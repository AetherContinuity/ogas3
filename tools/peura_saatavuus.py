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
body = json.dumps({"dataset": ID, "file": F}).encode()
for url in ["https://download.fairdata.fi/authorize", "https://etsin.fairdata.fi/api/v3/download/authorize",
            "https://etsin.fairdata.fi/api/download/authorize", "https://etsin.fairdata.fi/api/v2/download/authorize",
            "https://metax.fairdata.fi/v3/download/authorize", "https://etsin.fairdata.fi/api/v3/authorize"]:
    try:
        st, ct, b = get(url, body, "application/json")
        print("auth", url, st, b[:160]); tok = json.loads(b).get("token")
        if tok:
            st, ct, z = get("https://download.fairdata.fi/download?token=" + tok)
            print("  lataus", st, len(z), [(i.filename, i.file_size) for i in zipfile.ZipFile(io.BytesIO(z)).infolist()] if z[:2] == b"PK" else z[:200])
            break
    except Exception as e:
        print("auth", url, "VIRHE", e, getattr(e, "read", lambda: b"")()[:160])
    sys.stdout.flush()
