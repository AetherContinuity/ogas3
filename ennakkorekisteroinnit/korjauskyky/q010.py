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

Luokat: "tuettu" | "ei tuettu" | "ei arvioitavissa". Kaikki säännöt ovat yksipuolisia: "ei tuettu" ei
tarkoita vastakkaisen väitteen osoittamista. Puuttuva tieto on None, ei 0 eikä False.

Vain vakiokirjasto.
"""
import hashlib
import json
import os
import sys

RAHA = "data/rahavirrat"
KASI = "data/q010/kasisyotteet.json"
OUT = "ennakkorekisteroinnit/korjauskyky/tulokset"

TUETTU, EI_TUETTU, EI_ARV = "tuettu", "ei tuettu", "ei arvioitavissa"

# Eurostat-datasetin yksittäiset maat (aggregaatit pois). Kiinteä populaatio kaikille vuosille.
MAAT = ["NO", "CH", "UK", "TR", "UA", "RU", "DZ", "EG", "LY", "MA", "TN", "ZA", "NG", "CA", "US", "MX", "AR",
        "BR", "CL", "KZ", "CN_X_HK", "HK", "JP", "KR", "TW", "IN", "IR", "ID", "MY", "SG", "TH", "VN", "IL",
        "SA", "AE", "AU"]
KOKO = "EXT_EU27_2020"
ODOTETUT = {"freq": "M", "stk_flow": "IMP", "indic_et": "TRD_VAL", "sitc06": "SITC3", "geo": "EU27_2020"}
MITTAUS = [2027, 2028, 2029, 2030]
ANKKURIVUOSI = 2021


# ---------- käsisyötteet ----------

def kasisyotteet(raaka):
    """Palauttaa käsisyötteet, joihin _korjaukset on sovellettu (myöhäisin kirjaus voittaa).

    Korjausrivi: {"kentta": ..., "avain": ..., "arvo": ..., "lahde": ..., "kirjattu": "YYYY-MM-DD"}.
    Alkuperäinen arvo säilyy tulosteessa kentässä "_alkuperainen".
    """
    k = {kk: (dict(v) if isinstance(v, dict) else v) for kk, v in raaka.items()}
    for kor in sorted(raaka.get("_korjaukset", []), key=lambda x: x.get("kirjattu", "")):
        kentta, avain = kor["kentta"], str(kor["avain"])
        vanha = k.setdefault(kentta, {}).get(avain)
        k[kentta][avain] = {"arvo": kor["arvo"], "lahde": kor.get("lahde"), "kirjattu": kor.get("kirjattu"),
                            "_alkuperainen": vanha}
    return k


def arvo(k, kentta, avain):
    v = k.get(kentta, {}).get(str(avain))
    return None if v is None else v.get("arvo")


# ---------- Eurostat ----------

class Rakennevirhe(Exception):
    pass


def energia_osuudet(e):
    """Palauttaa {vuosi: {"osuus": {maa: % tai None}, "osittaiset": [maat]}} täysille vuosille (12 kk kokonaisuutta).

    Maa, jolta ei ole yhtään kuukautta, tulkitaan kaupattomaksi (0). Maa, jolta on 1-11 kuukautta, on
    osittainen: sen osuus on None ja maa listataan kenttään "osittaiset".
    """
    dims, size = e.get("id"), e.get("size")
    if not dims or not size or len(dims) != len(size):
        raise Rakennevirhe("id/size puuttuu tai ristiriitainen")
    idx = {d: e["dimension"][d]["category"]["index"] for d in dims}
    for d, odot in ODOTETUT.items():
        if d not in idx or list(idx[d].keys()) != [odot]:
            raise Rakennevirhe(f"dimensio {d}: odotettiin vain {odot}, saatiin {list(idx.get(d, {}).keys())}")
    if "partner" not in idx or "time" not in idx:
        raise Rakennevirhe("partner tai time puuttuu")

    def lue(p, t):
        if p not in idx["partner"]:
            return None
        pos = 0
        for d, s in zip(dims, size):
            k = {"partner": p, "time": t}.get(d) or ODOTETUT[d]
            pos = pos * s + idx[d][k]
        return e["value"].get(str(pos))

    kok, maa, kk = {}, {}, {}
    for t in idx["time"]:
        y = int(t[:4])
        v = lue(KOKO, t)
        if v is None:
            continue
        kk[y] = kk.get(y, 0) + 1
        kok[y] = kok.get(y, 0.0) + v
        for p in MAAT:
            w = lue(p, t)
            if w is not None:
                s = maa.setdefault((y, p), [0.0, 0])
                s[0] += w
                s[1] += 1
    out = {}
    for y in kok:
        if kk[y] != 12 or kok[y] <= 0:
            continue
        osuus, osittaiset = {}, []
        for p in MAAT:
            s = maa.get((y, p))
            if s is None:
                osuus[p] = 0.0
            elif s[1] == 12:
                osuus[p] = 100 * s[0] / kok[y]
            else:
                osuus[p] = None
                osittaiset.append(p)
        out[y] = {"osuus": osuus, "osittaiset": osittaiset}
    return out


# ---------- WDI ----------

def tiv_netto(tuonti, vienti, maa="EUU"):
    im = {x["vuosi"]: x["arvo"] for x in tuonti if x["maa"] == maa and x["arvo"] is not None}
    ex = {x["vuosi"]: x["arvo"] for x in vienti if x["maa"] == maa and x["arvo"] is not None}
    return {y: (ex[y] - im[y]) / 1e6 for y in im if y in ex}


def ka(xs):
    return sum(xs) / len(xs) if xs else None


# ---------- päätössäännöt (yksipuoliset) ----------

def m1(k):
    """Jäsenmaat estävät. Tuettu: EDA:n yhteishankintaosuus < 35 % jokaisena vuonna 2027-2030."""
    s = {y: arvo(k, "eda_yhteishankinta_pct", y) for y in MITTAUS}
    puuttuu = [y for y, v in s.items() if v is None]
    if puuttuu:
        return {"tila": EI_ARV, "puuttuu": puuttuu, "arvot": s}
    return {"tila": TUETTU if all(v < 35.0 for v in s.values()) else EI_TUETTU, "arvot": s}


def m2(netto, k):
    """Menot kasvavat, EU pysyy nettotuojana. Tuettu: TIV-netto ka 2027-2030 <= 0 ja EDA-menot 2029 > 2025
    (nimellisinä euroina)."""
    mitt = {y: netto.get(y) for y in MITTAUS}
    e25, e29 = arvo(k, "eda_menot_mrd_eur", 2025), arvo(k, "eda_menot_mrd_eur", 2029)
    puuttuu = [f"TIV {y}" for y, v in mitt.items() if v is None] + \
              [f"EDA {y}" for y, v in ((2025, e25), (2029, e29)) if v is None]
    if puuttuu:
        return {"tila": EI_ARV, "puuttuu": puuttuu}
    kn = ka(list(mitt.values()))
    return {"tila": TUETTU if (kn <= 0 and e29 > e25) else EI_TUETTU, "netto_ka_2027_2030": kn,
            "eda_2025": e25, "eda_2029": e29}


def m4_energia(osuudet):
    """Tuettu: suurimman muun kuin venäläisen toimittajan osuuden ka 2027-2030 >= Venäjän osuus 2021.
    Venäjä-paluu ohittaa: jos Venäjä on suurin toimittaja yhtenäkin mittausvuonna, tila on "Venäjä-paluu"."""
    if ANKKURIVUOSI not in osuudet or osuudet[ANKKURIVUOSI]["osuus"].get("RU") in (None, 0.0):
        return {"tila": EI_ARV, "syy": "Venäjän 2021 osuus puuttuu, osittainen tai nolla"}
    raja = osuudet[ANKKURIVUOSI]["osuus"]["RU"]
    puuttuu = [y for y in MITTAUS if y not in osuudet]
    osittain = {y: osuudet[y]["osittaiset"] for y in MITTAUS if y in osuudet and osuudet[y]["osittaiset"]}
    if puuttuu or osittain:
        return {"tila": EI_ARV, "puuttuu": puuttuu, "osittaiset": osittain, "raja": raja}
    suurin, muu_suurin, venaja = {}, {}, {}
    for y in MITTAUS:
        o = osuudet[y]["osuus"]
        suurin[y] = max(o, key=o.get)
        muut = {p: s for p, s in o.items() if p != "RU"}
        p = max(muut, key=muut.get)
        muu_suurin[y] = (p, muut[p])
        venaja[y] = o["RU"]
    if any(p == "RU" for p in suurin.values()):
        return {"tila": "Venäjä-paluu", "raja": raja, "suurin": suurin, "muu_suurin": muu_suurin,
                "venaja": venaja}
    kn = ka([s for _, s in muu_suurin.values()])
    return {"tila": TUETTU if kn >= raja else EI_TUETTU, "ka": kn, "raja": raja, "muu_suurin": muu_suurin,
            "venaja": venaja}


def m4_aseet_kuvaileva(netto, k):
    return {"tila": "kuvaileva",
            "sipri_us_osuus_euro_nato": {w: arvo(k, "sipri_us_osuus_euro_nato_pct", w)
                                         for w in ("2021-2025", "2026-2030")},
            "tiv_netto": {y: netto.get(y) for y in [2025] + MITTAUS}}


def m3_kuvaileva(k):
    kirjaukset = k.get("edip_12_4_kaytto", {})
    return {"tila": "kuvaileva", "julkaistu": bool(kirjaukset), "kirjaukset": kirjaukset}


# ---------- ajot ----------

def tiiviste(polku):
    return hashlib.sha256(open(polku, "rb").read()).hexdigest()


def lataa():
    polut = {"eurostat": f"{RAHA}/eurostat_sitc3_kaikki.json", "tiv_tuonti": f"{RAHA}/wdi_MS.MIL.MPRT.KD.json",
             "tiv_vienti": f"{RAHA}/wdi_MS.MIL.XPRT.KD.json", "kasi": KASI}
    puuttuvat = [n for n, p in polut.items() if not os.path.exists(p)]
    if puuttuvat:
        raise FileNotFoundError(f"syötetiedostot puuttuvat: {puuttuvat}")
    d = {n: json.load(open(p, encoding="utf-8")) for n, p in polut.items()}
    vintage = {n: {"polku": p, "sha256": tiiviste(p)} for n, p in polut.items()}
    return d, vintage


def laske(d):
    k = kasisyotteet(d["kasi"])
    netto = tiv_netto(d["tiv_tuonti"], d["tiv_vienti"])
    try:
        m4e = m4_energia(energia_osuudet(d["eurostat"]))
    except Rakennevirhe as e:
        m4e = {"tila": EI_ARV, "syy": f"Eurostat-rakenne: {e}"}
    return {"M1": m1(k), "M2": m2(netto, k), "M3": m3_kuvaileva(k), "M4_energia": m4e,
            "M4_aseet": m4_aseet_kuvaileva(netto, k)}


def seuranta(d):
    k = kasisyotteet(d["kasi"])
    try:
        o, virhe = energia_osuudet(d["eurostat"]), None
    except Rakennevirhe as e:
        o, virhe = {}, str(e)
    return {"eurostat_virhe": virhe,
            "energia_suurin": {y: max(((p, round(s, 1)) for p, s in v["osuus"].items() if s is not None),
                                      key=lambda x: x[1]) for y, v in sorted(o.items())},
            "venaja": {y: (None if v["osuus"]["RU"] is None else round(v["osuus"]["RU"], 1))
                       for y, v in sorted(o.items())},
            "tiv_netto": {y: round(v) for y, v in sorted(tiv_netto(d["tiv_tuonti"], d["tiv_vienti"]).items())},
            "kasisyotteet": {kk: v for kk, v in k.items() if not kk.startswith("_")}}


# ---------- testit ----------

def _eurostat(osuudet_vuosittain, puuttuvat_kk=None, lisadim=None):
    """Synteettinen JSON-stat. osuudet_vuosittain {vuosi: {maa: %}}; kokonaisuus 100/kk.
    puuttuvat_kk {(vuosi, maa): [kk,...]} poistaa kuukausia; lisadim {dim: [kategoriat]} rikkoo rakenteen."""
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
            v = 100.0 if p == KOKO else osuudet_vuosittain[y].get(p)
            if v is None:
                continue
            pos = 0
            for d, s in zip(dims, size):
                c = {"partner": p, "time": t}.get(d) or kat[d][0]
                pos = pos * s + dim[d]["category"]["index"][c]
            val[str(pos)] = v / 12
    return {"id": dims, "size": size, "dimension": dim, "value": val}


def testi():
    vika = 0

    def t(nimi, saatu, odotus):
        nonlocal vika
        ok = saatu == odotus
        vika += not ok
        print(("OK   " if ok else "VIKA ") + f"{nimi}: {saatu!r}" + ("" if ok else f" (odotus {odotus!r})"))

    base = {2021: {"RU": 26.6, "US": 8.6, "NO": 7.7}}

    def mk(mitt):
        return {**base, **{y: mitt for y in MITTAUS}}

    # M4-energia
    o = energia_osuudet(_eurostat(mk({"RU": 3.0, "US": 27.0, "NO": 12.0})))
    t("osuus palautuu", round(o[2027]["osuus"]["US"], 6), 27.0)
    t("puuttuva maa = 0", o[2027]["osuus"]["DZ"], 0.0)
    t("M4e tuettu (27 >= 26,6)", m4_energia(o)["tila"], TUETTU)
    t("M4e ei tuettu (22 < 26,6)", m4_energia(energia_osuudet(_eurostat(mk({"RU": 3.0, "US": 22.0}))))["tila"],
      EI_TUETTU)
    t("M4e Venäjä-paluu 85 %", m4_energia(energia_osuudet(_eurostat(mk({"RU": 85.0, "US": 14.0}))))["tila"],
      "Venäjä-paluu")
    ilman21 = {y: {"RU": 3.0, "US": 27.0} for y in MITTAUS}
    t("M4e 2021 puuttuu, ei kaadu", m4_energia(energia_osuudet(_eurostat(ilman21)))["tila"], EI_ARV)
    ru21 = {2021: {"US": 8.6}, **{y: {"RU": 3.0, "US": 27.0} for y in MITTAUS}}
    t("M4e Venäjä 2021 puuttuu -> ei nollaa", m4_energia(energia_osuudet(_eurostat(ru21)))["tila"], EI_ARV)
    osit = _eurostat(mk({"RU": 3.0, "US": 27.0}), puuttuvat_kk={(2028, "US"): [5, 6]})
    r = m4_energia(energia_osuudet(osit))
    t("M4e osittainen kuukausidata", (r["tila"], r["osittaiset"]), (EI_ARV, {2028: ["US"]}))
    ilman30 = {k_: v for k_, v in mk({"RU": 3.0, "US": 27.0}).items() if k_ != 2030}
    t("M4e mittausvuosi puuttuu", m4_energia(energia_osuudet(_eurostat(ilman30)))["tila"], EI_ARV)
    try:
        energia_osuudet(_eurostat(mk({"US": 27.0}), lisadim={"stk_flow": ["IMP", "EXP"]}))
        t("rakennevirhe havaitaan", "ei havaittu", "Rakennevirhe")
    except Rakennevirhe:
        t("rakennevirhe havaitaan", "Rakennevirhe", "Rakennevirhe")

    # M1
    def kk(vals):
        return {"eda_yhteishankinta_pct": {str(y): {"arvo": v} for y, v in vals.items()}}
    t("M1 tuettu", m1(kk({2027: 25, 2028: 27, 2029: 30, 2030: 31}))["tila"], TUETTU)
    t("M1 ei tuettu", m1(kk({2027: 25, 2028: 36, 2029: 30, 2030: 31}))["tila"], EI_TUETTU)
    t("M1 yksi vuosi puuttuu", m1(kk({2027: 25, 2028: 27, 2029: 30}))["tila"], EI_ARV)
    t("M1 2026 ei mittausvuosi", m1(kk({2026: 20, 2027: 25, 2028: 27, 2029: 30}))["tila"], EI_ARV)

    # M2
    netto = {y: -500.0 for y in MITTAUS}

    def eda(a, b):
        return {"eda_menot_mrd_eur": {"2025": {"arvo": a}, "2029": {"arvo": b}}}
    t("M2 tuettu", m2(netto, eda(418, 520))["tila"], TUETTU)
    t("M2 netto positiivinen", m2({y: 500.0 for y in MITTAUS}, eda(418, 520))["tila"], EI_TUETTU)
    t("M2 menot eivät kasvaneet", m2(netto, eda(418, 400))["tila"], EI_TUETTU)
    t("M2 EDA 2029 puuttuu -> ei False", m2(netto, {"eda_menot_mrd_eur": {"2025": {"arvo": 418}}})["tila"], EI_ARV)
    t("M2 TIV-vuosi puuttuu", m2({2027: -1.0, 2028: -1.0, 2029: -1.0}, eda(418, 520))["tila"], EI_ARV)

    # käsisyötteiden korjaukset
    raaka = {"eda_menot_mrd_eur": {"2025": {"arvo": 418}, "2029": {"arvo": 400}},
             "_korjaukset": [{"kentta": "eda_menot_mrd_eur", "avain": "2029", "arvo": 520,
                              "kirjattu": "2030-08-01"}]}
    kor = kasisyotteet(raaka)
    t("_korjaukset sovelletaan", arvo(kor, "eda_menot_mrd_eur", 2029), 520)
    t("alkuperäinen säilyy", kor["eda_menot_mrd_eur"]["2029"]["_alkuperainen"]["arvo"], 400)
    t("raakasyöte ei muutu", raaka["eda_menot_mrd_eur"]["2029"]["arvo"], 400)
    t("korjaus muuttaa M2:n", m2(netto, kor)["tila"], TUETTU)

    # M3, M4-aseet
    t("M3 julkaisematon", m3_kuvaileva({})["julkaistu"], False)
    t("M3 julkaistu", m3_kuvaileva({"edip_12_4_kaytto": {"2028": {"arvo": 3}}})["julkaistu"], True)
    t("M4-aseet lukee SIPRI-kentän", m4_aseet_kuvaileva({}, {"sipri_us_osuus_euro_nato_pct": {
        "2026-2030": {"arvo": 51}}})["sipri_us_osuus_euro_nato"]["2026-2030"], 51)

    # kokonaisuus
    d = {"eurostat": _eurostat(ilman21), "tiv_tuonti": [], "tiv_vienti": [], "kasi": {}}
    r = laske(d)
    t("laske() puutteellisella datalla", sorted((k_, v["tila"]) for k_, v in r.items()),
      [("M1", EI_ARV), ("M2", EI_ARV), ("M3", "kuvaileva"), ("M4_aseet", "kuvaileva"), ("M4_energia", EI_ARV)])
    t("ei yhteistä onnistumisluokkaa", "korjaus_onnistui" in r, False)
    t("laske() rikkinäinen Eurostat", laske(dict(d, eurostat={"id": ["x"], "size": [1, 2]}))["M4_energia"]["tila"],
      EI_ARV)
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
        os.makedirs(OUT, exist_ok=True)
        json.dump(tulos, open(f"{OUT}/q010-{tila}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1,
                  default=str)
        print(json.dumps(tulos, ensure_ascii=False, default=str)[:3000])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
