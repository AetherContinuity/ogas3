"""Q-013: Ovatko rakennetut tuulivoimalat Suomenselän metsäpeuran alueilla tiheämmässä vai harvemmassa kuin muualla?

Ks. q013.md. Lukittu yhdistettäessä; korjaukset poikkeamina.

Vaiheet:
  --keraa DIR      lataa Luken tiheysrasterit (Fairdata) ja OSM-tuulivoimalat (Overpass) hakemistoon DIR
  --mittaa DIR     laskee tuloksen DIR:n tiedostoista, kirjoittaa --out JSONin
  --testi          synteettinen testi (ei verkkoa, ei oikeaa dataa)

Vain Pythonin vakiokirjasto.
"""
import argparse
import hashlib
import io
import json
import math
import random
import struct
import sys
import urllib.parse
import urllib.request
import zipfile
import zlib
from datetime import datetime, timezone

UA = {"User-Agent": "ACI-ogas3/1.0 (+https://github.com/AetherContinuity/ogas3)", "Accept": "*/*"}

LUKE_CR_ID = "069fc75b-4bf7-45aa-8896-74f52fcd78ba"  # doi:10.23729/507b9134-bde5-4212-8bf1-8759e44920b0
LUKE_TIEDOSTO = "/metsapeurojen-paikkatieto/wfr_ss_geotif_5x5.zip"
KAUDET = {"kesa": "ss_summer_dens_5x5", "talvi": "ss_winter_dens_5x5", "vaellus": "SS_LineDen_migr_5x5"}
ENSISIJAINEN = "kesa"

OVERPASS = "https://overpass-api.de/api/interpreter"
OVERPASS_KYSELY = ('[out:json][timeout:180];area["ISO3166-1"="FI"][admin_level=2]->.a;'
                   'node["generator:source"="wind"](area.a);out body;')

PUISTOETAISYYS_M = 2000.0   # yhden linkin klusterointi
PUISTO_MIN = 3              # puisto = vähintään 3 voimalaa
BOOT_N = 10_000
SIEMEN = 13
RAJA_YLOS = 1.25
RAJA_ALAS = 0.80


# ---------------------------------------------------------------- projektio

def wgs84_etrstm35fin(lat, lon):
    """WGS84/ETRS89 maantieteelliset -> ETRS-TM35FIN (EPSG:3067). Krüger-sarja, GRS80."""
    a = 6378137.0
    f = 1 / 298.257222101
    k0, lon0, fe = 0.9996, math.radians(27.0), 500000.0
    n = f / (2 - f)
    A = a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    al = [None,
          n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16,
          13 * n ** 2 / 48 - 3 * n ** 3 / 5,
          61 * n ** 3 / 240]
    e = math.sqrt(f * (2 - f))
    phi, lam = math.radians(lat), math.radians(lon) - lon0
    t = math.sinh(math.atanh(math.sin(phi)) - e * math.atanh(e * math.sin(phi)))
    xi = math.atan2(t, math.cos(lam))
    eta = math.atanh(math.sin(lam) / math.sqrt(1 + t * t))
    x = eta + sum(al[j] * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j in (1, 2, 3))
    y = xi + sum(al[j] * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j in (1, 2, 3))
    return fe + k0 * A * x, k0 * A * y


# ---------------------------------------------------------------- TIFF

def lue_tiff(data):
    """Minimaalinen GeoTIFF-lukija: yksi kanava, raidat, pakkaus 1/5/8, ei ennustinta.
    Palauttaa (leveys, korkeus, rivit[list[list[float]]], nodata|None)."""
    bo = {b"II": "<", b"MM": ">"}[data[:2]]
    if struct.unpack(bo + "H", data[2:4])[0] != 42:
        raise ValueError("ei klassinen TIFF")
    ifd = struct.unpack(bo + "I", data[4:8])[0]
    n = struct.unpack(bo + "H", data[ifd:ifd + 2])[0]
    koot = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 11: 4, 12: 8, 16: 8}
    muodot = {1: "B", 2: "c", 3: "H", 4: "I", 11: "f", 12: "d", 16: "Q"}
    tagit = {}
    for i in range(n):
        p = ifd + 2 + 12 * i
        tag, typ, cnt = struct.unpack(bo + "HHI", data[p:p + 8])
        koko = koot[typ] * cnt
        paikka = p + 8 if koko <= 4 else struct.unpack(bo + "I", data[p + 8:p + 12])[0]
        raaka = data[paikka:paikka + koko]
        if typ == 2:
            tagit[tag] = raaka.rstrip(b"\0").decode("ascii", "replace")
        elif typ == 5:
            tagit[tag] = [struct.unpack(bo + "II", raaka[8 * k:8 * k + 8]) for k in range(cnt)]
        else:
            tagit[tag] = list(struct.unpack(bo + muodot[typ] * cnt, raaka))
    lev, kor = tagit[256][0], tagit[257][0]
    bps = tagit.get(258, [8])[0]
    pakkaus = tagit.get(259, [1])[0]
    if tagit.get(277, [1])[0] != 1:
        raise ValueError("vain yksikanavainen")
    if tagit.get(317, [1])[0] != 1:
        raise ValueError("ennustin ei tuettu")
    if 322 in tagit:
        raise ValueError("tiilet ei tuettu")
    sf = tagit.get(339, [1])[0]
    muoto = {(1, 8): "B", (1, 16): "H", (1, 32): "I", (2, 8): "b", (2, 16): "h", (2, 32): "i",
             (3, 32): "f", (3, 64): "d"}[(sf, bps)]
    raaka = b""
    for off, cnt in zip(tagit[273], tagit[279]):
        pala = data[off:off + cnt]
        if pakkaus == 1:
            raaka += pala
        elif pakkaus in (8, 32946):
            raaka += zlib.decompress(pala)
        elif pakkaus == 5:
            raaka += _lzw(pala)
        else:
            raise ValueError(f"pakkaus {pakkaus} ei tuettu")
    tavu = bps // 8
    arvot = struct.unpack(bo + muoto * (lev * kor), raaka[:lev * kor * tavu])
    rivit = [list(arvot[r * lev:(r + 1) * lev]) for r in range(kor)]
    nodata = float(tagit[42113].strip()) if 42113 in tagit and tagit[42113].strip() else None
    return lev, kor, rivit, nodata


def _lzw(d):
    sanakirja = [bytes([i]) for i in range(256)] + [b"", b""]
    out = bytearray()
    bitti, leveys, edellinen = 0, 9, None
    kokonais = len(d) * 8
    while bitti + leveys <= kokonais:
        tavu = bitti // 8
        pala = int.from_bytes(d[tavu:tavu + 3].ljust(3, b"\0"), "big")
        koodi = (pala >> (24 - leveys - (bitti % 8))) & ((1 << leveys) - 1)
        bitti += leveys
        if koodi == 256:
            sanakirja = sanakirja[:258]
            leveys, edellinen = 9, None
            continue
        if koodi == 257:
            break
        if edellinen is None:
            merkki = sanakirja[koodi]
        elif koodi < len(sanakirja):
            merkki = sanakirja[koodi]
            sanakirja.append(edellinen + merkki[:1])
        else:
            merkki = edellinen + edellinen[:1]
            sanakirja.append(merkki)
        out += merkki
        edellinen = merkki
        if len(sanakirja) + 1 >= (1 << leveys) and leveys < 12:
            leveys += 1
    return bytes(out)


def lue_tfw(teksti):
    a, d, b, e, c, f = [float(x) for x in teksti.split()]
    if d != 0 or b != 0:
        raise ValueError("kierretty rasteri ei tuettu")
    return a, e, c, f  # pikselin leveys, korkeus (neg.), vasemman yläpikselin keskipiste x, y


class Ruudukko:
    def __init__(self, tif, tfw):
        self.lev, self.kor, self.rivit, self.nodata = lue_tiff(tif)
        self.dx, self.dy, self.cx, self.cy = lue_tfw(tfw)
        x0, y0 = self.cx - self.dx / 2, self.cy - self.dy / 2
        x1, y1 = x0 + self.dx * self.lev, y0 + self.dy * self.kor
        # ETRS-TM35FIN-tarkistus: Suomen kattavuus
        if not (-100_000 < x0 < 900_000 and 6_500_000 < y1 < 7_900_000 and 6_500_000 < y0 < 7_900_000):
            raise ValueError(f"rasteri ei näytä EPSG:3067:ltä: {x0:.0f},{y1:.0f}–{x1:.0f},{y0:.0f}")
        self.ulottuvuus = (x0, y1, x1, y0)

    def kelpaa(self, v):
        return v is not None and not math.isnan(v) and (self.nodata is None or v != self.nodata)

    def solu(self, x, y):
        c = math.floor((x - (self.cx - self.dx / 2)) / self.dx)
        r = math.floor((y - (self.cy - self.dy / 2)) / self.dy)
        if 0 <= c < self.lev and 0 <= r < self.kor:
            return r, c
        return None

    def arvo(self, rc):
        return self.rivit[rc[0]][rc[1]]


# ---------------------------------------------------------------- voimalat ja puistot

def puistot(pisteet, raja=PUISTOETAISYYS_M):
    """Yhden linkin klusterointi; palauttaa listan indeksilistoja."""
    n = len(pisteet)
    vanhempi = list(range(n))

    def juuri(i):
        while vanhempi[i] != i:
            vanhempi[i] = vanhempi[vanhempi[i]]
            i = vanhempi[i]
        return i
    jarj = sorted(range(n), key=lambda i: pisteet[i][0])
    r2 = raja * raja
    for a_i, i in enumerate(jarj):
        xi, yi = pisteet[i]
        for j in jarj[a_i + 1:]:
            xj, yj = pisteet[j]
            if xj - xi > raja:
                break
            if (xj - xi) ** 2 + (yj - yi) ** 2 <= r2:
                vanhempi[juuri(i)] = juuri(j)
    ryhmat = {}
    for i in range(n):
        ryhmat.setdefault(juuri(i), []).append(i)
    return list(ryhmat.values())


# ---------------------------------------------------------------- mittari

def suhde(ruudukko, pisteet, ryhmat, kynnys=0.0):
    """A = voimaloiden osuus peura-ruuduissa (arvo > kynnys), B = peura-ruutujen osuus kelpaavista ruuduista.
    Vain rasterin kelpaavilla ruuduilla olevat voimalat. Palauttaa dict ja puistokohtaiset (n, n_peura)."""
    kelpaavat = peura = 0
    for rivi in ruudukko.rivit:
        for v in rivi:
            if ruudukko.kelpaa(v):
                kelpaavat += 1
                if v > kynnys:
                    peura += 1
    puistodata = []
    for g in ryhmat:
        n = n_p = 0
        for i in g:
            rc = ruudukko.solu(*pisteet[i])
            if rc is None or not ruudukko.kelpaa(ruudukko.arvo(rc)):
                continue
            n += 1
            if ruudukko.arvo(rc) > kynnys:
                n_p += 1
        if n:
            puistodata.append((n, n_p))
    N = sum(p[0] for p in puistodata)
    Np = sum(p[1] for p in puistodata)
    B = peura / kelpaavat if kelpaavat else float("nan")
    A = Np / N if N else float("nan")
    return {"ruutuja": kelpaavat, "peura_ruutuja": peura, "B": B, "voimaloita": N,
            "voimaloita_peura": Np, "puistoja": len(puistodata), "A": A,
            "R": A / B if B else float("nan")}, puistodata


def bootstrap(puistodata, B, n=BOOT_N, siemen=SIEMEN):
    rnd = random.Random(siemen)
    k = len(puistodata)
    tulos = []
    for _ in range(n):
        N = Np = 0
        for _ in range(k):
            a, b = puistodata[rnd.randrange(k)]
            N += a
            Np += b
        tulos.append((Np / N) / B if N and B else float("nan"))
    tulos.sort()
    return tulos[int(0.025 * n)], tulos[int(0.975 * n) - 1]


def paatos(R, ala, yla):
    if R >= RAJA_YLOS and ala > 1:
        return "kasautuu"
    if R <= RAJA_ALAS and yla < 1:
        return "valttaa"
    if ala > RAJA_ALAS and yla < RAJA_YLOS:
        return "ei_olennaista_eroa"
    return "ratkaisematon"


# ---------------------------------------------------------------- keruu

def _get(url, data=None, ct=None, timeout=300):
    h = dict(UA)
    if ct:
        h["Content-Type"] = ct
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout) as r:
        return r.read()


def keraa(hak):
    import os
    os.makedirs(hak, exist_ok=True)
    vast = json.loads(_get("https://etsin.fairdata.fi/api/v3/download/authorize",
                           json.dumps({"cr_id": LUKE_CR_ID, "file": LUKE_TIEDOSTO}).encode(), "application/json"))
    z = _get(vast["url"])
    with open(os.path.join(hak, "luke.zip"), "wb") as f:
        f.write(z)
    o = _get(OVERPASS, urllib.parse.urlencode({"data": OVERPASS_KYSELY}).encode(),
             "application/x-www-form-urlencoded")
    with open(os.path.join(hak, "osm.json"), "wb") as f:
        f.write(o)
    meta = {"haettu": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "luke_sha256": hashlib.sha256(z).hexdigest(), "osm_sha256": hashlib.sha256(o).hexdigest(),
            "osm_timestamp": json.loads(o).get("osm3s", {}).get("timestamp_osm_base")}
    with open(os.path.join(hak, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("haettu:", meta)  # vain tiivisteet ja aikaleimat lokiin


# ---------------------------------------------------------------- mittaus

def mittaa(luke_zip, osm_json):
    zf = zipfile.ZipFile(io.BytesIO(luke_zip))
    ruudukot = {k: Ruudukko(zf.read(n + ".tif"), zf.read(n + ".tfw").decode()) for k, n in KAUDET.items()}
    aux = {k: zf.read(n + ".tif.aux.xml").decode("utf-8", "replace") for k, n in KAUDET.items()
           if n + ".tif.aux.xml" in zf.namelist()}
    osm = json.loads(osm_json)
    kaikki = [wgs84_etrstm35fin(e["lat"], e["lon"]) for e in osm["elements"] if e.get("type") == "node"]
    ryhmat_kaikki = puistot(kaikki)
    ryhmat_puisto = [g for g in ryhmat_kaikki if len(g) >= PUISTO_MIN]
    tulos = {"voimaloita_suomi": len(kaikki), "puistoja_suomi": len(ryhmat_puisto),
             "voimaloita_puistoissa_suomi": sum(len(g) for g in ryhmat_puisto), "kaudet": {}}
    for k, rd in ruudukot.items():
        perus, pd = suhde(rd, kaikki, ryhmat_puisto)
        ala, yla = bootstrap(pd, perus["B"])
        rivi = dict(perus, ci95=[ala, yla], ulottuvuus=rd.ulottuvuus, pikseli=[rd.dx, rd.dy],
                    nodata=rd.nodata)
        if k == ENSISIJAINEN:
            rivi["H1"] = paatos(perus["R"], ala, yla)
        # S2: kaikki voimalat (myös yksittäiset), S3: tihein neljännes peura-ruuduista
        s2, _ = suhde(rd, kaikki, [[i] for i in range(len(kaikki))])
        pos = sorted(v for r in rd.rivit for v in r if rd.kelpaa(v) and v > 0)
        q3 = pos[int(0.75 * (len(pos) - 1))] if pos else float("inf")
        s3, pd3 = suhde(rd, kaikki, ryhmat_puisto, kynnys=q3)
        rivi["S2_kaikki_voimalat"] = s2
        rivi["S3_tihein_neljannes"] = dict(s3, kynnys=q3, ci95=list(bootstrap(pd3, s3["B"])))
        tulos["kaudet"][k] = rivi
    tulos["aux_xml_alku"] = {k: v[:600] for k, v in aux.items()}
    return tulos


# ---------------------------------------------------------------- synteettinen testi

def _tee_tiff(lev, kor, arvot, nodata=-9999.0):
    """Pakkaamaton float32 little-endian GeoTIFF testiä varten."""
    data = struct.pack("<" + "f" * (lev * kor), *arvot)
    nd = (str(nodata) + "\0").encode()
    tagit = [(256, 3, 1, lev), (257, 3, 1, kor), (258, 3, 1, 32), (259, 3, 1, 1), (277, 3, 1, 1),
             (278, 3, 1, kor), (339, 3, 1, 3)]
    n = len(tagit) + 3
    ifd_koko = 2 + 12 * n + 4
    off_nd = 8 + ifd_koko
    off_data = off_nd + len(nd)
    ifd = struct.pack("<H", n)
    for t, ty, c, v in tagit:
        ifd += struct.pack("<HHIHH", t, ty, c, v, 0)
    ifd += struct.pack("<HHII", 273, 4, 1, off_data)
    ifd += struct.pack("<HHII", 279, 4, 1, len(data))
    ifd += struct.pack("<HHII", 42113, 2, len(nd), off_nd)
    ifd += b"\0\0\0\0"
    return b"II" + struct.pack("<HI", 42, 8) + ifd + nd + data


def testi():
    # projektio: keskimeridiaanilla x = 500 000; itään x kasvaa; pohjoiseen y kasvaa
    x, y = wgs84_etrstm35fin(63.0, 27.0)
    assert abs(x - 500000) < 1e-6, x
    assert wgs84_etrstm35fin(63.0, 28.0)[0] > x and wgs84_etrstm35fin(64.0, 27.0)[1] > y
    # rasteri 10x10, 5 km, vasen yläkulma (300000, 7000000). Peura-ruudut: sarakkeet 0-4 (B = 0,5).
    lev = kor = 10
    arvot = [(1.0 if c < 5 else 0.0) for r in range(kor) for c in range(lev)]
    arvot[99] = -9999.0  # yksi nodata -> 99 kelpaavaa, 50 peura
    tif = _tee_tiff(lev, kor, arvot)
    tfw = "5000\n0\n0\n-5000\n302500\n6997500\n"
    rd = Ruudukko(tif, tfw)
    assert rd.solu(300001, 6999999) == (0, 0) and rd.solu(349999, 6950001) == (9, 9)
    assert rd.solu(299999, 6999999) is None
    # 4 puistoa à 5 voimalaa: 3 peura-alueella (x < 325 000), 1 muualla -> A = 0,75, R = 0,75/(50/99)
    pisteet, ryhmat = [], []
    for k, (x0, y0) in enumerate([(305000, 6995000), (312000, 6975000), (318000, 6960000), (340000, 6980000)]):
        g = []
        for j in range(5):
            g.append(len(pisteet))
            pisteet.append((x0 + 300 * j, y0))
        ryhmat.append(g)
    assert sorted(map(len, puistot(pisteet))) == [5, 5, 5, 5]
    perus, pd = suhde(rd, pisteet, ryhmat)
    assert perus["ruutuja"] == 99 and perus["peura_ruutuja"] == 50, perus
    assert abs(perus["R"] - 0.75 / (50 / 99)) < 1e-12, perus
    ala, yla = bootstrap(pd, perus["B"], n=2000)
    assert ala <= perus["R"] <= yla
    assert paatos(1.5, 1.1, 2.0) == "kasautuu" and paatos(0.5, 0.3, 0.9) == "valttaa"
    assert paatos(1.0, 0.85, 1.2) == "ei_olennaista_eroa" and paatos(1.3, 0.9, 1.8) == "ratkaisematon"
    # tunnettu LZW-jono (Clear, 'A','B', 258='AB', EOI) 9 bitin koodeina
    bitit = "".join(format(k, "09b") for k in (256, 65, 66, 258, 257))
    bitit += "0" * (-len(bitit) % 8)
    assert _lzw(int(bitit, 2).to_bytes(len(bitit) // 8, "big")) == b"ABAB"
    print("testi OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keraa")
    ap.add_argument("--mittaa")
    ap.add_argument("--out")
    ap.add_argument("--testi", action="store_true")
    a = ap.parse_args()
    if a.testi:
        testi()
    elif a.keraa:
        keraa(a.keraa)
    elif a.mittaa:
        import os
        with open(os.path.join(a.mittaa, "luke.zip"), "rb") as f:
            z = f.read()
        with open(os.path.join(a.mittaa, "osm.json"), "rb") as f:
            o = f.read()
        tulos = mittaa(z, o)
        with open(os.path.join(a.mittaa, "meta.json")) as f:
            tulos["meta"] = json.load(f)
        tulos["laskettu"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(a.out, "w") as f:
            json.dump(tulos, f, indent=1, ensure_ascii=False)
        print(json.dumps({k: {kk: v.get(kk) for kk in ("R", "ci95", "H1")} for k, v in tulos["kaudet"].items()},
                         ensure_ascii=False))
    else:
        ap.print_help()
        sys.exit(2)


if __name__ == "__main__":
    main()
