"""Q-013 diagnoosi 2: TIFF-tagit (rakenne). Ei pikseliarvoja, ei tile-offsetteja."""
import io, json, struct, sys, zipfile
sys.path.insert(0, "ennakkorekisteroinnit/peura-tuuli")
import q013
v = json.loads(q013._get("https://etsin.fairdata.fi/api/v3/download/authorize",
               json.dumps({"cr_id": q013.LUKE_CR_ID, "file": q013.LUKE_TIEDOSTO}).encode(), "application/json"))
zf = zipfile.ZipFile(io.BytesIO(q013._get(v["url"])))
for k, n in q013.KAUDET.items():
    d = zf.read(n + ".tif"); bo = {b"II": "<", b"MM": ">"}[d[:2]]
    ifd = struct.unpack(bo + "I", d[4:8])[0]; cnt = struct.unpack(bo + "H", d[ifd:ifd + 2])[0]
    tagit = []
    for i in range(cnt):
        p = ifd + 2 + 12 * i
        tag, typ, c = struct.unpack(bo + "HHI", d[p:p + 8])
        arvo = struct.unpack(bo + "I", d[p + 8:p + 12])[0] if typ == 4 and c == 1 else (struct.unpack(bo + "H", d[p + 8:p + 10])[0] if typ == 3 and c == 1 else None)
        tagit.append((tag, typ, c, arvo if tag not in (273, 279, 324, 325) else "-"))
    seuraava = struct.unpack(bo + "I", d[ifd + 2 + 12 * cnt: ifd + 6 + 12 * cnt])[0]
    print(k, n, tagit, "seuraava IFD:", seuraava)
    print("  tfw:", zf.read(n + ".tfw").decode().split())
