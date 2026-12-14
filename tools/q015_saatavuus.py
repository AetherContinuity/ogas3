"""Q-015 saatavuuskoe: tavoittaako Actions fingrid.fi:n ja löytyvätkö suppilon lähteet.

Ei tallenna sivujen tai PDF:ien sisältöä. Kirjaa jokaisesta pyynnöstä tilan,
tyypin, koon ja sha256:n sekä avainsanoihin osuvat URL:t sitemapista.
Kevyt: enintään ~40 pyyntöä, 2 s väli. Vain vakiokirjasto.
"""
import argparse, hashlib, json, re, time, urllib.request, urllib.error
from datetime import datetime, timezone

UA = "ogas3-q015-saatavuus/0.1 (+https://github.com/AetherContinuity/ogas3)"
JUURI = "https://www.fingrid.fi"
SIVUT = [
    "/robots.txt",
    "/sitemap.xml",
    "/sivut/ajankohtaista/tiedotteet/",
    "/kantaverkko/liitynta-kantaverkkoon/",
    "/kantaverkko/kehittaminen/",
    "/sijoittajat/",
]
AVAINSANAT = ["puolivuosikatsaus", "vuosikatsaus", "tilinpaatos", "toimintakertomus",
              "kehittamissuunnitelma", "liityntakysel", "liityntatilanne", "datakesk",
              "liittymissopimu", "half-year", "annual-report", "grid-development-plan"]
VALI = 2.0
MAX_PYYNNOT = 40


def hae(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            b = r.read()
            return {"url": url, "tila": r.status, "tyyppi": r.headers.get("Content-Type"),
                    "tavut": len(b), "sha256": hashlib.sha256(b).hexdigest(),
                    "kesto_s": round(time.time() - t0, 2)}, b
    except urllib.error.HTTPError as e:
        return {"url": url, "tila": e.code, "virhe": str(e)}, b""
    except Exception as e:
        return {"url": url, "tila": None, "virhe": f"{type(e).__name__}: {e}"}, b""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rivit, osumat, n = [], set(), 0
    sitemapit = []
    for polku in SIVUT:
        r, b = hae(JUURI + polku); n += 1; rivit.append(r); time.sleep(VALI)
        teksti = b.decode("utf-8", "replace")
        if polku == "/robots.txt":
            sitemapit += re.findall(r"(?im)^sitemap:\s*(\S+)", teksti)
        for u in re.findall(r"""(?:href=["']|<loc>)([^"'<\s]+)""", teksti):
            if any(k in u.lower() for k in AVAINSANAT):
                osumat.add(u if u.startswith("http") else JUURI + u)
            if u.endswith(".xml") and "sitemap" in u.lower():
                sitemapit.append(u if u.startswith("http") else JUURI + u)
    for sm in list(dict.fromkeys(sitemapit))[:15]:
        if n >= MAX_PYYNNOT: break
        r, b = hae(sm); n += 1; rivit.append(r); time.sleep(VALI)
        for u in re.findall(r"<loc>([^<]+)</loc>", b.decode("utf-8", "replace")):
            if any(k in u.lower() for k in AVAINSANAT):
                osumat.add(u)
    # tarkista otsakkeet enintään jäljellä olevalle määrälle PDF-osumia (sisältöä ei tallenneta)
    for u in sorted(osumat):
        if n >= MAX_PYYNNOT: break
        if u.lower().endswith(".pdf"):
            r, _ = hae(u); n += 1; rivit.append(r); time.sleep(VALI)
    tulos = {"skeema": "q015-saatavuus/0", "aika_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "pyyntoja": n, "pyynnot": rivit, "osumat": sorted(osumat)}
    import os
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "saatavuus.json"), "w", encoding="utf-8") as f:
        json.dump(tulos, f, ensure_ascii=False, indent=1)
    print(f"pyyntöjä {n}, osumia {len(osumat)}")
    for r in rivit:
        print(r.get("tila"), r["url"], r.get("tavut", ""))


if __name__ == "__main__":
    main()
