"""Hakee VM:n pilvipalveluselvityksen (marraskuu 2026) Valtioneuvoston julkaisuarkistosta
ja poimii raportista CN-004 v0.4:n tarkistettavat luvut.

Vain vakiokirjasto + pdftotext (poppler-utils). Ei committaa PDF:ää, vain metatiedot
ja tekstiotteet hakusanojen ympäriltä: data/vm-pilviselvitys/poiminta.txt
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

BASE = "https://julkaisut.valtioneuvosto.fi/server/api"
UA = "Mozilla/5.0 (ogas3 vm_pilviselvitys; +https://github.com/AetherContinuity/ogas3)"
OUT = "data/vm-pilviselvitys"
TIEDOSTO = "poiminta-2.txt"
HAUT = [
    "Pilvipalveluiden käyttöönotto julkishallinnossa",
    "pilvipalveluiden käyttöönotto julkishallinnossa digisuvereniteetti",
    "pilvipalvelut julkishallinto kitkakohdat",
]
AVAINSANAT = ["Taulukko 6", "vaihdon syy", "vaihtaneet", "vaihtanut", "irtautum", "exit",
              "siirrettäv", "lukittu", "lukkiutu", "toimittajaloukku", "vendor lock", "poistumis",
              "toimittajariippuvuu", "Taulukko 4", "Taulukko 5"]


def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else json.loads(data.decode("utf-8"))


def meta(item, key):
    v = item.get("metadata", {}).get(key) or []
    return v[0]["value"] if v else None


def etsi():
    for q in HAUT:
        url = f"{BASE}/discover/search/objects?query={urllib.parse.quote(q)}&dsoType=ITEM&size=10&sort=dc.date.issued,DESC"
        try:
            d = get(url)
        except Exception as e:  # noqa: BLE001
            print(f"HAKU VIRHE {q!r}: {e}")
            continue
        objs = d.get("_embedded", {}).get("searchResult", {}).get("_embedded", {}).get("objects", [])
        for o in objs:
            it = o.get("_embedded", {}).get("indexableObject", {})
            t = meta(it, "dc.title") or ""
            pvm = meta(it, "dc.date.issued") or ""
            print(f"OSUMA {pvm} | {t[:120]} | {it.get('uuid')}")
            if "pilvi" in t.lower() and pvm.startswith("2026"):
                return it
    return None


def pdf_url(item):
    b = get(f"{BASE}/core/items/{item['uuid']}/bundles")
    for bundle in b.get("_embedded", {}).get("bundles", []):
        if bundle.get("name") != "ORIGINAL":
            continue
        bs = get(f"{BASE}/core/bundles/{bundle['uuid']}/bitstreams")
        for s in bs.get("_embedded", {}).get("bitstreams", []):
            if s.get("name", "").lower().endswith(".pdf"):
                return f"{BASE}/core/bitstreams/{s['uuid']}/content", s["name"]
    return None, None


def main():
    os.makedirs(OUT, exist_ok=True)
    item = etsi()
    rivit = []
    if not item:
        rivit.append("TULOS: raporttia ei löytynyt hakusanoilla.")
        open(f"{OUT}/{TIEDOSTO}", "w", encoding="utf-8").write("\n".join(rivit) + "\n")
        print(rivit[0])
        return 1
    for k in ("dc.title", "dc.date.issued", "dc.identifier.isbn", "dc.relation.ispartofseries",
              "dc.identifier.urn", "dc.contributor.author", "dc.publisher"):
        rivit.append(f"{k}: {meta(item, k)}")
    rivit.append(f"uuid: {item['uuid']}")
    url, nimi = pdf_url(item)
    rivit.append(f"pdf: {nimi} {url}")
    if url:
        pdf = get(url, binary=True)
        open("/tmp/r.pdf", "wb").write(pdf)
        txt = subprocess.run(["pdftotext", "-layout", "/tmp/r.pdf", "-"], capture_output=True,
                             text=True).stdout
        rivit.append(f"sivuja_teksti_merkkeja: {len(txt)}")
        txt_s = re.sub(r"[ \t]+", " ", txt)
        for a in AVAINSANAT:
            for m in list(re.finditer(re.escape(a), txt_s, re.IGNORECASE))[:3]:
                ote = txt_s[max(0, m.start() - 300): m.end() + 500].replace("\n", " ")
                rivit.append(f"\n[{a}] …{ote}…")
    open(f"{OUT}/{TIEDOSTO}", "w", encoding="utf-8").write("\n".join(rivit) + "\n")
    print("\n".join(rivit[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
