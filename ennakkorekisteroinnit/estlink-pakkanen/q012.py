"""Q-012: Estlinkin suunta Suomen kylmimpinä tunteina, talvi 2026–27 vs 2025–26.

Lukitaan yhdistettäessä (q012.md). Vain vakiokirjasto.

  --testi                      synteettinen aineisto, ei verkkoa
  --keraa --out DATA.json      hakee virrat ja hinnat aci-entsoe-proxysta molemmilta talvilta
  --mittaa DATA.json --lampotila data/itameri/lampotila-2025-2027.json --out TULOS.json

Lämpötila luetaan Itämeri-keruun FMI-datasta (Helsinki Kaisaniemi, Kuopio Savilahti,
Rovaniemi rautatieasema), painot 0,45 / 0,30 / 0,25.
"""
import argparse
import datetime as dt
import json
import math
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

PROXY = "https://aci-entsoe-proxy.ruotsalainen-marko.workers.dev"
UA = "ogas3 q012 (github.com/AetherContinuity/ogas3)"
HKI = ZoneInfo("Europe/Helsinki")

# Jaksot UTC, [alku, loppu). Sama kalenterijakso molempina talvina.
TALVET = {
    "2025-26": ("2025-12-03T00", "2026-04-01T00"),
    "2026-27": ("2026-12-03T00", "2027-04-01T00"),
}
PAINOT = {"Helsinki": 0.45, "Kuopio": 0.30, "Rovaniemi": 0.25}
OSUUS_KYLMIN = 0.05      # kylmimmät 5 % kelpaavista tunneista
RAJA_ABS = -15.0         # S1: absoluuttinen raja °C
MIN_ABS_H = 24           # S1: vähintään näin monta tuntia kummaltakin talvelta
MUUTOS_PP = 0.20         # H1: olennainen muutos osuudessa
BOOT_N = 10000
SIEMEN = 12


# --- keruu ------------------------------------------------------------------

def hae(polku, params, yritykset=5):
    url = f"{PROXY}/{polku}?" + urllib.parse.urlencode(params)
    for i in range(yritykset):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=240) as r:
                return json.loads(r.read())
        except (OSError, ValueError) as e:
            print(f"  yritys {i + 1}: {e}", flush=True)
            time.sleep(15 * (i + 1))
    raise SystemExit(f"EPÄONNISTUI: {url}")


def tunneittain(sarja):
    """ENTSO-E {series:[{points}]} → {"YYYY-MM-DDTHH": keskiarvo}; päällekkäiset aikaleimat kerran."""
    acc, nahty = {}, set()
    for srj in (sarja or {}).get("series", []):
        for p in srj.get("points", []):
            t, q = p.get("timestamp"), p.get("quantity")
            if t is None or q is None or t in nahty:
                continue
            nahty.add(t)
            acc.setdefault(t[:13], []).append(float(q))
    return {h: sum(v) / len(v) for h, v in acc.items()}


def kuukaudet(alku, loppu):
    a = alku
    while a < loppu:
        b = min(loppu, (a.replace(day=1) + dt.timedelta(days=32)).replace(day=1))
        yield a, b
        a = b


def keraa(out):
    data = {"lahde": "ENTSO-E Transparency Platform aci-entsoe-proxyn kautta",
            "haettu": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "netto_ee_fi_mw": {}, "hinta_fi": {}, "hinta_ee": {}}
    for alku, loppu in TALVET.values():
        a = dt.date.fromisoformat(alku[:10])
        b = dt.date.fromisoformat(loppu[:10])
        for x, y in kuukaudet(a, b):
            ps = {"periodStart": f"{x}T00:00:00Z", "periodEnd": f"{y}T00:00:00Z"}
            print(x, y, flush=True)
            d = hae("cross-border-flow", {"from": "EE", "to": "FI", **ps})
            ee_fi, fi_ee = tunneittain(d.get("EE_to_FI")), tunneittain(d.get("FI_to_EE"))
            for h in set(ee_fi) & set(fi_ee):
                data["netto_ee_fi_mw"][h] = round(ee_fi[h] - fi_ee[h], 1)
            for z in ("FI", "EE"):
                data[f"hinta_{z.lower()}"].update(
                    {h: round(v, 2) for h, v in tunneittain(hae("day-ahead-price", {"bzn": z, **ps})).items()})
            time.sleep(1)
    with open(out, "w") as f:
        json.dump(data, f, separators=(",", ":"))


# --- mittaus ----------------------------------------------------------------

def tunnit_valilla(alku, loppu):
    a = dt.datetime.strptime(alku, "%Y-%m-%dT%H")
    b = dt.datetime.strptime(loppu, "%Y-%m-%dT%H")
    while a < b:
        yield a.strftime("%Y-%m-%dT%H")
        a += dt.timedelta(hours=1)


def painotettu_lampotila(lampo):
    t, L = lampo["tunnit"], lampo["lampotila_c"]
    out = {}
    for i, h in enumerate(t):
        arvot = [L[k][i] for k in PAINOT]
        if any(v is None for v in arvot):
            continue  # ei uudelleennormitusta
        out[h] = sum(PAINOT[k] * L[k][i] for k in PAINOT)
    return out


def paiva(h):
    u = dt.datetime.strptime(h, "%Y-%m-%dT%H").replace(tzinfo=dt.timezone.utc)
    return u.astimezone(HKI).date().isoformat()


def kylmimmat(kelpaavat, temp):
    """Kylmimmät ceil(5 %) tuntia; tasapelit aiemman aikaleiman hyväksi."""
    k = math.ceil(OSUUS_KYLMIN * len(kelpaavat))
    return sorted(kelpaavat, key=lambda h: (temp[h], h))[:k]


def osuus_tuonti(tunnit, netto):
    return sum(1 for h in tunnit if netto[h] > 0) / len(tunnit) if tunnit else None


def bootstrap_ero(t0, t1, netto, rng):
    """Päivälohkobootstrap kummankin talven sisällä. Palauttaa (2,5 %, 97,5 %) P1 − P0:lle."""
    def lohkot(tunnit):
        d = {}
        for h in tunnit:
            d.setdefault(paiva(h), []).append(1 if netto[h] > 0 else 0)
        return list(d.values())
    l0, l1 = lohkot(t0), lohkot(t1)

    def otos(lohkot_):
        valinta = [lohkot_[rng.randrange(len(lohkot_))] for _ in lohkot_]
        n = sum(len(x) for x in valinta)
        return sum(sum(x) for x in valinta) / n
    erot = sorted(otos(l1) - otos(l0) for _ in range(BOOT_N))
    return erot[int(0.025 * BOOT_N)], erot[int(0.975 * BOOT_N) - 1]


def luokittele(ero, ala, yla):
    if (ala > 0 or yla < 0) and abs(ero) >= MUUTOS_PP:
        return "muuttunut"
    if ala > -MUUTOS_PP and yla < MUUTOS_PP:
        return "ei olennaista muutosta"
    return "ratkaisematon"


def mittaa(data, lampo):
    temp = painotettu_lampotila(lampo)
    netto, pfi, pee = data["netto_ee_fi_mw"], data["hinta_fi"], data["hinta_ee"]
    rng = random.Random(SIEMEN)
    tul, kylma, abs_t = {"talvet": {}}, {}, {}
    for nimi, (a, b) in TALVET.items():
        kaikki = list(tunnit_valilla(a, b))
        kelp = [h for h in kaikki if h in temp and h in netto]
        k = kylmimmat(kelp, temp)
        kylma[nimi] = k
        abs_t[nimi] = [h for h in kelp if temp[h] <= RAJA_ABS]
        hinnalliset = [h for h in k if h in pfi and h in pee]
        tul["talvet"][nimi] = {
            "tunteja_jaksossa": len(kaikki),
            "kelpaavia": len(kelp),
            "kylmimpia": len(k),
            "kylmyysraja_c": round(temp[k[-1]], 2) if k else None,
            "kylmimpien_paivia": len({paiva(h) for h in k}),
            "P_tuonti_virosta": osuus_tuonti(k, netto),
            "S2_netto_ee_fi_ka_mw": round(sum(netto[h] for h in k) / len(k), 1) if k else None,
            "S3_fi_kalliimpi_osuus": (sum(1 for h in hinnalliset if pfi[h] > pee[h]) / len(hinnalliset)
                                      if hinnalliset else None),
            "S1_tunteja_alle_raja": len(abs_t[nimi]),
            "S1_P_tuonti_virosta": osuus_tuonti(abs_t[nimi], netto),
        }
    t0, t1 = kylma["2025-26"], kylma["2026-27"]
    P0, P1 = osuus_tuonti(t0, netto), osuus_tuonti(t1, netto)
    if P0 is None or P1 is None:
        tul["H1"] = {"tila": "ei arvioitavissa"}
        return tul
    ala, yla = bootstrap_ero(t0, t1, netto, rng)
    ero = P1 - P0
    tul["H1"] = {"P0": round(P0, 4), "P1": round(P1, 4), "ero": round(ero, 4),
                 "lv95": [round(ala, 4), round(yla, 4)], "tila": luokittele(ero, ala, yla)}
    a0, a1 = abs_t["2025-26"], abs_t["2026-27"]
    if len(a0) >= MIN_ABS_H and len(a1) >= MIN_ABS_H:
        s_ala, s_yla = bootstrap_ero(a0, a1, netto, rng)
        tul["S1"] = {"ero": round(osuus_tuonti(a1, netto) - osuus_tuonti(a0, netto), 4),
                     "lv95": [round(s_ala, 4), round(s_yla, 4)]}
    else:
        tul["S1"] = {"tila": f"ei arvioitavissa (alle {MIN_ABS_H} h jommallakummalla talvella)"}
    return tul


# --- testi ------------------------------------------------------------------

def synteettinen(p0, p1, siemen):
    rng = random.Random(siemen)
    tunnit, L = [], {k: [] for k in PAINOT}
    netto, pfi, pee = {}, {}, {}
    for nimi, (a, b) in TALVET.items():
        p = p0 if nimi == "2025-26" else p1
        for h in tunnit_valilla(a, b):
            tunnit.append(h)
            t = -5 + 10 * math.sin(len(tunnit) / 300) + rng.gauss(0, 3)
            for k in PAINOT:
                L[k].append(round(t + rng.gauss(0, 1), 1))
            kylma = t < -12
            netto[h] = (400 if rng.random() < p else -400) if kylma else -800
            pfi[h], pee[h] = 80.0, 100.0
    return ({"netto_ee_fi_mw": netto, "hinta_fi": pfi, "hinta_ee": pee},
            {"tunnit": tunnit, "lampotila_c": L})


def testi():
    # 1. Sama todennäköisyys → ei olennaista muutosta.
    t = mittaa(*synteettinen(0.8, 0.8, 1))
    assert t["H1"]["tila"] == "ei olennaista muutosta", t["H1"]
    # 2. Suuri lasku → muuttunut, ero negatiivinen.
    t = mittaa(*synteettinen(0.85, 0.10, 2))
    assert t["H1"]["tila"] == "muuttunut" and t["H1"]["ero"] < 0, t["H1"]
    # 3. Puuttuva asema → tunti hylätään eikä normiteta.
    d, L = synteettinen(0.5, 0.5, 3)
    L["lampotila_c"]["Kuopio"][0] = None
    assert L["tunnit"][0] not in painotettu_lampotila(L)
    # 4. Kylmimmät: ceil(5 %), tasapelit aikajärjestyksessä.
    temp = {"a": -1.0, "b": -1.0, "c": 0.0}
    assert kylmimmat(["c", "b", "a"], temp) == ["a"]
    # 5. Luokittelu.
    assert luokittele(-0.3, -0.5, -0.1) == "muuttunut"
    assert luokittele(-0.1, -0.15, 0.05) == "ei olennaista muutosta"
    assert luokittele(-0.15, -0.4, 0.1) == "ratkaisematon"
    print("testi ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--testi", action="store_true")
    ap.add_argument("--keraa", action="store_true")
    ap.add_argument("--mittaa", default=None)
    ap.add_argument("--lampotila", default="data/itameri/lampotila-2025-2027.json")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.testi:
        return testi()
    if a.keraa:
        return keraa(a.out)
    if a.mittaa:
        if dt.datetime.now(dt.timezone.utc) < dt.datetime(2027, 4, 6, tzinfo=dt.timezone.utc):
            raise SystemExit("Q-012 mitataan aikaisintaan 6.4.2027")
        with open(a.mittaa) as f:
            data = json.load(f)
        with open(a.lampotila) as f:
            lampo = json.load(f)
        tul = mittaa(data, lampo)
        tul["ajettu"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        with open(a.out, "w") as f:
            json.dump(tul, f, ensure_ascii=False, indent=1)
        print(json.dumps(tul["H1"], ensure_ascii=False))


if __name__ == "__main__":
    main()
