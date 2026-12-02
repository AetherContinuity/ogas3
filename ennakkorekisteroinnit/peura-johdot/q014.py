"""Q-014: Kulkevatko voimajohdot Suomenselän metsäpeuran vaellusalueiden kautta tiheämmin kuin muualla?

Ks. q014.md. Lukittu yhdistettäessä; korjaukset poikkeamina.

  --keraa DIR    lataa Luken rasterit, OSM-voimajohdot ja -tuulivoimalat (Overpass) sekä Natural Earthin
                 maa- ja järvipolygonit hakemistoon DIR
  --mittaa DIR   laskee tuloksen, kirjoittaa --out JSONin
  --testi        synteettinen testi

Vain Pythonin vakiokirjasto. Rasterin luku, projektio ja puistoklusterointi tulevat Q-013:sta
(q013.py + q013_poikkeama_1.py, molemmat lukittuja).
"""
import argparse
import hashlib
import io
import json
import math
import os
import random
import re
import sys
import urllib.parse
import zipfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "peura-tuuli"))
import q013_poikkeama_1  # noqa: E402,F401  (korvaa q013:n TIFF-lukijan tiilituella)
import q013  # noqa: E402

ENSISIJAINEN = "vaellus"
JANNITTEET = (110000, 220000, 400000)
OVERPASS_JOHDOT = ('[out:json][timeout:300];area["ISO3166-1"="FI"][admin_level=2]->.a;'
                   'way["power"="line"]["voltage"~"110000|220000|400000"](area.a);out geom;')
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
NAYTEVALI_M = 100.0
LOHKO = 5            # 5 x 5 ruutua = 25 x 25 km
BOOT_N = 10_000
SIEMEN = 14
RAJA_YLOS, RAJA_ALAS = q013.RAJA_YLOS, q013.RAJA_ALAS


# ---------------------------------------------------------------- käänteisprojektio

def etrstm35fin_wgs84(x, y):
    """EPSG:3067 -> (lat, lon). Krüger-sarjan käänteismuoto, GRS80."""
    a = 6378137.0
    f = 1 / 298.257222101
    k0, lon0, fe = 0.9996, 27.0, 500000.0
    n = f / (2 - f)
    A = a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    be = [None, n / 2 - 2 * n ** 2 / 3 + 37 * n ** 3 / 96, n ** 2 / 48 + n ** 3 / 15, 17 * n ** 3 / 480]
    de = [None, 2 * n - 2 * n ** 2 / 3 - 2 * n ** 3, 7 * n ** 2 / 3 - 8 * n ** 3 / 5, 56 * n ** 3 / 15]
    xi = y / (k0 * A)
    eta = (x - fe) / (k0 * A)
    xi_ = xi - sum(be[j] * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j in (1, 2, 3))
    eta_ = eta - sum(be[j] * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j in (1, 2, 3))
    chi = math.asin(math.sin(xi_) / math.cosh(eta_))
    phi = chi + sum(de[j] * math.sin(2 * j * chi) for j in (1, 2, 3))
    lam = math.atan2(math.sinh(eta_), math.cos(xi_))
    return math.degrees(phi), lon0 + math.degrees(lam)


# ---------------------------------------------------------------- piste monikulmiossa

class Monikulmiot:
    """Parillisuustesti itään suuntautuvalla säteellä lon/lat-tasossa. Reunat ryhmitellään
    leveysvyöhykkeisiin (0,1°), jotta testi on nopea."""

    def __init__(self, geojson, lat_min=55.0, lat_max=75.0, vyo=0.1):
        self.vyo, self.lat_min = vyo, lat_min
        self.vyot = {}
        for ft in geojson["features"]:
            g = ft["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                for rengas in poly:
                    for (x1, y1), (x2, y2) in zip(rengas, rengas[1:] + rengas[:1]):
                        lo, hi = min(y1, y2), max(y1, y2)
                        if hi < lat_min or lo > lat_max or y1 == y2:
                            continue
                        for b in range(int((lo - lat_min) // vyo), int((hi - lat_min) // vyo) + 1):
                            self.vyot.setdefault(b, []).append((x1, y1, x2, y2))

    def sisalla(self, lat, lon):
        risteyksia = 0
        for x1, y1, x2, y2 in self.vyot.get(int((lat - self.lat_min) // self.vyo), ()):
            if (y1 > lat) != (y2 > lat):
                xr = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
                if xr > lon:
                    risteyksia += 1
        return risteyksia % 2 == 1


def maamaski(rd, maa, jarvet):
    """True, jos ruudun keskipiste on maalla eikä järvessä."""
    m = []
    for r in range(rd.kor):
        rivi = []
        for c in range(rd.lev):
            x = rd.cx + c * rd.dx
            y = rd.cy + r * rd.dy
            lat, lon = etrstm35fin_wgs84(x, y)
            rivi.append(maa.sisalla(lat, lon) and not jarvet.sisalla(lat, lon))
        m.append(rivi)
    return m


# ---------------------------------------------------------------- johtojen pituus ruuduittain

def johtonaytteet(osm, min_kv):
    """OSM-viivat -> näytepisteet 100 m välein (EPSG:3067). Jännite = suurin tagin arvoista."""
    pisteet = []
    for e in osm["elements"]:
        if e.get("type") != "way" or "geometry" not in e:
            continue
        v = [int(s) for s in re.findall(r"\d+", e.get("tags", {}).get("voltage", "")) if int(s) in JANNITTEET]
        if not v or max(v) < min_kv:
            continue
        xy = [q013.wgs84_etrstm35fin(p["lat"], p["lon"]) for p in e["geometry"]]
        for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
            d = math.hypot(x2 - x1, y2 - y1)
            k = max(1, int(round(d / NAYTEVALI_M)))
            for i in range(k):
                t = (i + 0.5) / k
                pisteet.append((x1 + t * (x2 - x1), y1 + t * (y2 - y1), d / k))
    return pisteet


def lohkot(rd, maski, naytteet):
    """Lohkokohtaiset summat: (ruutuja, peura_ruutuja, pituus_m, pituus_peura_m)."""
    L = {}
    for r in range(rd.kor):
        for c in range(rd.lev):
            v = rd.rivit[r][c]
            if not rd.kelpaa(v) or (maski is not None and not maski[r][c]):
                continue
            b = L.setdefault((r // LOHKO, c // LOHKO), [0, 0, 0.0, 0.0])
            b[0] += 1
            b[1] += v > 0
    for x, y, pit in naytteet:
        rc = rd.solu(x, y)
        if rc is None:
            continue
        r, c = rc
        if not rd.kelpaa(rd.rivit[r][c]) or (maski is not None and not maski[r][c]):
            continue
        b = L[(r // LOHKO, c // LOHKO)]
        b[2] += pit
        b[3] += pit * (rd.rivit[r][c] > 0)
    return list(L.values())


def suhde(lohkolista):
    N = sum(b[0] for b in lohkolista)
    Np = sum(b[1] for b in lohkolista)
    P = sum(b[2] for b in lohkolista)
    Pp = sum(b[3] for b in lohkolista)
    B = Np / N if N else float("nan")
    A = Pp / P if P else float("nan")
    return {"ruutuja": N, "peura_ruutuja": Np, "B": B, "johtoa_km": P / 1000, "johtoa_peura_km": Pp / 1000,
            "A": A, "R": A / B if B else float("nan"), "lohkoja": len(lohkolista)}


def bootstrap(lohkolista, n=BOOT_N, siemen=SIEMEN):
    rnd = random.Random(siemen)
    k = len(lohkolista)
    out = []
    for _ in range(n):
        N = Np = P = Pp = 0.0
        for _ in range(k):
            b = lohkolista[rnd.randrange(k)]
            N += b[0]
            Np += b[1]
            P += b[2]
            Pp += b[3]
        out.append((Pp / P) / (Np / N) if P and Np else float("nan"))
    out = sorted(x for x in out if not math.isnan(x))
    return out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]


# ---------------------------------------------------------------- keruu ja mittaus

def keraa(hak):
    os.makedirs(hak, exist_ok=True)
    import time
    for yritys in range(4):  # Fairdata palautti 2.12.2026 tilapäisesti HTTP 500 (Q-013 poikkeama 1)
        try:
            q013.keraa(hak)  # luke.zip, osm.json (tuulivoimalat), meta.json
            break
        except Exception as e:
            print(f"keruu yritys {yritys + 1}: {type(e).__name__} {getattr(e, 'code', '')}")
            if yritys == 3:
                raise
            time.sleep(30 * (yritys + 1))
    o = q013._get(q013.OVERPASS, urllib.parse.urlencode({"data": OVERPASS_JOHDOT}).encode(),
                  "application/x-www-form-urlencoded", timeout=600)
    with open(os.path.join(hak, "osm_johdot.json"), "wb") as f:
        f.write(o)
    meta = json.load(open(os.path.join(hak, "meta.json")))
    meta["osm_johdot_sha256"] = hashlib.sha256(o).hexdigest()
    meta["osm_johdot_timestamp"] = json.loads(o).get("osm3s", {}).get("timestamp_osm_base")
    for nimi in ("ne_10m_land", "ne_10m_lakes"):
        d = q013._get(NE + nimi + ".geojson", timeout=300)
        with open(os.path.join(hak, nimi + ".geojson"), "wb") as f:
            f.write(d)
        meta[nimi + "_sha256"] = hashlib.sha256(d).hexdigest()
    json.dump(meta, open(os.path.join(hak, "meta.json"), "w"), indent=1)
    print("haettu:", {k: v for k, v in meta.items() if "sha" in k or "time" in k or k == "haettu"})


def mittaa(hak):
    zf = zipfile.ZipFile(io.BytesIO(open(os.path.join(hak, "luke.zip"), "rb").read()))
    ruudukot = {k: q013.Ruudukko(zf.read(n + ".tif"), zf.read(n + ".tfw").decode())
                for k, n in q013.KAUDET.items()}
    maa = Monikulmiot(json.load(open(os.path.join(hak, "ne_10m_land.geojson"))))
    jarvet = Monikulmiot(json.load(open(os.path.join(hak, "ne_10m_lakes.geojson"))))
    johdot = json.load(open(os.path.join(hak, "osm_johdot.json")))
    n110 = johtonaytteet(johdot, 110000)
    n220 = johtonaytteet(johdot, 220000)
    tulos = {"johtoa_suomi_km_110plus": sum(p for *_, p in n110) / 1000,
             "johtoa_suomi_km_220plus": sum(p for *_, p in n220) / 1000, "kaudet": {}}
    for k, rd in ruudukot.items():
        maski = maamaski(rd, maa, jarvet)
        lk = lohkot(rd, maski, n110)
        perus = suhde(lk)
        ala, yla = bootstrap(lk)
        rivi = dict(perus, ci95=[ala, yla], maaruutuja=sum(map(sum, maski)))
        if k == ENSISIJAINEN:
            rivi["H1"] = q013.paatos(perus["R"], ala, yla)
        lk220 = lohkot(rd, maski, n220)
        rivi["S1_220plus"] = dict(suhde(lk220), ci95=list(bootstrap(lk220)))
        rivi["S3_ilman_maamaskia"] = suhde(lohkot(rd, None, n110))
        tulos["kaudet"][k] = rivi

    # S4 (jälkikäteinen Q-013:n kannalta, EI testi): tuulivoimaloiden R maaruuduilla
    osm = json.load(open(os.path.join(hak, "osm.json")))
    kaikki = [q013.wgs84_etrstm35fin(e["lat"], e["lon"]) for e in osm["elements"] if e.get("type") == "node"]
    puistot = [g for g in q013.puistot(kaikki) if len(g) >= q013.PUISTO_MIN]
    s4 = {}
    for k, rd in ruudukot.items():
        maski = maamaski(rd, maa, jarvet)
        # maaruudun tarkistus tehdään asettamalla meri- ja järviruuduille nodata
        rivit0 = rd.rivit
        rd.rivit = [[v if maski[r][c] else float("nan") for c, v in enumerate(rivi)] for r, rivi in enumerate(rivit0)]
        perus, pd = q013.suhde(rd, kaikki, puistot)
        s4[k] = dict(perus, ci95=list(q013.bootstrap(pd, perus["B"])))
        rd.rivit = rivit0
    tulos["S4_q013_maaruuduilla_jalkikateinen"] = s4
    return tulos


# ---------------------------------------------------------------- testi

def testi():
    # käänteisprojektio: edestakainen virhe < 1 mm
    rnd = random.Random(1)
    for _ in range(500):
        lat, lon = rnd.uniform(59.5, 70.1), rnd.uniform(19.0, 31.6)
        la2, lo2 = etrstm35fin_wgs84(*q013.wgs84_etrstm35fin(lat, lon))
        x1, y1 = q013.wgs84_etrstm35fin(lat, lon)
        x2, y2 = q013.wgs84_etrstm35fin(la2, lo2)
        assert math.hypot(x2 - x1, y2 - y1) < 1e-3
    # monikulmio: neliö 20–30°E, 60–70°N, reikä 24–26°E 64–66°N
    gj = {"features": [{"geometry": {"type": "Polygon", "coordinates": [
        [[20, 60], [30, 60], [30, 70], [20, 70]], [[24, 64], [26, 64], [26, 66], [24, 66]]]}}]}
    m = Monikulmiot(gj)
    assert m.sisalla(62, 22) and not m.sisalla(65, 25) and not m.sisalla(62, 31) and m.sisalla(65, 27)
    # johtonäytteet: 10 km suora johto -> 100 näytettä, pituus 10 km
    lat0, lon0 = 63.0, 25.0
    x0, y0 = q013.wgs84_etrstm35fin(lat0, lon0)
    la1, lo1 = etrstm35fin_wgs84(x0 + 10000, y0)
    osm = {"elements": [{"type": "way", "tags": {"voltage": "110000"},
                         "geometry": [{"lat": lat0, "lon": lon0}, {"lat": la1, "lon": lo1}]},
                        {"type": "way", "tags": {"voltage": "20000"},
                         "geometry": [{"lat": lat0, "lon": lon0}, {"lat": la1, "lon": lo1}]}]}
    n = johtonaytteet(osm, 110000)
    assert len(n) == 100 and abs(sum(p for *_, p in n) - 10000) < 0.01, (len(n), sum(p for *_, p in n))
    assert johtonaytteet(osm, 220000) == []
    # lohkot ja suhde: 10x10 rasteri, sarakkeet 0-4 peura; johto kokonaan peura-alueella -> R = 1/B = 2
    arvot = [(1.0 if c < 5 else 0.0) for r in range(10) for c in range(10)]
    rd = q013.Ruudukko(q013._tee_tiff(10, 10, arvot), "5000\n0\n0\n-5000\n302500\n6997500\n")
    nayt = [(301000 + 100 * i, 6990000, 100.0) for i in range(200)]  # x 301–321 km, sarakkeet 0–3
    lk = lohkot(rd, None, nayt)
    s = suhde(lk)
    assert s["ruutuja"] == 100 and s["peura_ruutuja"] == 50 and abs(s["R"] - 2.0) < 1e-12, s
    maski = [[c != 9 for c in range(10)] for r in range(10)]  # sarake 9 merta
    s2 = suhde(lohkot(rd, maski, nayt))
    assert s2["ruutuja"] == 90 and abs(s2["R"] - 1.8) < 1e-12, s2
    ala, yla = bootstrap(lk, n=500)
    assert ala <= yla
    print("q014 testi OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keraa")
    ap.add_argument("--mittaa")
    ap.add_argument("--out")
    ap.add_argument("--testi", action="store_true")
    a = ap.parse_args()
    if a.testi:
        q013.testi()
        q013_poikkeama_1.testi()
        testi()
    elif a.keraa:
        keraa(a.keraa)
    elif a.mittaa:
        t = mittaa(a.mittaa)
        t["meta"] = json.load(open(os.path.join(a.mittaa, "meta.json")))
        t["laskettu"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        json.dump(t, open(a.out, "w"), indent=1, ensure_ascii=False)
        print(json.dumps({k: {kk: v.get(kk) for kk in ("R", "ci95", "H1")} for k, v in t["kaudet"].items()}))
    else:
        ap.print_help()
        sys.exit(2)


if __name__ == "__main__":
    main()
