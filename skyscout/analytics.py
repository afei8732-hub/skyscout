"""Query layer: turns the SQLite index into coach-readable answers.

Everything here is deterministic and computed from the GRID data at query time;
nothing is pre-baked into the repository.
"""
from __future__ import annotations

import math
import sqlite3
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass

from .config import PHASES, map_label
from .db import connect
from .zones import classify, load_mapinfo, load_sites, zone_order


# noinspection PyClassHasNoInit
@dataclass
class Filters:
    map: str
    team_id: str | None = None
    side: str | None = None
    player_id: str | None = None
    agent: str | None = None
    ability: str | None = None
    phase: str | None = None
    event: str | None = None
    patch: str | None = None
    weapon: str | None = None


def _conn() -> sqlite3.Connection:
    return connect()


def open_db() -> sqlite3.Connection:
    """Public connection helper (kept patchable in tests)."""
    return _conn()


def _phase_bounds(phase: str | None) -> tuple[int, int] | None:
    for key, _label, lo, hi in PHASES:
        if key == phase:
            return lo * 1000, min(hi, 600) * 1000
    return None


def _common(f: Filters, alias: str, team_col: str, player_col: str, side_col: str,
            accept: set[str]) -> list:
    clauses = [f"{alias}.map = ?"]
    args: list = [f.map]
    if f.team_id:
        clauses.append(f"{alias}.{team_col} = ?")
        args.append(f.team_id)
    if f.side:
        clauses.append(f"{alias}.{side_col} = ?")
        args.append(f.side)
    if f.player_id:
        clauses.append(f"{alias}.{player_col} = ?")
        args.append(f.player_id)
    if "agent" in accept and f.agent:
        clauses.append(f"{alias}.agent = ?")
        args.append(f.agent)
    if "ability" in accept and f.ability:
        clauses.append(f"{alias}.ability = ?")
        args.append(f.ability)
    if "weapon" in accept and f.weapon:
        clauses.append(f"{alias}.weapon = ?")
        args.append(f.weapon)
    if f.event:
        clauses.append(f"{alias}.game_id IN (SELECT game_id FROM games WHERE event = ?)")
        args.append(f.event)
    if f.patch:
        clauses.append(f"{alias}.game_id IN (SELECT game_id FROM games WHERE patch = ?)")
        args.append(f.patch)
    return clauses, args


def _where(f: Filters, alias: str = "c", include_ability: bool = True) -> tuple[str, list]:
    accept = {"agent", "ability"} if include_ability else {"agent"}
    clauses, args = _common(f, alias, "team_id", "player_id", "side", accept)
    clauses.append(f"{alias}.t_ms >= 0")
    if include_ability:
        bounds = _phase_bounds(f.phase)
        if bounds:
            clauses.append(f"{alias}.t_ms BETWEEN ? AND ?")
            args.extend(bounds)
    return " AND ".join(clauses), args


def _setup_where(f: Filters, alias: str = "s") -> tuple[str, list]:
    clauses, args = _common(f, alias, "team_id", "player_id", "side", {"agent", "weapon"})
    return " AND ".join(clauses), args


def _kill_where(f: Filters, alias: str = "k") -> tuple[str, list]:
    clauses, args = _common(f, alias, "killer_team_id", "killer_id", "killer_side", {"weapon"})
    clauses.append(f"{alias}.t_ms >= 0")
    bounds = _phase_bounds(f.phase)
    if bounds:
        clauses.append(f"{alias}.t_ms BETWEEN ? AND ?")
        args.extend(bounds)
    return " AND ".join(clauses), args


def _pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 1) if whole else 0.0


def _confidence(n: int) -> str:
    if n >= 100:
        return "high"
    if n >= 30:
        return "medium"
    return "low"


def _zone_counts(points: list[tuple[float, float]], sites: list[dict], mapinfo: dict | None) -> list[dict]:
    counter = Counter(classify(x, y, sites, mapinfo) for x, y in points if x is not None and y is not None)
    total = sum(counter.values())
    ordered = zone_order(list(counter))
    return [{"zone": z, "n": counter[z], "pct": _pct(counter[z], total)} for z in ordered]


def _site_totals(zone_counter: Counter, total: int) -> list[dict]:
    totals: Counter = Counter()
    for zone, count in zone_counter.items():
        letter = zone.split(" ")[0]
        if letter in {"A", "B", "C", "D"} and zone.endswith(("Site", "Approach")):
            totals[letter] += count
    return [{"site": letter, "n": count, "pct": _pct(count, total)}
            for letter, count in totals.most_common()]


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 1) if values else None


# --------------------------------------------------------------------------- #
# bootstrap / options
# --------------------------------------------------------------------------- #
def bootstrap(conn: sqlite3.Connection) -> dict:
    teams = [dict(r) for r in conn.execute(
        "SELECT team_id, name, games FROM teams ORDER BY games DESC, name"
    )]
    maps = [{"map": r["map"], "label": map_label(r["map"]), "games": r["n"]}
            for r in conn.execute("SELECT map, COUNT(*) n FROM games GROUP BY map ORDER BY n DESC")]
    events = [r["event"] for r in conn.execute(
        "SELECT event, COUNT(*) n FROM games WHERE event IS NOT NULL GROUP BY event ORDER BY n DESC"
    )]
    patches = [r["patch"] for r in conn.execute(
        "SELECT patch, COUNT(*) n FROM games WHERE patch IS NOT NULL GROUP BY patch ORDER BY n DESC"
    )]
    agents = [{"agent": r["agent"], "n": r["n"]} for r in conn.execute(
        "SELECT agent, COUNT(*) n FROM casts WHERE agent IS NOT NULL GROUP BY agent ORDER BY n DESC"
    )]
    abilities = [{"ability": r["ability"], "n": r["n"]} for r in conn.execute(
        "SELECT ability, COUNT(*) n FROM casts GROUP BY ability ORDER BY n DESC LIMIT 120"
    )]
    players = [dict(r) for r in conn.execute(
        "SELECT player_id, player_name, team_id, team_name, COUNT(*) games FROM game_players GROUP BY player_id ORDER BY games DESC"
    )]
    c9 = [t for t in teams if t["name"].lower().startswith("cloud9")]
    coverage = conn.execute(
        "SELECT COUNT(*) games, (SELECT COUNT(*) FROM casts) casts, (SELECT COUNT(*) FROM rounds) rounds, "
        "(SELECT COUNT(*) FROM teams) teams FROM games"
    ).fetchone()
    return {
        "teams": teams, "maps": maps, "events": events, "patches": patches,
        "agents": agents, "abilities": abilities, "players": players,
        "cloud9": c9, "coverage": dict(coverage),
    }


def team_players(conn: sqlite3.Connection, team_id: str) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT player_id, player_name, agent, COUNT(*) n FROM game_players "
        "WHERE team_id = ? GROUP BY player_id, agent ORDER BY n DESC", (team_id,)
    )]


# --------------------------------------------------------------------------- #
# heatmap
# --------------------------------------------------------------------------- #
def heatmap(f: Filters, bins: int = 46) -> dict:
    conn = _conn()
    sites = load_sites(conn, f.map)
    mapinfo = load_mapinfo(conn, f.map)
    where, args = _where(f)
    rows = conn.execute(
        f"SELECT c.x, c.y, c.game_id, c.round_number, c.player_id, c.agent, c.ability, c.side, c.t_ms "
        f"FROM casts c WHERE {where}", args,
    ).fetchall()
    conn.close()
    if not rows:
        return {"map": f.map, "label": map_label(f.map), "sites": sites, "mapinfo": mapinfo,
                "cells": [], "max": 0, "n": 0, "rounds": 0, "zones": [], "abilities": [],
                "players": [], "agents": [], "sides": [], "timeline": [], "zone_abilities": {},
                "site_totals": [], "confidence": "low"}

    min_x, min_y, max_x, max_y = (mapinfo["min_x"], mapinfo["min_y"], mapinfo["max_x"], mapinfo["max_y"]) if mapinfo else (0, 0, 1, 1)
    span_x, span_y = max(max_x - min_x, 1e-6), max(max_y - min_y, 1e-6)
    grid: Counter[tuple[int, int]] = Counter()
    points = []
    for r in rows:
        x, y = r["x"], r["y"]
        if x is None or y is None:
            continue
        points.append((x, y))
        bx = min(bins - 1, max(0, int((x - min_x) / span_x * bins)))
        by = min(bins - 1, max(0, int((y - min_y) / span_y * bins)))
        grid[(bx, by)] += 1

    zone_counter: Counter = Counter()
    zone_abilities: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        if r["x"] is None or r["y"] is None:
            continue
        zone = classify(r["x"], r["y"], sites, mapinfo)
        zone_counter[zone] += 1
        zone_abilities[zone][r["ability"]] += 1

    top_players = Counter(r["player_id"] for r in rows if r["player_id"]).most_common(8)
    top_abilities = Counter(r["ability"] for r in rows).most_common(8)
    top_agents = Counter(r["agent"] for r in rows if r["agent"]).most_common(8)
    sides = Counter(r["side"] for r in rows if r["side"])
    rounds = len({(r["game_id"], r["round_number"]) for r in rows})

    # utility timeline in 5 s buckets, top abilities
    bucket: dict[int, Counter] = defaultdict(Counter)
    for r in rows:
        if r["t_ms"] is None:
            continue
        bucket[min(23, max(0, int(r["t_ms"] / 5000)))][r["ability"]] += 1
    timeline = [{"t": b * 5, "n": sum(c.values())} for b, c in sorted(bucket.items())]

    return {
        "map": f.map, "label": map_label(f.map),
        "sites": sites, "mapinfo": mapinfo,
        "bins": bins,
        "cells": [[bx, by, n] for (bx, by), n in sorted(grid.items())],
        "max": max(grid.values()) if grid else 0,
        "n": len(points),
        "rounds": rounds,
        "zones": [{"zone": z, "n": n, "pct": _pct(n, len(rows))}
                  for z, n in zone_counter.most_common()],
        "site_totals": _site_totals(zone_counter, len(rows)),
        "zone_abilities": {
            zone: [{"ability": a, "n": n} for a, n in counter.most_common(3)]
            for zone, counter in zone_abilities.items()
        },
        "abilities": [{"key": k, "n": n, "pct": _pct(n, len(rows))} for k, n in top_abilities],
        "players": [{"key": k, "n": n, "pct": _pct(n, len(rows))} for k, n in top_players],
        "agents": [{"key": k, "n": n, "pct": _pct(n, len(rows))} for k, n in top_agents],
        "sides": [{"key": k, "n": n, "pct": _pct(n, len(rows))} for k, n in sides.most_common()],
        "timeline": timeline,
        "confidence": _confidence(len(points)),
    }


# --------------------------------------------------------------------------- #
# setups (buy-end positions)
# --------------------------------------------------------------------------- #
def setups(f: Filters, limit: int = 5000) -> dict:
    conn = _conn()
    sites = load_sites(conn, f.map)
    mapinfo = load_mapinfo(conn, f.map)
    where, args = _setup_where(f)
    rows = conn.execute(
        f"SELECT s.x, s.y, s.game_id, s.round_number, s.player_id, s.player_name, s.agent, "
        f"s.weapon, s.has_operator, s.side FROM setups s WHERE {where}", args,
    ).fetchall()
    conn.close()
    points = [r for r in rows if r["x"] is not None]
    if len(points) > limit:
        step = math.ceil(len(points) / limit)
        points = points[::step]

    zones = _zone_counts([(r["x"], r["y"]) for r in rows], sites, mapinfo)
    weapons = Counter(r["weapon"] for r in rows if r["weapon"]).most_common(10)
    op_players = Counter(r["player_name"] for r in rows if r["has_operator"]).most_common(8)

    # stack tendency: rounds with 3+ players in the same zone
    per_round: dict[tuple, Counter] = defaultdict(Counter)
    for r in rows:
        if r["x"] is None:
            continue
        per_round[(r["game_id"], r["round_number"])][classify(r["x"], r["y"], sites, mapinfo)] += 1
    stack_rounds = Counter()
    for counter in per_round.values():
        for zone, n in counter.items():
            if n >= 3:
                stack_rounds[zone] += 1

    return {
        "map": f.map, "label": map_label(f.map), "sites": sites, "mapinfo": mapinfo,
        "n": len(rows), "rounds": len(per_round),
        "points": [
            {"x": r["x"], "y": r["y"], "p": r["player_name"], "a": r["agent"],
             "w": r["weapon"], "op": r["has_operator"], "side": r["side"], "r": r["round_number"]}
            for r in points
        ],
        "zones": zones,
        "weapons": [{"key": k, "n": n, "pct": _pct(n, len(rows))} for k, n in weapons],
        "op_players": [{"key": k, "n": n} for k, n in op_players],
        "stacks": [{"zone": z, "n": n, "pct": _pct(n, len(per_round))} for z, n in
                   sorted(stack_rounds.items(), key=lambda kv: -kv[1])],
        "confidence": _confidence(len(rows)),
    }


# --------------------------------------------------------------------------- #
# operator profiler
# --------------------------------------------------------------------------- #
def operator_profile(f: Filters) -> dict:
    conn = _conn()
    sites = load_sites(conn, f.map)
    mapinfo = load_mapinfo(conn, f.map)
    where, args = _setup_where(f)
    holds = conn.execute(
        f"SELECT s.x, s.y, s.player_name, s.agent, s.round_number, s.game_id, s.side "
        f"FROM setups s WHERE {where} AND s.has_operator = 1", args,
    ).fetchall()

    kill_where, kill_args = _kill_where(f)
    kill_where += " AND k.weapon = 'operator'"
    kills = conn.execute(
        f"SELECT k.x, k.y, k.victim_x, k.victim_y, k.killer_name, k.killer_id, k.round_number, "
        f"k.game_id, k.t_ms, k.killer_side FROM kills k WHERE {kill_where}", kill_args,
    ).fetchall()

    op_rounds = {(h["game_id"], h["round_number"]) for h in holds}
    win_row = None
    if op_rounds and f.team_id:
        rows = conn.execute(
            f"SELECT game_id, round_number, winner_team_id FROM rounds "
            f"WHERE (game_id || ':' || round_number) IN ({','.join('?' * len(op_rounds))})",
            [f"{g}:{r}" for g, r in op_rounds],
        ).fetchall()
        won = sum(1 for r in rows if r["winner_team_id"] == f.team_id)
        win_row = {"rounds": len(op_rounds), "won": won, "pct": _pct(won, len(op_rounds))}
    conn.close()

    distances = [math.dist((k["x"], k["y"]), (k["victim_x"], k["victim_y"]))
                 for k in kills if None not in (k["x"], k["y"], k["victim_x"], k["victim_y"])]
    by_player = Counter(k["killer_name"] for k in kills).most_common(8)
    hold_zones = Counter(classify(h["x"], h["y"], sites, mapinfo) for h in holds if h["x"] is not None)
    kill_zones = Counter(classify(k["x"], k["y"], sites, mapinfo) for k in kills if k["x"] is not None)
    total_hold_rounds = len({(h["game_id"], h["round_number"]) for h in holds})

    return {
        "map": f.map, "label": map_label(f.map), "sites": sites, "mapinfo": mapinfo,
        "holds": [{"x": h["x"], "y": h["y"], "p": h["player_name"], "a": h["agent"],
                   "r": h["round_number"], "side": h["side"]} for h in holds if h["x"] is not None],
        "sightlines": [{"x": k["x"], "y": k["y"], "vx": k["victim_x"], "vy": k["victim_y"],
                        "p": k["killer_name"], "r": k["round_number"]} for k in kills],
        "stats": {
            "op_rounds": total_hold_rounds,
            "op_kills": len(kills),
            "kills_per_op_round": round(len(kills) / total_hold_rounds, 2) if total_hold_rounds else 0,
            "median_kill_distance": _median(distances),
            "median_kill_distance_m": round(_median(distances) / 100, 1) if distances else None,
            "win_rate": win_row,
        },
        "players": [{"key": k, "n": n} for k, n in by_player],
        "hold_zones": [{"zone": z, "n": n, "pct": _pct(n, sum(hold_zones.values()))}
                       for z, n in sorted(hold_zones.items(), key=lambda kv: -kv[1])],
        "kill_zones": [{"zone": z, "n": n, "pct": _pct(n, sum(kill_zones.values()))}
                       for z, n in sorted(kill_zones.items(), key=lambda kv: -kv[1])],
        "confidence": _confidence(total_hold_rounds),
    }


# --------------------------------------------------------------------------- #
# attack tendencies / pace
# --------------------------------------------------------------------------- #
def attack_sites(f: Filters) -> dict:
    conn = _conn()
    sites = load_sites(conn, f.map)
    clauses = ["g.map = ?", "r.plant_x IS NOT NULL"]
    args: list = [f.map]
    if f.team_id:
        clauses.append("r.plant_team_id = ?")
        args.append(f.team_id)
    if f.event:
        clauses.append("g.event = ?")
        args.append(f.event)
    if f.patch:
        clauses.append("g.patch = ?")
        args.append(f.patch)
    rows = conn.execute(
        f"SELECT r.plant_x, r.plant_y, r.game_id, r.round_number, r.winner_team_id, r.plant_team_id "
        f"FROM rounds r JOIN games g ON g.game_id = r.game_id WHERE {' AND '.join(clauses)}", args,
    ).fetchall()
    conn.close()
    counter = Counter()
    won = Counter()
    for r in rows:
        if not sites:
            break
        nearest = min(sites, key=lambda s: math.dist((r["plant_x"], r["plant_y"]), (s["x"], s["y"])))
        counter[nearest["label"]] += 1
        if r["winner_team_id"] and r["winner_team_id"] == r["plant_team_id"]:
            won[nearest["label"]] += 1
    total = sum(counter.values())
    return {
        "total": total,
        "sites": [{"site": label, "n": n, "pct": _pct(n, total),
                   "won": won[label], "won_pct": _pct(won[label], n)}
                  for label, n in counter.most_common()],
        "confidence": _confidence(total),
    }


def team_overview(team_id: str) -> dict:
    conn = _conn()
    team = conn.execute("SELECT * FROM teams WHERE team_id = ?", (team_id,)).fetchone()
    if not team:
        conn.close()
        return {}
    side_rows = conn.execute(
        "SELECT rs.side, COUNT(*) n, SUM(CASE WHEN r.winner_team_id = ? THEN 1 ELSE 0 END) won "
        "FROM rounds r JOIN round_sides rs ON rs.game_id = r.game_id AND rs.round_number = r.round_number "
        "WHERE rs.team_id = ? GROUP BY rs.side", (team_id, team_id),
    ).fetchall()
    maps = conn.execute(
        "SELECT g.map, COUNT(*) n FROM games g WHERE g.team1_id = ? OR g.team2_id = ? GROUP BY g.map ORDER BY n DESC",
        (team_id, team_id),
    ).fetchall()
    agents = conn.execute(
        "SELECT agent, COUNT(*) n FROM game_players WHERE team_id = ? AND agent IS NOT NULL "
        "GROUP BY agent ORDER BY n DESC LIMIT 12", (team_id,),
    ).fetchall()
    players = conn.execute(
        "SELECT player_name, COUNT(DISTINCT game_id) games, COUNT(*) picks FROM game_players "
        "WHERE team_id = ? GROUP BY player_name ORDER BY games DESC", (team_id,),
    ).fetchall()
    opponents = conn.execute(
        "SELECT CASE WHEN team1_id = ? THEN team2_name ELSE team1_name END name, COUNT(*) n "
        "FROM games WHERE team1_id = ? OR team2_id = ? GROUP BY name ORDER BY n DESC LIMIT 12",
        (team_id, team_id, team_id),
    ).fetchall()
    events = conn.execute(
        "SELECT event, COUNT(*) n FROM games WHERE team1_id = ? OR team2_id = ? AND event IS NOT NULL "
        "GROUP BY event ORDER BY n DESC LIMIT 8", (team_id, team_id),
    ).fetchall()
    conn.close()
    return {
        "team": dict(team),
        "sides": [{"side": r["side"], "n": r["n"], "won": r["won"], "pct": _pct(r["won"], r["n"])} for r in side_rows],
        "maps": [{"map": r["map"], "label": map_label(r["map"]), "n": r["n"]} for r in maps],
        "agents": [{"key": r["agent"], "n": r["n"]} for r in agents],
        "players": [{"player_name": r["player_name"], "games": r["games"]} for r in players],
        "opponents": [{"name": r["name"], "n": r["n"]} for r in opponents],
        "events": [{"key": r["event"], "n": r["n"]} for r in events],
    }


def compare(map_name: str, side: str | None, team_a: str, team_b: str) -> dict:
    out = {}
    for key, team in (("a", team_a), ("b", team_b)):
        f = Filters(map=map_name, team_id=team, side=side)
        heat = heatmap(f, bins=1)
        setup = setups(f, limit=1)
        op = operator_profile(f)
        out[key] = {
            "zones": {z["zone"]: z["pct"] for z in heat["zones"]},
            "zone_n": {z["zone"]: z["n"] for z in heat["zones"]},
            "casts": heat["n"], "rounds": heat["rounds"],
            "stack": setup["stacks"][:3],
            "op_rounds": op["stats"]["op_rounds"],
            "op_kills": op["stats"]["op_kills"],
            "agents": heat["agents"][:6],
        }
    zones = sorted(set(out["a"]["zones"]) | set(out["b"]["zones"]))
    out["zones"] = [
        {"zone": z, "a": out["a"]["zones"].get(z, 0), "b": out["b"]["zones"].get(z, 0)}
        for z in zone_order(zones)
    ]
    return out


def pace(f: Filters) -> dict:
    conn = _conn()
    where, args = _where(f)
    rows = conn.execute(
        f"SELECT c.game_id, c.round_number, MIN(c.t_ms) first_cast FROM casts c "
        f"WHERE {where} GROUP BY c.game_id, c.round_number", args,
    ).fetchall()
    kill_where, kill_args = _kill_where(f)
    first_kills = conn.execute(
        f"SELECT k.game_id, k.round_number, MIN(k.t_ms) first_kill FROM kills k "
        f"WHERE {kill_where} GROUP BY k.game_id, k.round_number", kill_args,
    ).fetchall()
    conn.close()
    casts = [r["first_cast"] / 1000 for r in rows if r["first_cast"] is not None and r["first_cast"] >= 0]
    kills = [r["first_kill"] / 1000 for r in first_kills if r["first_kill"] is not None and r["first_kill"] >= 0]
    return {
        "first_utility_median_s": _median(casts),
        "first_contact_median_s": _median(kills),
        "rounds": len(rows),
        "confidence": _confidence(len(rows)),
    }


def options(f: Filters) -> dict:
    """Filter values that actually exist for the current scope."""
    conn = _conn()
    where, args = _where(Filters(map=f.map, team_id=f.team_id, side=f.side,
                                 player_id=f.player_id, phase=f.phase, event=f.event, patch=f.patch))
    agents = [dict(r) for r in conn.execute(
        f"SELECT agent key, COUNT(*) n FROM casts c WHERE {where} AND agent IS NOT NULL "
        f"GROUP BY agent ORDER BY n DESC", args)]
    abilities = [dict(r) for r in conn.execute(
        f"SELECT ability key, COUNT(*) n FROM casts c WHERE {where} AND ability IS NOT NULL "
        f"GROUP BY ability ORDER BY n DESC", args)]
    players = [dict(r) for r in conn.execute(
        "SELECT player_id id, MAX(player_name) name, COUNT(*) n FROM game_players "
        "WHERE team_id = ? GROUP BY player_id ORDER BY n DESC", (f.team_id,),
    )] if f.team_id else []
    conn.close()
    return {"agents": agents, "abilities": abilities, "players": players}


def personnel(f: Filters) -> list[dict]:
    """Per-player read: main agent, utility zone, Operator usage."""
    conn = _conn()
    sites = load_sites(conn, f.map)
    mapinfo = load_mapinfo(conn, f.map)
    where, args = _where(f)
    rows = conn.execute(
        f"SELECT c.player_id, c.agent, c.x, c.y, c.game_id, c.round_number FROM casts c WHERE {where}", args
    ).fetchall()
    names = {}
    if f.team_id:
        names = {r["player_id"]: r["player_name"] for r in conn.execute(
            "SELECT player_id, MAX(player_name) player_name FROM game_players WHERE team_id=? GROUP BY player_id",
            (f.team_id,))}
    op_where, op_args = _setup_where(f)
    op_rows = conn.execute(
        f"SELECT s.player_id, s.x, s.y, s.game_id, s.round_number FROM setups s "
        f"WHERE {op_where} AND s.has_operator = 1", op_args,
    ).fetchall()
    conn.close()

    casts: dict[str, int] = Counter()
    agents: dict[str, Counter] = defaultdict(Counter)
    zones: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        pid = r["player_id"]
        casts[pid] += 1
        if r["agent"]:
            agents[pid][r["agent"]] += 1
        if r["x"] is not None:
            zones[pid][classify(r["x"], r["y"], sites, mapinfo)] += 1

    op_rounds: Counter = Counter()
    op_zones: dict[str, Counter] = defaultdict(Counter)
    seen: set[tuple] = set()
    for r in op_rows:
        pid = r["player_id"]
        key = (pid, r["game_id"], r["round_number"])
        if key not in seen:
            seen.add(key)
            op_rounds[pid] += 1
        if r["x"] is not None:
            op_zones[pid][classify(r["x"], r["y"], sites, mapinfo)] += 1

    result = []
    for pid, count in casts.most_common(10):
        zone = zones[pid].most_common(1)
        result.append({
            "player_id": pid,
            "name": names.get(pid, pid),
            "casts": count,
            "agent": agents[pid].most_common(1)[0][0] if agents[pid] else None,
            "zone": zone[0][0] if zone else None,
            "zone_pct": _pct(zone[0][1], sum(zones[pid].values())) if zone else 0,
            "op_rounds": op_rounds.get(pid, 0),
            "op_zone": (op_zones[pid].most_common(1)[0][0] if op_zones.get(pid) else None),
        })
    return result
