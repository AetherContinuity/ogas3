"""Q-009 mittauskoodi. Lukittuu yhdistettäessä yhdessä q009.md:n kanssa.

Käyttö:
  python3 ennakkorekisteroinnit/huippukerronta/q009.py ajo      # haku + laskenta (vain Actionsista)
  python3 ennakkorekisteroinnit/huippukerronta/q009.py testi    # synteettinen luokittelijatesti

Vain vakiokirjasto.
"""
import json
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request

EP = "https://ldf.fi/semparl/sparql"
UA = "Mozilla/5.0 (ogas3 q009)"
OUT = "ennakkorekisteroinnit/huippukerronta/tulokset"
VUODET = range(2000, 2026)
JAKSO_A = range(2001, 2010)
JAKSO_B = range(2014, 2026)
HUIPPU_KOVA = 2007  # PISA 2006 -tulosten julkaisuvuosi
SIEMEN = 9

# Palvelimen osajonosuodattimet (XPath-regex, ei \b): aihe ja ehdokas
T_SERVER = "koulu|opetu|opettaj|oppimis|pisa|sivistys"
S_SERVER = "maailman (paras|parhaa|parhai|huippu|kärje|kärki)|huippumaa|mallimaa|ihmemaa|pisa-?ihme"

# Paikalliset tarkat säännöt (lukittu)
S_RE = re.compile(
    r"\bmaailman\s+(paras|parhaa\w*|parhai\w*|huippu\w*|kärje\w*|kärki\w*)"
    r"|\bhuippumaa\w*|\bmallimaa\w*|\bihmemaa\w*|\bpisa-?ihme\w*",
    re.IGNORECASE)
E_RE = re.compile(
    r"\b(koulu\w*|koulutu\w*|peruskoul\w*|opetu\w*|opettaj\w*|oppimis\w*|pisa\w*|sivistys\w*)",
    re.IGNORECASE)
N_RE = re.compile(
    r"\b(ei|eivät|emme|enää|oli|olimme|olivat|ollut|olleet|aikoinaan|aiemmin|ennen"
    r"|menettä\w*|pudo\w*|putos\w*|laske\w*|heikke\w*|heikenty\w*)\b",
    re.IGNORECASE)
VIRKE_RE = re.compile(r"[.!?\n]+")


def virkkeet(teksti):
    return [v.strip() for v in VIRKE_RE.split(teksti) if v.strip()]


def luokittele(virke):
    """Palauttaa None (ei C), 'A' (myönteinen) tai 'R' (takautuva/kielteinen)."""
    if not (S_RE.search(virke) and E_RE.search(virke)):
        return None
    return "R" if N_RE.search(virke) else "A"


def sparql(query, timeout=300, yritykset=4):
    data = urllib.parse.urlencode({"query": query}).encode()
    for i in range(yritykset):
        try:
            req = urllib.request.Request(EP, data=data, headers={
                "User-Agent": UA, "Accept": "application/sparql-results+json",
                "Content-Type": "application/x-www-form-urlencoded"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                j = json.loads(r.read().decode("utf-8"))
            return [{k: v["value"] for k, v in b.items()} for b in j["results"]["bindings"]]
        except Exception as e:  # noqa: BLE001
            if i == yritykset - 1:
                raise
            print(f"  uudelleenyritys {i + 1}: {e}", flush=True)
            time.sleep(10 * (i + 1))
    return []


PRE = ("PREFIX semparl: <http://ldf.fi/schema/semparl/> "
       "PREFIX dcterms: <http://purl.org/dc/terms/> ")


def hae_vuosi(y):
    base = (f"?s a semparl:Speech ; dcterms:date ?d ; semparl:content ?c . "
            f"FILTER(?d >= \"{y}-01-01\"^^<http://www.w3.org/2001/XMLSchema#date> && "
            f"?d <= \"{y}-12-31\"^^<http://www.w3.org/2001/XMLSchema#date>) "
            f"FILTER(REGEX(?c, \"{T_SERVER}\", \"i\")) ")
    t = int(sparql(PRE + f"SELECT (COUNT(?s) AS ?n) WHERE {{ {base} }}")[0]["n"])
    ehd = sparql(PRE + f"SELECT ?s ?c WHERE {{ {base} FILTER(REGEX(?c, \"{S_SERVER}\", \"i\")) }}")
    return t, ehd


def keskiarvo(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def ajo():
    os.makedirs(OUT, exist_ok=True)
    sarja, otosvarasto = {}, {"A": [], "B": []}
    for y in VUODET:
        t, ehd = hae_vuosi(y)
        a_puheet = c_puheet = a_v = r_v = 0
        for row in ehd:
            luokat = [luokittele(v) for v in virkkeet(row["c"])]
            luokat_c = [(v, k) for v, k in zip(virkkeet(row["c"]), luokat) if k]
            if luokat_c:
                c_puheet += 1
                if any(k == "A" for _, k in luokat_c):
                    a_puheet += 1
                a_v += sum(1 for _, k in luokat_c if k == "A")
                r_v += sum(1 for _, k in luokat_c if k == "R")
                jakso = "A" if y in JAKSO_A else "B" if y in JAKSO_B else None
                if jakso:
                    otosvarasto[jakso].extend(v for v, _ in luokat_c)
        sarja[y] = {"T": t, "ehdokkaat": len(ehd), "A_puheet": a_puheet, "C_puheet": c_puheet,
                    "A_virkkeet": a_v, "R_virkkeet": r_v,
                    "s": a_puheet / t if t else None, "c": c_puheet / t if t else None,
                    "r": r_v / (a_v + r_v) if (a_v + r_v) else None}
        print(y, json.dumps(sarja[y]), flush=True)

    s = {y: v["s"] for y, v in sarja.items()}
    q = None
    ka_a, ka_b = keskiarvo([s[y] for y in JAKSO_A]), keskiarvo([s[y] for y in JAKSO_B])
    if ka_a:
        q = ka_b / ka_a
    liuku = {}
    for y in VUODET:
        ik = [s.get(y - 1), s.get(y), s.get(y + 1)]
        if all(v is not None for v in ik):
            liuku[y] = sum(ik) / 3
    huippu = max(liuku, key=liuku.get) if liuku else None
    lag = huippu - HUIPPU_KOVA if huippu else None

    def h1(q):
        if q is None:
            return "ei laskettavissa"
        return "tuettu" if q >= 1.0 else "kumoutui" if q < 0.5 else "ratkaisematon"

    def h2(lag):
        if lag is None:
            return "ei laskettavissa"
        return "tuettu" if lag >= 3 else "kumoutui" if lag <= 0 else "ratkaisematon"

    def jakso_osuus(jakso):
        a = sum(sarja[y]["A_virkkeet"] for y in jakso)
        r = sum(sarja[y]["R_virkkeet"] for y in jakso)
        return {"A": a, "R": r, "A_osuus": a / (a + r) if (a + r) else None}

    tulos = {
        "lahde": EP, "ajettu": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sarja": sarja, "ka_s_A": ka_a, "ka_s_B": ka_b, "Q": q, "H1": h1(q),
        "liukuva_s": liuku, "huippuvuosi": huippu, "L": lag, "H2": h2(lag),
        "kontrolli_A": jakso_osuus(JAKSO_A), "kontrolli_B": jakso_osuus(JAKSO_B),
        "kontrolli_valitus": (jakso_osuus(JAKSO_B)["A_osuus"] or 1) < 0.5,
    }
    pvm = time.strftime("%Y-%m-%d")
    json.dump(tulos, open(f"{OUT}/q009-{pvm}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    rnd = random.Random(SIEMEN)
    otos = []
    for jakso in ("A", "B"):
        vara = otosvarasto[jakso]
        otos += [{"virke": v} for v in rnd.sample(vara, min(30, len(vara)))]
    rnd.shuffle(otos)
    for i, o in enumerate(otos):
        o["id"] = i + 1
        o["kasikoodi"] = None
    json.dump(otos, open(f"{OUT}/validointi_otos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # Avain (vuosijakso ja koneluokka) erikseen; koodaaja ei avaa ennen käsikoodausta.
    avain = []
    for o in otos:
        avain.append({"id": o["id"], "kone": luokittele(o["virke"]),
                      "jakso": "A" if o["virke"] in otosvarasto["A"] else "B"})
    json.dump(avain, open(f"{OUT}/validointi_avain.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: tulos[k] for k in ("Q", "H1", "huippuvuosi", "L", "H2", "kontrolli_valitus")}))
    return 0


def testi():
    tapaukset = [
        ("Suomella on maailman paras koulutusjärjestelmä", "A"),
        ("Meillä oli aikoinaan maailman paras peruskoulu", "R"),
        ("Emme ole enää PISA-ihmemaa", "R"),
        ("Suomi on koulutuksen mallimaa", "A"),
        ("Maailman parhaat opettajat ovat Suomessa", "A"),
        ("Oppimistulokset ovat laskeneet, vaikka olimme maailman kärjessä", "R"),
        ("Suomella on maailman paras metsäteollisuus", None),
        ("Koulutukseen pitää panostaa", None),
    ]
    vika = 0
    for teksti, odotus in tapaukset:
        tulos = luokittele(teksti)
        ok = tulos == odotus
        vika += not ok
        print(("OK " if ok else "VIKA ") + f"{odotus!s:>4} {tulos!s:>4}  {teksti}")
    assert virkkeet("Yksi. Kaksi! Kolme?\nNeljä") == ["Yksi", "Kaksi", "Kolme", "Neljä"]
    print("vikoja", vika)
    return 1 if vika else 0


if __name__ == "__main__":
    sys.exit({"ajo": ajo, "testi": testi}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: 2)())
