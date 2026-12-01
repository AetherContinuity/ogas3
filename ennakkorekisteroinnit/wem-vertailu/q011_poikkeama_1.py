"""Q-011 poikkeama 1: S6 = w168.epp_v3 (d−1). Ks. poikkeama_1.md. Lukittua q011.py:tä ei muuteta.

  python3 ennakkorekisteroinnit/wem-vertailu/q011_poikkeama_1.py --tallenne ... --l1 ... --out .../q011_poikkeama_1.json
  python3 ennakkorekisteroinnit/wem-vertailu/q011_poikkeama_1.py --testi
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q011  # noqa: E402  lukittu


def aja(tall: dict, l1: dict) -> dict:
    out = {"id": "Q-011 poikkeama 1", "huom": "H1 pätee vain lukitun q011.py:n ajosta"}
    for nimi, viive in (("viive1", 1), ("samanaikainen", 0)):
        q011.MITTARIT.pop("S6", None)
        perus, _ = q011.rivit(tall, l1, viive)
        q011.MITTARIT["S6"] = ("w168", "epp_v3", 1)
        try:
            R, hyl = q011.rivit(tall, l1, viive)
        finally:
            q011.MITTARIT.pop("S6", None)
        q011.MITTARIT["S6"] = ("w168", "epp_v3", 1)
        try:
            koko = q011.analyysi(R)
            puhdas = q011.analyysi([r for r in R if r["d"] >= q011.PUHDAS_ALKU])
        finally:
            q011.MITTARIT.pop("S6", None)
        out[nimi] = {
            "n_ilman_S6": len(perus), "n_S6": len(R), "hylatty_S6_puuttuu": len(perus) - len(R),
            "hylatyt": hyl,
            "S6": {"koko": {"auc": koko["auc"]["S6"], "lv95": koko["lv95_auc"]["S6"],
                            "ero_B": koko["ero_B"]["S6"], "lv95_ero_B": koko["lv95_ero_B"]["S6"],
                            "n": koko["n"], "n_pos": koko["n_pos"]},
                   "puhdas": {"auc": puhdas["auc"]["S6"], "lv95": puhdas["lv95_auc"]["S6"],
                              "ero_B": puhdas["ero_B"]["S6"], "lv95_ero_B": puhdas["lv95_ero_B"]["S6"],
                              "n": puhdas["n"], "n_pos": puhdas["n_pos"]}},
        }
    return out


def testi() -> int:
    t, l = q011.synteettinen(1, 0.9)
    for k, v in t["paivat"].items():
        v["w168"]["epp_v3"] = v["w168"]["sp_depth"]           # S6 kantaa saman signaalin
    t["paivat"][sorted(t["paivat"])[10]]["w168"]["epp_v3"] = None  # yksi puuttuva
    r = aja(t, l)
    s6 = r["viive1"]["S6"]["koko"]
    assert s6["auc"] > 0.85, s6
    assert r["viive1"]["hylatty_S6_puuttuu"] == 1, r["viive1"]
    assert "S6" not in q011.MITTARIT
    print("testi ok:", s6["auc"], r["viive1"]["hylatty_S6_puuttuu"])
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tallenne"); ap.add_argument("--l1"); ap.add_argument("--out")
    ap.add_argument("--testi", action="store_true")
    a = ap.parse_args()
    if a.testi:
        return testi()
    tulos = aja(json.load(open(a.tallenne, encoding="utf-8")), json.load(open(a.l1, encoding="utf-8")))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(tulos, f, ensure_ascii=False, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
