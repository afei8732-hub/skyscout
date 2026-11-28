"""Sanity-check the built index against the source coverage.

    python scripts/verify_index.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skyscout.config import DB_PATH, SITE_ANCHORS  # noqa: E402


def main() -> int:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    def q(statement: str):
        return conn.execute(statement).fetchone()[0]
    print("== coverage ==")
    for table in ("series", "games", "rounds", "setups", "kills", "casts", "sites"):
        print(f"  {table:8} {q(f'SELECT COUNT(*) FROM {table}'):>9,}")
    print(f"  teams    {q('SELECT COUNT(*) FROM teams'):>9,}")
    print(f"  maps     {q('SELECT COUNT(*) FROM mapinfo'):>9,}")

    print("\n== integrity ==")
    checks = {
        "casts without map": "SELECT COUNT(*) FROM casts WHERE map IS NULL",
        "casts without round": "SELECT COUNT(*) FROM casts WHERE round_number IS NULL",
        "kills without weapon": "SELECT COUNT(*) FROM kills WHERE weapon IS NULL",
        "rounds without sides": (
            "SELECT COUNT(*) FROM rounds r WHERE NOT EXISTS "
            "(SELECT 1 FROM round_sides s WHERE s.game_id=r.game_id AND s.round_number=r.round_number)"
        ),
        "games without mapinfo": "SELECT COUNT(*) FROM games g WHERE NOT EXISTS (SELECT 1 FROM mapinfo m WHERE m.map=g.map)",
    }
    for label, sql in checks.items():
        print(f"  {label:26} {q(sql):>8,}")

    print("\n== sites vs anchors ==")
    for row in conn.execute("SELECT map, MIN(x) x, MIN(y) y, SUM(n) n FROM sites GROUP BY map ORDER BY map"):
        anchor_note = ""
        if row["map"] in SITE_ANCHORS:
            anchor_note = "anchored"
        print(f"  {row['map']:10} plants={row['n'] or 0:5}  {anchor_note}")

    print("\n== sample sizes (top 8 team/map/side) ==")
    for row in conn.execute(
        "SELECT c.team_id, t.name, c.map, c.side, COUNT(*) n, COUNT(DISTINCT c.game_id||':'||c.round_number) rounds "
        "FROM casts c JOIN teams t ON t.team_id=c.team_id GROUP BY c.team_id, c.map, c.side "
        "ORDER BY n DESC LIMIT 8"
    ):
        print(f"  {row['name'][:22]:22} {row['map']:8} {row['side']:9} casts={row['n']:6} rounds={row['rounds']}")
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
