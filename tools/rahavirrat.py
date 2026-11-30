"""Rahavirtakirja: energian, puhtaan teknologian ja puolustuksen rahavirrat 2019-2025.

Hakee julkiset sarjat raakana tiedostoihin data/rahavirrat/. Ajetaan Actionsista.
Vain vakiokirjasto.

Lähteet:
  - UN Comtrade public preview API (ei avainta): HS 27 (mineraalipolttoaineet),
    854140/854142/854143 (aurinkokennot/-moduulit), 850760 (Li-ion), 870380 (sähköautot).
  - Eurostat ext_st_eu27_2020sitc: EU:n ulkokauppa SITC 3 (polttoaineet) kumppaneittain.
  - Our World in Data -välitys SIPRIn sotilasmenoille; Maailmanpankin WDI SIPRIn TIV-sarjoille.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

OUT = "data/rahavirrat"
UA = "Mozilla/5.0 (ogas3 rahavirrat; research)"
VUODET = list(range(2019, 2026))
HS_PUHDAS = ["854140", "854142", "854143", "850760", "870380"]
EU27 = {"AUT": 40, "BEL": 56, "BGR": 100, "HRV": 191, "CYP": 196, "CZE": 203, "DNK": 208,
        "EST": 233, "FIN": 246, "FRA": 251, "DEU": 276, "GRC": 300, "HUN": 348, "IRL": 372,
        "ITA": 380, "LVA": 428, "LTU": 440, "LUX": 442, "MLT": 470, "NLD": 528, "POL": 616,
        "PRT": 620, "ROU": 642, "SVK": 703, "SVN": 705, "ESP": 724, "SWE": 752}
loki = []


def hae(url, yritykset=4, odotus=5):
    for i in range(yritykset):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
            loki.append({"url": url, "ok": True, "tavuja": len(b)})
            return b
        except urllib.error.HTTPError as e:
            viesti = f"HTTP {e.code}"
            if e.code in (400, 403, 404):
                loki.append({"url": url, "ok": False, "virhe": viesti})
                return None
        except Exception as e:  # noqa: BLE001
            viesti = f"{type(e).__name__}: {e}"
        print(f"  yritys {i + 1}: {viesti} {url[:120]}", flush=True)
        time.sleep(odotus * (i + 1))
    loki.append({"url": url, "ok": False, "virhe": viesti})
    return None


def comtrade(reporters, partner, cmds, flows, vuodet):
    q = urllib.parse.urlencode({
        "reporterCode": ",".join(str(r) for r in reporters), "period": ",".join(str(v) for v in vuodet),
        "partnerCode": str(partner), "cmdCode": ",".join(cmds), "flowCode": ",".join(flows),
        "includeDesc": "true"}, safe=",")
    b = hae("https://comtradeapi.un.org/public/v1/preview/C/A/HS?" + q)
    time.sleep(2)
    if not b:
        return []
    j = json.loads(b)
    rivit = j.get("data") or []
    if j.get("count", 0) >= 500 or len(rivit) >= 500:
        print("  VAROITUS: 500 rivin raja täyttyi", flush=True)
        loki.append({"varoitus": "500 rivin raja", "reporters": reporters, "vuodet": vuodet})
    keep = ("refYear", "reporterCode", "reporterISO", "flowCode", "partnerCode", "partnerISO",
            "cmdCode", "primaryValue", "netWgt", "isReported", "isAggregate")
    return [{k: r.get(k) for k in keep} for r in rivit]


def kirjoita(nimi, data):
    with open(f"{OUT}/{nimi}", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
    print(f"  -> {nimi}", flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    # 1. USA, Kiina, Intia: energia ja puhdas teknologia, maailma kumppanina
    print("Comtrade: USA/CHN/IND x maailma", flush=True)
    a = []
    for v in VUODET:  # preview: yksi vuosi kyselyä kohden
        a += comtrade([842, 156, 699], 0, ["27"] + HS_PUHDAS, ["M", "X"], [v])
    kirjoita("comtrade_suuret_maailma.json", a)

    # 2. Venäjän energiavienti peiliaineistona: tuojien raportoima tuonti Venäjältä
    print("Comtrade: tuonti Venäjältä (peili)", flush=True)
    b = []
    for v in VUODET:
        b += comtrade([842, 156, 699, 792, 392, 410] + list(EU27.values()), 643, ["27"], ["M"], [v])
    kirjoita("comtrade_tuonti_venajalta.json", b)

    # 3. EU-maiden puhtaan teknologian tuonti Kiinasta
    print("Comtrade: EU27 tuonti Kiinasta (puhdas teknologia)", flush=True)
    if os.path.exists(f"{OUT}/comtrade_eu_tuonti_kiinasta.json") and os.path.getsize(f"{OUT}/comtrade_eu_tuonti_kiinasta.json") > 100:
        print("  olemassa, ohitetaan", flush=True)
    else:
        c = []
        for v in VUODET:
            c += comtrade(list(EU27.values()), 156, HS_PUHDAS, ["M"], [v])
        kirjoita("comtrade_eu_tuonti_kiinasta.json", c)

    # 4. EU-maiden energiatuonti Yhdysvalloista ja maailmasta (HS 27)
    print("Comtrade: EU27 HS27 tuonti USA:sta", flush=True)
    d = []
    for v in VUODET:
        d += comtrade(list(EU27.values()), 842, ["27"], ["M"], [v])
    kirjoita("comtrade_eu_tuonti_usasta.json", d)

    # 5. Eurostat: EU:n ulkokauppa SITC3 kumppaneittain
    print("Eurostat SITC3", flush=True)
    base = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ext_st_eu27_2020sitc"
    for nimi, params in {
        "eurostat_sitc3.json": [("sitc06", "SITC3"), ("geo", "EU27_2020"), ("partner", "EXT_EU27_2020"), ("partner", "US"),
                                ("partner", "RU"), ("partner", "NO"), ("partner", "CN"), ("partner", "IN"),
                                ("partner", "QA"), ("partner", "DZ"), ("partner", "GB"), ("partner", "AE"), ("partner", "SA"), ("partner", "KZ"), ("sinceTimePeriod", "2019")],
    }.items():
        bb = hae(base + "?" + urllib.parse.urlencode(params))
        if bb:
            kirjoita(nimi, json.loads(bb))
    # Kaikki saatavilla olevat kumppanit (tuonti, arvo) suurimman toimittajan määrittämiseksi
    bb = hae(base + "?" + urllib.parse.urlencode([("sitc06", "SITC3"), ("geo", "EU27_2020"), ("stk_flow", "IMP"),
                                                  ("indic_et", "TRD_VAL"), ("sinceTimePeriod", "2019")]))
    if bb:
        kirjoita("eurostat_sitc3_kaikki.json", json.loads(bb))

    # 6. SIPRI via OWID (CSV)
    print("OWID/SIPRI", flush=True)
    for slug in ("military-spending-sipri",):
        bb = hae(f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true")
        if bb:
            with open(f"{OUT}/owid_{slug}.csv", "wb") as f:
                f.write(bb)
            print(f"  -> owid_{slug}.csv", flush=True)

    # 7. Maailmanpankki WDI: SIPRI TIV (asetuonti/-vienti), sotilasmenot USD, energian nettotuonti % kulutuksesta
    print("Maailmanpankki WDI", flush=True)
    maat = "USA;CHN;IND;RUS;EUU;WLD;UKR;AUT;BEL;BGR;HRV;CYP;CZE;DNK;EST;FIN;FRA;DEU;GRC;HUN;IRL;ITA;LVA;LTU;LUX;MLT;NLD;POL;PRT;ROU;SVK;SVN;ESP;SWE"
    for ind in ("MS.MIL.MPRT.KD", "MS.MIL.XPRT.KD", "MS.MIL.XPND.CD", "EG.IMP.CONS.ZS"):
        bb = hae(f"https://api.worldbank.org/v2/country/{maat}/indicator/{ind}?format=json&date=2015:2025&per_page=2000")
        if bb:
            j = json.loads(bb)
            rivit = j[1] if isinstance(j, list) and len(j) > 1 and j[1] else []
            kirjoita(f"wdi_{ind}.json", [{"maa": x["countryiso3code"], "vuosi": int(x["date"]), "arvo": x["value"]}
                                         for x in rivit])

    kirjoita("loki.json", loki)
    ok = sum(1 for x in loki if x.get("ok"))
    print(f"valmis: {ok}/{len(loki)} pyyntöä onnistui", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
