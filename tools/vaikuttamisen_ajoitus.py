"""Milloin vaikuttamismerkintä tuli julki suhteessa eduskunnan päätökseen?

Kuvaileva laskenta, EI ennuste eikä Q-kysymys: aineisto oli nähty ennen kuin
luokat määriteltiin (1.1.2027). Ei kuulu tulostauluun.

YKSIKKÖ
  Hanketunnuksellinen vaikuttamismerkintä (toimintailmoituksen aihe, joka
  viittaa hankkeeseen tunnuksella). Yhdessä toimintailmoituksessa voi olla
  monta merkintää. Ei siis ilmoitus, ei yhteydenotto.

AIKA
  julki      known_at = toimintailmoituksen päivä
  esitys     vanhin 'Eduskuntakäsittelyn vireilletulo'
  päätös     eduskunnan vastaus (chains(): vanhin; voi olla myös hylkäävä)
Yhteydenoton päivää ei tunneta. Laskenta ei kerro, tapahtuiko se ennen
päätöstä, vain milloin siitä sai tiedon.

LUOKAT (ensimmäinen täyttyvä)
  paatos_ennen_jaksoa  päätös ennen raportointijakson alkua -> ei nimittäjään
  paatoksen_jalkeen    päätös <= julki
  kasittelyn_aikana    esitys <= julki, ei päätöstä siihen mennessä
  ennen_esitysta       esitys > julki

TÄYDENNYS
  --taydennys (voi toistaa) tuo käsittelyt niille esityksille, joiden
  eduskuntahaku epäonnistui merkintäsnapshotissa; ensimmäinen osuma voittaa.
  Seuraava snapshot yksin EI riitä: se ei hae jo päättyneitä esityksiä, joten
  puolikas täydennys aliarvioi päätöksen jälkeisten osuuden (26,2 % vs 29,3 %). Hanke -> HE -liitos
  tulee aina merkintäsnapshotista. Snapshotteja ei muokata.

Käyttö:
  python3 tools/vaikuttamisen_ajoitus.py --merkinnat snapshots/2026-12.json \
      --taydennys snapshots/2027-01.json \
      --taydennys data/vaikuttamisen-ajoitus/taydennys-2027-01-01.json \
      --out data/vaikuttamisen-ajoitus/2026-1.json
Vain vakiokirjasto.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from decision_chain import chains, he_key  # noqa: E402

VIREILLE = "Eduskuntakäsittelyn vireilletulo"
NIMITTAJA = ("ennen_esitysta", "kasittelyn_aikana", "paatoksen_jalkeen")


def luokka(julki: str, esitys: str, paatos: str | None, jakso_alku: str) -> str:
    if paatos and paatos < jakso_alku:
        return "paatos_ennen_jaksoa"
    if paatos and paatos <= julki:
        return "paatoksen_jalkeen"
    return "kasittelyn_aikana" if esitys <= julki else "ennen_esitysta"


def kasittelyt(events: list[dict]) -> dict[str, dict]:
    """HE -> {esitys, paatos}. Vain esitykset, joiden vireilletulopäivä tunnetaan."""
    ed = [e for e in events if e.get("source") == "Eduskunta"]
    esitys: dict[str, str] = {}
    for e in ed:
        p = e.get("parameters") or {}
        k = he_key(p.get("eduskuntatunnus") or "")
        if k and p.get("vaihe") == VIREILLE and e.get("occurred_at"):
            d = e["occurred_at"][:10]
            esitys[k] = min(d, esitys.get(k, d))
    ch = chains(ed)
    return {k: {"esitys": d, "paatos": ch[k]["eduskunta_vastaus"]} for k, d in esitys.items()}


def laske(snap: dict, taydennykset: list[dict] | None = None) -> dict:
    ev = snap["events"]
    tunnus_he: dict[str, set] = {}
    for e in ev:
        p = e.get("parameters") or {}
        if e.get("source") == "Hankeikkuna":
            for h in p.get("heNumerot") or []:
                if isinstance(h, str) and he_key(h):
                    tunnus_he.setdefault(p["tunnus"], set()).add(he_key(h))
    kas = kasittelyt(ev)
    lisa: dict[str, dict] = {}
    for t in taydennykset or []:
        lisa = {**kasittelyt(t["events"]), **lisa}
    pois: Counter = Counter()
    rivit, taydennetty = [], 0
    av = [e for e in ev if e.get("source") == "Avoimuusrekisteri"]
    for e in av:
        p = e["parameters"]
        hes = tunnus_he.get(p["tunnus"], set())
        if not e.get("known_at"):
            pois["ilmoituspaiva_puuttuu"] += 1
        elif not hes:
            pois["ei_esitysnumeroa"] += 1
        elif len(hes) > 1:
            pois["useita_esityksia"] += 1      # ei arvata, kumpaa tarkoitettiin
        else:
            he = next(iter(hes))
            k = kas.get(he)
            if k is None and he in lisa:
                k, taydennetty = lisa[he], taydennetty + 1
            if k is None:
                pois["kasittely_puuttuu"] += 1
                continue
            julki = e["known_at"][:10]
            rivit.append({"he": he, "tunnus": p["tunnus"], "hanke": p.get("hanke_nimi"),
                          "ilmoittaja": p.get("ilmoittaja"), "ilmoitus": p.get("diaarinumero"),
                          "julki": julki, **k,
                          "luokka": luokka(julki, k["esitys"], k["paatos"], p["kausi"]["alku"])})
    n = Counter(r["luokka"] for r in rivit)
    N = sum(n[x] for x in NIMITTAJA)
    jalk = [r for r in rivit if r["luokka"] == "paatoksen_jalkeen"]
    mukana = [r for r in rivit if r["luokka"] in NIMITTAJA]
    puuttuu = pois["kasittely_puuttuu"]
    viive = [(date.fromisoformat(r["julki"]) - date.fromisoformat(r["paatos"])).days for r in jalk]
    parit = {(r["ilmoittaja"], r["tunnus"]): r["luokka"] for r in mukana}
    per_he = []
    for he in sorted({r["he"] for r in jalk}):
        rs = [r for r in mukana if r["he"] == he]
        j = [r for r in rs if r["luokka"] == "paatoksen_jalkeen"]
        per_he.append({"he": he, "hanke": rs[0]["hanke"], "esitys": rs[0]["esitys"], "paatos": rs[0]["paatos"],
                       "merkintoja": len(rs), "paatoksen_jalkeen": len(j),
                       "ilmoittajia": len({r["ilmoittaja"] for r in rs})})
    per_he.sort(key=lambda r: (-r["paatoksen_jalkeen"], r["he"]))

    def osuus(a, b):
        return round(100 * a / b, 1) if b else None
    return {
        "merkintoja": len(av),
        "toimintailmoituksia": len({e["parameters"].get("diaarinumero") for e in av}),
        "ilmoittajia": len({e["parameters"].get("ilmoittaja") for e in av}),
        "julki_ensimmainen": min((e["known_at"][:10] for e in av if e.get("known_at")), default=None),
        "julki_viimeinen": max((e["known_at"][:10] for e in av if e.get("known_at")), default=None),
        "myohassa": sum(bool(e["parameters"].get("myohassa")) for e in av),
        "pois": dict(pois), "paatos_ennen_jaksoa": n["paatos_ennen_jaksoa"],
        "taydennetty": taydennetty, "nimittaja": N,
        "luokat": {x: {"n": n[x], "pros": osuus(n[x], N)} for x in NIMITTAJA},
        "esityksia": {x: len({r["he"] for r in rivit if r["luokka"] == x}) for x in NIMITTAJA},
        # Jos kaikki puuttuvat olisivat / eivät olisi päätöksen jälkeisiä.
        "raja_pros": [osuus(len(jalk), N + puuttuu), osuus(len(jalk) + puuttuu, N + puuttuu)],
        "viive_paatoksesta_vrk": {"mediaani": statistics.median(viive), "min": min(viive),
                                  "max": max(viive)} if viive else None,
        "herkkyys_ilmoittaja_hanke_parit": {
            "n": len(parit), "pros": osuus(sum(v == "paatoksen_jalkeen" for v in parit.values()), len(parit))},
        "esitykset_paatoksen_jalkeen": per_he,
    }


def _lue(p: str) -> tuple[dict, dict]:
    raw = Path(p).read_bytes()
    return json.loads(raw), {"tiedosto": p, "sha256": hashlib.sha256(raw).hexdigest()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--merkinnat", required=True)
    ap.add_argument("--taydennys", action="append", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    snap, l1 = _lue(a.merkinnat)
    tay = [_lue(p) for p in a.taydennys]
    out = {"_schema": "aci/vaikuttamisen-ajoitus/v0.1",
           "_luonne": "kuvaileva, jälkikäteen määritelty; ei ennakkorekisteröity",
           "lahteet": {"merkinnat": l1, "taydennykset": [l for _, l in tay]},
           "ilman_taydennysta": laske(snap)}
    if tay:
        out["taydennetty"] = laske(snap, [t for t, _ in tay])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
