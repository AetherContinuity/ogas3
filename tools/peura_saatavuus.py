"""Saatavuuskoe 6: Etsin v3 -latauspolut JS:stä; Overpass-peilit (vain lukumäärä)."""
import json, re, socket, sys, urllib.request, urllib.parse
UA = {"User-Agent": "curl/8.5.0"}
_orig = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: [r for r in _orig(*a, **k) if r[0] == socket.AF_INET]  # vain IPv4
def get(url, data=None):
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=180) as x:
        return x.read()
t = get("https://etsin.fairdata.fi/build/assets/index-B-g9RlCe.js").decode("utf-8", "replace")
for m in re.finditer(r'(download|authorize)', t):
    s = t[max(0, m.start()-120): m.end()+120]
    if re.search(r'(/api|https?:|`/|"/)', s) and ("v3" in s or "authorize" in s or "/download" in s):
        print("  ..", s.replace("\n", " ")[:260])
sys.stdout.flush()
q = '[out:json][timeout:120];area["ISO3166-1"="FI"][admin_level=2]->.a;node["generator:source"="wind"](area.a);out count;'
for host in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"):
    try:
        b = get(host, urllib.parse.urlencode({"data": q}).encode())
        print("overpass", host, json.loads(b)["elements"][0]["tags"]); break
    except Exception as e:
        print("overpass", host, "VIRHE", e)
