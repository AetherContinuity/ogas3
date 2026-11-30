"""Q-009 kattavuuskoe ENNEN ennakkokirjauksen lukitusta.

Selvittää eduskunnan avoimen datan rakenteen: mitkä taulut ovat olemassa, montako riviä
niissä on ja miltä vuosilta täysistuntojen pöytäkirjoja ja puheenvuoroja on saatavilla.
EI hae eikä laske mitään sisältöfraaseja (sokkous tulokselle säilyy).

Vain vakiokirjasto. Tuotos: data/q009/kattavuus.json + kattavuus.txt
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter

API = "https://avoindata.eduskunta.fi/api/v1"
UA = "Mozilla/5.0 (ogas3 q009_kattavuus)"
OUT = "data/q009"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    os.makedirs(OUT, exist_ok=True)
    tulos = {"api": API, "taulut": {}, "huomiot": []}
    lines = []
    try:
        taulut = get(f"{API}/tables/")
    except Exception as e:  # noqa: BLE001
        lines.append(f"VIRHE taululistassa: {e}")
        taulut = []
    lines.append(f"taulut: {taulut}")
    for t in taulut if isinstance(taulut, list) else []:
        try:
            c = get(f"{API}/tables/{t}/rows?page=0&perPage=1")
            cols = c.get("columnNames")
            n = c.get("rowCount")
            tulos["taulut"][t] = {"sarakkeet": cols, "rivit": n}
            lines.append(f"{t}: rivit={n} sarakkeet={cols}")
        except Exception as e:  # noqa: BLE001
            lines.append(f"{t}: VIRHE {e}")

    # Puheenvuoro- ja istuntotaulujen vuosijakauma (metatieto, ei sisältöä)
    for t, meta in tulos["taulut"].items():
        cols = meta.get("sarakkeet") or []
        if not re.search(r"Puheenvuoro|Istunto|VaskiData", t):
            continue
        pvm_cols = [c for c in cols if re.search(r"(pvm|Pvm|Date|date|Aika|aika|Vuosi|vuosi|Created|Imported)", c)]
        lines.append(f"\n{t}: aikasarakkeet {pvm_cols}")
        if not pvm_cols or (meta.get("rivit") or 0) == 0:
            continue
        # otos: sivuja tasaisesti läpi rivimäärästä, 100 riviä/sivu, enintään 60 sivua
        n = meta["rivit"]
        per = 100
        sivuja = max(1, n // per)
        askel = max(1, sivuja // 60)
        vuodet = Counter()
        tyypit = Counter()
        for p in range(0, sivuja + 1, askel):
            try:
                c = get(f"{API}/tables/{t}/rows?page={p}&perPage={per}")
            except Exception as e:  # noqa: BLE001
                lines.append(f"  sivu {p}: VIRHE {e}")
                continue
            cn = c.get("columnNames") or cols
            for row in c.get("rowData", []):
                d = dict(zip(cn, row))
                for pc in pvm_cols:
                    v = str(d.get(pc) or "")
                    m = re.search(r"(19|20)\d\d", v)
                    if m:
                        vuodet[m.group(0)] += 1
                        break
                if t == "VaskiData":
                    x = str(d.get("XmlData") or d.get("XmlDataFi") or "")[:3000]
                    m = re.search(r'AsiakirjatyyppiNimi[^>]*>([^<]{2,60})<', x) or re.search(r'<(?:\w+:)?AsiakirjatyyppiKoodi[^>]*>([^<]{1,20})<', x)
                    if m:
                        tyypit[m.group(1).strip()] += 1
        meta["vuosijakauma_otos"] = dict(sorted(vuodet.items()))
        meta["otos_sivuaskel"] = askel
        lines.append(f"  vuosijakauma (otos, joka {askel}. sivu): {dict(sorted(vuodet.items()))}")
        if tyypit:
            meta["asiakirjatyypit_otos"] = dict(tyypit.most_common(25))
            lines.append(f"  asiakirjatyypit (otos): {dict(tyypit.most_common(25))}")

    json.dump(tulos, open(f"{OUT}/kattavuus.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(f"{OUT}/kattavuus.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
