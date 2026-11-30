"""Rahavirtakirja: laskenta raakatiedostoista data/rahavirrat/ -> kirja.json + kirja.md.

Ei verkkoa. Vain vakiokirjasto. Kaikki luvut ovat lähteen arvoja tai niistä suoraan laskettuja.
"""
import collections
import csv
import json

IN = "data/rahavirrat"
Y = list(range(2019, 2026))
EU_ISO = {"AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA", "DEU", "GRC", "HUN", "IRL",
          "ITA", "LVA", "LTU", "LUX", "MLT", "NLD", "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "SWE"}
EU_NIMI = ["Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland",
           "France", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg",
           "Malta", "Netherlands", "Poland", "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"]


def lue(f):
    return json.load(open(f"{IN}/{f}", encoding="utf-8"))


def mrd(x, d=1):
    return None if x is None else round(x / 1e9, d)


def eurostat():
    e = lue("eurostat_sitc3.json")
    dims, size = e["id"], e["size"]
    idx = {d: e["dimension"][d]["category"]["index"] for d in dims}
    out = {}
    for p in idx["partner"]:
        for fl in ("IMP", "EXP"):
            acc = collections.defaultdict(lambda: [0.0, 0])
            for t in idx["time"]:
                pos = 0
                for d, s in zip(dims, size):
                    k = {"freq": "M", "stk_flow": fl, "indic_et": "TRD_VAL", "partner": p, "sitc06": "SITC3",
                         "geo": "EU27_2020", "time": t}[d]
                    pos = pos * s + idx[d][k]
                v = e["value"].get(str(pos))
                if v is not None:
                    acc[t[:4]][0] += v
                    acc[t[:4]][1] += 1
            out[f"{p}_{fl}"] = {y: {"mrd_eur": round(v[0] / 1000, 1), "kk": v[1]} for y, v in sorted(acc.items())}
    return out


def main():
    k = {"lahteet": {
        "comtrade": "UN Comtrade public preview API, HS, primaryValue (USD), haettu ogas3 workflow rahavirrat",
        "eurostat": "Eurostat ext_st_eu27_2020sitc, SITC3, TRD_VAL (milj. EUR), kuukausisummat",
        "sipri_milex": "SIPRI Military Expenditure Database via OWID military-spending-sipri (vakio 2024 USD)",
        "sipri_tiv": "SIPRI TIV via Maailmanpankki WDI MS.MIL.MPRT.KD / MS.MIL.XPRT.KD (milj. TIV)"}}

    # 1. Energian nettokauppa HS27, USA/CHN/IND (mrd USD)
    v = collections.defaultdict(float)
    for r in lue("comtrade_suuret_maailma.json"):
        v[(r["reporterISO"], r["cmdCode"], r["flowCode"], r["refYear"])] += r["primaryValue"] or 0
    k["energia_hs27_mrd_usd"] = {c: {y: {"vienti": mrd(v[(c, "27", "X", y)], 0), "tuonti": mrd(v[(c, "27", "M", y)], 0),
                                         "netto": mrd(v[(c, "27", "X", y)] - v[(c, "27", "M", y)], 0)} for y in Y}
                                 for c in ("USA", "CHN", "IND")}
    # 2. Puhdas teknologia 2022-2025 (PV 854142+854143, Li-ion 850760, sähköautot 870380)
    pt = {}
    for c in ("USA", "CHN", "IND"):
        pt[c] = {}
        for y in range(2022, 2026):
            rivi = {}
            for nimi, koodit in (("pv", ("854142", "854143")), ("liion", ("850760",)), ("ev", ("870380",))):
                rivi[nimi] = {"vienti": mrd(sum(v[(c, kk, "X", y)] for kk in koodit)),
                              "tuonti": mrd(sum(v[(c, kk, "M", y)] for kk in koodit))}
            rivi["netto"] = round(sum(rivi[n]["vienti"] - rivi[n]["tuonti"] for n in ("pv", "liion", "ev")), 1)
            pt[c][y] = rivi
    k["puhdas_teknologia_mrd_usd"] = pt
    kk = collections.defaultdict(float)
    for r in lue("comtrade_eu_tuonti_kiinasta.json"):
        kk[(r["cmdCode"], r["refYear"])] += r["primaryValue"] or 0
    k["eu_tuonti_kiinasta_puhdas_mrd_usd"] = {
        y: {"pv": mrd(kk[("854142", y)] + kk[("854143", y)]), "liion": mrd(kk[("850760", y)]),
            "ev": mrd(kk[("870380", y)]),
            "yht": mrd(kk[("854142", y)] + kk[("854143", y)] + kk[("850760", y)] + kk[("870380", y)])}
        for y in range(2022, 2026)}
    # 3. Venäjän energiavienti peilinä (tuojien raportoima tuonti Venäjältä, HS27)
    w = collections.defaultdict(float)
    for r in lue("comtrade_tuonti_venajalta.json"):
        w[(r["reporterISO"], r["refYear"])] += r["primaryValue"] or 0
    k["tuonti_venajalta_hs27_mrd_usd"] = {
        y: {"EU27": mrd(sum(w[(c, y)] for c in EU_ISO)), "CHN": mrd(w[("CHN", y)]), "IND": mrd(w[("IND", y)]),
            "TUR": mrd(w[("TUR", y)]), "JPN": mrd(w[("JPN", y)]), "KOR": mrd(w[("KOR", y)]), "USA": mrd(w[("USA", y)]),
            "yht_alaraja": mrd(sum(w[(c, y)] for c in EU_ISO | {"CHN", "IND", "TUR", "JPN", "KOR", "USA"}))}
        for y in Y}
    u = collections.defaultdict(float)
    for r in lue("comtrade_eu_tuonti_usasta.json"):
        u[r["refYear"]] += r["primaryValue"] or 0
    k["eu_tuonti_usasta_hs27_comtrade_mrd_usd"] = {y: mrd(u[y]) for y in Y}
    # 4. EU:n energiatuonti kumppaneittain (Eurostat, mrd EUR)
    es = eurostat()
    k["eu_sitc3_mrd_eur"] = es
    osuus = {}
    for y in [str(x) for x in Y] + ["2026"]:
        tot = es["EXT_EU27_2020_IMP"].get(y)
        if tot:
            osuus[y] = {p: round(100 * es[f"{p}_IMP"][y]["mrd_eur"] / tot["mrd_eur"], 1)
                        for p in ("US", "RU", "NO", "DZ", "SA", "KZ", "AE", "IN") if y in es[f"{p}_IMP"]}
            osuus[y]["kk"] = tot["kk"]
    k["eu_energiatuonti_osuudet_pct"] = osuus
    # 5. Sotilasmenot (SIPRI, vakio 2024 USD)
    rows = list(csv.DictReader(open(f"{IN}/owid_military-spending-sipri.csv", encoding="utf-8")))
    d = {(r["entity"], int(r["year"])): float(r["constant_usd"]) for r in rows if r["constant_usd"]}
    sm = {}
    for y in Y:
        sm[y] = {n: mrd(d.get((e, y))) for n, e in (("USA", "United States"), ("CHN", "China"), ("IND", "India"),
                                                    ("RUS", "Russia"), ("UKR", "Ukraine"), ("WLD", "World"))}
        sm[y]["EU27"] = mrd(sum(d.get((e, y), 0) for e in EU_NIMI))
    k["sotilasmenot_mrd_usd_2024hinnoin"] = sm
    k["sotilasmenot_muutos_2021_2025_pct"] = {c: round(100 * (sm[2025][c] / sm[2021][c] - 1)) for c in sm[2025]}
    # 6. Asekauppa TIV (milj.). EU27-aggregaatin netto = EU:n ulkopuolinen netto (sisäkauppa kumoutuu).
    tiv = {}
    for nimi, f in (("tuonti", "wdi_MS.MIL.MPRT.KD.json"), ("vienti", "wdi_MS.MIL.XPRT.KD.json")):
        for x in lue(f):
            if x["arvo"] is not None:
                tiv.setdefault(x["maa"], {}).setdefault(x["vuosi"], {})[nimi] = round(x["arvo"] / 1e6)
    for maa in tiv:
        for y, r in tiv[maa].items():
            if "tuonti" in r and "vienti" in r:
                r["netto"] = r["vienti"] - r["tuonti"]
    k["asekauppa_tiv_milj"] = {m: {y: tiv[m][y] for y in sorted(tiv[m]) if y >= 2019} for m in
                              ("USA", "CHN", "IND", "RUS", "EUU", "UKR", "POL", "FIN", "WLD") if m in tiv}
    json.dump(k, open(f"{IN}/kirja.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"sotilasmenot_muutos": k["sotilasmenot_muutos_2021_2025_pct"],
                      "eu_tiv": k["asekauppa_tiv_milj"]["EUU"], "osuudet": osuus}, ensure_ascii=False))


if __name__ == "__main__":
    main()
