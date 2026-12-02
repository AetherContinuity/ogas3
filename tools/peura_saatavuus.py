"""Saatavuuskoe: metsäpeura-tiheysruudukko (Luke) ja maakuntakaavojen tuulivoima-alueet (Syke).

Tulostaa VAIN metatiedot: HTTP-tila, sisältötyyppi, koko, zip-tiedostojen nimet, JSON-avaimet,
GetCapabilities-tasojen nimet. Ei arvoja, ei geometrioita, ei ruutujen tiheyksiä.
Tarkoitus: varmistaa ennen ennakkorekisteröintiä, että aineistot ovat ladattavissa ilman pyyntöä.
"""
import io
import json
import sys
import urllib.request
import zipfile

UA = {"User-Agent": "curl/8.5.0"}
DOI = "10.23729/507b9134-bde5-4212-8bf1-8759e44920b0"

ID = "069fc75b-4bf7-45aa-8896-74f52fcd78ba"
KOHTEET = [
    ("metax-v3-files", f"https://metax.fairdata.fi/v3/datasets/{ID}/files"),
    ("metax-v2-files", f"https://metax.fairdata.fi/rest/v2/datasets/{ID}/files"),
    ("dl-v1-files", f"https://download.fairdata.fi/api/v1/dataset/{ID}"),
    ("syke-ckan-mkkanta", "https://ckan.ymparisto.fi/api/3/action/package_show?id=valtakunnallinen-maakuntakaavapaikkatietokanta"),

    ("metax-v3-doi", f"https://metax.fairdata.fi/v3/datasets?persistent_identifier=doi:{DOI}"),
    ("metax-v2-doi", f"https://metax.fairdata.fi/rest/v2/datasets?preferred_identifier=doi:{DOI}"),
    ("doi-resolve", f"https://doi.org/{DOI}"),
    ("luke-ckan", "https://opendata.luke.fi/api/3/action/package_search?q=mets%C3%A4peura"),
    ("syke-ckan-mk", "https://ckan.ymparisto.fi/api/3/action/package_search?q=maakuntakaavat"),
    ("syke-ckan-tv", "https://ckan.ymparisto.fi/api/3/action/package_search?q=tuulivoima"),
    ("syke-geoserver-caps", "https://paikkatiedot.ymparisto.fi/geoserver/wfs?service=WFS&request=GetCapabilities"),
    ("syke-arcgis-rest", "https://paikkatieto.ymparisto.fi/arcgis/rest/services?f=json"),
    ("syke-geoportal-meta", "https://geoportal.ymparisto.fi/meta/julkinen/dokumentit/Maakuntakaavat.pdf"),
]


def hae(url, maks=60_000_000):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.headers.get("Content-Type", ""), r.geturl(), r.read(maks)


def kuvaa(nimi, data, ctype):
    if data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data))
        print(f"  zip: {[i.filename for i in z.infolist()][:40]}")
        return
    if "json" in ctype or data[:1] in (b"{", b"["):
        try:
            j = json.loads(data)
        except Exception:
            print("  json-jäsennys epäonnistui")
            return
        # vain rakenne ja resurssien URL:t/formaatit, ei sisältöarvoja
        def resurssit(o, syv=0):
            if syv > 6:
                return
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("url", "download_url", "access_url", "format", "name", "title",
                             "file_format", "identifier", "file_path", "pathname", "size", "byte_size", "filename", "resource_locator", "path", "license", "access_type", "results"):
                        if isinstance(v, (str, int)):
                            print(f"  {k}: {str(v)[:160]}")
                    resurssit(v, syv + 1)
            elif isinstance(o, list):
                for v in o[:30]:
                    resurssit(v, syv + 1)
        resurssit(j)
        return
    teksti = data[:400_000].decode("utf-8", "replace")
    import re
    tasot = re.findall(r"<(?:wfs:)?Name>([^<]+)</", teksti)
    osumat = [t for t in tasot if any(s in t.lower() for s in ("tuuli", "mk", "maakunta", "peura"))]
    print(f"  tasoja {len(tasot)}, osumia: {osumat[:40]}")
    linkit = re.findall(r'href="([^"]+)"', teksti)
    linkit = [l for l in linkit if any(s in l.lower() for s in ("zip", "download", "lataa", "files", "tiff", "shp", "gpkg"))]
    print(f"  latauslinkit: {linkit[:20]}")


def main():
    for nimi, url in KOHTEET:
        print(f"== {nimi}: {url}")
        try:
            st, ct, lopullinen, data = hae(url)
            print(f"  {st} {ct} {len(data)} B -> {lopullinen}")
            kuvaa(nimi, data, ct)
        except Exception as e:
            print(f"  VIRHE {type(e).__name__}: {str(e)[:200]}")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
