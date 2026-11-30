"""Q-009 kattavuuskoe ENNEN ennakkokirjauksen lukitusta.

Lähde: ParlamenttiSampo (Aalto/SeCo), SPARQL https://ldf.fi/semparl/sparql.
Selvittää vain rakenteen: puheluokan, sen ominaisuudet ja puheiden määrän vuosittain.
EI hae eikä laske sisältöfraaseja (sokkous tulokselle säilyy).

Vain vakiokirjasto. Tuotos: data/q009/kattavuus.json + kattavuus.txt
"""
import json
import os
import sys
import urllib.parse
import urllib.request

EP = "https://ldf.fi/semparl/sparql"
UA = "Mozilla/5.0 (ogas3 q009_kattavuus)"
OUT = "data/q009"


def q(sparql, timeout=180):
    data = urllib.parse.urlencode({"query": sparql}).encode()
    req = urllib.request.Request(EP, data=data, headers={
        "User-Agent": UA, "Accept": "application/sparql-results+json",
        "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        j = json.loads(r.read().decode("utf-8"))
    return [{k: v["value"] for k, v in b.items()} for b in j["results"]["bindings"]]


def main():
    os.makedirs(OUT, exist_ok=True)
    res, lines = {}, []

    def log(s):
        lines.append(s)
        print(s, flush=True)

    try:
        cls = q("SELECT ?c (COUNT(?s) AS ?n) WHERE { ?s a ?c } GROUP BY ?c ORDER BY DESC(?n) LIMIT 30")
        res["luokat"] = cls
        log("luokat: " + "; ".join(f"{r['c']}={r['n']}" for r in cls))
    except Exception as e:  # noqa: BLE001
        log(f"VIRHE luokat: {e}")
        cls = []

    speech = next((r["c"] for r in cls if r["c"].lower().endswith("speech")), None)
    res["puheluokka"] = speech
    log(f"puheluokka: {speech}")
    if not speech:
        json.dump(res, open(f"{OUT}/kattavuus.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(f"{OUT}/kattavuus.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
        return 1

    # Ominaisuudet yhdestä esimerkkipuheesta (arvot katkaistu, sisältö ei tulostu)
    props = q(f"SELECT ?p (SAMPLE(DATATYPE(?o)) AS ?dt) (SAMPLE(STRLEN(STR(?o))) AS ?len) WHERE {{ "
              f"{{ SELECT ?s WHERE {{ ?s a <{speech}> }} LIMIT 1 }} ?s ?p ?o }} GROUP BY ?p")
    res["ominaisuudet"] = props
    log("ominaisuudet: " + "; ".join(f"{r['p']} [{r.get('dt','')}] len={r.get('len','')}" for r in props))

    # Päivämääräominaisuus: xsd:date / dateTime
    datep = next((r["p"] for r in props if r.get("dt", "").endswith(("#date", "#dateTime"))), None)
    res["paivamaaraominaisuus"] = datep
    log(f"päivämääräominaisuus: {datep}")
    if datep:
        per = q(f"SELECT ?y (COUNT(?s) AS ?n) WHERE {{ ?s a <{speech}> ; <{datep}> ?d . "
                f"BIND(YEAR(?d) AS ?y) FILTER(?y >= 1995) }} GROUP BY ?y ORDER BY ?y", timeout=300)
        res["puheet_vuosittain"] = {r["y"]: int(r["n"]) for r in per}
        log("puheet vuosittain (1995–): " + json.dumps(res["puheet_vuosittain"]))

    json.dump(res, open(f"{OUT}/kattavuus.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(f"{OUT}/kattavuus.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
