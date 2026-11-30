"""Baltic Transparency Dashboard (AST, Elering, Litgrid) -> data/btd/.

BTD estää Cloudflare-workerin pyynnöt (aci-baltic-proxy ?btd= palauttaa 403,
30.11.2026), joten haku tehdään Actionsista. Raakavastaus tallennetaan
sellaisenaan (JSON), yksi tiedosto per raportti ja jakso. Ei analyysia.

Parametrit baltic-py-kirjaston dokumentaation mukaan: id, start_date,
end_date (yyyy-MM-ddTHH:mm, ilman vyöhykettä, loppu ei sisälly),
output_time_zone. Ensimmäinen ajo tarkistaa ne: jos BTD palauttaa virheen,
vastauksen alku kirjoitetaan lokiin ja tiedostoon *_virhe.txt.

Data: kantaverkkoyhtiöiden läpinäkyvyysjulkaisu, käytetään lähde mainiten
(päätös 30.11.2026). Vain vakiokirjasto.
"""
import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api-baltic.transparency-dashboard.eu/api/v1/export"
UA = "Mozilla/5.0 (ogas3 btd; research; aethercontinuity.org)"


def hae(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, r.read(), url
        except urllib.error.HTTPError as e:
            return e.code, e.read(), url
        except Exception as e:  # noqa: BLE001
            print(f"  yritys {i + 1}: {type(e).__name__}: {e}", flush=True)
            time.sleep(10 * (i + 1))
    return None, b"", url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raportit", required=True, help="pilkuin, esim. imbalance_prices,neutrality_component")
    ap.add_argument("--alku", required=True, help="YYYY-MM-DD")
    ap.add_argument("--loppu", required=True, help="YYYY-MM-DD, ei sisälly")
    ap.add_argument("--out", default="data/btd")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for rid in [r.strip() for r in a.raportit.split(",") if r.strip()]:
        params = {"id": rid, "start_date": f"{a.alku}T00:00", "end_date": f"{a.loppu}T00:00",
                  "output_time_zone": "UTC"}
        status, body, url = hae(params)
        nimi = os.path.join(a.out, f"{rid}_{a.alku}_{a.loppu}")
        print(f"{rid}: HTTP {status}, {len(body)} tavua, {url}", flush=True)
        try:
            data = json.loads(body)
            ok = status == 200
        except ValueError:
            data, ok = None, False
        if ok:
            with open(nimi + ".json", "w") as f:
                json.dump({"lahde": "Baltic Transparency Dashboard (AST, Elering, Litgrid)",
                           "url": url, "data": data}, f, ensure_ascii=False)
        else:
            txt = body[:2000].decode("utf-8", "replace")
            print(txt[:500], flush=True)
            with open(nimi + "_virhe.txt", "w") as f:
                f.write(f"HTTP {status}\n{url}\n\n{txt}")
        time.sleep(2)


if __name__ == "__main__":
    main()
