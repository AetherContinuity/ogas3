"""Q-013 latausvian diagnoosi: vain HTTP-tilat ja koot, ei sisältöä."""
import json, socket, sys, urllib.request
sys.path.insert(0, "ennakkorekisteroinnit/peura-tuuli")
import q013
def koe(nimi):
    try:
        v = json.loads(q013._get("https://etsin.fairdata.fi/api/v3/download/authorize",
                                 json.dumps({"cr_id": q013.LUKE_CR_ID, "file": q013.LUKE_TIEDOSTO}).encode(), "application/json"))
        print(nimi, "authorize OK, url-host:", v["url"].split("/download")[0])
        z = q013._get(v["url"]); print(nimi, "lataus OK", len(z))
    except Exception as e:
        print(nimi, "VIRHE", e, getattr(e, "read", lambda: b"")()[:300])
    sys.stdout.flush()
koe("oletus")
_o = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: [r for r in _o(*a, **k) if r[0] == socket.AF_INET]
koe("ipv4")
