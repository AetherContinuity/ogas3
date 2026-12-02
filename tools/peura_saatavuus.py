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
for nimi, url, data in [
    ("dl-get", f"https://download.fairdata.fi/download?dataset={ID}&file={ek}", None),
    ("dl-api-v1-download", f"https://download.fairdata.fi/api/v1/download?dataset={ID}&file={ek}", None),
    ("ida-download", f"https://ida.fairdata.fi/download?dataset={ID}&file={ek}", None),
    ("metax-v3-dl", f"https://metax.fairdata.fi/v3/datasets/{ID}/download?file={ek}", None),
]:
    try:
        st, ct, b = get(url, data)
        print(nimi, st, ct, len(b), [(i.filename, i.file_size) for i in zipfile.ZipFile(io.BytesIO(b)).infolist()] if b[:2] == b"PK" else b[:200])
    except Exception as e:
        print(nimi, "VIRHE", e, getattr(e, "read", lambda: b"")()[:200])
    sys.stdout.flush()
q = '[out:json][timeout:120];area["ISO3166-1"="FI"][admin_level=2]->.a;node["generator:source"="wind"](area.a);out count;'
try:
    st, ct, b = get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode(), "application/x-www-form-urlencoded")
    print("overpass", json.loads(b)["elements"][0]["tags"])
except Exception as e:
    print("overpass VIRHE", e, getattr(e, "read", lambda: b"")()[:200])
