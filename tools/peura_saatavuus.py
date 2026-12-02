"""Saatavuuskoe 3: Fairdata-lataus (vain zip-nimet) ja Syken maakuntakaava-rajapinnat (vain metatiedot)."""
import io, json, re, sys, urllib.request, zipfile
UA = {"User-Agent": "curl/8.5.0"}
ID = "069fc75b-4bf7-45aa-8896-74f52fcd78ba"
F = "/metsapeurojen-paikkatieto/wfr_ss_geotif_5x5.zip"

def req(url, data=None, ct=None):
    h = dict(UA)
    if ct: h["Content-Type"] = ct
    r = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(r, timeout=60) as x:
        return x.status, x.headers.get("Content-Type", ""), x.read(5_000_000)

def yritä(nimi, f):
    print("==", nimi)
    try: f()
    except Exception as e: print("  VIRHE", type(e).__name__, str(e)[:300])
    sys.stdout.flush()

def fairdata():
    for base in ("https://download.fairdata.fi", "https://download.fairdata.fi/api/v1"):
        try:
            st, ct, b = req(base + "/authorize", json.dumps({"dataset": ID, "file": F}).encode(), "application/json")
            tok = json.loads(b).get("token")
            print(" ", base, "authorize", st, "token" if tok else b[:200])
            st, ct, b = req(base + "/download?token=" + tok)
            print("  download", st, ct, len(b))
            z = zipfile.ZipFile(io.BytesIO(b)); print("  zip:", [(i.filename, i.file_size) for i in z.infolist()])
            return
        except Exception as e:
            print(" ", base, "VIRHE", type(e).__name__, str(e)[:200])

def syke_pkg():
    st, ct, b = req("https://ckan.ymparisto.fi/api/3/action/package_show?id=valtakunnallinen-maakuntakaavapaikkatietokanta")
    j = json.loads(b)["result"]
    for r in j.get("resources", []): print("  res:", {k: r.get(k) for k in ("name", "url", "format")})
    for e in j.get("extras", []):
        if any(s in e["key"].lower() for s in ("url", "access", "licen", "resource", "constraint", "date")):
            print("  extra:", e["key"], "=", str(e["value"])[:300])

def arcgis():
    st, ct, b = req("https://paikkatieto.ymparisto.fi/arcgis/rest/services?f=json"); print(" ", b[:400])
    for fld in json.loads(b).get("folders", []):
        try:
            st, ct, b2 = req(f"https://paikkatieto.ymparisto.fi/arcgis/rest/services/{fld}?f=json")
            s = [x["name"] for x in json.loads(b2).get("services", [])]
            print(f"  {fld}: {[x for x in s if re.search('kaava|tuuli|Mk', x, re.I)] or len(s)}")
        except Exception as e: print(" ", fld, "VIRHE", str(e)[:100])

yritä("fairdata", fairdata)
yritä("syke-pkg", syke_pkg)
yritä("syke-arcgis", arcgis)
