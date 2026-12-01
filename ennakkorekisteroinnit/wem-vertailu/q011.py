"""Q-011: WEM:n mittarit (d−1) vs. WEM-L1:n fyysinen kireys (d). Ks. q011.md.

  python3 ennakkorekisteroinnit/wem-vertailu/q011.py --tallenne data/wem-tallenne/talvi-2026-2027.json \
      --l1 data/wem-lopputulos/2026-2027.json --out ennakkorekisteroinnit/wem-vertailu/tulokset/q011.json
  python3 ennakkorekisteroinnit/wem-vertailu/q011.py --testi      # synteettinen, ei oikeaa dataa

Vain vakiokirjasto.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HKI = ZoneInfo("Europe/Helsinki")
JAKSO = (date(2026, 10, 2), date(2027, 3, 31))
PUHDAS_ALKU = date(2026, 12, 2)
MIN_VARTIT = 80
MIN_VRK_H, MIN_W168_H = 20, 150
MIN_KELPO, MIN_POS, MIN_POS_PUHDAS = 120, 10, 8
BOOT, SIEMEN = 2000, 20261201
RAJA_ERO = 0.05

MITTARIT = {  # tunnus: (osio, kenttä, etumerkki)
    "P":  ("w168", "sp_depth", 1),
    "S1": ("w168", "sp", 1),
    "S2": ("w168", "pisin_stressi_h", 1),
    "S3": ("w168", "fs", -1),          # 1 − fs: sama järjestys kuin −fs
    "S4": ("vrk", "sp_depth", 1),
    "S5": ("vrk", "pisin_stressi_h", 1),
    "B":  ("vrk", "kulutus_ka", 1),
}


def hki_paiva(ts: str) -> date:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(HKI).date()


def lopputulokset(l1: dict) -> dict[date, dict]:
    """WEM-L1:n kaava ja kelpoisuus: margin vain, jos offered_up ja activated ovat olemassa
    ja offered_up > 0. Hinta, jos price on olemassa."""
    out: dict[date, dict] = {}
    for ts, r in l1["data"].items():
        p = hki_paiva(ts)
        o = out.setdefault(p, {"n_m": 0, "n_h": 0, "m20": 0, "h500": 0})
        up, act, pr = r.get("offered_up"), r.get("activated"), r.get("price")
        if up is not None and act is not None and up > 0:
            o["n_m"] += 1
            if (up - max(0.0, act)) / up < 0.2:
                o["m20"] += 1
        if pr is not None:
            o["n_h"] += 1
            if pr >= 500:
                o["h500"] += 1
    return out


def arvo(rec: dict, mittari: str):
    osio, kentta, sgn = MITTARIT[mittari]
    v = (rec.get(osio) or {}).get(kentta)
    return None if v is None else sgn * float(v)


def rivit(tall: dict, l1: dict, viive: int) -> tuple[list[dict], dict]:
    Y = lopputulokset(l1)
    P = tall["paivat"]
    out, hyl = [], {"ei_l1": 0, "l1_vajaa": 0, "ei_tallenne": 0, "tallenne_vajaa": 0, "mittari_puuttuu": 0}
    d = JAKSO[0]
    while d <= JAKSO[1]:
        x = P.get((d - timedelta(days=viive)).isoformat())
        y = Y.get(d)
        if y is None:
            hyl["ei_l1"] += 1
        elif y["n_m"] < MIN_VARTIT or y["n_h"] < MIN_VARTIT:
            hyl["l1_vajaa"] += 1
        elif x is None:
            hyl["ei_tallenne"] += 1
        elif (x.get("vrk") or {}).get("n_h", 0) < MIN_VRK_H or (x.get("w168") or {}).get("n_h", 0) < MIN_W168_H:
            hyl["tallenne_vajaa"] += 1
        else:
            vals = {m: arvo(x, m) for m in MITTARIT}
            if any(v is None for v in vals.values()):
                hyl["mittari_puuttuu"] += 1
            else:
                out.append({"d": d, "y": int(y["m20"] > 0 or y["h500"] > 0), **vals})
        d += timedelta(days=1)
    return out, hyl


def auc(xs: list[float], ys: list[int]) -> float | None:
    pos = [x for x, y in zip(xs, ys) if y == 1]
    neg = [x for x, y in zip(xs, ys) if y == 0]
    if not pos or not neg:
        return None
    s = 0.0
    for a in pos:
        for b in neg:
            s += 1.0 if a > b else 0.5 if a == b else 0.0
    return s / (len(pos) * len(neg))


def bootstrap(R: list[dict], mittarit: list[str]) -> dict[str, list[float]]:
    viikot: dict[tuple, list[dict]] = {}
    for r in R:
        viikot.setdefault(tuple(r["d"].isocalendar()[:2]), []).append(r)
    avaimet = sorted(viikot)
    rng = random.Random(SIEMEN)
    tulos: dict[str, list[float]] = {m: [] for m in mittarit}
    tulos.update({f"{m}-B": [] for m in mittarit if m != "B"})
    for _ in range(BOOT):
        otos = [r for k in (rng.choice(avaimet) for _ in avaimet) for r in viikot[k]]
        ys = [r["y"] for r in otos]
        a = {m: auc([r[m] for r in otos], ys) for m in mittarit}
        if any(v is None for v in a.values()):
            continue
        for m in mittarit:
            tulos[m].append(a[m])
            if m != "B":
                tulos[f"{m}-B"].append(a[m] - a["B"])
    return tulos


def vali(v: list[float]) -> list[float] | None:
    if len(v) < 100:
        return None
    s = sorted(v)
    return [round(s[int(0.025 * len(s))], 4), round(s[int(0.975 * len(s)) - 1], 4)]


def analyysi(R: list[dict]) -> dict:
    ys = [r["y"] for r in R]
    m = list(MITTARIT)
    pist = {k: auc([r[k] for r in R], ys) for k in m}
    bs = bootstrap(R, m)
    return {
        "n": len(R), "n_pos": sum(ys),
        "auc": {k: None if v is None else round(v, 4) for k, v in pist.items()},
        "ero_B": {k: None if pist[k] is None or pist["B"] is None else round(pist[k] - pist["B"], 4) for k in m if k != "B"},
        "lv95_auc": {k: vali(bs[k]) for k in m},
        "lv95_ero_B": {k: vali(bs[f"{k}-B"]) for k in m if k != "B"},
        "bootstrap_kelpaavat": len(bs["B"]),
    }


def h1(koko: dict, puhdas: dict) -> str:
    if koko["n"] < MIN_KELPO or koko["n_pos"] < MIN_POS or puhdas["n_pos"] < MIN_POS_PUHDAS:
        return "aineisto puutteellinen"
    ok = lambda a: (a["ero_B"]["P"] is not None and a["ero_B"]["P"] >= RAJA_ERO
                    and a["lv95_ero_B"]["P"] is not None and a["lv95_ero_B"]["P"][0] > 0)
    if ok(koko) and ok(puhdas):
        return "tuettu"
    if ok(koko):
        return "tuettu, ei puhtaalla osajaksolla"
    return "ei tuettu"


def aja(tall: dict, l1: dict) -> dict:
    out = {"id": "Q-011", "ajettu": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    for nimi, viive in (("viive1", 1), ("samanaikainen", 0)):
        R, hyl = rivit(tall, l1, viive)
        koko = analyysi(R)
        puhdas = analyysi([r for r in R if r["d"] >= PUHDAS_ALKU])
        osa = {"hylatyt": hyl, "koko": koko, "puhdas": puhdas}
        if viive == 1:
            osa["H1"] = h1(koko, puhdas)
            p = koko["auc"]["P"]; lv = koko["lv95_auc"]["P"]
            osa["H2_kuvaileva"] = ("erottelee" if p is not None and p >= 0.65 and lv and lv[0] > 0.5 else "ei erottele")
        out[nimi] = osa
    return out


def synteettinen(seed: int, signaali: float) -> tuple[dict, dict]:
    """Testiaineisto: P kantaa signaalia Y:stä seuraavana päivänä, B on kohinaa."""
    rng = random.Random(seed)
    paivat, l1 = {}, {}
    d = JAKSO[0] - timedelta(days=1)
    while d <= JAKSO[1]:
        piilo = rng.random()
        paivat[d.isoformat()] = {
            "vrk": {"n_h": 24, "kulutus_ka": 11000 + rng.gauss(0, 500), "sp_depth": rng.random(), "pisin_stressi_h": rng.randint(0, 24)},
            "w168": {"n_h": 168, "sp_depth": signaali * piilo + (1 - signaali) * rng.random(), "sp": rng.random(), "pisin_stressi_h": rng.randint(0, 72), "fs": rng.random()},
            "_piilo": piilo,
        }
        if d >= JAKSO[0]:
            prev = paivat[(d - timedelta(days=1)).isoformat()]["_piilo"]
            kirea = prev > 0.8
            a = datetime(d.year, d.month, d.day, tzinfo=HKI).astimezone(timezone.utc)
            for q in range(96):
                t = (a + timedelta(minutes=15 * q)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
                l1[t] = {"offered_up": 1000.0, "activated": 900.0 if (kirea and q == 40) else 100.0, "price": 60.0}
        d += timedelta(days=1)
    return {"paivat": paivat}, {"data": l1}


def testi() -> int:
    t, l = synteettinen(1, 0.9)
    r = aja(t, l)
    k = r["viive1"]["koko"]
    assert k["auc"]["P"] > 0.85, k["auc"]
    assert abs(k["auc"]["B"] - 0.5) < 0.15, k["auc"]
    assert r["viive1"]["H1"] == "tuettu", r["viive1"]["H1"]
    t, l = synteettinen(2, 0.0)          # negatiivikontrolli: ei signaalia
    r0 = aja(t, l)
    assert r0["viive1"]["H1"] in ("ei tuettu", "aineisto puutteellinen"), r0["viive1"]["H1"]
    assert auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1.0 and auc([1, 1], [0, 1]) == 0.5
    print("testi ok:", r["viive1"]["H1"], k["auc"]["P"], "| nolla:", r0["viive1"]["H1"], r0["viive1"]["koko"]["auc"]["P"])
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tallenne"); ap.add_argument("--l1"); ap.add_argument("--out")
    ap.add_argument("--testi", action="store_true")
    a = ap.parse_args()
    if a.testi:
        return testi()
    tall = json.load(open(a.tallenne, encoding="utf-8"))
    l1 = json.load(open(a.l1, encoding="utf-8"))
    tulos = aja(tall, l1)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(tulos, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps({k: tulos["viive1"][k] for k in ("H1", "H2_kuvaileva")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
