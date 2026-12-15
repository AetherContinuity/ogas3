"""Itämeren rengas: tuuli- ja aurinkotuotanto tunneittain sekä asennettu kapasiteetti.

Lähde ENTSO-E Transparency Platform aci-entsoe-proxyn kautta:
  /generation-by-type  A75/A16, psrType B16 (aurinko), B18 (merituuli), B19 (maatuuli)
  /installed-capacity  A68/A33, vuosittainen asennettu kapasiteetti tyypeittäin
ENTSO-E:n data on uudelleenkäytettävissä lähde mainiten.

Tuotos data/itameri/tuotanto-2025-2027.json:
  tunnit                   UTC "YYYY-MM-DDTHH", tunnin alku
  maatuuli_mw[alue]        B19, tunnin keskiarvo; null = tunti puuttuu
  merituuli_mw[alue]       B18, vain alueet, jotka raportoivat (PL heinäkuusta 2026)
  aurinko_mw[alue]         B16
Alue puuttuu sarjasta, jos se ei raportoi tyyppiä lainkaan. Tyyppejä ei summata eikä
puuttuvia tunteja täytetä nollalla: PL:n merituuli alkaa kesken jakson.
  kapasiteetti_mw[alue][vuosi][tyyppi]   A68 vuoden alun ilmoitus (B16, B18, B19)
Kapasiteettikerrointa ei lasketa tähän (ei analyysia). A68 voi olla vanhentunut:
LV:n maatuuli 2026 ilmoitettu 136 MW, mutta tuotanto on käynyt 338 MW:ssa.
ENTSO-E:n "No matching data" (koodi 999) on tyhjä vastaus, ei virhe: ei uudelleenyrityksiä,
kirjataan puutteisiin.
Inkrementaalinen: olemassa olevasta tiedostosta haetaan uudelleen kaksi viimeistä
päivää ja siitä eteenpäin. Vain vakiokirjasto.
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
ALUEET = ["SE1", "SE2", "SE3", "SE4", "FI", "EE", "LV", "LT", "PL", "NO4"]
TUULI = ["B18", "B19"]
AURINKO = ["B16"]
RYHMAT = {"maatuuli_mw": "B19", "merituuli_mw": "B18", "aurinko_mw": "B16"}
UA = "Mozilla/5.0 (ogas3 itameri_tuotanto; research)"


def hae(polku, params, yritykset=5):
    url = f"{PROXY}/{polku}?" + urllib.parse.urlencode(params)
    for i in range(yritykset):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=240) as r:
                d = json.loads(r.read())
            if "error" in d:
                raise RuntimeError(str(d["error"])[:200])
            return d
        except urllib.error.HTTPError as e:
            runko = e.read().decode("utf-8", "replace")
            if "No matching data" in runko:
                return {"series": [], "ei_dataa": True}
            print(f"  yritys {i + 1}: {e} {runko[:150]}", flush=True)
            time.sleep(15 * (i + 1))
        except (OSError, RuntimeError, ValueError) as e:
            print(f"  yritys {i + 1}: {e}", flush=True)
            time.sleep(15 * (i + 1))
    print(f"  EPÄONNISTUI: {url}", flush=True)
    return None


def tunneittain(points):
    acc, nahty = {}, set()
    for p in points:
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alku", default="2025-10-01")
    ap.add_argument("--loppu", default=None, help="oletus: tänään + 1 pv")
    ap.add_argument("--out", default="data/itameri/tuotanto-2025-2027.json")
    a = ap.parse_args()
    alku = dt.date.fromisoformat(a.alku)
    loppu = dt.date.fromisoformat(a.loppu) if a.loppu else dt.date.today() + dt.timedelta(days=1)

    vanha = {}
    if os.path.exists(a.out):
        with open(a.out) as f:
            vanha = json.load(f)
    hakualku = alku
    if vanha.get("tunnit"):
        hakualku = max(alku, dt.date.fromisoformat(vanha["tunnit"][-1][:10]) - dt.timedelta(days=2))

    # tyypit[alue][psr] = {tunti: MW}
    tyypit = {z: {} for z in ALUEET}
    puutteet = []
    for x, y in kuukaudet(hakualku, loppu):
        ps = {"periodStart": f"{x}T00:00:00Z", "periodEnd": f"{y}T00:00:00Z"}
        print(f"{x} – {y}", flush=True)
        for z in ALUEET:
            d = hae("generation-by-type", {"bzn": z, "psrType": ",".join(TUULI + AURINKO), **ps})
            if d is None:
                puutteet.append(f"A75 {z} {x}–{y}")
                continue
            for s in d.get("series", []):
                if s.get("direction") != "generation":
                    continue
                tyypit[z].setdefault(s["psrType"], {}).update(tunneittain(s["points"]))
            time.sleep(2.5)  # proxyn IP-raja 30 / 60 s (aci-entsoe-proxy 0.3.0)

    # Kapasiteetti: jokainen vuosi jakson alusta kuluvaan.
    kap = vanha.get("kapasiteetti_mw", {})
    for z in ALUEET:
        for v in range(alku.year, loppu.year + 1):
            if str(v) in kap.get(z, {}) and v < dt.date.today().year:
                continue
            d = hae("installed-capacity", {"bzn": z, "year": v, "psrType": "all"})
            if d is None:
                puutteet.append(f"A68 {z} {v}")
                continue
            if d.get("ei_dataa"):
                puutteet.append(f"A68 {z} {v}: ENTSO-E ei dataa")
            rivi = {}
            for s in d.get("series", []):
                if s.get("psrType") in TUULI + AURINKO and s.get("points"):
                    rivi[s["psrType"]] = s["points"][0].get("quantity")
            kap.setdefault(z, {})[str(v)] = rivi
            time.sleep(2.5)  # proxyn IP-raja 30 / 60 s (aci-entsoe-proxy 0.3.0)

    def vanhat(ryhma, z):
        t, v = vanha.get("tunnit", []), vanha.get(ryhma, {}).get(z, [])
        return {h: x for h, x in zip(t, v) if x is not None}

    t0 = dt.datetime.combine(alku, dt.time())
    t1 = dt.datetime.combine(loppu, dt.time())
    tunnit = []
    x = t0
    while x < t1:
        tunnit.append(x.strftime("%Y-%m-%dT%H"))
        x += dt.timedelta(hours=1)

    # Jokainen tyyppi omana sarjanaan; ei summia eikä nollatäyttöä.
    sarjat = {k: {} for k in RYHMAT}
    for k, psr in RYHMAT.items():
        for z in ALUEET:
            uusi, vt = tyypit[z].get(psr, {}), vanhat(k, z)
            rivi = [round(uusi[h], 1) if h in uusi else vt.get(h) for h in tunnit]
            if any(v is not None for v in rivi):
                sarjat[k][z] = rivi
    # Leikkaa loppu, jossa kaikki sarjat ovat tyhjiä (tulevat tunnit).
    while tunnit and all(r[-1] is None for g in sarjat.values() for r in g.values()):
        tunnit.pop()
        for g in sarjat.values():
            for r in g.values():
                r.pop()

    out = {
        "lahde": "ENTSO-E Transparency Platform (A75/A16 B16, B18, B19; A68/A33) aci-entsoe-proxyn kautta",
        "aikavyohyke": "UTC, tunnin alku",
        "yksikot": "MW (tunnin keskiarvo); kapasiteetti MW, vuoden alun ilmoitus",
        "paivitetty": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "puutteet": puutteet,
        "tunnit": tunnit,
        **sarjat,
        "kapasiteetti_mw": kap,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    for k, g in sarjat.items():
        print(k, {z: sum(v is None for v in r) for z, r in g.items()}, flush=True)
    print(f"{len(tunnit)} tuntia; puutteita {len(puutteet)}", flush=True)


if __name__ == "__main__":
    main()
