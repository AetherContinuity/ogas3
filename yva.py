"""OGAS3 — YVA-menettely: ympäristövaikutusten arvioinnin vaiheet.

MIKSI
-----
YVA on ainoa julkinen lähde, jossa suuri uusi kuorma (datakeskus,
teollisuuslaitos, voimalaitos) näkyy ennen investointipäätöstä ja
ennen liittymäsopimusta. Fingridin liittymisjono ei ole julkinen;
YVA-menettely on. Siksi se on D-tapahtumien (uusi kuorma) paras lähde.

Se on ERI KANAVA kuin säädösvalmistelu: YVA-lausunnot menevät
yhteysviranomaiselle, eivät Lausuntopalveluun tai Hankeikkunaan. YVA-
hankkeilla ei ole HE-numeroa, joten ne eivät liity päätösketjuihin.

TAPAHTUMAT
----------
Jokainen hankesivun aikataulurivi, jonka vaihe tunnistetaan:

    ohjelma_nahtavilla     arviointiohjelma nähtävillä   = menettelyn alku
    ohjelma_lausunto       yhteysviranomaisen lausunto ohjelmasta
    selostus_nahtavilla    arviointiselostus nähtävillä
    taydennyspyynto        yhteysviranomaisen täydennyspyyntö (viivästys)
    selostus_lausunto      lausunto selostuksesta = loppu (YVA-laki < 16.5.2017)
    perusteltu_paatelma    yhteysviranomaisen perusteltu päätelmä = loppu

    yleisotilaisuus tunnistetaan (proxy), mutta se ei ole menettelyn vaihe:
    lasketaan lokiin "tunnettuja_ohitettu", ei tunnistamattomiin.

    2026-10-01: proxy tunnistaa "kuultavana"/"kuulutus" nähtävilläolon
    synonyymeinä. Q-001 H4 käyttää ohjelma_nahtavilla-vaihetta — ks.
    ennakkorekisteroinnit/q001/poikkeama_1.md.

    occurred_at = known_at = rivin päivä. Nähtävilläolo ja päätös
    kuulutetaan julkisesti, joten tieto on julkinen samana päivänä —
    sama perustelu kuin täysistunnossa. Tarkkuus on päivä.

Tyyppiä ei aseteta. Kaikki YVA-hankkeet eivät ole uutta sähkökuormaa
(turvetuotanto, kiviaines); `aihealue` kulkee mukana luokitusta varten.

KUORMA
------
Hankesivuja on ~790. Jokainen kaappaus hakee vain sivut, jotka voivat
muuttua: uudet, keskeneräiset ja yli 180 vrk sitten tarkistetut.
Tila säilytetään tiedostossa snapshots/yva-rekisteri.json. Ensimmäinen
ajo hakee kaikki kerran. max_pages rajaa ajon; loput siirtyvät
seuraavaan kuukauteen ja se kirjataan, ei niellä.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from typing import Callable

from fetchers import RawEvent

YVA_PROXY = "https://aci-yva-proxy.ruotsalainen-marko.workers.dev/"
REGISTRY = Path(__file__).resolve().parent / "snapshots" / "yva-rekisteri.json"
VAIHEET = ("ohjelma_nahtavilla", "ohjelma_lausunto", "selostus_nahtavilla",
           "taydennyspyynto", "selostus_lausunto", "perusteltu_paatelma")
EI_VAIHE = ("yleisotilaisuus",)
REFRESH_DAYS = 180
# Proxyn jäsennin muuttui: tätä ennen tarkistetut sivut haetaan kerran
# uudelleen, muuten päättyneet hankkeet saisivat uudet vaiheet vasta
# 180 vrk:n päästä. ISO-aikaleima, verrataan merkkijonona.
PARSER_SINCE = "2026-10-01T16:00:00+00:00"
SPACING_S = 1.0

Getter = Callable[[dict], dict]


class YvaError(RuntimeError):
    pass


RETRY_WAIT_S = (20, 60)   # 2026-11-01: yksi index-haun 502 pudotti koko kuun YVA:n


def _get(params: dict) -> dict:
    url = YVA_PROXY + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "OGAS3/0.1"})
    for wait in (*RETRY_WAIT_S, None):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            if e.code >= 500 and wait is not None:
                time.sleep(wait)
                continue
            raise YvaError(f"yva-proxy HTTP {e.code}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            if wait is not None:
                time.sleep(wait)
                continue
            raise YvaError(f"yva-proxy verkko: {e}") from e
    if isinstance(d, dict) and d.get("error"):
        raise YvaError(f"yva-proxy: {d['error']}")
    time.sleep(SPACING_S)
    return d


# ── O–Ö-HAKEMISTON KIERTO (lisätty 2026-12-02, Q-001 poikkeama 3) ──────
# ymparisto.fi:n nginx palauttaa O–Ö-lyhytosoitesivulle HTTP 406 Cloudflare
# Workerin pyynnöille kaikilla otsakkeilla (proxyn ?diag, 2.12.2026), mutta
# sivu aukeaa selaimella ja A–N toimii proxyn kautta. `index=all` kaatui siksi
# kokonaan 2026-11 ja 2026-12, ja koko YVA puuttui molemmista snapshoteista.
#
# Kierto: A–N proxyn kautta, O–Ö suoraan ymparisto.fi:stä samalla
# linkkisäännöllä kuin proxyn parseIndex. Hankesivut haetaan edelleen
# proxyn kautta. Reitti kirjataan lokiin (hakemisto_reitti), ei niellä.
YMPARISTO = "https://www.ymparisto.fi"
OO_PATH = "/fi/yva-hankkeiden-o-o-lyhytosoitteet-ymparistofissa"
_LINK = re.compile(r'<a\s+href="(/fi/osallistu-ja-vaikuta/ymparistovaikutusten-arviointi/[^"]+)"'
                   r'[^>]*?title="([^"]*)"[^>]*>([^<]*)</a>', re.I)
MIN_PROJECTS = 100   # sama turvakynnys kuin proxyssä: lyhyt lista on jäsentimen vika


def parse_index_html(html: str, section: str) -> list[dict]:
    """Proxyn parseIndex Pythonina. Sama hanke voi olla sivulla kahdesti."""
    out, seen = [], set()
    for path, title, short in _LINK.findall(html):
        if path in seen:
            continue
        seen.add(path)
        out.append({"name": unescape(title).strip(), "slug": path.rsplit("/", 1)[-1],
                    "path": path, "url": YMPARISTO + path,
                    "shortcut": short.strip() or None, "section": section})
    return out


def _get_direct_html(path: str) -> str:
    req = urllib.request.Request(YMPARISTO + path, headers={
        "User-Agent": "OGAS3/0.1 (aethercontinuity.org)", "Accept": "text/html"})
    for wait in (*RETRY_WAIT_S, None):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("utf-8", "replace")
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            if wait is not None:
                time.sleep(wait)
                continue
            raise YvaError(f"ymparisto.fi suora {path}: {e}") from e
    raise YvaError("ei pitäisi tapahtua")


def index(get: Getter = None, direct: Callable[[str], str] = None) -> tuple[list[dict], dict]:
    """Koko hakemisto ja reitti. Ensin proxy `all`; jos se kaatuu, A–N
    proxyn kautta ja O–Ö suoraan. Molempien epäonnistuminen = YvaError."""
    get = get or _get
    direct = direct or _get_direct_html
    try:
        return get({"index": "all"}).get("data") or [], {"hakemisto_reitti": "proxy:all"}
    except YvaError as exc_all:
        first = str(exc_all)[:200]
    an = get({"index": "A-N"}).get("data") or []
    oo = parse_index_html(direct(OO_PATH), "O-Ö")
    projects = an + oo
    if len(projects) < MIN_PROJECTS or not oo:
        raise YvaError(f"hakemisto kierrolla liian lyhyt: A-N {len(an)}, O-Ö {len(oo)} "
                       f"(proxy all: {first})")
    return projects, {"hakemisto_reitti": "proxy:A-N + suora:O-Ö",
                      "proxy_all_virhe": first, "n_A-N": len(an), "n_O-Ö": len(oo)}


def _closed(tila: str | None) -> bool:
    return bool(tila) and tila.lower().startswith("päättynyt")


def needs_fetch(slug: str, reg: dict, now: datetime) -> bool:
    r = reg.get(slug)
    if not r or not r.get("checked_at"):
        return True
    if r["checked_at"] < PARSER_SINCE:
        return True
    if not _closed(r.get("tila")):
        return True
    return now - datetime.fromisoformat(r["checked_at"]) > timedelta(days=REFRESH_DAYS)


def project_events(page: dict, slug: str, name: str, stats: dict | None = None) -> list[RawEvent]:
    """Tunnistetut, jo tapahtuneet vaiheet. Tulevaksi kuulutettu vaihe
    (päivä hakuhetken jälkeen) EI ole tapahtuma — se on odotus, sama
    periaate kuin tracen expected-solmuissa. Se lasketaan lokiin."""
    out = []
    retrieved = (page.get("fetched") or "").replace("Z", "+00:00")
    stats = stats if stats is not None else {}
    for a in page.get("aikataulu") or []:
        v = a.get("vaihe")
        if not a.get("alku"):
            continue
        if v in EI_VAIHE:
            stats["tunnettuja_ohitettu"] = stats.get("tunnettuja_ohitettu", 0) + 1
            continue
        if v not in VAIHEET:
            stats.setdefault("tunnistamattomat", []).append(a.get("text", "")[:120])
            continue
        if retrieved and a["alku"] > retrieved[:10]:
            stats["tulevia"] = stats.get("tulevia", 0) + 1
            continue
        ts = f"{a['alku']}T00:00:00+03:00"
        out.append(RawEvent(
            event_id=f"YVA:{slug}:{v}:{a['alku']}",
            occurred_at=ts, known_at=ts, retrieved_at=retrieved,
            source="YVA", source_url=page.get("url") or "",
            subtype=v,
            parameters={
                "slug": slug, "hanke": name, "tila": page.get("tila"),
                "aihealue": page.get("aihealue"), "alueet": page.get("alueet"),
                "asianumero": page.get("asianumero"), "julkaisija": page.get("julkaisija"),
                "vaihe": v, "vaihe_paatelty": a.get("vaihe_paatelty"), "loppu": a.get("loppu"), "asiakirjoja": page.get("n_documents"),
                "data_class": "authoritative (lakisääteinen YVA-menettely)",
            },
            evidence=[{"quote": a.get("text", "")[:300], "location": "YVA-menettelyn aikataulu",
                       "source_url": page.get("url") or "", "retrieved_at": retrieved}],
        ))
    return out


def capture(now: datetime | None = None, get: Getter = _get, registry: Path = REGISTRY,
            max_pages: int = 900, direct: Callable[[str], str] | None = None
            ) -> tuple[list[RawEvent], dict, dict]:
    """Palauttaa (tapahtumat, loki, päivitetty rekisteri). Rekisteriä ei
    kirjoiteta tässä — kutsuja päättää (kuivaharjoitus ei kirjoita)."""
    now = now or datetime.now(timezone.utc)
    reg = json.loads(registry.read_text(encoding="utf-8")) if registry.exists() else {}
    projects, route = index(get, direct)
    # Järjestys: ensin koskaan tarkistamattomat (uudet hankkeet), sitten
    # keskeneräiset, lopuksi vanhentuneet päättyneet. Lykkäys osuu näin
    # vähiten muuttuviin.
    def prio(p):
        r = reg.get(p["slug"]) or {}
        return 0 if not r.get("checked_at") else 1 if not _closed(r.get("tila")) else 2
    todo = sorted((p for p in projects if needs_fetch(p["slug"], reg, now)), key=prio)
    deferred = todo[max_pages:]
    events: list[RawEvent] = []
    errors = []
    stats: dict = {}
    for p in todo[:max_pages]:
        try:
            page = get({"project": p["slug"]})
        except YvaError as exc:
            errors.append({"slug": p["slug"], "error": str(exc)[:200]})
            continue
        events.extend(project_events(page, p["slug"], p["name"], stats))
        reg[p["slug"]] = {"name": p["name"], "tila": page.get("tila"),
                          "aihealue": page.get("aihealue"),
                          "paivitetty": page.get("paivitetty") or page.get("julkaistu"),
                          "vaiheita": len([a for a in page.get("aikataulu") or [] if a.get("vaihe")]),
                          "checked_at": now.replace(microsecond=0).isoformat()}
    known = {p["slug"] for p in projects}
    for slug in reg:
        reg[slug]["hakemistossa"] = slug in known     # poistunut hanke: merkitään, ei poisteta
    log = {"source": "YVA", **route, "hakemistossa": len(projects), "haettu": len(todo) - len(deferred),
           "lykatty_seuraavaan": len(deferred), "virheita": len(errors), "virheet": errors[:20],
           "tapahtumia": len(events),
           "tulevia_ohitettu": stats.get("tulevia", 0),
           "tunnettuja_ohitettu": stats.get("tunnettuja_ohitettu", 0),
           "tunnistamattomia_riveja": len(stats.get("tunnistamattomat", [])),
           "tunnistamattomat_esimerkit": stats.get("tunnistamattomat", [])[:15],
           "vaiheettomia": sum(1 for p in todo[:max_pages] if reg.get(p["slug"], {}).get("vaiheita") == 0)}
    return events, log, reg


def write_registry(reg: dict, registry: Path = REGISTRY) -> None:
    registry.write_text(json.dumps(dict(sorted(reg.items())), ensure_ascii=False, indent=1), encoding="utf-8")
