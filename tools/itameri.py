"""Itämeren rengas: day-ahead-hinnat ja rajojen nettovirrat tunneittain.

Lähde ENTSO-E Transparency Platform aci-entsoe-proxyn kautta (A44, A11).
ENTSO-E:n data on uudelleenkäytettävissä lähde mainiten, joten tulos voidaan
committata. Nord Poolin UMM-viestejä EI kerätä tähän (ks. CLAUDE.md, 16.11.2026).

Tuotos: {"tunnit": [UTC "YYYY-MM-DDTHH"], "hinta": {alue: [€/MWh]},
         "virta": {"A-B": [MW, + = A→B]}, ...}. Vartit keskiarvoistetaan
tunneiksi. Puuttuva arvo = null. Ei analyysia.

Käyttö: python3 tools/itameri.py --alku 2026-11-01 --loppu 2026-12-01 --out data/itameri/2026-2027.json
Inkrementaalinen: olemassa olevasta tiedostosta haetaan uudelleen vain kaksi
viimeistä päivää ja siitä eteenpäin. Vain vakiokirjasto.
"""
import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

PROXY = "https://aci-entsoe-proxy.ruotsalainen-marko.workers.dev"
ALUEET = ["SE1", "SE2", "SE3", "SE4", "FI", "EE", "LV", "LT", "PL"]
RAJAT = [("SE1", "FI"), ("FI", "SE3"), ("FI", "EE"), ("EE", "LV"), ("LV", "LT"),
         ("LT", "SE4"), ("LT", "PL"), ("SE2", "SE3"), ("SE3", "SE4"), ("SE4", "PL")]
UA = "Mozilla/5.0 (ogas3 itameri; research)"


def hae(polku, params, yritykset=4):
    url = f"{PROXY}/{polku}?" + urllib.parse.urlencode(params)
    for i in range(yritykset):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                print(f"  {e.code} {url}", flush=True)
                return None
            print(f"  yritys {i + 1}: HTTP {e.code}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  yritys {i + 1}: {type(e).__name__}: {e}", flush=True)
        time.sleep(10 * (i + 1))
    return None


def tunneittain(sarja):
    """ENTSO-E-pisteet -> {tunti: keskiarvo}. Päällekkäiset aikaleimat otetaan kerran."""
    kertyma, nahty = {}, set()
    for s in (sarja or {}).get("series", []):
        for p in s.get("points", []):
            t = p["timestamp"]
            if t in nahty or p.get("quantity") is None:
                continue
            nahty.add(t)
            kertyma.setdefault(t[:13], []).append(float(p["quantity"]))
    return {k: sum(v) / len(v) for k, v in kertyma.items()}


def jakso(alku, loppu):
    """Kuukauden mittaiset palat (proxyn vastauskoko pysyy kohtuullisena)."""
    a = alku
    while a < loppu:
        b = min(loppu, (a.replace(day=1) + dt.timedelta(days=32)).replace(day=1))
        yield a, b
        a = b


def keraa(alku, loppu):
    hinta = {z: {} for z in ALUEET}
    virta = {f"{a}-{b}": {} for a, b in RAJAT}
    for a, b in jakso(alku, loppu):
        ps = {"periodStart": a.strftime("%Y-%m-%dT00:00:00Z"),
              "periodEnd": b.strftime("%Y-%m-%dT00:00:00Z")}
        print(f"{ps['periodStart'][:10]} – {ps['periodEnd'][:10]}", flush=True)
        for z in ALUEET:
            d = hae("day-ahead-price", {"bzn": z, **ps})
            hinta[z].update(tunneittain(d))
            time.sleep(2.5)  # proxyn IP-raja 30 / 60 s (aci-entsoe-proxy 0.3.0)
        for x, y in RAJAT:
            d = hae("cross-border-flow", {"from": x, "to": y, **ps})
            if d:
                xy, yx = tunneittain(d.get(f"{x}_to_{y}")), tunneittain(d.get(f"{y}_to_{x}"))
                for h in set(xy) | set(yx):
                    virta[f"{x}-{y}"][h] = xy.get(h, 0.0) - yx.get(h, 0.0)
            time.sleep(2.5)  # proxyn IP-raja 30 / 60 s (aci-entsoe-proxy 0.3.0)
    return hinta, virta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alku", required=True)
    ap.add_argument("--loppu", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    alku = dt.date.fromisoformat(a.alku)
    loppu = min(dt.date.fromisoformat(a.loppu), dt.date.today() + dt.timedelta(days=2))

    vanha = {}
    if os.path.exists(a.out):
        with open(a.out) as f:
            vanha = json.load(f)
        if vanha.get("tunnit"):
            alku = max(alku, dt.date.fromisoformat(vanha["tunnit"][-1][:10]) - dt.timedelta(days=2))

    hinta, virta = keraa(alku, loppu)

    # Yhdistä vanhaan: uusi haku korvaa samat tunnit.
    def vanhat(ryhma, k):
        t, v = vanha.get("tunnit", []), vanha.get(ryhma, {}).get(k, [])
        return {h: x for h, x in zip(t, v) if x is not None}
    for z in ALUEET:
        hinta[z] = {**vanhat("hinta", z), **hinta[z]}
    for k in virta:
        virta[k] = {**vanhat("virta", k), **virta[k]}

    tunnit = sorted(set().union(*hinta.values(), *virta.values()))
    pyor = lambda x: None if x is None else round(x, 2)  # noqa: E731
    out = {
        "lahde": "ENTSO-E Transparency Platform (A44 day-ahead-hinnat, A11 fyysiset rajavirrat) "
                 "aci-entsoe-proxyn kautta",
        "yksikot": {"hinta": "EUR/MWh", "virta": "MW, tunnin keskiarvo; + = ensimmäisestä "
                    "alueesta toiseen (nettovirta)"},
        "aikavyohyke": "UTC, tunnin alku",
        "paivitetty": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "tunnit": tunnit,
        "hinta": {z: [pyor(hinta[z].get(h)) for h in tunnit] for z in ALUEET},
        "virta": {k: [pyor(virta[k].get(h)) for h in tunnit] for k in virta},
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    puuttuu = {k: sum(x is None for x in v) for k, v in {**out["hinta"], **out["virta"]}.items()}
    print(f"{len(tunnit)} tuntia; puuttuvia: {puuttuu}", flush=True)


if __name__ == "__main__":
    main()
