"""Overpass-saatavuus: pieni count-kysely eri palvelimille, IPv4. Ei geometrioita."""
import json, socket, time, urllib.parse, urllib.request
_o = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: [r for r in _o(*a, **k) if r[0] == socket.AF_INET] or _o(*a, **k)
q = '[out:json][timeout:60];node["generator:source"="wind"](63.0,24.0,63.1,24.1);out count;'
for host in ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
             "https://overpass.kumi.systems/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
             "https://overpass.osm.jp/api/interpreter"]:
    t0 = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(host, data=urllib.parse.urlencode({"data": q}).encode(),
            headers={"User-Agent": "ACI-ogas3/1.0 (+https://github.com/AetherContinuity/ogas3)", "Content-Type": "application/x-www-form-urlencoded"}), timeout=90)
        b = json.loads(r.read()); print(host, "OK", round(time.time()-t0,1), "s", b.get("osm3s", {}).get("timestamp_osm_base"))
    except Exception as e:
        print(host, "VIRHE", type(e).__name__, getattr(e, "code", ""), str(getattr(e, "reason", e))[:120], round(time.time()-t0,1), "s")
try:
    print("status:", urllib.request.urlopen("https://overpass-api.de/api/status", timeout=30).read().decode()[:400])
except Exception as e:
    print("status VIRHE", e)
