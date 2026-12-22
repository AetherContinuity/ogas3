"""Q-001 poikkeama 4 — H1, H1b ja H2 kaikilla lausunnoilla. JÄLKIKÄTEINEN.

Ei korvaa q001.py:tä. Lukittu laskenta ajetaan sellaisenaan; vain trace on
2.12.2026 trace + poikkeama_4_asiakirjat.json (suomenkielistä nimeä vailla
olleet lausunnot). Lukittuihin traceihin ei kosketa.

Ajo: python3 ennakkorekisteroinnit/q001/q001_poikkeama_4.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import q001  # noqa: E402
from snapshot_trace import nodes_from_asiakirjat  # noqa: E402

LISA = json.loads((HERE / "poikkeama_4_asiakirjat.json").read_text(encoding="utf-8"))


def trace(tunnus: str, taydennys: bool) -> dict:
    stem = tunnus.replace(":", "").replace("/", "-")
    t = json.loads((ROOT / "traces" / f"{stem}-trace-2026-12-02.json").read_text(encoding="utf-8"))
    if taydennys:
        t["observed"] = t["observed"] + nodes_from_asiakirjat(LISA["asiakirjat"][tunnus], LISA["haettu"])
    return t


def aja(taydennys: bool) -> dict:
    alku = q001.latest_trace
    q001.latest_trace = lambda tunnus, _min: trace(tunnus, taydennys)
    try:
        return {"H1": q001.h1(), "H1b": q001.h1b(), "H2": q001.h2()}
    finally:
        q001.latest_trace = alku


if __name__ == "__main__":
    a, b = aja(False), aja(True)
    print(json.dumps({
        "H1": {"kirjattu": a["H1"]["n_dt"], "taydennetty": b["H1"]["n_dt"],
               "lisaa": [x for x in b["H1"]["dt"] if x not in a["H1"]["dt"]], "tulos": b["H1"]["tulos"]},
        "H1b": {"kirjattu": a["H1b"]["n"], "taydennetty": b["H1b"]["n"], "tulos": b["H1b"]["tulos"]},
        "H2": {k: {"min": r["H2"]["ei_viranomaisia_min"], "max": r["H2"]["ei_viranomaisia_max"]}
               for k, r in (("kirjattu", a), ("taydennetty", b))}
        | {"lisaa": {x: b["H2"]["roolit"][x] for x in b["H2"]["yhteiset"] if x not in a["H2"]["yhteiset"]},
           "tulos": b["H2"]["tulos"]},
        "lausunnonantajia_TEM043": [a["H1"]["lausunnonantajia"], b["H1"]["lausunnonantajia"]],
    }, ensure_ascii=False, indent=2))
