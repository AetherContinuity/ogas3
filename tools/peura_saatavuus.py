"""Saatavuuskoe 4: latausreitit (vain tilat, koot, zip-nimet; ei arvoja)."""
import io, json, re, sys, urllib.request, zipfile
UA = {"User-Agent": "curl/8.5.0"}
ID = "069fc75b-4bf7-45aa-8896-74f52fcd78ba"
FID = "63b281c793a9a176577973f71770580"
F = "/metsapeurojen-paikkatieto/wfr_ss_geotif_5x5.zip"

def req(url, data=None, ct=None, n=30_000_000):
    h = dict(UA)
    if ct: h["Content-Type"] = ct
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=90) as x:
        return x.status, x.headers.get("Content-Type", ""), x.read(n)

def kuvaa(b, ct):
    if b[:2] == b"PK":
        print("  zip:", [(i.filename, i.file_size) for i in zipfile.ZipFile(io.BytesIO(b)).infolist()][:60])
    else:
        print("  alku:", b[:300])

def koe(nimi, url, data=None, ct=None):
    print("==", nimi, url)
    try:
        st, c, b = req(url, data, ct); print(" ", st, c, len(b)); kuvaa(b, c); return b
    except Exception as e:
        print("  VIRHE", type(e).__name__, str(e)[:200]); body = getattr(e, "read", lambda: b"")(); print("  ", body[:300])
    finally: sys.stdout.flush()

koe("dl-root", "https://download.fairdata.fi/")
for p in ("/authorize", "/api/v1/authorize", "/api/v2/authorize"):
    koe("dl-auth" + p, "https://download.fairdata.fi" + p, json.dumps({"dataset": ID, "file": F}).encode(), "application/json")
koe("etsin-dl-v2", f"https://etsin.fairdata.fi/api/v2/dl?cr_id={ID}&file_id={FID}")
koe("etsin-dl", f"https://etsin.fairdata.fi/api/dl?cr_id={ID}&file_id={FID}")
koe("etsin-dl-pkg", f"https://etsin.fairdata.fi/api/download?cr_id={ID}&file_id={FID}")

b = koe("syke-lataussivu", "https://www.syke.fi/fi/ymparistotieto/ladattavat-paikkatietoaineistot")
if b:
    t = b.decode("utf-8", "replace")
    print("  maakunta-linkit:", sorted(set(re.findall(r'href="([^"]*(?:aakunta|kaava|Mk|tuuli)[^"]*)"', t)))[:30])
    print("  zip-linkkejä:", len(re.findall(r'\.zip', t)))
koe("syke-atom-mk", "http://wwwd3.ymparisto.fi/d3/INSPIREAtom/PLU_maakuntakaavat.xml")
