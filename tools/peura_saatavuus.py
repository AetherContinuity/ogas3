"""Saatavuuskoe 5: Etsinin latausrajapinnan polku JS-paketista; Overpass (OSM) tuulivoimaloiden lukumäärä Suomessa.
Ei sijainteja, ei peura-arvoja."""
import json, re, sys, urllib.request, urllib.parse
UA = {"User-Agent": "curl/8.5.0"}
def get(url, data=None):
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=180) as x:
        return x.read()
try:
    h = get("https://etsin.fairdata.fi/dataset/069fc75b-4bf7-45aa-8896-74f52fcd78ba").decode()
    js = sorted(set(re.findall(r'src="([^"]+\.js)"', h)))
    print("js:", js)
    for j in js:
        u = j if j.startswith("http") else "https://etsin.fairdata.fi" + j
        t = get(u).decode("utf-8", "replace")
        osumat = sorted(set(re.findall(r'["\'`](/?(?:api/)?[a-z0-9/_\-]*(?:download|authorize|package|dl)[a-z0-9/_\-]*)["\'`]', t)))
        print(" ", j, len(t), osumat[:40])
        hostit = sorted(set(re.findall(r'https://[a-z0-9.\-]*fairdata\.fi[a-z0-9/_\-]*', t)))
        print("   hostit:", hostit[:30])
except Exception as e:
    print("etsin VIRHE", e)
sys.stdout.flush()
try:
    q = '[out:json][timeout:120];area["ISO3166-1"="FI"][admin_level=2]->.a;node["generator:source"="wind"](area.a);out count;'
    b = get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode())
    print("overpass:", json.loads(b)["elements"][0]["tags"])
except Exception as e:
    print("overpass VIRHE", e)
