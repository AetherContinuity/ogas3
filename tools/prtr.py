"""PRTR-hiilidioksidi laitoksittain SYKEn PRTR-rajapinnasta (E-PRTR:n Suomen data).

Hakee laitokset nimellä ja niiden CO2 (kokonais, sis. biomassa) ja CO2EXCLBIOMASS -päästöt
kaikilta vuosilta. Biogeeninen = CO2 - CO2EXCLBIOMASS. Vain vakiokirjasto.

Käyttö: python3 tools/prtr.py --out data/prtr --hae Mondi --hae Powerflute --hae "Kuopion Energia"
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASES = ("https://syke-prtr-fastapi-d-cont.azurewebsites.net/api/v1",)
UA = "Mozilla/5.0 (compatible; ACI-OGAS3/1.0; +https://aethercontinuity.org)"


def get(base, path, params):
    q = urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(f"{base}{path}?{q}", headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:500]
    except Exception as e:  # noqa: BLE001
        return None, repr(e)[:500]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--hae", action="append", default=[])
    ap.add_argument("--diag", action="append", default=[], help="laitostunnus: kaikki päästörivit ilman suodatinta")
    a = ap.parse_args(argv)
    out = dict(lahde="SYKE PRTR API (E-PRTR Suomi)", haettu=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), yritykset=[], laitokset={})
    for base in BASES:
        st, meta = get(base, "/prtr-metadata", {})
        out["yritykset"].append(dict(base=base, path="/prtr-metadata", status=st))
        out["metadata"] = meta if st == 200 else str(meta)
        if st != 200:
            continue
        for term in a.hae:
            st, fac = get(base, "/facilities", {"name_search_str": term, "limit": 50})
            out["yritykset"].append(dict(base=base, path="/facilities", hae=term, status=st))
            if st != 200:
                continue
            for f in fac.get("data", []):
                fid = f.get("facilityId") or f.get("facility_id") or f.get("FacilityInspireId")
                if fid in out["laitokset"]:
                    continue
                time.sleep(1.0)
                st2, rel = get(base, "/releases", {"facility_id": fid, "pollutant_code": ["CO2", "CO2EXCLBIOMASS"], "limit": 500})
                rows = rel.get("data", []) if st2 == 200 else []
                byyear = {}
                for r in rows:
                    y = r.get("reportingYear") or r.get("reporting_year")
                    code = r.get("pollutantCode") or r.get("pollutant_code")
                    tot = r.get("totalPollutantQuantityKg") or r.get("total_pollutant_quantity_kg")
                    byyear.setdefault(str(y), {})[code] = tot
                for y, d in byyear.items():
                    if d.get("CO2") is not None and d.get("CO2EXCLBIOMASS") is not None:
                        d["CO2_BIO_kg"] = d["CO2"] - d["CO2EXCLBIOMASS"]
                out["laitokset"][fid] = dict(laitos=f, releases_status=st2, raaka=rows[:5] if rows else rel if st2 != 200 else [], vuosittain=dict(sorted(byyear.items())))
        break
    if a.diag:
        base = BASES[0]
        dg = {}
        st, fac = get(base, "/facilities", {"placename": ["Kuopio"], "limit": 200})
        dg["kuopio_facilities_status"] = st
        dg["kuopio_facilities"] = [dict(id=f.get("facilityId"), nimi=f.get("nameOfFeature"), toiminta=f.get("mainActivityCode"), tila=f.get("status")) for f in (fac.get("data", []) if st == 200 else [])]
        for fid in a.diag:
            time.sleep(1.0)
            st, rel = get(base, "/releases", {"facility_id": fid, "limit": 500})
            rows = rel.get("data", []) if st == 200 else []
            dg[fid] = dict(status=st, n=len(rows), koodit=sorted({(r.get("pollutantCode"), r.get("reportingYear")) for r in rows})[:80])
        time.sleep(1.0)
        st, rel = get(base, "/releases", {"placename": ["Kuopio"], "pollutant_code": ["CO2", "CO2EXCLBIOMASS"], "limit": 500})
        dg["kuopio_co2_status"] = st
        dg["kuopio_co2"] = [dict(id=r.get("facilityId"), nimi=r.get("nameOfFeature"), vuosi=r.get("reportingYear"), koodi=r.get("pollutantCode"), kg=r.get("totalPollutantQuantityKg")) for r in (rel.get("data", []) if st == 200 else [])]
        out["diagnoosi"] = dg
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "tulos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["yritykset"], ensure_ascii=False))


if __name__ == "__main__":
    main()
