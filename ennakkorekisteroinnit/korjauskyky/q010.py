"""Q-010 mittauskoodi. Lukittuu yhdistettäessä yhdessä q010.md:n kanssa.

Käyttö:
  python3 ennakkorekisteroinnit/korjauskyky/q010.py arvio      # loppuarvio (aikaisintaan 30.9.2031)
  python3 ennakkorekisteroinnit/korjauskyky/q010.py seuranta   # kuvaileva vuosiseuranta, ei luokituksia
  python3 ennakkorekisteroinnit/korjauskyky/q010.py testi       # synteettiset ja puutteellisten syötteiden testit

Syötteet (dataa, eivät lukittuja):
  data/rahavirrat/eurostat_sitc3_kaikki.json   Eurostat ext_st_eu27_2020sitc, SITC3, IMP, TRD_VAL, kuukausittain
  data/rahavirrat/wdi_MS.MIL.MPRT.KD.json      SIPRI TIV tuonti (Maailmanpankki WDI)
  data/rahavirrat/wdi_MS.MIL.XPRT.KD.json      SIPRI TIV vienti (Maailmanpankki WDI)
  data/q010/kasisyotteet.json                  käsin kirjatut arvot lähteineen; korjaukset kentässä _korjaukset

Tilat: "tuettu" | "ei tuettu" | "ei arvioitavissa"; lisäksi M4 energialla "Venäjä-paluu" ja M3:lla
"kuvaileva" / "ei julkaistu". Säännöt ovat yksipuolisia: "ei tuettu" ei osoita vastakkaista väitettä.
Puuttuva tieto on None, ei 0 eikä False. Virheellinen syöte ei päädy luokitteluun.

Vain vakiokirjasto.
"""
import datetime
import hashlib
import json
import math
import os
import sys

RAHA = "data/rahavirrat"
KASI = "data/q010/kasisyotteet.json"
OUT = "ennakkorekisteroinnit/korjauskyky/tulokset"

TUETTU, EI_TUETTU, EI_ARV = "tuettu", "ei tuettu", "ei arvioitavissa"
PALUU = "Venäjä-paluu"

# Eurostat-datasetin yksittäiset maat (aggregaatit pois). Kiinteä populaatio kaikille vuosille.
MAAT = ["NO", "CH", "UK", "TR", "UA", "RU", "DZ", "EG", "LY", "MA", "TN", "ZA", "NG", "CA", "US", "MX", "AR",
        "BR", "CL", "KZ", "CN_X_HK", "HK", "JP", "KR", "TW", "IN", "IR", "ID", "MY", "SG", "TH", "VN", "IL",
        "SA", "AE", "AU"]
KOKO = "EXT_EU27_2020"
ODOTETUT = {"freq": "M", "stk_flow": "IMP", "indic_et": "TRD_VAL", "sitc06": "SITC3", "geo": "EU27_2020"}
MITTAUS = [2027, 2028, 2029, 2030]
ANKKURIVUOSI = 2021


class Syotevirhe(Exception):
    pass


class Rakennevirhe(Syotevirhe):
    pass


def luku(x, mista):
    """Hyväksyy vain äärellisen int/float-luvun (ei bool, ei merkkijono). None -> None."""
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise Syotevirhe(f"{mista}: ei äärellinen luku: {x!r}")
    return float(x)


# ---------- käsisyötteet ----------

def kasisyotteet(raaka):
    """Palauttaa (syötteet, korjaushistoria). Korjaukset sovelletaan kirjauspäivän mukaan nousevasti;
    samana päivänä kirjatut tiedostojärjestyksessä. Raakasyötettä ei muuteta."""
    k = json.loads(json.dumps(raaka))  # syväkopio
    historia = []
    korj = list(enumerate(raaka.get("_korjaukset", [])))
    for _, kor in sorted(korj, key=lambda x: (x[1].get("kirjattu", ""), x[0])):
        kentta, avain = kor["kentta"], str(kor["avain"])
        vanha = k.setdefault(kentta, {}).get(avain)
        k[kentta][avain] = {"arvo": kor["arvo"], "lahde": kor.get("lahde"), "kirjattu": kor.get("kirjattu")}
        historia.append({"kentta": kentta, "avain": avain, "vanha": None if vanha is None else vanha.get("arvo"),
                         "uusi": kor["arvo"], "kirjattu": kor.get("kirjattu"), "lahde": kor.get("lahde")})
    return k, historia


def arvo(k, kentta, avain):
    v = k.get(kentta, {}).get(str(avain))
    if v is None:
        return None
    if not isinstance(v, dict) or "arvo" not in v:
        raise Syotevirhe(f"{kentta}/{avain}: odotettiin {{'arvo': ...}}")
    return luku(v["arvo"], f"{kentta}/{avain}")


# ---------- Eurostat ----------

def energia_osuudet(e):
    """Palauttaa {vuosi: {"osuus": {maa: % tai None}, "puuttuvat": [maat]}} vuosille, joilla kokonaisuudesta on
    kuukaudet 01-12. Eurostat tallentaa nollat eksplisiittisesti (tarkistettu 30.11.2026), joten maan
    puuttuva kuukausi on puuttuvaa tietoa: maan vuosiosuus on None ja maa listataan kenttään "puuttuvat".
    Kaikki rakenne- ja arvovirheet nostetaan Rakennevirheenä."""
    try:
        dims, size = e["id"], e["size"]
        if not isinstance(dims, list) or not isinstance(size, list) or len(dims) != len(size):
            raise Rakennevirhe("id/size ristiriitainen")
        idx = {d: e["dimension"][d]["category"]["index"] for d in dims}
        if set(dims) != set(ODOTETUT) | {"partner", "time"}:
            raise Rakennevirhe(f"odottamattomat dimensiot: {dims}")
        for d, odot in ODOTETUT.items():
            if list(idx[d].keys()) != [odot]:
                raise Rakennevirhe(f"dimensio {d}: odotettiin vain {odot}, saatiin {list(idx[d].keys())}")
        for d, s in zip(dims, size):
            if sorted(idx[d].values()) != list(range(s)):
                raise Rakennevirhe(f"dimension {d} indeksit eivät vastaa kokoa {s}")
        arvot = e["value"]
        if isinstance(arvot, list):
            arvot = {str(i): v for i, v in enumerate(arvot) if v is not None}

        def lue(p, t):
            if p not in idx["partner"]:
                return None
            pos = 0
            for d, s in zip(dims, size):
                k = {"partner": p, "time": t}.get(d) or ODOTETUT[d]
                pos = pos * s + idx[d][k]
            v = arvot.get(str(pos))
            return None if v is None else luku(v, f"Eurostat {p} {t}")

        kok, maa, kuukaudet = {}, {}, {}
        for t in idx["time"]:
            y, m = int(t[:4]), int(t[5:7])
            v = lue(KOKO, t)
            if v is None:
                continue
            kuukaudet.setdefault(y, set()).add(m)
            kok[y] = kok.get(y, 0.0) + v
            for p in MAAT:
                w = lue(p, t)
                if w is not None:
                    s = maa.setdefault((y, p), [0.0, set()])
                    s[0] += w
                    s[1].add(m)
    except Rakennevirhe:
        raise
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, Syotevirhe) as x:
        raise Rakennevirhe(f"{type(x).__name__}: {x}") from x
    out = {}
    taysi = set(range(1, 13))
    for y in kok:
        if kuukaudet[y] != taysi or kok[y] <= 0:
            continue
        osuus, puuttuvat = {}, []
        for p in MAAT:
            s = maa.get((y, p))
            if s is not None and s[1] == taysi:
                osuus[p] = 100 * s[0] / kok[y]
            else:
                osuus[p] = None
                puuttuvat.append(p)
        out[y] = {"osuus": osuus, "puuttuvat": puuttuvat}
    return out


# ---------- WDI ----------

def tiv_netto(tuonti, vienti, maa="EUU"):
    def sarja(rivit, nimi):
        out = {}
        for x in rivit:
            if x.get("maa") == maa:
                v = luku(x.get("arvo"), f"WDI {nimi} {x.get('vuosi')}")
                if v is not None:
                    out[int(x["vuosi"])] = v
        return out
    im, ex = sarja(tuonti, "tuonti"), sarja(vienti, "vienti")
    return {y: (ex[y] - im[y]) / 1e6 for y in im if y in ex}


def ka(xs):
    return sum(xs) / len(xs) if xs else None


# ---------- päätössäännöt (yksipuoliset) ----------

def m1(k):
    """Tuettu: EDA:n yhteishankintaosuus < 35 % jokaisena vuonna 2027-2030."""
    try:
        s = {y: arvo(k, "eda_yhteishankinta_pct", y) for y in MITTAUS}
    except Syotevirhe as x:
        return {"tila": EI_ARV, "syy": str(x)}
    puuttuu = [y for y, v in s.items() if v is None]
    if puuttuu:
        return {"tila": EI_ARV, "puuttuu": puuttuu, "arvot": s}
    return {"tila": TUETTU if all(v < 35.0 for v in s.values()) else EI_TUETTU, "arvot": s}


def m2(netto, k):
    """Tuettu: TIV-netto ka 2027-2030 <= 0 ja EDA-menot 2029 > 2025 (nimellisinä euroina)."""
    if netto is None:
        return {"tila": EI_ARV, "syy": "TIV-syöte virheellinen"}
    try:
        e25, e29 = arvo(k, "eda_menot_mrd_eur", 2025), arvo(k, "eda_menot_mrd_eur", 2029)
    except Syotevirhe as x:
        return {"tila": EI_ARV, "syy": str(x)}
    mitt = {y: netto.get(y) for y in MITTAUS}
    puuttuu = [f"TIV {y}" for y, v in mitt.items() if v is None] + \
              [f"EDA {y}" for y, v in ((2025, e25), (2029, e29)) if v is None]
    if puuttuu:
        return {"tila": EI_ARV, "puuttuu": puuttuu}
    kn = ka(list(mitt.values()))
    return {"tila": TUETTU if (kn <= 0 and e29 > e25) else EI_TUETTU, "netto_ka_2027_2030": kn,
            "eda_2025": e25, "eda_2029": e29}


def m4_energia(osuudet):
    """Järjestys:
    1. Venäjä-paluu: jos jonakin mittausvuonna, jolta Venäjän ja kaikkien muiden maiden osuudet ovat
       tiedossa, Venäjän osuus on vähintään yhtä suuri kuin minkään muun maan (tasapeli = paluu), tila on
       "Venäjä-paluu". Tämä ohittaa muiden vuosien puutteet.
    2. Ei arvioitavissa: ankkuri (Venäjän 2021 osuus) puuttuu tai on 0, tai jokin mittausvuosi puuttuu tai
       jonkin maan osuus jonakin mittausvuonna on None.
    3. Tuettu: suurin maakohtainen nelivuotiskeskiarvo (ei Venäjä) >= ankkuri. Muuten ei tuettu.
       Mittari on yksi seuraaja: kunkin maan oma keskiarvo 2027-2030, niistä suurin."""
    for y in MITTAUS:
        if y in osuudet and not osuudet[y]["puuttuvat"]:
            o = osuudet[y]["osuus"]
            if o["RU"] >= max(s for p, s in o.items() if p != "RU"):
                return {"tila": PALUU, "vuosi": y, "venaja": o["RU"]}
    anks = osuudet.get(ANKKURIVUOSI, {}).get("osuus", {}).get("RU")
    if anks is None or anks == 0.0:
        return {"tila": EI_ARV, "syy": "Venäjän 2021 osuus puuttuu tai on nolla"}
    puuttuu = [y for y in MITTAUS if y not in osuudet]
    vajaat = {y: osuudet[y]["puuttuvat"] for y in MITTAUS if y in osuudet and osuudet[y]["puuttuvat"]}
    if puuttuu or vajaat:
        return {"tila": EI_ARV, "puuttuu": puuttuu, "puuttuvat_maat": vajaat, "raja": anks}
    maa_ka = {p: ka([osuudet[y]["osuus"][p] for y in MITTAUS]) for p in MAAT if p != "RU"}
    seuraaja = max(sorted(maa_ka), key=lambda p: maa_ka[p])  # tasapelissä aakkosjärjestys
    return {"tila": TUETTU if maa_ka[seuraaja] >= anks else EI_TUETTU, "seuraaja": seuraaja,
            "seuraaja_ka": maa_ka[seuraaja], "raja": anks,
            "venaja": {y: osuudet[y]["osuus"]["RU"] for y in MITTAUS}}


def m4_aseet_kuvaileva(netto, k):
    try:
        us = {w: arvo(k, "sipri_us_osuus_euro_nato_pct", w) for w in ("2021-2025", "2026-2030")}
    except Syotevirhe as x:
        us = {"virhe": str(x)}
    return {"tila": "kuvaileva", "sipri_us_osuus_euro_nato": us,
            "tiv_netto": None if netto is None else {y: netto.get(y) for y in [2025] + MITTAUS}}


def m3_kuvaileva(k):
    """Kirjaus: avain = toimen tunniste, arvo = {"vuosi", "luokka" ("ammus"|"ohjus"), "lahde"}."""
    kirj = k.get("edip_12_4_kaytto", {})
    if not kirj:
        return {"tila": "ei julkaistu", "kirjaukset": {}}
    virheet = []
    for tunn, v in kirj.items():
        if not isinstance(v, dict) or not all(x in v for x in ("vuosi", "luokka", "lahde")) \
                or v.get("luokka") not in ("ammus", "ohjus"):
            virheet.append(tunn)
    return {"tila": "kuvaileva", "kirjaukset": kirj, "virheelliset": virheet}


# ---------- ajot ----------

def tiiviste_tavut(b):
    return hashlib.sha256(b).hexdigest()


def lataa():
    polut = {"eurostat": f"{RAHA}/eurostat_sitc3_kaikki.json", "tiv_tuonti": f"{RAHA}/wdi_MS.MIL.MPRT.KD.json",
             "tiv_vienti": f"{RAHA}/wdi_MS.MIL.XPRT.KD.json", "kasi": KASI}
    puuttuvat = [n for n, p in polut.items() if not os.path.exists(p)]
    if puuttuvat:
        raise FileNotFoundError(f"syötetiedostot puuttuvat: {puuttuvat}")
    d, vintage = {}, {}
    for n, p in polut.items():
        b = open(p, "rb").read()  # sama tavujono tiivisteeseen ja jäsennykseen
        d[n] = json.loads(b.decode("utf-8"))
        vintage[n] = {"polku": p, "sha256": tiiviste_tavut(b)}
    return d, vintage


def laske(d):
    k, historia = kasisyotteet(d["kasi"])
    try:
        netto = tiv_netto(d["tiv_tuonti"], d["tiv_vienti"])
    except (Syotevirhe, KeyError, TypeError, ValueError):
        netto = None
    try:
        m4e = m4_energia(energia_osuudet(d["eurostat"]))
    except Rakennevirhe as x:
        m4e = {"tila": EI_ARV, "syy": f"Eurostat-rakenne: {x}"}
    return {"M1": m1(k), "M2": m2(netto, k), "M3": m3_kuvaileva(k), "M4_energia": m4e,
            "M4_aseet": m4_aseet_kuvaileva(netto, k), "_korjaushistoria": historia}


def seuranta(d):
    k, historia = kasisyotteet(d["kasi"])
    try:
        o, virhe = energia_osuudet(d["eurostat"]), None
    except Rakennevirhe as x:
        o, virhe = {}, str(x)
    suurin = {}
    for y, v in sorted(o.items()):
        tunnetut = {p: s for p, s in v["osuus"].items() if s is not None}
        if tunnetut:
            p = max(sorted(tunnetut), key=lambda q: tunnetut[q])  # valinta raaka-arvoista
            suurin[y] = (p, round(tunnetut[p], 1))
    try:
        netto = {y: round(v) for y, v in sorted(tiv_netto(d["tiv_tuonti"], d["tiv_vienti"]).items())}
    except (Syotevirhe, KeyError, TypeError, ValueError) as x:
        netto = {"virhe": str(x)}
    return {"eurostat_virhe": virhe, "energia_suurin": suurin,
            "venaja": {y: (None if v["osuus"]["RU"] is None else round(v["osuus"]["RU"], 1))
                       for y, v in sorted(o.items())},
            "tiv_netto": netto, "kasisyotteet": {kk: v for kk, v in k.items() if not kk.startswith("_")},
            "_korjaushistoria": historia}


# ---------- testit ----------

def _eurostat(osuudet_vuosittain, puuttuvat_kk=None, lisadim=None):
    """Synteettinen JSON-stat. osuudet_vuosittain {vuosi: {maa: %}}; kokonaisuus 100/kk; muut maat 0.
    puuttuvat_kk {(vuosi, maa): [kk,...]} poistaa havaintoja; lisadim {dim: [kategoriat]} rikkoo rakenteen."""
    puuttuvat_kk = puuttuvat_kk or {}
    partners = [KOKO] + MAAT
    times = [f"{y}-{m:02d}" for y in sorted(osuudet_vuosittain) for m in range(1, 13)]
    dims = ["freq", "stk_flow", "indic_et", "partner", "sitc06", "geo", "time"]
    kat = {d: [v] for d, v in ODOTETUT.items()}
    kat.update(lisadim or {})
    kat["partner"], kat["time"] = partners, times
    size = [len(kat[d]) for d in dims]
    dim = {d: {"category": {"index": {c: i for i, c in enumerate(kat[d])}}} for d in dims}
    val = {}
    for p in partners:
        for t in times:
            y, m = int(t[:4]), int(t[5:7])
            if m in puuttuvat_kk.get((y, p), []):
                continue
            v = 100.0 if p == KOKO else osuudet_vuosittain[y].get(p, 0.0)
            pos = 0
            for d, s in zip(dims, size):
                c = {"partner": p, "time": t}.get(d) or kat[d][0]
                pos = pos * s + dim[d]["category"]["index"][c]
            val[str(pos)] = v / 12
    return {"id": dims, "size": size, "dimension": dim, "value": val}


def _kasin_fixtuuri():
    """Itsenäinen, käsin indeksöity JSON-stat eri dimensiojärjestyksellä: time ensin, partner viimeisenä.
    Vain KOKO, RU ja US; kaikki muut maat puuttuvat -> niiden osuus None."""
    times = ["2021-%02d" % m for m in range(1, 13)]
    dims = ["time", "freq", "stk_flow", "indic_et", "sitc06", "geo", "partner"]
    size = [12, 1, 1, 1, 1, 1, 3]
    dim = {"time": {"category": {"index": {t: i for i, t in enumerate(times)}}},
           "partner": {"category": {"index": {"RU": 0, KOKO: 1, "US": 2}}}}
    for d, v in ODOTETUT.items():
        dim[d] = {"category": {"index": {v: 0}}}
    val = {}
    for ti in range(12):
        val[str(ti * 3 + 0)] = 2.0   # RU 24/vuosi
        val[str(ti * 3 + 1)] = 10.0  # KOKO 120/vuosi
        val[str(ti * 3 + 2)] = 1.0   # US 12/vuosi
    return {"id": dims, "size": size, "dimension": dim, "value": val}


def testi():
    vika = 0

    def t(nimi, saatu, odotus):
        nonlocal vika
        ok = saatu == odotus
        vika += not ok
        print(("OK   " if ok else "VIKA ") + f"{nimi}: {saatu!r}" + ("" if ok else f" (odotus {odotus!r})"))

    base = {2021: {"RU": 26.6, "US": 8.6, "NO": 7.7}}

    def mk(mitt, **vuodet):
        d = {**base, **{y: mitt for y in MITTAUS}}
        d.update({int(k_[1:]): v for k_, v in vuodet.items()})
        return d

    def m4(d, **kw):
        return m4_energia(energia_osuudet(_eurostat(d, **kw)))

    # Eurostat-jäsennys
    o = energia_osuudet(_eurostat(mk({"RU": 3.0, "US": 27.0, "NO": 12.0})))
    t("osuus palautuu", round(o[2027]["osuus"]["US"], 6), 27.0)
    t("eksplisiittinen nolla = 0", o[2027]["osuus"]["DZ"], 0.0)
    k1 = energia_osuudet(_kasin_fixtuuri())
    t("käsin indeksöity: RU 20 %", round(k1[2021]["osuus"]["RU"], 6), 20.0)
    t("käsin indeksöity: US 10 %", round(k1[2021]["osuus"]["US"], 6), 10.0)
    t("käsin indeksöity: puuttuva maa None", k1[2021]["osuus"]["NO"], None)
    vajaa = _eurostat(mk({"US": 27.0}), puuttuvat_kk={(2027, KOKO): [12]})
    t("kokonaisuus 11 kk -> vuosi pois", 2027 in energia_osuudet(vajaa), False)
    for nimi, rikki in (("lisädimensio", _eurostat(mk({"US": 27.0}), lisadim={"stk_flow": ["IMP", "EXP"]})),
                        ("ei dimension-avainta", {"id": ["a"], "size": [1]}),
                        ("merkkijonoarvo", {**_eurostat(base), "value": {"0": "x"}})):
        try:
            energia_osuudet(rikki)
            t(f"rakennevirhe: {nimi}", "ei havaittu", "Rakennevirhe")
        except Rakennevirhe:
            t(f"rakennevirhe: {nimi}", "Rakennevirhe", "Rakennevirhe")

    # M4 energia
    t("M4 tuettu, yksi seuraaja 27 >= 26,6", m4(mk({"RU": 3.0, "US": 27.0}))["tila"], TUETTU)
    t("M4 ei tuettu 22", m4(mk({"RU": 3.0, "US": 22.0}))["tila"], EI_TUETTU)
    t("M4 raja tasan = tuettu", m4(mk({"RU": 3.0, "US": 26.6}))["tila"], TUETTU)
    vuorottelu = mk({"RU": 3.0, "US": 30.0, "NO": 0.0}, y2029={"RU": 3.0, "US": 0.0, "NO": 30.0},
                    y2030={"RU": 3.0, "US": 0.0, "NO": 30.0})
    r = m4(vuorottelu)
    t("M4 vuorotteleva suurin ei ole yksi seuraaja", (r["tila"], round(r["seuraaja_ka"], 9)), (EI_TUETTU, 15.0))
    t("M4 Venäjä-paluu 85 %", m4(mk({"RU": 85.0, "US": 14.0}))["tila"], PALUU)
    t("M4 paluu vain yhtenä vuonna", m4(mk({"RU": 3.0, "US": 27.0}, y2029={"RU": 30.0, "US": 20.0}))["tila"], PALUU)
    t("M4 tasapeli RU=NO = paluu", m4(mk({"RU": 3.0, "US": 27.0}, y2028={"RU": 25.0, "NO": 25.0}))["tila"], PALUU)
    t("M4 tasapeli RU=US = paluu", m4(mk({"RU": 3.0, "US": 27.0}, y2028={"RU": 25.0, "US": 25.0}))["tila"], PALUU)
    t("M4 paluu ohittaa toisen vuoden puutteen",
      m4(mk({"RU": 3.0, "US": 27.0}, y2029={"RU": 30.0, "US": 20.0}), puuttuvat_kk={(2028, "US"): [5]})["tila"], PALUU)
    t("M4 paluu ohittaa puuttuvan ankkurin",
      m4({y: {"RU": 30.0, "US": 20.0} for y in MITTAUS})["tila"], PALUU)
    t("M4 2021 puuttuu", m4({y: {"RU": 3.0, "US": 27.0} for y in MITTAUS})["tila"], EI_ARV)
    t("M4 ankkuri nolla", m4({2021: {"US": 8.6}, **{y: {"RU": 3.0, "US": 27.0} for y in MITTAUS}})["tila"], EI_ARV)
    r = m4(mk({"RU": 3.0, "US": 27.0}), puuttuvat_kk={(2028, "US"): [5, 6]})
    t("M4 maan puuttuva kuukausi", (r["tila"], r["puuttuvat_maat"]), (EI_ARV, {2028: ["US"]}))
    t("M4 Venäjän puuttuva kuukausi mittausvuonna",
      m4(mk({"RU": 3.0, "US": 27.0}), puuttuvat_kk={(2027, "RU"): [1]})["tila"], EI_ARV)
    t("M4 mittausvuosi puuttuu", m4({k_: v for k_, v in mk({"RU": 3.0, "US": 27.0}).items() if k_ != 2030})["tila"],
      EI_ARV)
    kaikki_pois = {(2027, p): list(range(1, 13)) for p in MAAT}
    t("M4 kaikki maat puuttuvat -> ei 'ei tuettu'", m4(mk({"US": 27.0}), puuttuvat_kk=kaikki_pois)["tila"], EI_ARV)

    # TIV
    tu = [{"maa": "EUU", "vuosi": 2027, "arvo": 3e9}, {"maa": "EUU", "vuosi": 2028, "arvo": None}]
    vi = [{"maa": "EUU", "vuosi": 2027, "arvo": 1e9}, {"maa": "EUU", "vuosi": 2028, "arvo": 5e9}]
    t("tiv_netto etumerkki ja None", tiv_netto(tu, vi), {2027: -2000.0})
    try:
        tiv_netto([{"maa": "EUU", "vuosi": 2027, "arvo": "3"}], vi)
        t("tiv_netto merkkijono", "ei havaittu", "Syotevirhe")
    except Syotevirhe:
        t("tiv_netto merkkijono", "Syotevirhe", "Syotevirhe")

    # M1
    def kk(vals):
        return {"eda_yhteishankinta_pct": {str(y): {"arvo": v} for y, v in vals.items()}}
    t("M1 tuettu", m1(kk({2027: 25, 2028: 27, 2029: 30, 2030: 31}))["tila"], TUETTU)
    t("M1 ei tuettu", m1(kk({2027: 25, 2028: 36, 2029: 30, 2030: 31}))["tila"], EI_TUETTU)
    t("M1 35 tasan ei tuettu", m1(kk({2027: 25, 2028: 35, 2029: 30, 2030: 31}))["tila"], EI_TUETTU)
    t("M1 vuosi puuttuu", m1(kk({2027: 25, 2028: 27, 2029: 30}))["tila"], EI_ARV)
    t("M1 merkkijono", m1(kk({2027: "24", 2028: 27, 2029: 30, 2030: 31}))["tila"], EI_ARV)
    t("M1 bool", m1(kk({2027: True, 2028: 27, 2029: 30, 2030: 31}))["tila"], EI_ARV)
    t("M1 NaN", m1(kk({2027: float("nan"), 2028: 27, 2029: 30, 2030: 31}))["tila"], EI_ARV)
    t("M1 väärä rakenne", m1({"eda_yhteishankinta_pct": {"2027": 24}})["tila"], EI_ARV)

    # M2
    netto = {y: -500.0 for y in MITTAUS}

    def eda(a, b):
        return {"eda_menot_mrd_eur": {"2025": {"arvo": a}, "2029": {"arvo": b}}}
    t("M2 tuettu", m2(netto, eda(418, 520))["tila"], TUETTU)
    t("M2 netto tasan 0 tuettu", m2({y: 0.0 for y in MITTAUS}, eda(418, 520))["tila"], TUETTU)
    t("M2 netto positiivinen", m2({y: 500.0 for y in MITTAUS}, eda(418, 520))["tila"], EI_TUETTU)
    t("M2 menot eivät kasvaneet", m2(netto, eda(418, 400))["tila"], EI_TUETTU)
    t("M2 merkkijonot eivät vertaudu", m2(netto, eda("418", "50"))["tila"], EI_ARV)
    t("M2 EDA 2029 puuttuu", m2(netto, {"eda_menot_mrd_eur": {"2025": {"arvo": 418}}})["tila"], EI_ARV)
    t("M2 TIV-vuosi puuttuu", m2({2027: -1.0, 2028: -1.0, 2029: -1.0}, eda(418, 520))["tila"], EI_ARV)
    t("M2 TIV virheellinen", m2(None, eda(418, 520))["tila"], EI_ARV)

    # korjaukset
    raaka = {"eda_menot_mrd_eur": {"2025": {"arvo": 418}, "2029": {"arvo": 400}},
             "_korjaukset": [{"kentta": "eda_menot_mrd_eur", "avain": "2029", "arvo": 530, "kirjattu": "2030-09-01"},
                             {"kentta": "eda_menot_mrd_eur", "avain": "2029", "arvo": 520, "kirjattu": "2030-08-01"},
                             {"kentta": "eda_menot_mrd_eur", "avain": "2029", "arvo": 540, "kirjattu": "2030-09-01"}]}
    kor, hist = kasisyotteet(raaka)
    t("korjaukset: myöhäisin päivä, sama päivä tiedostojärjestys", arvo(kor, "eda_menot_mrd_eur", 2029), 540.0)
    t("korjaushistoria järjestyksessä", [h["uusi"] for h in hist], [520, 530, 540])
    t("raakasyöte ei muutu", raaka["eda_menot_mrd_eur"]["2029"]["arvo"], 400)
    r = laske({"eurostat": _eurostat(base), "tiv_tuonti": [], "tiv_vienti": [], "kasi": raaka})
    t("korjaushistoria loppuarviossa", [h["vanha"] for h in r["_korjaushistoria"]], [400, 520, 530])

    # M3
    t("M3 ei julkaistu", m3_kuvaileva({})["tila"], "ei julkaistu")
    ok3 = {"edip_12_4_kaytto": {"EDIP-2028-001": {"vuosi": 2028, "luokka": "ohjus", "lahde": "https://x"}}}
    t("M3 kelvollinen kirjaus", (m3_kuvaileva(ok3)["tila"], m3_kuvaileva(ok3)["virheelliset"]), ("kuvaileva", []))
    t("M3 virheellinen kirjaus", m3_kuvaileva({"edip_12_4_kaytto": {"x": {"vuosi": 2028}}})["virheelliset"], ["x"])

    # M4 aseet
    t("M4-aseet lukee SIPRI-kentän", m4_aseet_kuvaileva({}, {"sipri_us_osuus_euro_nato_pct": {
        "2026-2030": {"arvo": 51}}})["sipri_us_osuus_euro_nato"]["2026-2030"], 51.0)

    # kokonaisuus ja seuranta
    d = {"eurostat": _eurostat({y: {"RU": 3.0, "US": 27.0} for y in MITTAUS}), "tiv_tuonti": [], "tiv_vienti": [],
         "kasi": {}}
    r = laske(d)
    t("laske() puutteellisella datalla", sorted((k_, v["tila"]) for k_, v in r.items() if not k_.startswith("_")),
      [("M1", EI_ARV), ("M2", EI_ARV), ("M3", "ei julkaistu"), ("M4_aseet", "kuvaileva"), ("M4_energia", EI_ARV)])
    t("ei yhteistä onnistumisluokkaa", "korjaus_onnistui" in r, False)
    t("laske() rikkinäinen Eurostat", laske(dict(d, eurostat={"id": ["x"], "size": [1, 2]}))["M4_energia"]["tila"],
      EI_ARV)
    t("laske() rikkinäinen WDI", laske(dict(d, tiv_tuonti=[{"maa": "EUU", "vuosi": 2027, "arvo": "x"}]))["M2"]["tila"],
      EI_ARV)
    lahella = _eurostat({2027: {"US": 17.04, "NO": 17.01}})
    t("seuranta valitsee raaka-arvosta", seuranta(dict(d, eurostat=lahella))["energia_suurin"][2027][0], "US")
    b = json.dumps({"a": 1}).encode()
    t("tiiviste lasketaan luetuista tavuista", tiiviste_tavut(b), hashlib.sha256(b).hexdigest())
    print("vikoja", vika)
    return 1 if vika else 0


def main():
    tila = sys.argv[1] if len(sys.argv) > 1 else ""
    if tila == "testi":
        return testi()
    if tila in ("arvio", "seuranta"):
        d, vintage = lataa()
        tulos = laske(d) if tila == "arvio" else seuranta(d)
        tulos["_vintage"] = vintage
        tulos["_ajettu"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        os.makedirs(OUT, exist_ok=True)
        f = f"{OUT}/q010-{tila}-{tulos['_ajettu'][:10]}.json"
        if os.path.exists(f):
            f = f"{OUT}/q010-{tila}-{tulos['_ajettu'].replace(':', '')}.json"
        json.dump(tulos, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
        print(f)
        print(json.dumps(tulos, ensure_ascii=False, default=str)[:3000])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
