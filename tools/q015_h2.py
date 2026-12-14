"""Q-015 H2-aineisto: kehittämissuunnitelman investoinnit perusteen mukaan + puolivuosikatsauksen PDF.

Hakee kehittämissuunnitelman sivut, niiden PDF-linkit ja puolivuosikatsauksen 2026 PDF:n,
purkaa PDF-tekstin vakiokirjastolla (FlateDecode + Tj/TJ) ja kirjaa ehdokaslauseet:
euromäärät (M€, miljoonaa, miljardia) ja GW/TWh-luvut avainsanojen läheltä.
PDF:iä eikä sivuja tallenneta; vain URL, sha256, koko, purun onnistuminen ja enintään 300 merkin
ehdokaskatkelmat tarkistusta varten. Enintään ~25 pyyntöä, 2 s väli.
"""
import argparse, hashlib, html, json, os, re, time, urllib.request, urllib.error, zlib
from datetime import datetime, timezone

UA = "ogas3-q015-h2/0.1 (+https://github.com/AetherContinuity/ogas3)"
J = "https://www.fingrid.fi"
SIVUT = [
    "/kantaverkko/kehittaminen/kehittamissuunnitelma/",
    "/kantaverkko/kehittaminen/kehittamissuunnitelma/kehittamissuunnitelma/",
    "/ajankohtaista/tiedotteet/2025/kantaverkon-kehittamissuunnitelma-paivitetty-kantaverkon-vahvistaminen-luo-kasvun-edellytyksia-koko-maahan/",
    "/ajankohtaista/tiedotteet/2025/kantaverkon-kehittamissuunnitelma-investoinnit-sahkonsiirtoyhteyksiin-kasvavat-edelleen/",
]
PDF_SUORAT = [
    "/globalassets/dokumentit/fi/sijoittajat/taloudelliset-julkaisut/2026/fingrid-oyj---puolivuosikatsaus-2026.pdf",
]
PDF_SANAT = ("kehittamissuunnitelma", "kehityssuunnitelma", "development-plan", "kantaverkon-kehit")
RAHA = re.compile(r"(\d{1,3}(?:[  ]\d{3})*(?:,\d+)?)\s*(M€|milj\.?\s*€|miljoonaa|miljardia|mrd)", re.I)
MUU = re.compile(r"(\d{1,3}(?:[  ]\d{3})*(?:,\d+)?)\s*(GW|TWh|gigawat\w*|terawattitun\w*)", re.I)
AVAIN = ("kulutu", "datakesk", "teollis", "liitty", "liitäntä", "kysely", "investoin", "siirr", "uusi kulutus",
         "korvaus", "rajayhtey", "tuotan")
VALI = 2.0


def hae(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return {"url": url, "tila": r.status, "tavut": len(b), "sha256": hashlib.sha256(b).hexdigest()}, b
    except urllib.error.HTTPError as e:
        return {"url": url, "tila": e.code}, b""
    except Exception as e:
        return {"url": url, "tila": None, "virhe": f"{type(e).__name__}: {e}"}, b""


def html_teksti(b):
    s = b.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", s)))


def _pdf_str(s):
    s = re.sub(rb"\\([0-7]{1,3})", lambda m: bytes([int(m.group(1), 8) & 255]), s)
    s = s.replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\")
    return s.decode("latin-1")


def pdf_teksti(b):
    """Karkea: purkaa FlateDecode-virrat ja poimii (..)Tj / [..]TJ -merkkijonot."""
    osat = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", b, re.S):
        raaka = m.group(1)
        try:
            d = zlib.decompress(raaka)
        except Exception:
            continue
        for blk in re.findall(rb"BT(.*?)ET", d, re.S):
            rivi = []
            for t in re.finditer(rb"\[(.*?)\]\s*TJ|\(((?:\\.|[^\\)])*)\)\s*Tj", blk, re.S):
                if t.group(1) is not None:
                    rivi += [_pdf_str(x) for x in re.findall(rb"\(((?:\\.|[^\\)])*)\)", t.group(1))]
                else:
                    rivi.append(_pdf_str(t.group(2)))
            if rivi:
                osat.append("".join(rivi))
    return re.sub(r"\s+", " ", " ".join(osat))


EURO = re.compile(r"(euro|€|investoin|asiakastarpe|kustannu)", re.I)


def lauseet(teksti, url, laji):
    out = []
    for l in re.split(r"(?<=[.!?])\s+", teksti):
        if EURO.search(l) and re.search(r"\d", l) and len(l) < 500:
            out.append({"url": url, "laji": laji, "lause": l[:350]})
    return out


def ehdokkaat(teksti, url, laji):
    out = lauseet(teksti, url, laji)
    for rx in (RAHA, MUU):
        for m in rx.finditer(teksti):
            ymp = teksti[max(0, m.start() - 200): m.end() + 80]
            if any(k in ymp.lower() for k in AVAIN):
                out.append({"url": url, "laji": laji, "luku": m.group(1), "yksikko": m.group(2), "konteksti": ymp[-300:]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t = {"skeema": "q015-h2/0", "aika_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "pyynnot": [], "pdf": [], "ehdokkaat": []}
    pdfit = [J + p for p in PDF_SUORAT]
    for p in SIVUT:
        r, b = hae(J + p); t["pyynnot"].append(r); time.sleep(VALI)
        if not b:
            continue
        t["ehdokkaat"] += ehdokkaat(html_teksti(b), J + p, "html")
        for h in re.findall(r'href="([^"]+\.pdf)"', b.decode("utf-8", "replace")):
            if any(k in h.lower() for k in PDF_SANAT):
                pdfit.append(h if h.startswith("http") else J + h)
    for u in list(dict.fromkeys(pdfit))[:15]:
        r, b = hae(u); time.sleep(VALI)
        txt = pdf_teksti(b) if b else ""
        r["teksti_merkkeja"] = len(txt)
        t["pdf"].append(r)
        t["ehdokkaat"] += ehdokkaat(txt, u, "pdf")
    os.makedirs(a.out, exist_ok=True)
    json.dump(t, open(os.path.join(a.out, "h2-ehdokkaat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"pdf {len(t['pdf'])}, ehdokkaita {len(t['ehdokkaat'])}")
    for r in t["pyynnot"] + t["pdf"]:
        print(r.get("tila"), r.get("teksti_merkkeja", ""), r["url"])


if __name__ == "__main__":
    main()
