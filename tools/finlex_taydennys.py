"""Kuukauden Finlex-säädökset erilliseen tiedostoon, kun kaappauksen haku epäonnistui.

Snapshot on todiste, eikä sitä muokata. Tulos on tapahtumia samassa muodossa kuin
snapshotissa, mutta retrieved_at on täydennyshaun hetki, ei kaappauksen.

  python3 tools/finlex_taydennys.py --kk 2026-12 --out data/finlex-taydennys/2026-12.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from decision_chain import statutes_published_between  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kk", required=True, help="julkaisukuukausi YYYY-MM")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    y, m = map(int, a.kk.split("-"))
    evs, log = statutes_published_between(date(y, m, 1), date(y + m // 12, m % 12 + 1, 1))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({
        "_schema": "aci/finlex-taydennys/v0.1",
        "_note": "Täydennyshaku, ei snapshot. Kaappauksen Finlex-haku epäonnistui.",
        "query": log, "events": [e.to_dict() for e in evs]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
