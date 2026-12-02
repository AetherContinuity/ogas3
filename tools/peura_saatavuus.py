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
import itertools
for url, (kentta_ds, kentta_f), muoto in itertools.product(
        ["https://etsin.fairdata.fi/api/v3/download/authorize", "https://etsin.fairdata.fi/api/download/authorize"],
        [("cr_id", "file"), ("dataset", "file"), ("dataset_id", "file"), ("cr_id", "files"), ("dataset", "files")],
        ["json", "form"]):
    arvo_f = [F] if kentta_f == "files" else F
    d = {kentta_ds: ID, kentta_f: arvo_f}
    body, ct = (json.dumps(d).encode(), "application/json") if muoto == "json" else (urllib.parse.urlencode(d, doseq=True).encode(), "application/x-www-form-urlencoded")
    try:
        st, c, b = get(url, body, ct)
        print("auth OK", url, kentta_ds, kentta_f, muoto, st, b[:200]); tok = json.loads(b).get("token")
        if tok:
            st, c, z = get("https://download.fairdata.fi/download?token=" + tok)
            print("  lataus", st, len(z), [(i.filename, i.file_size) for i in zipfile.ZipFile(io.BytesIO(z)).infolist()] if z[:2] == b"PK" else z[:200])
            break
    except Exception as e:
        r = getattr(e, "read", lambda: b"")()
        print("auth", url[-28:], kentta_ds, kentta_f, muoto, "VIRHE", getattr(e, "code", e), r[-160:].replace(b"\n", b" "))
    sys.stdout.flush()
