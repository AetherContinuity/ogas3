"""Q-015 suppilo: poimi GW-luvut Fingridin tiedotteista (2022–).

Lähdelista otetaan saatavuuskokeen osumista (data/q015/saatavuus.json): suomenkieliset
tiedotteet vuosilta >= 2022, joiden polussa on katsaus, tilinpäätös tai liityntä.
Sivua ei tallenneta. Kirjataan URL, sha256 ja jokainen GW/MW-luku, jonka ±100 merkin
ympäristössä on liityntään viittaava sana, sekä lyhyt konteksti tarkistusta varten.
Poiminta on ehdokaslista; ihminen/istunto vahvistaa luvut ennen q015.md:n lukitusta.
Vain vakiokirjasto.
"""
import argparse, hashlib, html, json, os, re, time, urllib.request, urllib.error
from datetime import datetime, timezone

UA = "ogas3-q015-suppilo/0.1 (+https://github.com/AetherContinuity/ogas3)"
VALI = 2.0
POLKU = re.compile(r"/ajankohtaista/tiedotteet/(20(2[2-9]))/")
TYYPPI = ("katsaus", "tilinpaatos", "liitty", "liitynt")
LUKU = re.compile(r"(\d{1,3}(?:[  ]\d{3})*(?:[,.]\d+)?)\s*(GW|MW|gigawat\w*|megawat\w*)", re.I)
KONTEKSTI = ("liityn", "liittym", "kysely", "datakesk", "kulutu", "tuotan", "sopimu", "hakemu")


def teksti(b):
    s = b.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saatavuus", default="data/q015/saatavuus.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    osumat = json.load(open(a.saatavuus, encoding="utf-8"))["osumat"]
    lahteet = [u for u in osumat if POLKU.search(u) and any(t in u.lower() for t in TYYPPI)]
    tulos = {"skeema": "q015-suppilo/0", "aika_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "lahteet": [], "ehdokkaat": []}
    for u in lahteet:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read(); tila = r.status
        except urllib.error.HTTPError as e:
            tulos["lahteet"].append({"url": u, "tila": e.code}); time.sleep(VALI); continue
        except Exception as e:
            tulos["lahteet"].append({"url": u, "tila": None, "virhe": str(e)}); time.sleep(VALI); continue
        t = teksti(b)
        tulos["lahteet"].append({"url": u, "tila": tila, "sha256": hashlib.sha256(b).hexdigest(), "tavut": len(b)})
        diag = "/2026/" in u  # 2026: ei kontekstisuodatinta + lauseet, joissa sopimus/datakeskus/PDF-linkki
        if diag:
            for lause in re.split(r"(?<=[.!?])\s+", t):
                ll = lause.lower()
                if ("sopimu" in ll or "datakesk" in ll) and len(lause) < 400:
                    tulos.setdefault("diag_lauseet", []).append({"url": u, "lause": lause[:300]})
            for pdf in sorted(set(re.findall(r'href="([^"]+\.pdf)"', b.decode("utf-8", "replace")))):
                tulos.setdefault("diag_pdf", []).append({"url": u, "pdf": pdf})
        for m in LUKU.finditer(t):
            ymp = t[max(0, m.start() - 100): m.end() + 60]
            if not diag and not any(k in ymp.lower() for k in KONTEKSTI):
                continue
            tulos["ehdokkaat"].append({"url": u, "vuosi": POLKU.search(u).group(1),
                                      "luku": m.group(1), "yksikko": m.group(2), "konteksti": ymp.strip()})
        time.sleep(VALI)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "suppilo-ehdokkaat.json"), "w", encoding="utf-8") as f:
        json.dump(tulos, f, ensure_ascii=False, indent=1)
    print(f"lähteitä {len(lahteet)}, ehdokkaita {len(tulos['ehdokkaat'])}")


if __name__ == "__main__":
    main()
