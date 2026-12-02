"""Saatavuuskoe 7: Fairdata suora lataus ja Overpass oikealla UA:lla. Tulostaa vain tilat, koot, zip-nimet, lukumäärän."""
import io, json, socket, sys, urllib.request, urllib.parse, zipfile
UA = {"User-Agent": "ACI-ogas3/1.0 (+https://github.com/AetherContinuity/ogas3)", "Accept": "*/*"}
_o = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: [r for r in _o(*a, **k) if r[0] == socket.AF_INET]
ID = "069fc75b-4bf7-45aa-8896-74f52fcd78ba"; F = "/metsapeurojen-paikkatieto/wfr_ss_geotif_5x5.zip"
def get(url, data=None, ct=None):
    h = dict(UA)
    if ct: h["Content-Type"] = ct
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=180) as x:
        return x.status, x.headers.get("Content-Type", ""), x.read()
ek = urllib.parse.quote(F)
st, c, b = get("https://etsin.fairdata.fi/api/v3/download/authorize", json.dumps({"cr_id": ID, "file": F}).encode(), "application/json")
st, c, z = get(json.loads(b)["url"])
print("lataus", st, c, len(z))
zf = zipfile.ZipFile(io.BytesIO(z))
for i in zf.infolist():
    alku = zf.read(i.filename)[:4]
    print("  ", i.filename, i.file_size, alku)
