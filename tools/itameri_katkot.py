"""Itämeren rengas: tuotanto- ja siirtokatkot tunneittain (ENTSO-E A80, A78).

Lähde aci-entsoe-proxy (/generation-unavailability, /transmission-unavailability).
ENTSO-E:n data on uudelleenkäytettävissä lähde mainiten. Nord Poolin UMM-viestejä
ei kerätä tähän (ks. CLAUDE.md, 16.11.2026; UMM on yksityisessä arkistossa).

Tuotos data/itameri/katkot-2025-2027.json:
  tunnit                    UTC "YYYY-MM-DDTHH", sama alku kuin itameri-sarjassa
  tuotanto_poissa_mw[alue]  poissa oleva teho = nimellisteho - jäljellä oleva,
                            summa yksiköistä; saman yksikön päällekkäisistä
                            ilmoituksista otetaan tunnin suurin
  tuotanto_poissa_suunnittelematon_mw[alue]  sama vain A54-katkoista
  siirto_kaytettavissa_mw["A>B"]  pienin ilmoitettu jäljellä oleva kapasiteetti
                            suuntaan A→B; null = ei ilmoitettua rajoitusta
  tapahtumat                tiivis lista katkoista (uusin revisio; ei PL-tuotantoa)

Yksiköt >= 100 MW (A80). Ei analyysia. Inkrementaalisuus: koko jakso haetaan
joka kerta uudelleen, koska katkojen revisiot muuttavat menneitäkin aikoja.
Vain vakiokirjasto.
"""
import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

PROXY = "https://aci-entsoe-proxy.ruotsalainen-marko.workers.dev"
ALUEET = ["FI", "EE", "LV", "LT", "SE1", "SE2", "SE3", "SE4", "PL", "NO4"]
RAJAT = [("SE1", "FI"), ("FI", "SE3"), ("FI", "EE"), ("EE", "LV"), ("LV", "LT"),
         ("LT", "SE4"), ("LT", "PL"), ("SE2", "SE3"), ("SE3", "SE4"), ("SE4", "PL"),
         ("FI", "NO4")]
UA = "Mozilla/5.0 (ogas3 itameri_katkot; research)"
# Puolan A80-ilmoituksia on ~12 000 / 14 kk (päivittäiset ilmoitukset); ne ovat
# tuntisarjassa mutta eivät tapahtumalistassa, jotta tiedosto pysyy kohtuullisena.
TAPAHTUMAT_POIS = {"PL"}


def hae(polku, params, yritykset=4):
    url = f"{PROXY}/{polku}?" + urllib.parse.urlencode(params)
    for i in range(yritykset):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=240) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read()[:300].decode("utf-8", "replace")
            if e.code in (400, 404):
                print(f"  {e.code} {url}: {body}", flush=True)
                return None
            print(f"  yritys {i + 1}: HTTP {e.code} {body[:120]}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  yritys {i + 1}: {type(e).__name__}: {e}", flush=True)
        time.sleep(15 * (i + 1))
    print(f"  EPÄONNISTUI: {url}", flush=True)
    return None


def jaksot(alku, loppu, kk=3):
    a = alku
    while a < loppu:
        m = a.month - 1 + kk
        b = min(loppu, dt.date(a.year + m // 12, m % 12 + 1, 1))
        yield a, b
        a = b


def sivut(polku, params):
    """Kaikki sivut (offset 200:n välein)."""
    out, offset = [], 0
    while True:
        p = dict(params)
        if offset:
            p["offset"] = offset
        d = hae(polku, p)
        if not d:
            return out, False
        out.extend(d.get("outages", []))
        if not d.get("next_offset"):
            return out, True
        offset = d["next_offset"]
        time.sleep(2.5)  # proxyn IP-raja 30 / 60 s (aci-entsoe-proxy 0.3.0)


def tunneittain(alku_iso, loppu_iso):
    a = dt.datetime.fromisoformat(alku_iso.replace("Z", "+00:00")).replace(minute=0, second=0, microsecond=0)
    b = dt.datetime.fromisoformat(loppu_iso.replace("Z", "+00:00"))
    while a < b:
        yield a.strftime("%Y-%m-%dT%H")
        a += dt.timedelta(hours=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alku", default="2025-10-01")
    ap.add_argument("--loppu", default=None, help="oletus: tänään + 21 pv")
    ap.add_argument("--out", default="data/itameri/katkot-2025-2027.json")
    a = ap.parse_args()
    alku = dt.date.fromisoformat(a.alku)
    loppu = dt.date.fromisoformat(a.loppu) if a.loppu else dt.date.today() + dt.timedelta(days=21)

    tuotanto, siirto, puutteet = {}, {}, []
    for x, y in jaksot(alku, loppu):
        ps = {"periodStart": f"{x}T00:00:00Z", "periodEnd": f"{y}T00:00:00Z"}
        print(f"{x} – {y}", flush=True)
        for z in ALUEET:
            rivit, ok = sivut("generation-unavailability", {"bzn": z, **ps})
            if not ok:
                puutteet.append(f"A80 {z} {x}–{y}")
            for o in rivit:
                tuotanto[(o["document_mrid"], o.get("start"), o.get("end"))] = (z, o)
            time.sleep(2.5)  # proxyn IP-raja 30 / 60 s (aci-entsoe-proxy 0.3.0)
        for s, t in RAJAT:
            for f, g in ((s, t), (t, s)):
                rivit, ok = sivut("transmission-unavailability", {"from": f, "to": g, **ps})
                if not ok:
                    puutteet.append(f"A78 {f}>{g} {x}–{y}")
                for o in rivit:
                    siirto[(o["document_mrid"], f, g, o.get("start"))] = (f"{f}>{g}", o)
                time.sleep(2.5)  # proxyn IP-raja 30 / 60 s (aci-entsoe-proxy 0.3.0)

    # Sama dokumentti voi tulla usealta jaksolta: avain (mrid, alku, ...) poistaa
    # kaksoiskappaleet; proxy on jo pitänyt kustakin dokumentista uusimman revision.
    tuotanto_l, siirto_l = list(tuotanto.values()), list(siirto.values())

    t0 = dt.datetime.combine(alku, dt.time()).replace(tzinfo=dt.timezone.utc)
    t1 = dt.datetime.combine(loppu, dt.time()).replace(tzinfo=dt.timezone.utc)
    tunnit = list(tunneittain(t0.isoformat(), t1.isoformat()))
    ix = {h: i for i, h in enumerate(tunnit)}

    # Tuotanto: yksikkö x tunti -> suurin poissa oleva teho, sitten summa alueittain.
    yks = {}
    for z, o in tuotanto_l:
        u = o.get("production_unit") or {}
        nom = u.get("nominal_mw")
        if nom is None:
            continue
        avain = (z, u.get("unit_mrid") or u.get("mrid") or u.get("unit_name"))
        for seg in o.get("available", []):
            if seg.get("available_mw") is None or not seg.get("start") or not seg.get("end"):
                continue
            poissa = max(0.0, nom - seg["available_mw"])
            for h in tunneittain(seg["start"], seg["end"]):
                if h not in ix:
                    continue
                r = yks.setdefault(avain, {})
                prev = r.get(h)
                if prev is None or poissa > prev[0]:
                    r[h] = (poissa, o.get("business_type") == "A54")
    poissa = {z: [0.0] * len(tunnit) for z in ALUEET}
    poissa_a54 = {z: [0.0] * len(tunnit) for z in ALUEET}
    for (z, _), r in yks.items():
        for h, (v, suunnittelematon) in r.items():
            poissa[z][ix[h]] += v
            if suunnittelematon:
                poissa_a54[z][ix[h]] += v

    # Siirto: suunta x tunti -> pienin ilmoitettu jäljellä oleva kapasiteetti.
    kap = {}
    for lab, o in siirto_l:
        for seg in o.get("available", []):
            if seg.get("available_mw") is None or not seg.get("start") or not seg.get("end"):
                continue
            for h in tunneittain(seg["start"], seg["end"]):
                if h not in ix:
                    continue
                r = kap.setdefault(lab, [None] * len(tunnit))
                v = seg["available_mw"]
                if r[ix[h]] is None or v < r[ix[h]]:
                    r[ix[h]] = v

    tapahtumat = []
    for z, o in tuotanto_l:
        if z in TAPAHTUMAT_POIS:
            continue
        u = o.get("production_unit") or {}
        tapahtumat.append({"laji": "tuotanto", "alue": z, "yksikko": u.get("unit_name"),
                           "laitos": u.get("name"), "tyyppi": u.get("psr_type"),
                           "nimellis_mw": u.get("nominal_mw"), "alku": o.get("start"),
                           "loppu": o.get("end"), "suunniteltu": o.get("planned"),
                           "jaljella_mw": [s.get("available_mw") for s in o.get("available", [])][:3],
                           "revisio": o.get("revision"), "mrid": o.get("document_mrid")})
    for lab, o in siirto_l:
        tapahtumat.append({"laji": "siirto", "suunta": lab,
                           "kohteet": [x.get("name") for x in o.get("assets", [])][:6],
                           "alku": o.get("start"), "loppu": o.get("end"),
                           "suunniteltu": o.get("planned"),
                           "jaljella_mw": [s.get("available_mw") for s in o.get("available", [])][:3],
                           "revisio": o.get("revision"), "mrid": o.get("document_mrid")})
    tapahtumat.sort(key=lambda e: (e["alku"] or "", e.get("alue") or e.get("suunta") or ""))

    out = {
        "lahde": "ENTSO-E Transparency Platform (A80 tuotantoyksiköt >= 100 MW, A78 siirtoverkko) "
                 "aci-entsoe-proxyn kautta",
        "aikavyohyke": "UTC, tunnin alku",
        "paivitetty": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "puutteet": puutteet,
        "tunnit": tunnit,
        "tuotanto_poissa_mw": {z: [round(v) for v in poissa[z]] for z in ALUEET},
        "tuotanto_poissa_suunnittelematon_mw": {z: [round(v) for v in poissa_a54[z]] for z in ALUEET},
        "siirto_kaytettavissa_mw": {k: [None if v is None else round(v) for v in vs] for k, vs in sorted(kap.items())},
        "tapahtumat": tapahtumat,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(tunnit)} tuntia, {len(tuotanto_l)} tuotantokatkoa, {len(siirto_l)} siirtokatkoa, "
          f"puutteita {len(puutteet)}", flush=True)


if __name__ == "__main__":
    main()
