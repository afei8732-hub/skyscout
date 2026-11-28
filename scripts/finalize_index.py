"""Post-ingest cleanup + site rebuild (safe to re-run).

- drops rows from invalid feed sessions (games not present in meta/games.csv)
- rebuilds sites/spawns with the current zone code
- reports anchor alignment per map
"""
from __future__ import annotations

import math
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skyscout import db  # noqa: E402
from skyscout.config import DB_PATH, SITE_ANCHORS  # noqa: E402
from skyscout.zones import compute_sites_and_mapinfo  # noqa: E402


def main() -> int:
    conn = db.connect(DB_PATH)
    for table in ("casts", "setups", "kills", "rounds", "round_sides"):
        conn.execute(f"DELETE FROM {table} WHERE game_id NOT IN (SELECT game_id FROM games)")
    conn.execute("DELETE FROM series WHERE series_id NOT IN (SELECT DISTINCT series_id FROM games)")
    conn.execute("DELETE FROM sites")
    conn.commit()

    compute_sites_and_mapinfo(conn)
    db.build_indexes(conn)
    conn.commit()

    print("== counts ==")
    for table in ("series", "games", "rounds", "setups", "kills", "casts", "sites"):
        print(f"  {table:8} {conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:>9,}")
    orphans = conn.execute("SELECT COUNT(*) FROM casts WHERE map IS NULL").fetchone()[0]
    print(f"  casts without map: {orphans}")

    print("\n== site anchor alignment (mean plant distance to nearest anchor) ==")
    points = defaultdict(list)
    for row in conn.execute(
        "SELECT g.map, r.plant_x x, r.plant_y y FROM rounds r JOIN games g ON g.game_id=r.game_id "
        "WHERE r.plant_x IS NOT NULL"
    ):
        points[row["map"]].append((row["x"], row["y"]))
    for map_name, pts in sorted(points.items()):
        anchors = SITE_ANCHORS.get(map_name)
        if not anchors:
            print(f"  {map_name:10} {len(pts):5} plants  (no anchors)")
            continue
        distances = [min(math.dist(pt, anchor) for anchor in anchors.values()) for pt in pts]
        print(f"  {map_name:10} {len(pts):5} plants  mean={sum(distances)/len(distances):7.0f}  "
              f"p90={sorted(distances)[int(len(distances)*0.9)]:7.0f}")
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
