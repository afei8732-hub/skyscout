"""Derive map sites, spawns and tactical zones from the data itself.

No Riot map art or hand-digitised callout polygons are used: site centres come
from where bombs were actually planted, and attacker spawns from where players
stand when the buy phase ends. Everything is reproducible from the feed.
"""
from __future__ import annotations

import math
import sqlite3
from collections import Counter, defaultdict

from .config import SITE_ANCHORS, SITE_COUNT, SITE_ORDER


def _kmeans(points: list[tuple[float, float]], k: int, iterations: int = 60) -> list[tuple[float, float]]:
    """Deterministic k-means with farthest-point initialisation."""
    if len(points) <= k:
        return list(points)
    ordered = sorted(points)
    centres = [ordered[0]]
    while len(centres) < k:
        best, best_d = None, -1.0
        for p in ordered[:: max(1, len(ordered) // 400)]:
            d = min((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 for c in centres)
            if d > best_d:
                best, best_d = p, d
        centres.append(best)
    for _ in range(iterations):
        buckets: list[list[tuple[float, float]]] = [[] for _ in centres]
        for p in points:
            idx = min(range(len(centres)), key=lambda i: (p[0] - centres[i][0]) ** 2 + (p[1] - centres[i][1]) ** 2)
            buckets[idx].append(p)
        new = []
        for idx, bucket in enumerate(buckets):
            if bucket:
                new.append((sum(p[0] for p in bucket) / len(bucket), sum(p[1] for p in bucket) / len(bucket)))
            else:
                new.append(centres[idx])
        if all(abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) < 0.5 for a, b in zip(new, centres)):
            centres = new
            break
        centres = new
    return centres


def _radius(points: list[tuple[float, float]], centre: tuple[float, float]) -> float:
    distances = sorted(math.dist(p, centre) for p in points)
    if not distances:
        return 500.0
    idx = min(len(distances) - 1, int(len(distances) * 0.75))
    return max(350.0, distances[idx] * 1.45)


def _densest_bin(points: list[tuple[float, float]], bounds: tuple[float, float, float, float], bins: int = 36):
    if not points:
        return None
    min_x, min_y, max_x, max_y = bounds
    span_x = max(max_x - min_x, 1e-6)
    span_y = max(max_y - min_y, 1e-6)
    counter: Counter[tuple[int, int]] = Counter()
    for x, y in points:
        counter[(int((x - min_x) / span_x * bins), int((y - min_y) / span_y * bins))] += 1
    (bx, by), _ = counter.most_common(1)[0]
    return (
        min_x + (bx + 0.5) / bins * span_x,
        min_y + (by + 0.5) / bins * span_y,
    )


def compute_sites_and_mapinfo(conn: sqlite3.Connection) -> None:
    plants: dict[str, list[tuple[float, float]]] = defaultdict(list)
    rows = conn.execute(
        "SELECT g.map, r.plant_x, r.plant_y FROM rounds r JOIN games g ON g.game_id = r.game_id "
        "WHERE r.plant_x IS NOT NULL AND r.plant_y IS NOT NULL"
    ).fetchall()
    for row in rows:
        plants[row["map"]].append((float(row["plant_x"]), float(row["plant_y"])))

    bounds = {
        row["map"]: (row["min_x"], row["min_y"], row["max_x"], row["max_y"])
        for row in conn.execute("SELECT * FROM mapinfo").fetchall()
        if None not in (row["min_x"], row["min_y"], row["max_x"], row["max_y"])
    }

    for map_name, points in plants.items():
        anchors = SITE_ANCHORS.get(map_name)
        if anchors and len(points) >= 6:
            buckets: dict[str, list[tuple[float, float]]] = defaultdict(list)
            for point in points:
                label = min(anchors, key=lambda letter: math.dist(point, anchors[letter]))
                buckets[label].append(point)
            rows = []
            for site_letter, centre in sorted(anchors.items()):
                bucket = buckets.get(site_letter, [])
                if bucket:
                    distances = sorted(math.dist(p, centre) for p in bucket)
                    radius = min(1800.0, max(450.0, distances[int(len(distances) * 0.75)] * 1.6))
                else:
                    radius = 600.0
                rows.append((map_name, site_letter, centre[0], centre[1], radius, len(bucket)))
            conn.executemany(
                "INSERT OR REPLACE INTO sites(map,label,x,y,radius,n) VALUES (?,?,?,?,?,?)", rows)
            continue

        k = SITE_COUNT.get(map_name, 2)
        if len(points) < k * 8:
            continue
        centres = _kmeans(points, k)
        axis, descending = SITE_ORDER.get(map_name, ("x", True))
        index = 0 if axis == "x" else 1
        centres.sort(key=lambda c: c[index], reverse=descending)
        letters = "ABCDEFGH"[: len(centres)]
        buckets: dict[int, list[tuple[float, float]]] = defaultdict(list)
        for p in points:
            idx = min(range(len(centres)), key=lambda i: math.dist(p, centres[i]))
            buckets[idx].append(p)
        conn.executemany(
            "INSERT OR REPLACE INTO sites(map,label,x,y,radius,n) VALUES (?,?,?,?,?,?)",
            [
                (map_name, letter, centre[0], centre[1],
                 _radius(buckets[i], centre), len(buckets[i]))
                for i, (letter, centre) in enumerate(zip(letters, centres))
            ],
        )

    # Attacker / defender spawn proxies from buy-end positions.
    spawn_points: dict[tuple[str, str], list[tuple[float, float]]] = defaultdict(list)
    for row in conn.execute(
        "SELECT g.map, s.side, s.x, s.y FROM setups s JOIN games g ON g.game_id = s.game_id "
        "WHERE s.x IS NOT NULL"
    ):
        spawn_points[(row["map"], row["side"])].append((float(row["x"]), float(row["y"])))

    for map_name in bounds:
        b = bounds[map_name]
        att = _densest_bin(spawn_points.get((map_name, "attacker"), []), b)
        deff = _densest_bin(spawn_points.get((map_name, "defender"), []), b)
        conn.execute(
            "UPDATE mapinfo SET att_spawn_x=?, att_spawn_y=?, def_spawn_x=?, def_spawn_y=? WHERE map=?",
            (att[0] if att else None, att[1] if att else None,
             deff[0] if deff else None, deff[1] if deff else None, map_name),
        )


def load_sites(conn: sqlite3.Connection, map_name: str) -> list[dict]:
    rows = conn.execute("SELECT * FROM sites WHERE map=? ORDER BY label", (map_name,)).fetchall()
    return [dict(r) for r in rows]


def load_mapinfo(conn: sqlite3.Connection, map_name: str) -> dict | None:
    row = conn.execute("SELECT * FROM mapinfo WHERE map=?", (map_name,)).fetchone()
    return dict(row) if row else None


def classify(x: float, y: float, sites: list[dict], mapinfo: dict | None) -> str:
    """Map a world coordinate to a coach-readable zone label."""
    if not sites:
        return "Unmapped"
    nearest = min(sites, key=lambda s: math.dist((x, y), (s["x"], s["y"])))
    distance = math.dist((x, y), (nearest["x"], nearest["y"]))
    radius = max(nearest["radius"], 1.0)
    if distance <= radius * 1.15:
        return f"{nearest['label']} Site"
    if mapinfo:
        cx = sum(s["x"] for s in sites) / len(sites)
        cy = sum(s["y"] for s in sites) / len(sites)
        diag = math.hypot(mapinfo["max_x"] - mapinfo["min_x"], mapinfo["max_y"] - mapinfo["min_y"])
        spawn = (mapinfo.get("att_spawn_x"), mapinfo.get("att_spawn_y"))
        if None not in spawn and math.dist((x, y), spawn) <= diag * 0.14:
            return "Attacker Spawn"
        if distance <= radius * 2.9:
            return f"{nearest['label']} Approach"
        if math.dist((x, y), (cx, cy)) <= diag * 0.16:
            return "Mid"
    return "Rotate / Other"


def zone_order(labels: list[str]) -> list[str]:
    preferred = ["A Site", "B Site", "C Site", "Mid",
                 "A Approach", "B Approach", "C Approach",
                 "Attacker Spawn", "Rotate / Other", "Unmapped"]
    return sorted(labels, key=lambda z: preferred.index(z) if z in preferred else 99)
