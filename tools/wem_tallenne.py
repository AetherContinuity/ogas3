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

1.12.2026 (Q-011 poikkeama 2): lämpötilatunti vain, jos kaikki kolme asemaa
ovat mukana (WEM normeeraa puuttuvan pois; tallenne ei). Vajaat tunnit lasketaan
kenttään n_h_lampotila_asema_puuttui.

1.12.2026 (Q-011 poikkeama 1): lisätty lämpötilat ja EPP v3 WEM:n kaavalla
(tools/ACI-INSTRUMENT-v2.html v2.16.7: expectedConsumption, calcWindow). Lämpötilat
Open-Meteon forecast-rajapinnasta (sama kuin WEM, past_days, GMT), kolme asemaa
painoin 0,45 / 0,30 / 0,25, puuttuvan aseman paino normeerataan pois kuten WEM:ssä.
Open-Meteo: CC BY 4.0. EPP v3 lasketaan WEM:n tavoin ikkunan keskiarvoista:
FS = (ydin + vesi tunneilta, joilla molemmat) / kulutus (kaikki tunnit),
WR = tuuli / tuotanto (tunnit, joilla ydin ja vesi), DP_t = (C − C_exp(T̄, vuosi, tuuli GW)) / 700
rajattuna [0, 1], P(T₁₆₈) = 0,12 / 0,05 / 0. EPP v3 = (1−FS)·0,3 + SP·0,3 + DP_t·0,2 + WR·0,2 + P.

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
METEO = "https://api.open-meteo.com/v1/forecast"
ASEMAT = (("helsinki", 60.17, 24.94, 0.45), ("kuopio", 62.89, 27.68, 0.30), ("rovaniemi", 66.50, 25.73, 0.25))
# WEM v2.16.7 C_exp-vakiot (ACI-INSTRUMENT-v2.html rivit 1749–1930)
T_HEAT_BASE, T_SLOPE, T_SLOPE2 = 18, 153, 76
T_COOL_BASE, T_COOL_SLOPE = 22, 60
T_BASE_LOAD, T_BASE_YEAR, T_DRIFT, T_WIND = 7506, 2024, 177, 182
T_CEIL, T_SIGMA = 13500, 700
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


VAJAAT_TUNNIT: set[datetime] = set()   # tunnit, joilta puuttui 1–2 asemaa


def hae_lampotilat(alku: datetime, loppu: datetime) -> dict[datetime, float]:
    """Painotettu tuntilämpötila. past_days = alusta tähän päivään (max 92)."""
    past = min(92, (datetime.now(timezone.utc) - alku).days + 2)
    asemat: dict[str, dict[datetime, float]] = {}
    for nimi, lat, lon, _ in ASEMAT:
        url = (f"{METEO}?latitude={lat}&longitude={lon}&hourly=temperature_2m"
               f"&past_days={past}&forecast_days=1&timezone=GMT")
        j = None
        for yritys in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=60) as r:
                    j = json.loads(r.read().decode("utf-8"))
                break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                print(f"Open-Meteo {nimi}: {e}", file=sys.stderr)
                time.sleep(5 * 2 ** yritys)
        if not j:
            continue
        h = j.get("hourly") or {}
        asemat[nimi] = {datetime.fromisoformat(t + "+00:00"): v
                        for t, v in zip(h.get("time", []), h.get("temperature_2m", [])) if v is not None}
        time.sleep(1.0)
    out: dict[datetime, float] = {}
    for t in set().union(*[m.keys() for m in asemat.values()]) if asemat else ():
        if not (alku <= t < loppu):
            continue
        ws = [(asemat[n][t], w) for n, _, _, w in ASEMAT if n in asemat and t in asemat[n]]
        # Q-011 poikkeama 2 (1.12.2026): tunti vain, jos kaikki kolme asemaa ovat mukana.
        # WEM normeeraa puuttuvan aseman painon pois; tallenteessa vajaa tunti jätetään
        # tyhjäksi ja lasketaan, jotta S6:n hylkäyssääntö voi laueta.
        if len(ws) == len(ASEMAT):
            out[t] = sum(v * w for v, w in ws) / sum(w for _, w in ws)
        elif ws:
            VAJAAT_TUNNIT.add(t)
    return out


def c_exp(temp: float, vuosi: int, tuuli_gw: float | None) -> float:
    if temp >= T_HEAT_BASE:
        heat = 0.0
    elif temp >= -5:
        heat = (T_HEAT_BASE - temp) * T_SLOPE
    else:
        heat = (T_HEAT_BASE + 5) * T_SLOPE + (-5 - temp) * T_SLOPE2
    cool = max(0.0, temp - T_COOL_BASE) * T_COOL_SLOPE
    flex = tuuli_gw * T_WIND if tuuli_gw is not None else 0.0
    return min(T_CEIL, T_BASE_LOAD + (vuosi - T_BASE_YEAR) * T_DRIFT + heat + cool + flex)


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
    # EPP v3 WEM:n calcWindow-tavalla (ikkunan keskiarvot)
    n = len(tunnit)
    avg_c = sc / n
    l = [t for t in tunnit if t in H["ydinvoima"] and t in H["vesivoima"]]
    w_all = [H["tuulivoima"][t] for t in tunnit if t in H["tuulivoima"]]
    avg_w = sum(w_all) / len(w_all) if w_all else None
    fs_wem = wr = None
    if len(l) >= min(12, max(1, n * 0.5)):
        avg_nh = sum(H["ydinvoima"][t] + H["vesivoima"][t] for t in l) / len(l)
        avg_pl = sum(p[t] for t in l) / len(l)
        fs_wem = min(1.0, avg_nh / avg_c) if avg_c > 0 else None
        wr = min(1.0, avg_w / avg_pl) if (avg_w is not None and avg_pl > 0) else None
    tt = [H["lampotila"][t] for t in tunnit if t in H["lampotila"]]
    temp = dpt = dpt_raw = None
    if len(tt) >= min(6, n * 0.3):
        temp = sum(tt) / len(tt)
        vuosi = tunnit[n // 2].astimezone(HKI).year
        ce = c_exp(temp, vuosi, avg_w / 1000 if avg_w is not None else None)
        dpt_raw = (avg_c - ce) / T_SIGMA
        dpt = min(1.0, max(0.0, dpt_raw))
    sp_ = sum(st.values()) / n
    t168 = pisin_jakso(tunnit, st)
    prem = 0.12 if t168 >= 24 else 0.05 if t168 >= 6 else 0.0
    epp = (min(1.0, max(0.0, (1 - fs_wem) * 0.3 + sp_ * 0.3 + dpt * 0.2 + wr * 0.2 + prem))
           if None not in (fs_wem, wr, dpt) else None)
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
        "n_h_lampotila": len(tt),
        "n_h_lampotila_asema_puuttui": sum(t in VAJAAT_TUNNIT for t in tunnit),
        "lampotila_ka": r(temp),
        "dp_t": r(dpt), "dp_t_raw": r(dpt_raw),
        "fs_wem": r(fs_wem), "wr": r(wr),
        "epp_v3": r(epp),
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
    H["lampotila"] = hae_lampotilat(alku, loppu)
    print(f"lämpötilatunteja {len(H['lampotila'])}", file=sys.stderr)

    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {
        "_schema": "aci/wem-tallenne/v1",
        "_purpose": "WEM:n mittarit vuorokausittain, talvi 2026–2027. Koosteet, ei raakadataa. Fyysiset lopputulokset: WEM-L1 (data/wem-lopputulos/).",
        "_source": "Fingrid Open Data (CC BY 4.0) aci-fingrid-proxyn kautta: DS " + ", ".join(map(str, SARJAT)),
        "_definitions": {
            "vuorokausi": "Helsingin kalenterivuorokausi",
            "stressitunti": "kulutus − tuotanto > 5 % kulutuksesta (WEM SP)",
            "fs": "(ydinvoima + vesivoima) / kulutus, tunneilta joilla kaikki kolme",
            "w168": "liukuva 168 h ikkuna, päättyy vuorokauden loppuun",
            "epp_v3": "WEM v2.16.7 kaava ikkunan keskiarvoista (ks. docstring); lisätty 1.12.2026, Q-011 poikkeama 1",
        },
        "paivat": {},
    }
    data.setdefault("_definitions", {})["epp_v3"] = (
        "WEM v2.16.7 kaava ikkunan keskiarvoista (ks. docstring); lisätty 1.12.2026, Q-011 poikkeama 1")
    data["_source_lampotila"] = "Open-Meteo forecast API (CC BY 4.0), Helsinki/Kuopio/Rovaniemi 0,45/0,30/0,25"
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
