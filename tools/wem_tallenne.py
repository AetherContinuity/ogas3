"""WEM-talvitallenne: vuorokausikoosteet Fingridin avoimesta datasta.

Tarkoitus: WEM laskee kaiken selaimessa eikä säilytä mitään. Tämä tallentaa
talven 2026–2027 jokaiselta vuorokaudelta WEM:n omat mittarit (FS, SP, SP_depth,
pisin stressijakso, kerrokset). Fyysiset lopputulokset (RP_margin, ylössäätöhinta)
EIVÄT ole tässä: ne on lukittu ennakkorekisteröinnissä WEM-L1
(data/wem-lopputulos/rekisterointi.json, tools/wem_lopputulos.py), eikä niistä
tehdä toista, eri tavalla laskettua sarjaa. Uuden yhdistelmämittarin arviointi =
tämän tiedoston mittarit vs. WEM-L1:n lopputulokset, kirjataan erikseen ennen
arviointia. DS 336 jätettiin WEM-L1:stä pois päätöksellä 27.11.2026; sitä ei
lisätä tännekään. Data on Fingrid Open Data, CC BY 4.0. Vain koosteet tallennetaan.

Vuorokausi = Helsingin kalenterivuorokausi. Liukuvat 168 h -mittarit päättyvät
vuorokauden loppuun.

Ajo:
  python3 tools/wem_tallenne.py                      # eilinen
  python3 tools/wem_tallenne.py 2026-11-01 2026-11-29  # väli (mukaan lukien)
Tulos: data/wem-tallenne/talvi-2026-2027.json (upsert päivämäärän mukaan).
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PROXY = "https://aci-fingrid-proxy.ruotsalainen-marko.workers.dev/api"
UA = "curl/8.5 (ACI wem-tallenne)"
HKI = ZoneInfo("Europe/Helsinki")
OUT = Path("data/wem-tallenne/talvi-2026-2027.json")
STRESS = 0.05          # sama kuin WEM: c − p > 5 % c

# ds: (resoluutio min, kuvaus)
SARJAT = {
    124: (15, "kulutus"), 192: (3, "tuotanto"), 188: (3, "ydinvoima"),
    191: (3, "vesivoima"), 181: (3, "tuulivoima"), 201: (3, "chp_kaukolampo"),
    202: (3, "chp_teollisuus"),
}


def hae(ds: int, alku: datetime, loppu: datetime) -> list[tuple[datetime, float]]:
    """Viipaloitu haku (≤ 1800 riviä/kutsu), peräkkäin, 429 → odota ja yritä uudelleen.
    Proxy palauttaa 429:n HTTP 200:lla rungossa {"error": "...429"}."""
    step = SARJAT[ds][0]
    viipale = timedelta(minutes=step * 1800)
    out: dict[datetime, float] = {}
    t = alku
    while t < loppu:
        b = min(t + viipale, loppu)
        url = (f"{PROXY}?ds={ds}&start={t.strftime('%Y-%m-%dT%H:%M:%SZ')}"
               f"&end={b.strftime('%Y-%m-%dT%H:%M:%SZ')}&size=2000")
        for yritys in range(5):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=60) as r:
                    j = json.loads(r.read().decode("utf-8"))
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                j = {"error": f"verkko: {e}"}
            if not j.get("error"):
                break
            if yritys == 4:
                raise RuntimeError(f"DS {ds} {t:%Y-%m-%d %H:%M}: {j['error']}")
            time.sleep(5 * 2 ** yritys)
        for x in j.get("data") or []:
            if x.get("value") is None:
                continue
            ts = datetime.fromisoformat(x["startTime"].replace("Z", "+00:00"))
            out[ts] = float(x["value"])
        t = b
        time.sleep(1.5)
    return sorted(out.items())


def tunneiksi(rivit):
    h: dict[datetime, list[float]] = {}
    for ts, v in rivit:
        h.setdefault(ts.replace(minute=0, second=0, microsecond=0), []).append(v)
    return {k: sum(v) / len(v) for k, v in h.items()}


def vrk_rajat(p: date) -> tuple[datetime, datetime]:
    a = datetime(p.year, p.month, p.day, tzinfo=HKI)
    b = a + timedelta(days=1)
    return a.astimezone(timezone.utc), b.astimezone(timezone.utc)


def pisin_jakso(tunnit: list[datetime], stressi: dict[datetime, bool]) -> int:
    best = run = 0
    prev = None
    for t in tunnit:
        if prev is not None and (t - prev) > timedelta(hours=1.5):
            run = 0
        run = run + 1 if stressi[t] else 0
        best = max(best, run)
        prev = t
    return best


def ikkuna(H, a: datetime, b: datetime) -> dict:
    c, p = H["kulutus"], H["tuotanto"]
    tunnit = sorted(t for t in c if t in p and a <= t < b)
    if not tunnit:
        return {"n_h": 0}
    gap = {t: c[t] - p[t] for t in tunnit}
    st = {t: gap[t] > STRESS * c[t] for t in tunnit}
    sc = sum(c[t] for t in tunnit)
    firm = [t for t in tunnit if t in H["ydinvoima"] and t in H["vesivoima"]]
    r = lambda x: None if x is None else round(x, 4)
    return {
        "n_h": len(tunnit),
        "kulutus_ka": round(sc / len(tunnit)),
        "tuotanto_ka": round(sum(p[t] for t in tunnit) / len(tunnit)),
        "gap_ka": round(sum(gap.values()) / len(tunnit)),
        "sp": r(sum(st.values()) / len(tunnit)),
        "sp_depth": r(sum(max(0.0, g) for g in gap.values()) / sc),
        "pisin_stressi_h": pisin_jakso(tunnit, st),
        "fs": r(sum(H["ydinvoima"][t] + H["vesivoima"][t] for t in firm) / sum(c[t] for t in firm)) if firm else None,
        "n_h_fs": len(firm),
        **{f"{k}_ka": (round(sum(H[k][t] for t in tunnit if t in H[k]) / n) if (n := sum(t in H[k] for t in tunnit)) else None)
           for k in ("ydinvoima", "vesivoima", "tuulivoima", "chp_kaukolampo", "chp_teollisuus")},
    }


def main(argv: list[str]) -> int:
    nyt = datetime.now(HKI).date()
    if len(argv) == 1:
        p0 = p1 = nyt - timedelta(days=1)
    elif len(argv) == 3:
        p0, p1 = date.fromisoformat(argv[1]), date.fromisoformat(argv[2])
    else:
        raise SystemExit(__doc__)
    if p1 >= nyt:
        raise SystemExit("vain päättyneet vuorokaudet")
    alku = vrk_rajat(p0)[0] - timedelta(hours=168)
    loppu = vrk_rajat(p1)[1]

    raw = {nimi: hae(ds, alku, loppu) for ds, (_, nimi) in SARJAT.items()}
    H = {k: tunneiksi(raw[k]) for k in ("kulutus", "tuotanto", "ydinvoima", "vesivoima",
                                         "tuulivoima", "chp_kaukolampo", "chp_teollisuus")}

    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {
        "_schema": "aci/wem-tallenne/v1",
        "_purpose": "WEM:n mittarit vuorokausittain, talvi 2026–2027. Koosteet, ei raakadataa. Fyysiset lopputulokset: WEM-L1 (data/wem-lopputulos/).",
        "_source": "Fingrid Open Data (CC BY 4.0) aci-fingrid-proxyn kautta: DS " + ", ".join(map(str, SARJAT)),
        "_definitions": {
            "vuorokausi": "Helsingin kalenterivuorokausi",
            "stressitunti": "kulutus − tuotanto > 5 % kulutuksesta (WEM SP)",
            "fs": "(ydinvoima + vesivoima) / kulutus, tunneilta joilla kaikki kolme",
            "w168": "liukuva 168 h ikkuna, päättyy vuorokauden loppuun",
        },
        "paivat": {},
    }
    p = p0
    while p <= p1:
        a, b = vrk_rajat(p)
        data["paivat"][p.isoformat()] = {
            "vrk": ikkuna(H, a, b),
            "w168": ikkuna(H, b - timedelta(hours=168), b),
            "haettu": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        p += timedelta(days=1)
    data["paivat"] = dict(sorted(data["paivat"].items()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"kirjoitettu {p0}…{p1} → {OUT} ({len(data['paivat'])} päivää)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
