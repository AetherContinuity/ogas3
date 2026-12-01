"""Itämeren rengas: tunnittainen lämpötila kulutuskeskuksissa.

Tarkoitus: lämmityskuorman selittäjä hinta-, virta- ja tuotantodatalle. Ei analyysia,
ei keskiarvoja asemien yli.

Asemat ja lähteet:
  FI  Helsinki Kaisaniemi (fmisid 100971), Jyväskylä lentoasema (101339),
      Oulu lentoasema (101786), Sodankylä Tähtelä (101932),
      Kuopio Savilahti (101586), Rovaniemi rautatieasema (101928). Kaksi viimeistä lisätty
      1.12.2026 WEM-tallenteen lämpötilasyötteen tarkistukseen: lähimmät FMI-asemat
      Open-Meteon pisteille 62,89/27,68 ja 66,50/25,73.
      Ilmatieteen laitos avoin data, WFS fmi::observations::weather::hourly::simple,
      TA_PT1H_AVG (tunnin keskiarvo). CC BY 4.0.
  SE3 Stockholm-Observatoriekullen A (98230), SMHI metobs parametri 1
      (hetkellinen, kerran tunnissa). CC BY 4.0.
  EE/LV/LT Tallinna, Riika, Vilna: Open-Meteo archive, temperature_2m (ERA5/ERA5T-
      reanalyysi, hetkellinen). CC BY 4.0. Reanalyysi, ei asemahavainto; viive ~5 pv.

Aikaleima: UTC "YYYY-MM-DDTHH" = tunnin alku. FMI:n tunnin keskiarvo, jonka aikaleima on
tunnin loppu, siirretään tunnin alkuun. Hetkelliset arvot (SMHI, Open-Meteo) pidetään
omalla tasatunnillaan. Ero on ≤ 1 h eikä vaikuta lämmityskuorman tarkasteluun, mutta
se on kirjattu tiedoston `lahteet`-kenttään.

Open-Meteon viimeiset ~5 päivää ovat malliarviota ennen ERA5T:tä; ne korvautuvat
seuraavalla ajolla, koska Open-Meteo haetaan aina koko jaksolta. Tulevat tunnit pudotetaan.

Inkrementaalinen: FMI ja SMHI haetaan 14 viimeistä päivää uudelleen, Open-Meteo koko jakso
(yksi kutsu per asema). Ensimmäisellä ajolla SMHI:n vanhempi osa haetaan corrected-archive-
CSV:stä. Vain vakiokirjasto. Ajetaan GitHub Actionsissa (työtilasta ei verkkoyhteyttä).
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = "ogas3-itameri-lampotila (github.com/AetherContinuity/ogas3)"

FMI = {"Helsinki": 100971, "Jyvaskyla": 137208, "Oulu": 101786, "Sodankyla": 101932,
       "Kuopio": 101586, "Rovaniemi": 101928}
SMHI = {"Tukholma": 98230}
OPENMETEO = {"Tallinna": (59.437, 24.754), "Riika": (56.949, 24.106), "Vilna": (54.687, 25.280)}

LAHTEET = {
    **{k: f"FMI fmisid {v}, TA_PT1H_AVG, tunnin keskiarvo" for k, v in FMI.items()},
    **{k: f"SMHI metobs station {v}, parametri 1, hetkellinen" for k, v in SMHI.items()},
    **{k: f"Open-Meteo archive {v[0]},{v[1]}, temperature_2m (ERA5), hetkellinen" for k, v in OPENMETEO.items()},
}


def get(url, yritykset=5):
    for i in range(yritykset):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            runko = e.read()[:300].decode("utf-8", "replace")
            print(f"  yritys {i + 1}: HTTP {e.code} {runko}", flush=True)
            if e.code in (400, 404):
                return None
        except OSError as e:
            print(f"  yritys {i + 1}: {e}", flush=True)
        time.sleep(10 * (i + 1))
    print(f"  EPÄONNISTUI: {url}", flush=True)
    return None


def tunti(t):
    return t.strftime("%Y-%m-%dT%H")


def jasenna_fmi(xml_bytes):
    """BsWfsElement: Time (tunnin loppu), ParameterValue. Palauttaa {tunnin alku: °C}."""
    ns = {"BsWfs": "http://xml.fmi.fi/schema/wfs/2.0"}
    out = {}
    for el in ET.fromstring(xml_bytes).iter("{http://xml.fmi.fi/schema/wfs/2.0}BsWfsElement"):
        t = el.findtext("BsWfs:Time", namespaces=ns)
        v = el.findtext("BsWfs:ParameterValue", namespaces=ns)
        if not t or v in (None, "", "NaN"):
            continue
        loppu = dt.datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ")
        out[tunti(loppu - dt.timedelta(hours=1))] = round(float(v), 1)
    return out


def hae_fmi(fmisid, alku, loppu):
    out = {}
    a = dt.datetime.combine(alku, dt.time())
    b = dt.datetime.combine(loppu, dt.time())
    while a < b:
        c = min(b, a + dt.timedelta(days=7))
        q = {
            "service": "WFS", "version": "2.0.0", "request": "getFeature",
            "storedquery_id": "fmi::observations::weather::hourly::simple",
            "fmisid": fmisid, "parameters": "TA_PT1H_AVG",
            # +1 h: viimeisen tunnin keskiarvo leimataan tunnin loppuun.
            "starttime": (a + dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endtime": c.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        x = get("https://opendata.fmi.fi/wfs?" + urllib.parse.urlencode(q))
        if x:
            out.update(jasenna_fmi(x))
        a = c
        time.sleep(0.5)
    return out


def jasenna_smhi_json(b):
    out = {}
    for r in json.loads(b).get("value") or []:
        if r.get("value") in (None, ""):
            continue
        t = dt.datetime.fromtimestamp(r["date"] / 1000, dt.timezone.utc).replace(tzinfo=None)
        if t.minute == 0:
            out[tunti(t)] = round(float(r["value"]), 1)
    return out


def jasenna_smhi_csv(b, alku):
    """corrected-archive: otsakerivejä, sitten 'Datum;Tid (UTC);Lufttemperatur;Kvalitet'."""
    out = {}
    teksti = b.decode("utf-8", "replace")
    for rivi in csv.reader(io.StringIO(teksti), delimiter=";"):
        if len(rivi) < 3 or len(rivi[0]) != 10 or rivi[0][4] != "-":
            continue
        try:
            t = dt.datetime.strptime(f"{rivi[0]} {rivi[1]}", "%Y-%m-%d %H:%M:%S")
            v = float(rivi[2])
        except ValueError:
            continue
        if t.date() >= alku and t.minute == 0:
            out[tunti(t)] = round(v, 1)
    return out


def hae_smhi(asema, alku, tarvitaan_arkisto):
    pohja = f"https://opendata-download-metobs.smhi.se/api/version/1.0/parameter/1/station/{asema}/period"
    out = {}
    if tarvitaan_arkisto:
        x = get(f"{pohja}/corrected-archive/data.csv")
        if x:
            out.update(jasenna_smhi_csv(x, alku))
    x = get(f"{pohja}/latest-months/data.json")
    if x:
        out.update(jasenna_smhi_json(x))
    return out


def hae_openmeteo(lat, lon, alku, loppu):
    q = {
        "latitude": lat, "longitude": lon, "hourly": "temperature_2m", "timezone": "UTC",
        "start_date": alku.isoformat(), "end_date": (loppu - dt.timedelta(days=1)).isoformat(),
    }
    x = get("https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode(q))
    if not x:
        return {}
    h = json.loads(x).get("hourly", {})
    nyt = tunti(dt.datetime.now(dt.timezone.utc).replace(tzinfo=None))
    # Archive palauttaa myös tulevia tunteja (ennuste); ne pois.
    return {t[:13]: v for t, v in zip(h.get("time", []), h.get("temperature_2m", []))
            if v is not None and t[:13] <= nyt}


def asemat(hakusana):
    """Tulostaa FMI:n asemat, joiden fmisid on hakusana tai joiden nimessä on hakusana."""
    q = {"service": "WFS", "version": "2.0.0", "request": "getFeature",
         "storedquery_id": "fmi::ef::stations"}
    x = get("https://opendata.fmi.fi/wfs?" + urllib.parse.urlencode(q))
    gml = "{http://www.opengis.net/gml/3.2}"
    for el in ET.fromstring(x).iter():
        if not el.tag.endswith("EnvironmentalMonitoringFacility"):
            continue
        fmisid = el.findtext(f"{gml}identifier")
        nimet = [n.text for n in el.findall(f"{gml}name")]
        if hakusana == fmisid or any(hakusana.lower() in (n or "").lower() for n in nimet):
            print("ASEMA", fmisid, nimet, flush=True)


def testi():
    fmi = b"""<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0"
      xmlns:BsWfs="http://xml.fmi.fi/schema/wfs/2.0"><wfs:member><BsWfs:BsWfsElement>
      <BsWfs:Time>2026-11-30T01:00:00Z</BsWfs:Time><BsWfs:ParameterName>TA_PT1H_AVG</BsWfs:ParameterName>
      <BsWfs:ParameterValue>-12.34</BsWfs:ParameterValue></BsWfs:BsWfsElement></wfs:member>
      <wfs:member><BsWfs:BsWfsElement><BsWfs:Time>2026-11-30T02:00:00Z</BsWfs:Time>
      <BsWfs:ParameterValue>NaN</BsWfs:ParameterValue></BsWfs:BsWfsElement></wfs:member></wfs:FeatureCollection>"""
    assert jasenna_fmi(fmi) == {"2026-11-30T00": -12.3}, jasenna_fmi(fmi)
    sj = json.dumps({"value": [{"date": 1764464400000, "value": "-3.1", "quality": "G"},
                               {"date": 1764466200000, "value": "-3.0", "quality": "G"}]}).encode()
    assert jasenna_smhi_json(sj) == {"2025-11-30T01": -3.1}, jasenna_smhi_json(sj)
    sc = "Stationsnamn;Klimatnummer\nStockholm;98230\n\nDatum;Tid (UTC);Lufttemperatur;Kvalitet\n" \
         "2025-09-30;23:00:00;8.0;G\n2025-10-01;00:00:00;7.5;G;;Tidsutsnitt\n".encode()
    assert jasenna_smhi_csv(sc, dt.date(2025, 10, 1)) == {"2025-10-01T00": 7.5}
    print("testi ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alku", default="2025-10-01")
    ap.add_argument("--loppu", default=None, help="oletus: huominen")
    ap.add_argument("--out", default="data/itameri/lampotila-2025-2027.json")
    ap.add_argument("--testi", action="store_true")
    ap.add_argument("--asemat", default=None, help="listaa FMI-asemat hakusanalla")
    a = ap.parse_args()
    if a.testi:
        return testi()
    if a.asemat:
        return asemat(a.asemat)
    alku = dt.date.fromisoformat(a.alku)
    loppu = dt.date.fromisoformat(a.loppu) if a.loppu else dt.date.today() + dt.timedelta(days=1)

    vanha = {}
    if os.path.exists(a.out):
        with open(a.out) as f:
            vanha = json.load(f)

    def vanhat(k):
        return {h: v for h, v in zip(vanha.get("tunnit", []), vanha.get("lampotila_c", {}).get(k, [])) if v is not None}

    uusi = {}
    for k, sid in FMI.items():
        v = vanhat(k)
        a0 = max(alku, dt.date.fromisoformat(max(v)[:10]) - dt.timedelta(days=14)) if v else alku
        print(f"FMI {k} {a0} – {loppu}", flush=True)
        uusi[k] = {**v, **hae_fmi(sid, a0, loppu)}
    for k, sid in SMHI.items():
        v = vanhat(k)
        print(f"SMHI {k}", flush=True)
        uusi[k] = {**v, **hae_smhi(sid, alku, not v)}
    for k, (lat, lon) in OPENMETEO.items():
        print(f"Open-Meteo {k}", flush=True)
        uusi[k] = {**vanhat(k), **hae_openmeteo(lat, lon, alku, loppu)}
        time.sleep(1)

    kaikki = [h for d in uusi.values() for h in d]
    if not kaikki:
        raise SystemExit("ei dataa")
    viim = dt.datetime.strptime(max(kaikki), "%Y-%m-%dT%H")
    tunnit, x = [], dt.datetime.combine(alku, dt.time())
    while x <= viim:
        tunnit.append(tunti(x))
        x += dt.timedelta(hours=1)

    out = {
        "lahde": "Ilmatieteen laitos, SMHI, Open-Meteo (ERA5); kaikki CC BY 4.0",
        "aikavyohyke": "UTC, tunnin alku",
        "yksikko": "°C",
        "lahteet": LAHTEET,
        "paivitetty": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "tunnit": tunnit,
        "lampotila_c": {k: [d.get(h) for h in tunnit] for k, d in uusi.items()},
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    tyhjat = []
    for k, r in out["lampotila_c"].items():
        arvot = [v for v in r if v is not None]
        print(f"{k}: {len(arvot)}/{len(r)} h, min {min(arvot, default=None)}", flush=True)
        if not arvot:
            tyhjat.append(k)
    if tyhjat:
        raise SystemExit(f"asemilta ei yhtään arvoa: {tyhjat}")


if __name__ == "__main__":
    main()
