"""Q-014 saatavuus: Overpass-johtokyselyn lukumäärä ja kesto. Ei geometrioita."""
import json, time, urllib.parse, urllib.request
q = '[out:json][timeout:300];area["ISO3166-1"="FI"][admin_level=2]->.a;way["power"="line"]["voltage"~"110000|220000|400000"](area.a);out count;'
t0 = time.time()
r = urllib.request.urlopen(urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(),
    headers={"User-Agent": "ACI-ogas3/1.0 (+https://github.com/AetherContinuity/ogas3)", "Content-Type": "application/x-www-form-urlencoded"}), timeout=600)
print("johdot count:", json.loads(r.read())["elements"][0]["tags"], round(time.time() - t0, 1), "s")
