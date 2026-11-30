"""Q-010 mittauskoodi. Lukittuu yhdistettäessä yhdessä q010.md:n kanssa.

Käyttö:
  python3 ennakkorekisteroinnit/korjauskyky/q010.py arvio [vuosi_loppu]   # päätössäännöt (loppuarvio 2031)
  python3 ennakkorekisteroinnit/korjauskyky/q010.py seuranta             # kuvaileva vuosiseuranta, ei päätöksiä
  python3 ennakkorekisteroinnit/korjauskyky/q010.py testi                # synteettinen testi

Syötteet (eivät lukittuja, ne ovat dataa):
  data/rahavirrat/eurostat_sitc3_kaikki.json   Eurostat ext_st_eu27_2020sitc, SITC3, IMP, TRD_VAL, kuukausittain
  data/rahavirrat/wdi_MS.MIL.MPRT.KD.json      SIPRI TIV tuonti (WDI)
  data/rahavirrat/wdi_MS.MIL.XPRT.KD.json      SIPRI TIV vienti (WDI)
  data/q010/kasisyotteet.json                  käsin kirjatut arvot lähteineen (EDA, SIPRI-julkaisut, EDIP)

Vain vakiokirjasto.
"""
import json
import os
import sys

RAHA = "data/rahavirrat"
KASI = "data/q010/kasisyotteet.json"
OUT = "ennakkorekisteroinnit/korjauskyky/tulokset"

# Eurostat-datasetin yksittäiset maat (aggregaatit pois). Kiinteä lista.
MAAT = ["NO", "CH", "UK", "TR", "UA", "RU", "DZ", "EG", "LY", "MA", "TN", "ZA", "NG", "CA", "US", "MX", "AR",
        "BR", "CL", "KZ", "CN_X_HK", "HK", "JP", "KR", "TW", "IN", "IR", "ID", "MY", "SG", "TH", "VN", "IL",
        "SA", "AE", "AU"]
MITTAUS = [2027, 2028, 2029, 2030]
ENNEN = list(range(2015, 2022))          # 2015-2021: ennen hyökkäystä
ANKKURI_E = 0.75                          # osuus Venäjän 2021 osuudesta
EDA_RAJA = 35.0                           # EDA:n yhteishankintojen vertailuarvo (%)
SIPRI_US_2021_25 = 58.0                   # SIPRI 3/2026: USA:n osuus eurooppalaisten Nato-maiden tuonnista


# ---------- lukeminen ----------

def energia_osuudet(e):
    """Palauttaa {vuosi: {"kk": n, "osuus": {maa: %}}} vuosittain, vain täydet 12 kk."""
    dims, size = e["id"], e["size"]
    idx = {d: e["dimension"][d]["category"]["index"] for d in dims}

    def arvo(p, t):
        pos = 0
        for d, s in zip(dims, size):
            k = {"partner": p, "time": t}.get(d) or next(iter(idx[d]))
            pos = pos * s + idx[d][k]
        return e["value"].get(str(pos))

    acc, kk = {}, {}
    for t in idx["time"]:
        y = int(t[:4])
        tot = arvo("EXT_EU27_2020", t)
        if tot is None:
            continue
        kk[y] = kk.get(y, 0) + 1
        a = acc.setdefault(y, {"EXT": 0.0})
        a["EXT"] += tot
        for p in MAAT:
            v = arvo(p, t)
            if v:
                a[p] = a.get(p, 0.0) + v
    out = {}
    for y, a in acc.items():
        if kk[y] == 12 and a["EXT"] > 0:
            out[y] = {"kk": 12, "osuus": {p: 100 * a.get(p, 0.0) / a["EXT"] for p in MAAT}}
    return out


def tiv_netto(tuonti, vienti, maa="EUU"):
    im = {x["vuosi"]: x["arvo"] for x in tuonti if x["maa"] == maa and x["arvo"] is not None}
    ex = {x["vuosi"]: x["arvo"] for x in vienti if x["maa"] == maa and x["arvo"] is not None}
    return {y: (ex[y] - im[y]) / 1e6 for y in im if y in ex}


def ka(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


# ---------- päätössäännöt ----------

def m1(kasi):
    """Jäsenmaat estävät: EDA:n yhteishankintaosuus pysyy alle 35 %."""
    s = {int(y): v["arvo"] for y, v in kasi.get("eda_yhteishankinta_pct", {}).items() if v.get("arvo") is not None}
    vuodet = [y for y in (2026, 2027, 2028, 2029) if y in s]
    if len(vuodet) < 3:
        return {"tila": "ei mitattavissa", "vuodet": vuodet}
    yli = [y for y in vuodet if s[y] >= EDA_RAJA]
    perakkain = any(y in yli and y + 1 in yli for y in yli)
    if perakkain:
        tila = "kumoutui"
    elif not yli:
        tila = "tuettu"
    else:
        tila = "ratkaisematon"
    return {"tila": tila, "arvot": {y: s[y] for y in vuodet}}


def m2(netto, kasi):
    """Raha liikkuu, kapasiteetti ei: menot kasvavat mutta EU pysyy suurten asejärjestelmien nettotuojana."""
    ankkuri = min(netto[y] for y in ENNEN if y in netto) if all(y in netto for y in ENNEN) else None
    mitt = [netto.get(y) for y in MITTAUS]
    if ankkuri is None or any(v is None for v in mitt):
        return {"tila": "ei mitattavissa", "puuttuu": [y for y, v in zip(MITTAUS, mitt) if v is None]}
    eda = {int(y): v["arvo"] for y, v in kasi.get("eda_menot_mrd_eur", {}).items() if v.get("arvo") is not None}
    menot_kasvoi = (2025 in eda and 2029 in eda and eda[2029] > eda[2025]) if eda else None
    k = ka(mitt)
    if k <= 0 and menot_kasvoi:
        tila = "tuettu"
    elif k >= ankkuri:
        tila = "kumoutui"
    else:
        tila = "ratkaisematon"
    return {"tila": tila, "netto_ka_2027_2030": k, "ankkuri_min_2015_2021": ankkuri, "menot_kasvoi": menot_kasvoi}


def m4(osuudet, kasi):
    """Riippuvuus siirtyy: energia (suurin muu kuin Venäjä) ja aseet (SIPRI USA-osuus + nettotuonti)."""
    if 2021 not in osuudet:
        return {"tila": "ei mitattavissa", "syy": "2021 puuttuu"}
    raja = ANKKURI_E * osuudet[2021]["osuus"]["RU"]
    vuodet = [y for y in MITTAUS if y in osuudet]
    if len(vuodet) < 4:
        energia = {"tila": "ei mitattavissa", "vuodet": vuodet}
    else:
        suurin = {}
        for y in vuodet:
            muut = {p: s for p, s in osuudet[y]["osuus"].items() if p != "RU"}
            p = max(muut, key=muut.get)
            suurin[y] = (p, muut[p])
        k = ka([s for _, s in suurin.values()])
        tila = "tuettu" if k >= raja else "kumoutui" if k < 15.0 else "ratkaisematon"
        energia = {"tila": tila, "ka": k, "raja": raja, "suurin": suurin}
    us = kasi.get("sipri_us_osuus_euro_nato_pct", {}).get("2026-2030", {}).get("arvo")
    return {"energia": energia, "us_osuus_2026_2030": us}


def m4_aseet(us, m2tulos):
    if us is None or m2tulos.get("netto_ka_2027_2030") is None:
        return "ei mitattavissa"
    if us < SIPRI_US_2021_25 and m2tulos["netto_ka_2027_2030"] <= 0:
        return "tuettu"
    if us >= SIPRI_US_2021_25:
        return "ei siirtymää (USA-riippuvuus ennallaan tai kasvanut)"
    return "kumoutui"


def arvio():
    e = json.load(open(f"{RAHA}/eurostat_sitc3_kaikki.json", encoding="utf-8"))
    tu = json.load(open(f"{RAHA}/wdi_MS.MIL.MPRT.KD.json", encoding="utf-8"))
    vi = json.load(open(f"{RAHA}/wdi_MS.MIL.XPRT.KD.json", encoding="utf-8"))
    kasi = json.load(open(KASI, encoding="utf-8")) if os.path.exists(KASI) else {}
    osuudet, netto = energia_osuudet(e), tiv_netto(tu, vi)
    r2 = m2(netto, kasi)
    r4 = m4(osuudet, kasi)
    r4["aseet"] = m4_aseet(r4.pop("us_osuus_2026_2030"), r2)
    tulos = {"M1": m1(kasi), "M2": r2, "M3": "kuvaileva, ei päätössääntöä (q010.md)", "M4": r4}
    tulos["korjaus_onnistui"] = (
        tulos["M1"]["tila"] == "kumoutui" and r2["tila"] == "kumoutui"
        and r4["energia"].get("tila") == "kumoutui" and r4["aseet"] in ("kumoutui",))
    return tulos


def seuranta():
    e = json.load(open(f"{RAHA}/eurostat_sitc3_kaikki.json", encoding="utf-8"))
    tu = json.load(open(f"{RAHA}/wdi_MS.MIL.MPRT.KD.json", encoding="utf-8"))
    vi = json.load(open(f"{RAHA}/wdi_MS.MIL.XPRT.KD.json", encoding="utf-8"))
    o = energia_osuudet(e)
    return {"energia_suurin": {y: max(((p, round(s, 1)) for p, s in v["osuus"].items()), key=lambda x: x[1])
                               for y, v in sorted(o.items())},
            "venaja": {y: round(v["osuus"]["RU"], 1) for y, v in sorted(o.items())},
            "tiv_netto": {y: round(v) for y, v in sorted(tiv_netto(tu, vi).items())}}


# ---------- testi ----------

def _eurostat_synteettinen(osuudet_vuosittain):
    """Rakentaa JSON-stat-rakenteen: osuudet_vuosittain {vuosi: {maa: %}}, EXT = 100 / kk."""
    partners = ["EXT_EU27_2020"] + MAAT
    times = [f"{y}-{m:02d}" for y in sorted(osuudet_vuosittain) for m in range(1, 13)]
    dims = ["freq", "stk_flow", "indic_et", "partner", "sitc06", "geo", "time"]
    size = [1, 1, 1, len(partners), 1, 1, len(times)]
    dim = {d: {"category": {"index": {}}} for d in dims}
    for d, v in (("freq", "M"), ("stk_flow", "IMP"), ("indic_et", "TRD_VAL"), ("sitc06", "SITC3"), ("geo", "EU27_2020")):
        dim[d]["category"]["index"] = {v: 0}
    dim["partner"]["category"]["index"] = {p: i for i, p in enumerate(partners)}
    dim["time"]["category"]["index"] = {t: i for i, t in enumerate(times)}
    val = {}
    for pi, p in enumerate(partners):
        for ti, t in enumerate(times):
            y = int(t[:4])
            v = 100.0 if p == "EXT_EU27_2020" else osuudet_vuosittain[y].get(p, 0.0)
            if v:
                val[str(pi * len(times) + ti)] = v / 12
    return {"id": dims, "size": size, "dimension": dim, "value": val}


def testi():
    vika = 0

    def tarkista(nimi, saatu, odotus):
        nonlocal vika
        ok = saatu == odotus
        vika += not ok
        print(("OK   " if ok else "VIKA ") + f"{nimi}: {saatu!r} (odotus {odotus!r})")

    base = {y: {"RU": 26.6, "US": 8.6, "NO": 7.7} for y in range(2019, 2022)}
    siirto = {**base, **{y: {"RU": 3.0, "US": 22.0, "NO": 12.0} for y in MITTAUS}}
    hajautus = {**base, **{y: {"RU": 0.0, "US": 12.0, "NO": 11.0} for y in MITTAUS}}
    o1 = energia_osuudet(_eurostat_synteettinen(siirto))
    tarkista("energia-osuus palautuu", round(o1[2027]["osuus"]["US"], 6), 22.0)
    tarkista("M4 energia siirtymä", m4(o1, {})["energia"]["tila"], "tuettu")
    tarkista("M4 energia hajautus", m4(energia_osuudet(_eurostat_synteettinen(hajautus)), {})["energia"]["tila"],
             "kumoutui")
    kesken = {k: v for k, v in siirto.items() if k != 2030}
    tarkista("M4 puuttuva vuosi", m4(energia_osuudet(_eurostat_synteettinen(kesken)), {})["energia"]["tila"],
             "ei mitattavissa")

    netto = {y: 4000.0 for y in ENNEN}
    netto.update({y: -500.0 for y in MITTAUS})
    kasi = {"eda_menot_mrd_eur": {"2025": {"arvo": 418}, "2029": {"arvo": 520}}}
    tarkista("M2 nettotuoja + menot kasvoi", m2(netto, kasi)["tila"], "tuettu")
    netto2 = {**netto, **{y: 4500.0 for y in MITTAUS}}
    tarkista("M2 palautui", m2(netto2, kasi)["tila"], "kumoutui")
    netto3 = {**netto, **{y: 1000.0 for y in MITTAUS}}
    tarkista("M2 välissä", m2(netto3, kasi)["tila"], "ratkaisematon")

    k1 = {"eda_yhteishankinta_pct": {str(y): {"arvo": v} for y, v in ((2026, 25), (2027, 27), (2028, 30), (2029, 31))}}
    tarkista("M1 alle rajan", m1(k1)["tila"], "tuettu")
    k2 = {"eda_yhteishankinta_pct": {str(y): {"arvo": v} for y, v in ((2026, 30), (2027, 36), (2028, 37), (2029, 33))}}
    tarkista("M1 kaksi peräkkäin yli", m1(k2)["tila"], "kumoutui")
    k3 = {"eda_yhteishankinta_pct": {str(y): {"arvo": v} for y, v in ((2026, 30), (2027, 36), (2028, 33), (2029, 36))}}
    tarkista("M1 yli mutta ei peräkkäin", m1(k3)["tila"], "ratkaisematon")
    tarkista("M1 liian vähän dataa", m1({})["tila"], "ei mitattavissa")

    tarkista("M4 aseet siirtymä", m4_aseet(50.0, {"netto_ka_2027_2030": -500}), "tuettu")
    tarkista("M4 aseet ennallaan", m4_aseet(60.0, {"netto_ka_2027_2030": -500}),
             "ei siirtymää (USA-riippuvuus ennallaan tai kasvanut)")
    tarkista("M4 aseet korjaus", m4_aseet(50.0, {"netto_ka_2027_2030": 2000}), "kumoutui")
    print("vikoja", vika)
    return 1 if vika else 0


def main():
    tila = sys.argv[1] if len(sys.argv) > 1 else ""
    if tila == "testi":
        return testi()
    if tila in ("arvio", "seuranta"):
        t = arvio() if tila == "arvio" else seuranta()
        os.makedirs(OUT, exist_ok=True)
        f = f"{OUT}/q010-{tila}.json"
        json.dump(t, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
        print(json.dumps(t, ensure_ascii=False, default=str)[:3000])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
