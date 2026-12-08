"""EU-avustukset Kuopiolle: onko haettu, onko saatu (TN-025 liite A, kysymys 9).

KAKSI OSAA
----------
A. Kohesio (EU:n koheesiopolitiikan hankerekisteri, julkinen): MYÖNNETYT hankkeet,
   joiden edunsaaja on Kuopion kaupunki, Kuopion Energia tai sen tytäryhtiö.
   Kohesion rajapintaa ei ole dokumentoitu; ensimmäinen ajo on diagnoosi, joka
   tallentaa raakavastaukset (data/eu-avustukset/kohesio-raw/), jotta oikea
   kyselymuoto voidaan lukita vasta niiden perusteella.
B. Kuopion Dynasty-pöytäkirjat (kuopio.oncloudos.com): HAKEMISEN jälki. Hylätyt
   hakemukset eivät ole julkisia rekistereissä, mutta valtuutus hakea tai
   omarahoitusosuus näkyy pykälän otsikossa. Haetaan valittujen toimielinten
   kokousten pykäläotsikot ja poimitaan EU-rahoitukseen viittaavat.

RAJAT
-----
- Dynastyn toimielinkohtainen kokousluettelo näyttää vain kuluvan ja edellisen
  vuoden kokoukset (todettu 8.12.2026: konsernijaosto 2025–2026). Vanhemmat
  pöytäkirjat eivät tule mukaan.
- Vain julkista aineistoa. Henkilönimiä ei tallenneta (vain pykälän otsikko,
  toimielin, päivä, linkki).
- Kevyt käyttö: yksi pyyntö / 1,5 s, enintään MAX_PYYNNOT pyyntöä Dynastyyn.
  403/429 = lopetetaan.
- Otsikkohaku löytää vain otsikossa näkyvät asiat. Hakemus, joka on piilossa
  esimerkiksi tiedonantojen alla, ei näy. Tulos on alaraja.

Vain vakiokirjasto.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "Mozilla/5.0 (compatible; ACI-OGAS3/1.0; +https://aethercontinuity.org)"
DYN = "https://kuopio.oncloudos.com/cgi/DREQUEST.PHP"
KOHESIO = "https://kohesio.ec.europa.eu/api/facet/eu/search/"
VALI = 1.5
MAX_PYYNNOT = 600

TOIMIELIMET = re.compile(r"kaupunginhallitus|konsernijaosto|omistajaohjausjaosto|kaupunginvaltuusto|elinvoima|"
                         r"ympäristö- ja rakennus|kaupunkirakenne", re.I)
EU = re.compile(r"\bEU\b|EU-|Euroopan|EAKR|ESR|JTF|oikeudenmukaisen siirtymän|PSLF|"
                r"Horizon|Interreg|LIFE\b|Innovation Fund|innovaatiorahasto|CEF\b|"
                r"Verkkojen Eurooppa|EIP\b|Euroopan investointipankki|elpymis|RRF|"
                r"rahoitushakemu|hankehakemu|avustushakemu|omarahoitusosuu", re.I)

pyynnot = 0


def hae(url: str, raw: bool = False) -> tuple[int, str]:
    global pyynnot
    pyynnot += 1
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return r.status, b.decode("utf-8", "replace") if not raw else b.decode("latin-1")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # noqa: BLE001
        return -1, str(e)
    finally:
        time.sleep(VALI)


def kohesio(out: Path) -> dict:
    """Diagnoosi: kokeile kyselymuotoja, tallenna raakavastaukset."""
    d = out / "kohesio-raw"
    d.mkdir(parents=True, exist_ok=True)
    yritykset = []
    for laji in ("beneficiaries", "project"):
        for avain in ("keywords", "name", "beneficiary"):
            for sana in ("Kuopio", "Kuopion Energia"):
                q = {"language": "fi", avain: sana, "country": "https://linkedopendata.eu/entity/Q20"}
                url = KOHESIO + laji + "?" + urllib.parse.urlencode(q)
                st, txt = hae(url)
                nimi = f"{laji}-{avain}-{sana.replace(' ', '_')}.json"
                if txt:
                    (d / nimi).write_text(txt[:2_000_000], encoding="utf-8")
                yritykset.append({"url": url, "status": st, "pituus": len(txt), "tiedosto": nimi if txt else None})
                if st in (403, 429):
                    return {"yritykset": yritykset, "keskeytetty": st}
    return {"yritykset": yritykset}


def linkit(txt: str, sivu: str) -> list[tuple[str, str]]:
    # Dynasty: <a aria-label='Pöytäkirja 19.11.2026'  href='../cgi/DREQUEST.PHP?page=meeting&id=2026736'>…</a>
    pat = re.compile(r"<a\b([^>]*?)href=['\"][^'\"]*page=" + sivu + r"&(?:amp;)?id=([0-9\-]+)['\"][^>]*>(.*?)</a>",
                     re.S | re.I)
    res = []
    for m in pat.finditer(txt):
        aria = re.search(r"aria-label=['\"]([^'\"]*)['\"]", m.group(1))
        teksti = aria.group(1) if aria else re.sub(r"<[^>]+>", " ", m.group(3))
        res.append((m.group(2), re.sub(r"\s+", " ", html.unescape(teksti)).strip()))
    return res


def dynasty(alku: str, out: Path) -> dict:
    d = out / "dynasty-raw"; d.mkdir(parents=True, exist_ok=True)
    st, txt = hae(f"{DYN}?page=meeting_frames")
    (d / "meeting_frames.html").write_text(txt, encoding="utf-8")
    for nimi, url in (("meetings_233644.html", f"{DYN}?page=meetings&id=233644"),
                      ("meeting_2026737.html", f"{DYN}?page=meeting&id=2026737")):
        s2, t2 = hae(url)
        (d / nimi).write_text(f"<!-- status {s2} -->\n" + t2, encoding="utf-8")
    if st != 200:
        return {"virhe": f"meeting_frames {st}"}
    # toimielinten kokousluettelot: page=meetings&id=...
    elimet = dict(linkit(txt, "meetings"))
    # jos nimiä ei saatu linkkiteksteistä, käytä riviä linkin ympäriltä
    valitut = {k: v for k, v in elimet.items() if TOIMIELIMET.search(v)} or elimet
    osumat, kokoukset_luettu, ohitetut = [], 0, []
    for eid, enimi in valitut.items():
        if pyynnot >= MAX_PYYNNOT:
            ohitetut.append(enimi); continue
        st, lst = hae(f"{DYN}?page=meetings&id={eid}")
        if st in (403, 429):
            return {"keskeytetty": st, "osumat": osumat}
        for kid, kteksti in linkit(lst, "meeting"):
            pv = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", kteksti)
            if pv:
                iso = f"{pv.group(3)}-{int(pv.group(2)):02d}-{int(pv.group(1)):02d}"
                if iso < alku:
                    continue
            else:
                iso = None
            if pyynnot >= MAX_PYYNNOT:
                ohitetut.append(f"{enimi} {kteksti}"); continue
            st, kok = hae(f"{DYN}?page=meeting&id={kid}")
            if st in (403, 429):
                return {"keskeytetty": st, "osumat": osumat}
            kokoukset_luettu += 1
            for pid, otsikko in linkit(kok, "meetingitem"):
                if EU.search(otsikko):
                    osumat.append({"toimielin": enimi, "kokous": kteksti, "paiva": iso,
                                   "pykala_id": pid, "otsikko": otsikko,
                                   "url": f"{DYN}?page=meetingitem&id={pid}"})
    return {"toimielimet_kaikki": len(elimet), "toimielimet_valitut": list(valitut.values()),
            "kokouksia_luettu": kokoukset_luettu, "ohitetut_pyyntokaton_vuoksi": ohitetut[:50],
            "osumat": osumat}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/eu-avustukset")
    ap.add_argument("--alku", default="2021-01-01")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tulos = {"haettu": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "rajaus": "Kohesio: myönnetyt; Dynasty: pykäläotsikot, joissa EU-rahoitusviite; tulos on alaraja",
             "kohesio": {"tila": "ei haettu", "syy": "rajapinta vastasi 403 ajossa 48052613467; ei kierretä, haetaan julkisesta latauksesta"},
             "dynasty": dynasty(a.alku, out),
             "pyyntoja": pyynnot}
    (out / "tulos.json").write_text(json.dumps(tulos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"pyyntoja": pyynnot,
                      "dynasty_osumia": len(tulos["dynasty"].get("osumat", [])),
                      "kokouksia": tulos["dynasty"].get("kokouksia_luettu")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
