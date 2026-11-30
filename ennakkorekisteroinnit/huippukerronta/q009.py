"""Q-009 mittauskoodi. Lukittuu yhdistettäessä yhdessä q009.md:n kanssa.

Käyttö:
  python3 ennakkorekisteroinnit/huippukerronta/q009.py ajo      # haku + laskenta (vain Actionsista)
  python3 ennakkorekisteroinnit/huippukerronta/q009.py testi    # synteettinen luokittelijatesti
  python3 ennakkorekisteroinnit/huippukerronta/q009.py validointi  # osuvuus käsikoodauksen jälkeen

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
# R: nimenomainen kielto, menneisyyteen sijoittava sana tai heikkenemistä ilmaiseva sana.
N_RE = re.compile(
    r"\b(ei|eivät|emme|en|et|ette)\b(?!\s+(vain|ainoastaan|pelkästään)\b)"
    r"|\b(enää|aikoinaan|aiemmin|joskus|takavuosina|entinen|entise\w*)\b"
    r"|\bennen\b(?!\s+kaikkea\b)"
    r"|\b(menettä\w*|menetti\w*|pudo\w*|putos\w*|pudonn\w*|laskenu\w*|laskenee\w*|laskusuun\w*"
    r"|heikke\w*|heikent\w*|heikenty\w*|romahd\w*|romaht\w*)",
    re.IGNORECASE)
# M: pelkkä mennyt aikamuoto ilman R-merkkiä. Monitulkintainen (tuore tulos vs. kaiho),
# siksi H1 lasketaan rajoina M:n molemmilla tulkinnoilla.
M_RE = re.compile(r"\b(oli|olivat|olimme|olitte|olin|olit|ollut|olleet|olleen)\b", re.IGNORECASE)
VIRKE_RE = re.compile(r"[.!?\n]+")


def virkkeet(teksti):
    return [v.strip() for v in VIRKE_RE.split(teksti) if v.strip()]


def luokittele(virke):
    """Palauttaa None (ei C), 'A' (myönteinen), 'R' (takautuva/kielteinen) tai 'M' (pelkkä mennyt aika)."""
    if not (S_RE.search(virke) and E_RE.search(virke)):
        return None
    if N_RE.search(virke):
        return "R"
    return "M" if M_RE.search(virke) else "A"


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
        a_puheet = am_puheet = c_puheet = a_v = r_v = m_v = 0
        for row in ehd:
            vv = virkkeet(row["c"])
            luokat_c = [(v, k) for v, k in ((v, luokittele(v)) for v in vv) if k]
            if luokat_c:
                c_puheet += 1
                kk = {k for _, k in luokat_c}
                a_puheet += "A" in kk
                am_puheet += bool(kk & {"A", "M"})
                a_v += sum(1 for _, k in luokat_c if k == "A")
                r_v += sum(1 for _, k in luokat_c if k == "R")
                m_v += sum(1 for _, k in luokat_c if k == "M")
                jakso = "A" if y in JAKSO_A else "B" if y in JAKSO_B else None
                if jakso:
                    otosvarasto[jakso].extend(v for v, _ in luokat_c)
        sarja[y] = {"T": t, "ehdokkaat": len(ehd), "A_puheet": a_puheet, "AM_puheet": am_puheet,
                    "C_puheet": c_puheet, "A_virkkeet": a_v, "R_virkkeet": r_v, "M_virkkeet": m_v,
                    "s": a_puheet / t if t else None, "s_laaja": am_puheet / t if t else None,
                    "c": c_puheet / t if t else None,
                    "r": r_v / (a_v + r_v + m_v) if (a_v + r_v + m_v) else None}
        print(y, json.dumps(sarja[y]), flush=True)

    s = {y: v["s"] for y, v in sarja.items()}
    sl = {y: v["s_laaja"] for y, v in sarja.items()}

    def ka(d, jakso):
        return keskiarvo([d[y] for y in jakso])

    def suhde(b, a):
        return b / a if (a and b is not None) else None

    q = suhde(ka(s, JAKSO_B), ka(s, JAKSO_A))          # piste-estimaatti: M ei myönteinen
    q_ala = suhde(ka(s, JAKSO_B), ka(sl, JAKSO_A))     # M myönteinen vain jaksossa A
    q_yla = suhde(ka(sl, JAKSO_B), ka(s, JAKSO_A))     # M myönteinen vain jaksossa B

    def huippuvuosi(d):
        liuku = {}
        for y in VUODET:
            ik = [d.get(y - 1), d.get(y), d.get(y + 1)]
            if all(v is not None for v in ik):
                liuku[y] = sum(ik) / 3
        return (max(liuku, key=liuku.get) if liuku else None), liuku

    huippu, liuku = huippuvuosi(s)
    huippu_l, liuku_l = huippuvuosi(sl)
    lag = huippu - HUIPPU_KOVA if huippu is not None else None
    lag_l = huippu_l - HUIPPU_KOVA if huippu_l is not None else None

    def h1(q_ala, q_yla):
        if q_ala is None or q_yla is None:
            return "ei laskettavissa"
        return "tuettu" if q_ala >= 1.0 else "kumoutui" if q_yla < 0.7 else "ratkaisematon"

    def h2(lag, lag_l):
        if lag is None or lag_l is None:
            return "ei laskettavissa"
        if lag >= 3 and lag_l >= 3:
            return "tuettu"
        if lag <= 0 and lag_l <= 0:
            return "kumoutui"
        return "ratkaisematon"

    def jakso_osuus(jakso):
        a = sum(sarja[y]["A_virkkeet"] for y in jakso)
        r = sum(sarja[y]["R_virkkeet"] for y in jakso)
        m = sum(sarja[y]["M_virkkeet"] for y in jakso)
        n = a + r + m
        return {"A": a, "R": r, "M": m, "A_osuus": a / n if n else None}

    osuus_b = jakso_osuus(JAKSO_B)["A_osuus"]
    tulos = {
        "lahde": EP, "ajettu": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sarja": sarja, "ka_s_A": ka(s, JAKSO_A), "ka_s_B": ka(s, JAKSO_B),
        "ka_s_laaja_A": ka(sl, JAKSO_A), "ka_s_laaja_B": ka(sl, JAKSO_B),
        "Q": q, "Q_ala": q_ala, "Q_yla": q_yla, "H1": h1(q_ala, q_yla),
        "liukuva_s": liuku, "liukuva_s_laaja": liuku_l,
        "huippuvuosi": huippu, "huippuvuosi_laaja": huippu_l, "L": lag, "L_laaja": lag_l,
        "H2": h2(lag, lag_l),
        "kontrolli_A": jakso_osuus(JAKSO_A), "kontrolli_B": jakso_osuus(JAKSO_B),
        "kontrolli_valitus": (osuus_b < 0.5) if osuus_b is not None else None,
    }
    pvm = time.strftime("%Y-%m-%d")
    json.dump(tulos, open(f"{OUT}/q009-{pvm}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    rnd = random.Random(SIEMEN)
    otos = []
    for jakso in ("A", "B"):
        vara = otosvarasto[jakso]
        otos += [{"virke": v, "_jakso": jakso} for v in rnd.sample(vara, min(30, len(vara)))]
    rnd.shuffle(otos)
    avain = []
    for i, o in enumerate(otos):
        o["id"] = i + 1
        avain.append({"id": o["id"], "kone": luokittele(o["virke"]), "jakso": o.pop("_jakso")})
        o["kasikoodi"] = None  # A tai R
    json.dump(otos, open(f"{OUT}/validointi_otos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # Avain (jakso ja koneluokka) erikseen; koodaaja ei avaa ennen käsikoodausta.
    json.dump(avain, open(f"{OUT}/validointi_avain.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: tulos[k] for k in ("Q", "Q_ala", "Q_yla", "H1", "L", "L_laaja", "H2", "kontrolli_valitus")}))
    return 0


def validointi():
    """Laskee osuvuuden käsikoodatusta otoksesta. Käsikoodi A/R; kone-M verrataan erikseen."""
    otos = {o["id"]: o for o in json.load(open(f"{OUT}/validointi_otos.json", encoding="utf-8"))}
    avain = json.load(open(f"{OUT}/validointi_avain.json", encoding="utf-8"))
    if any(otos[a["id"]]["kasikoodi"] not in ("A", "R") for a in avain):
        print("käsikoodaus kesken")
        return 1
    ar = [a for a in avain if a["kone"] in ("A", "R")]
    osu = sum(1 for a in ar if a["kone"] == otos[a["id"]]["kasikoodi"])
    m = {}
    for a in avain:
        if a["kone"] == "M":
            m.setdefault(a["jakso"], {"A": 0, "R": 0})[otos[a["id"]]["kasikoodi"]] += 1
    luotettava = (osu / len(ar) >= 0.8) if ar else None
    tulos = {"n_AR": len(ar), "osuvuus_AR": osu / len(ar) if ar else None,
             "M_kasikoodattuna_jaksoittain": m, "H1_luotettava": luotettava}
    # Toissijainen H1: M-puheiden myönteinen osuus jaksoittain käsikoodauksesta.
    # Käytetään vain, jos rajat jättivät H1:n ratkaisemattomaksi, luokittelija on luotettava
    # ja kummastakin jaksosta on >= 5 käsikoodattua M-virkettä.
    ajot = sorted(f for f in os.listdir(OUT) if f.startswith("q009-") and f.endswith(".json"))
    if ajot:
        t = json.load(open(f"{OUT}/{ajot[-1]}", encoding="utf-8"))
        p_a = {j: (v["A"] / (v["A"] + v["R"])) for j, v in m.items() if v["A"] + v["R"] >= 5}
        q_val = None
        if "A" in p_a and "B" in p_a:
            def ka_kor(jakso, pj):
                return keskiarvo([v["s"] + pj * (v["s_laaja"] - v["s"])
                                  for y, v in t["sarja"].items() if int(y) in jakso and v["s"] is not None])
            a_, b_ = ka_kor(JAKSO_A, p_a["A"]), ka_kor(JAKSO_B, p_a["B"])
            q_val = b_ / a_ if a_ else None
        tulos["M_myonteinen_osuus"] = p_a
        tulos["Q_val"] = q_val
        tulos["H1_val"] = (None if (t["H1"] != "ratkaisematon" or not luotettava or q_val is None)
                           else "tuettu" if q_val >= 1.0 else "kumoutui" if q_val < 0.7 else "ratkaisematon")
    json.dump(tulos, open(f"{OUT}/validointi_tulos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(tulos, ensure_ascii=False))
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
        ("Suomi oli PISA-tutkimuksessa maailman paras", "M"),
        ("Ennen kaikkea meillä on maailman paras koulutus", "A"),
        ("Laskelmien mukaan maailman paras koulutus maksaa itsensä takaisin", "A"),
        ("Ei ainoastaan maailman paras peruskoulu vaan myös hyvä ammattikoulutus", "A"),
        ("Leikkaukset heikentävät maailman parasta koulutusta", "R"),
        ("Entinen PISA-ihmemaa", "R"),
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
    sys.exit({"ajo": ajo, "testi": testi, "validointi": validointi}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: 2)())
