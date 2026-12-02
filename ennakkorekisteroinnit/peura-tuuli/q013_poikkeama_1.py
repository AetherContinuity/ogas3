"""Q-013 poikkeama 1: tiilitetyn GeoTIFFin luku ja nodata-vertailu toleranssilla (ks. poikkeama_1.md).

Ei muuta mittaria, rajoja, aineistoa eikä päätössääntöä. Korvaa vain q013.lue_tiff- ja
Ruudukko.kelpaa-funktiot ja ajaa sitten lukitun q013.main():n samoilla argumenteilla.
"""
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import q013  # noqa: E402

_lue_raidat = q013.lue_tiff


def _tagit(data):
    bo = {b"II": "<", b"MM": ">"}[data[:2]]
    ifd = struct.unpack(bo + "I", data[4:8])[0]
    n = struct.unpack(bo + "H", data[ifd:ifd + 2])[0]
    koot = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 11: 4, 12: 8, 16: 8}
    muodot = {1: "B", 3: "H", 4: "I", 11: "f", 12: "d", 16: "Q"}
    t = {}
    for i in range(n):
        p = ifd + 2 + 12 * i
        tag, typ, cnt = struct.unpack(bo + "HHI", data[p:p + 8])
        koko = koot[typ] * cnt
        paikka = p + 8 if koko <= 4 else struct.unpack(bo + "I", data[p + 8:p + 12])[0]
        raaka = data[paikka:paikka + koko]
        if typ == 2:
            t[tag] = raaka.rstrip(b"\0").decode("ascii", "replace")
        elif typ in muodot:
            t[tag] = list(struct.unpack(bo + muodot[typ] * cnt, raaka))
    return bo, t


def lue_tiff(data):
    bo, t = _tagit(data)
    if 322 not in t:
        return _lue_raidat(data)
    lev, kor = t[256][0], t[257][0]
    tw, th = t[322][0], t[323][0]
    bps = t.get(258, [8])[0]
    pakkaus = t.get(259, [1])[0]
    if t.get(277, [1])[0] != 1 or t.get(317, [1])[0] != 1 or t.get(284, [1])[0] != 1:
        raise ValueError("vain yksikanavainen, ei ennustinta, chunky")
    sf = t.get(339, [1])[0]
    muoto = {(1, 8): "B", (1, 16): "H", (1, 32): "I", (2, 8): "b", (2, 16): "h", (2, 32): "i",
             (3, 32): "f", (3, 64): "d"}[(sf, bps)]
    tavu = bps // 8
    tiilia_x = (lev + tw - 1) // tw
    rivit = [[None] * lev for _ in range(kor)]
    for k, (off, cnt) in enumerate(zip(t[324], t[325])):
        pala = data[off:off + cnt]
        if pakkaus == 1:
            raaka = pala
        elif pakkaus in (8, 32946):
            raaka = zlib.decompress(pala)
        elif pakkaus == 5:
            raaka = q013._lzw(pala)
        else:
            raise ValueError(f"pakkaus {pakkaus} ei tuettu")
        arvot = struct.unpack(bo + muoto * (tw * th), raaka[:tw * th * tavu])
        r0, c0 = (k // tiilia_x) * th, (k % tiilia_x) * tw
        for r in range(th):
            if r0 + r >= kor:
                break
            for c in range(tw):
                if c0 + c >= lev:
                    break
                rivit[r0 + r][c0 + c] = arvot[r * tw + c]
    nd = t.get(42113, "").strip()
    return lev, kor, rivit, float(nd) if nd else None


def kelpaa(self, v):
    if v is None or math.isnan(v) or math.isinf(v):
        return False
    if self.nodata is None:
        return True
    return not math.isclose(v, self.nodata, rel_tol=1e-6, abs_tol=0.0)


def _tee_tiilitiff(lev, kor, tw, arvot, nodata):
    """Synteettinen tiilitetty float32-TIFF (pakkaamaton) testiin."""
    tx, ty = (lev + tw - 1) // tw, (kor + tw - 1) // tw
    tiilet = []
    for a in range(ty):
        for b in range(tx):
            p = []
            for r in range(tw):
                for c in range(tw):
                    rr, cc = a * tw + r, b * tw + c
                    p.append(arvot[rr * lev + cc] if rr < kor and cc < lev else 0.0)
            tiilet.append(struct.pack("<" + "f" * len(p), *p))
    nd = (repr(nodata) + "\0").encode()
    perus = [(256, 3, 1, lev), (257, 3, 1, kor), (258, 3, 1, 32), (259, 3, 1, 1), (277, 3, 1, 1),
             (322, 3, 1, tw), (323, 3, 1, tw), (339, 3, 1, 3)]
    n = len(perus) + 3
    ifd_koko = 2 + 12 * n + 4
    off_nd = 8 + ifd_koko
    off_offs = off_nd + len(nd)
    off_cnts = off_offs + 4 * len(tiilet)
    off_data = off_cnts + 4 * len(tiilet)
    offs, o = [], off_data
    for ti in tiilet:
        offs.append(o)
        o += len(ti)
    ifd = struct.pack("<H", n)
    for tg, ty_, c, v in perus:
        ifd += struct.pack("<HHIHH", tg, ty_, c, v, 0)
    if len(tiilet) == 1:  # yksi arvo mahtuu IFD-kenttään
        ifd += struct.pack("<HHII", 324, 4, 1, offs[0])
        ifd += struct.pack("<HHII", 325, 4, 1, len(tiilet[0]))
    else:
        ifd += struct.pack("<HHII", 324, 4, len(tiilet), off_offs)
        ifd += struct.pack("<HHII", 325, 4, len(tiilet), off_cnts)
    ifd += struct.pack("<HHII", 42113, 2, len(nd), off_nd)
    ifd += b"\0\0\0\0"
    return (b"II" + struct.pack("<HI", 42, 8) + ifd + nd + struct.pack("<" + "I" * len(offs), *offs)
            + struct.pack("<" + "I" * len(tiilet), *map(len, tiilet)) + b"".join(tiilet))


def testi():
    nd = struct.unpack("<f", struct.pack("<f", -3.4028234663852886e+38))[0]
    lev, kor = 7, 5
    arvot = [float(r * 10 + c) for r in range(kor) for c in range(lev)]
    arvot[-1] = nd
    # yksi tiili ja monta tiiltä (tw=4 -> 2x2 tiiltä, reunat täytettyjä)
    for tw in (128, 4):
        l, k, rivit, nod = lue_tiff(_tee_tiilitiff(lev, kor, tw, arvot, -3.4028234663852886e+38))
        assert (l, k) == (lev, kor)
        assert rivit[2][3] == 23.0 and rivit[4][5] == 45.0 and rivit[0][6] == 6.0, rivit
        r = type("R", (), {"nodata": nod})()
        assert not kelpaa(r, rivit[4][6]) and kelpaa(r, rivit[0][0]) and kelpaa(r, 0.0)
    print("poikkeama 1 testi OK")


q013.lue_tiff = lue_tiff
q013.Ruudukko.kelpaa = kelpaa

if __name__ == "__main__":
    if "--testi" in sys.argv:
        q013.testi()
        testi()
    else:
        q013.main()
