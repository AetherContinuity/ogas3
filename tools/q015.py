"""Q-015 H1: suppilon kehitys (ennakkokirjaus ennakkorekisteroinnit/verkko-ennakko/q015.md § 5).

R = datakeskusten liittymissopimusten suunniteltu lopullinen laajuus (GW)
    / sähkön kulutuksen liityntäkyselyjen kumulatiivinen määrä (GW).

Molemmat luvut poimitaan Fingridin suomenkielisistä tiedotteista kiinteillä lausekaavoilla.
Jos kaava ei osu, arvo on None eikä sitä päätellä. Ei verkkoa testeissä; vain vakiokirjasto.

Käyttö (Actions):  python3 tools/q015.py --url <tiedote> [--url ...] --out data/q015/mittaus.json
"""
import argparse, hashlib, html, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone

SANAT = {"yksi": 1, "kaksi": 2, "kolme": 3, "neljä": 4, "viisi": 5, "kuusi": 6, "seitsemän": 7,
         "kahdeksan": 8, "yhdeksän": 9, "kymmenen": 10}
LUKU = r"(\d{1,3}(?:[  ]\d{3})*(?:,\d+)?|" + "|".join(SANAT) + r")"
YKS = r"(gigawat\w*|GW\w*|megawat\w*|MW\w*)"

# Osoittaja: "... liittymissopimusten tehneiden datakeskushankkeiden suunniteltu lopullinen
#   kokonaislaajuus ... yhteensä yli viisi gigawattia"
KAAVA_SOP = re.compile(r"liittymissopimusten tehneiden datakeskushankkeiden suunniteltu lopullinen "
                       r"kokonaislaajuus[^.]{0,160}?" + LUKU + r"\s*" + YKS, re.I)
# Nimittäjä: kulutuksen liityntäkyselyiden kumulatiivinen määrä ... yli 100 gigawattiin
KAAVA_KYS = re.compile(r"kulutuksen osalta liityntäkyselyiden kasvu[^.]{0,120}?kumulatiivinen määrä"
                       r"[^.]{0,60}?" + LUKU + r"\s*" + YKS, re.I)


# Nimittäjä, katsauksen PDF-muoto: "Sähkön kulutuksen kapasiteettia lisäävien liityntäkyselyiden
#   kumulatiivinen määrä on yli 145 gigawattia"
KAAVA_KYS2 = re.compile(r"kulutuksen kapasiteettia lisäävien liityntäkyselyiden kumulatiivinen määrä"
                        r"[^.]{0,40}?" + LUKU + r"\s*" + YKS, re.I)

# Varakaavat (ennalta kirjatut): lause, jossa kaikki avainsanat ja GW/MW-luku. Merkitään "laajennettu".
VARA_SOP = ("datakeskus", "liittymissopimu")
VARA_KYS = ("kulutu", "liityntäkysel", ("kumulatiivi", "yhteensä", "kaikkiaan"))


def _vara(teksti, avaimet):
    for lause in re.split(r"(?<=[.!?])\s+", teksti):
        ll = lause.lower()
        if all((any(x in ll for x in k) if isinstance(k, tuple) else k in ll) for k in avaimet):
            m = re.search(LUKU + r"\s*" + YKS, lause, re.I)
            if m:
                return arvo(m.group(1), m.group(2)), lause[:300]
    return None, None


def arvo(luku, yks):
    l = luku.lower()
    v = SANAT[l] if l in SANAT else float(re.sub(r"[  ]", "", l).replace(",", "."))
    return v / 1000 if yks.lower().startswith(("mw", "megawat")) else v


def poimi(teksti):
    """Palauttaa {'sopimus_gw','kysely_gw','sopimus_lause','kysely_lause'}; puuttuva = None."""
    out = {"sopimus_gw": None, "kysely_gw": None, "sopimus_lause": None, "kysely_lause": None,
           "sopimus_kaava": None, "kysely_kaava": None}
    for nimi, kaavat, vara in (("sopimus", (KAAVA_SOP,), VARA_SOP), ("kysely", (KAAVA_KYS, KAAVA_KYS2), VARA_KYS)):
        m = next((x for x in (k.search(teksti) for k in kaavat) if x), None)
        if m:
            out[nimi + "_gw"], out[nimi + "_lause"], out[nimi + "_kaava"] = arvo(m.group(1), m.group(2)), m.group(0)[-200:], "kiintea"
        else:
            v, l = _vara(teksti, vara)
            if v is not None:
                out[nimi + "_gw"], out[nimi + "_lause"], out[nimi + "_kaava"] = v, l, "laajennettu"
    return out


def suhde(sop, kys):
    return None if sop is None or kys in (None, 0) else sop / kys


def _teksti(b):
    s = b.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", s)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", action="append", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rivit = []
    for u in a.url:
        req = urllib.request.Request(u, headers={"User-Agent": "ogas3-q015/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            b = r.read()
        if b[:5] == b"%PDF-":
            from q015_h2 import pdf_teksti  # sama hakemisto
            p = poimi(pdf_teksti(b))
        else:
            p = poimi(_teksti(b))
        p.update({"url": u, "sha256": hashlib.sha256(b).hexdigest(), "R": suhde(p["sopimus_gw"], p["kysely_gw"])})
        rivit.append(p)
        time.sleep(2)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump({"skeema": "q015-mittaus/1", "aika_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "rivit": rivit}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(rivit, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
