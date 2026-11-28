"""Build the SkyScout SQLite database from the official GRID starter data.

The GRID data is proprietary. This module only *reads* it from ``STL_DATA_DIR``
and writes an aggregate SQLite database into the git-ignored ``var/`` directory.
No data file is ever copied into the repository.

Run:  python -m skyscout.ingest [--limit N] [--workers N] [--fresh]
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import orjson
import zstandard

from . import db
from .config import DATA_DIR, DB_PATH, PRIMARY_WEAPONS

ROUND = "round"
BUY_END_EVENT = "round-ended-freezetime"


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def iso_ms(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return None


def pick_primary(items: list[str]) -> str | None:
    present = set(items)
    for weapon in PRIMARY_WEAPONS:
        if weapon in present:
            return weapon
    return None


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


# --------------------------------------------------------------------------- #
# per-series parsing (runs in worker processes)
# --------------------------------------------------------------------------- #
# noinspection PyClassHasNoInit
@dataclass
class SeriesResult:
    series_id: str
    rounds: list = field(default_factory=list)
    sides: list = field(default_factory=list)
    setups: list = field(default_factory=list)
    kills: list = field(default_factory=list)
    casts: list = field(default_factory=list)
    mapinfo: list = field(default_factory=list)
    error: str | None = None


def _new_round(gid: str, number: int) -> dict:
    return {
        "game_id": gid,
        "round_number": number,
        "start_ms": None,
        "buy_end_ms": None,
        "end_ms": None,
        "winner_team_id": None,
        "win_type": None,
        "plant_x": None,
        "plant_y": None,
        "plant_team_id": None,
        "plant_player_id": None,
    }


def parse_feed(path: Path, roster: dict[str, dict[str, tuple[str, str]]]) -> SeriesResult:
    """Parse one GRID series feed.

    roster: game_id -> player_id -> (team_id, agent) from meta/rosters.csv
    """
    result = SeriesResult(series_id=path.stem.split("_")[1])
    rounds: dict[tuple[str, int], dict] = {}
    sides: dict[tuple[str, int], dict[str, str]] = {}
    maps: dict[str, tuple] = {}
    kills: list = []
    setups: list = []
    first_kill_seen: set[tuple[str, int]] = set()
    weapon_cumulative: dict[tuple[str, str], dict[str, int]] = {}
    active_game: str | None = None
    active_round: dict[str, int] = {}

    decompressor = zstandard.ZstdDecompressor()
    with open(path, "rb") as handle:
        reader = io.BufferedReader(decompressor.stream_reader(handle))
        for line in reader:
            if not line.strip():
                continue
            envelope = orjson.loads(line)
            ts = iso_ms(envelope.get("occurredAt"))
            for event in envelope.get("events", ()):
                etype = event.get("type", "")
                delta = event.get("seriesStateDelta") or {}
                for game in delta.get("games", ()):
                    gid = game.get("id")
                    if not gid:
                        continue
                    active_game = gid
                    map_obj = game.get("map")
                    if isinstance(map_obj, dict) and map_obj.get("bounds"):
                        bounds = map_obj["bounds"]
                        maps[map_obj.get("name") or "unknown"] = (
                            bounds["min"]["x"], bounds["min"]["y"],
                            bounds["max"]["x"], bounds["max"]["y"],
                        )
                    for seg in game.get("segments") or ():
                        if seg.get("type") != ROUND:
                            continue
                        number = seg.get("sequenceNumber")
                        if number is None:
                            continue
                        key = (gid, number)
                        rd = rounds.setdefault(key, _new_round(gid, number))
                        if seg.get("startedAt"):
                            rd["start_ms"] = iso_ms(seg["startedAt"])
                        if seg.get("finished"):
                            rd["end_ms"] = ts
                        for team in seg.get("teams") or ():
                            if team.get("side"):
                                sides.setdefault(key, {})[team["id"]] = team["side"]
                            if team.get("won"):
                                rd["winner_team_id"] = team["id"]
                                rd["win_type"] = team.get("winType") or seg.get("winType")
                        if seg.get("won") and not rd["winner_team_id"]:
                            rd["winner_team_id"] = seg.get("id")

                if etype == "game-started-round" and delta.get("games"):
                    for game in delta["games"]:
                        for seg in game.get("segments") or ():
                            if seg.get("type") == ROUND and seg.get("sequenceNumber"):
                                active_round[game["id"]] = seg["sequenceNumber"]

                if event.get("includesFullState") and etype == BUY_END_EVENT:
                    state = event.get("seriesState") or {}
                    for game in state.get("games") or ():
                        gid = game.get("id")
                        if not gid:
                            continue
                        active_game = gid
                        map_obj = game.get("map")
                        if isinstance(map_obj, dict) and map_obj.get("bounds"):
                            bounds = map_obj["bounds"]
                            maps[map_obj.get("name") or "unknown"] = (
                                bounds["min"]["x"], bounds["min"]["y"],
                                bounds["max"]["x"], bounds["max"]["y"],
                            )
                        # NOTE: segment sequenceNumber inside a full state is always 1
                        # (it is round-relative), so the real round comes from the
                        # structural game-started-round delta tracked in active_round.
                        number = active_round.get(gid)
                        if number is None:
                            continue
                        key = (gid, number)
                        rd = rounds.setdefault(key, _new_round(gid, number))
                        rd["buy_end_ms"] = ts
                        for team in game.get("teams") or ():
                            if team.get("side"):
                                sides.setdefault(key, {})[team["id"]] = team["side"]
                            for player in team.get("players") or ():
                                position = player.get("position") or {}
                                x, y = position.get("x"), position.get("y")
                                if x is None or y is None:
                                    continue
                                items = [i.get("id") for i in ((player.get("inventory") or {}).get("items") or [])]
                                roster_row = roster.get(gid, {}).get(str(player.get("id")))
                                setups.append((
                                    gid, number, str(player.get("id")), player.get("name"),
                                    team.get("id"), team.get("side"),
                                    (roster_row[1] if roster_row else (player.get("character") or {}).get("name")),
                                    float(x), float(y), pick_primary(items),
                                    1 if "operator" in items else 0,
                                ))

                if etype == "team-won-round":
                    for game in delta.get("games") or ():
                        gid = game.get("id")
                        for seg in game.get("segments") or ():
                            if seg.get("type") != ROUND:
                                continue
                            number = seg.get("sequenceNumber")
                            if number is None:
                                continue
                            rd = rounds.setdefault((gid, number), _new_round(gid, number))
                            for team in seg.get("teams") or ():
                                if team.get("won"):
                                    rd["winner_team_id"] = team["id"]
                                    rd["win_type"] = team.get("winType") or seg.get("winType")
                            if seg.get("winType"):
                                rd["win_type"] = seg["winType"]

                if etype == "player-completed-plantBomb":
                    actor = event.get("actor") or {}
                    state = actor.get("state") or {}
                    gid = active_game
                    number = active_round.get(gid) if gid else None
                    if not gid or number is None:
                        continue
                    position = (state.get("game") or {}).get("position") or {}
                    if position.get("x") is None:
                        # fall back to the full state attached to the plant event
                        for game in (event.get("seriesState") or {}).get("games") or ():
                            for team in game.get("teams") or ():
                                for player in team.get("players") or ():
                                    if str(player.get("id")) == str(actor.get("id")) and (player.get("position") or {}).get("x") is not None:
                                        position = player["position"]
                                        gid = game.get("id") or gid
                                        state = {**state, "teamId": team.get("id"), "side": team.get("side")}
                                        break
                    if position.get("x") is None:
                        continue
                    rd = rounds.setdefault((gid, number), _new_round(gid, number))
                    rd["plant_x"] = float(position["x"])
                    rd["plant_y"] = float(position["y"])
                    rd["plant_team_id"] = state.get("teamId")
                    rd["plant_player_id"] = str(actor.get("id"))
                    if state.get("side") and state.get("teamId"):
                        sides.setdefault((gid, number), {})[state["teamId"]] = state["side"]

                if etype == "player-killed-player":
                    actor = event.get("actor") or {}
                    target = event.get("target") or {}
                    astate = actor.get("state") or {}
                    tstate = target.get("state") or {}
                    gid = active_game
                    number = active_round.get(gid) if gid else None
                    if not gid or number is None:
                        continue
                    killer_game = astate.get("game") or {}
                    victim_game = tstate.get("game") or {}
                    kpos = killer_game.get("position") or {}
                    vpos = victim_game.get("position") or {}
                    killer_id = str(actor.get("id"))
                    weapon = None
                    cumulative = killer_game.get("weaponKills") or {}
                    previous = weapon_cumulative.get((gid, killer_id), {})
                    best = 0
                    for name, count in cumulative.items():
                        if count > previous.get(name, 0) and count - previous.get(name, 0) >= best:
                            weapon, best = name, count - previous.get(name, 0)
                    weapon_cumulative[(gid, killer_id)] = dict(cumulative)
                    key = (gid, number)
                    is_first = 0 if key in first_kill_seen else 1
                    first_kill_seen.add(key)
                    if astate.get("side") and astate.get("teamId"):
                        sides.setdefault(key, {})[astate["teamId"]] = astate["side"]
                    if tstate.get("side") and tstate.get("teamId"):
                        sides.setdefault(key, {})[tstate["teamId"]] = tstate["side"]
                    kills.append((
                        gid, number,
                        (ts - (rounds.get(key, {}).get("buy_end_ms") or ts)) if ts else None,
                        killer_id, astate.get("name"), astate.get("teamId"), astate.get("side"), weapon,
                        str(target.get("id")), tstate.get("name"), tstate.get("teamId"), tstate.get("side"),
                        kpos.get("x"), kpos.get("y"), vpos.get("x"), vpos.get("y"), is_first,
                    ))

    result.rounds = [tuple(r.values()) for r in rounds.values()]
    result.sides = [
        (gid, number, team_id, side)
        for (gid, number), team_sides in sides.items()
        for team_id, side in team_sides.items()
    ]
    result.setups = setups
    result.kills = kills
    result.mapinfo = [(name, *bounds) for name, bounds in maps.items()]
    return result


def parse_supplement(path: Path, rounds_by_game: dict[str, list], sides: dict[tuple[str, int], dict[str, str]],
                     roster: dict[str, dict[str, tuple[str, str]]], series_id: str) -> list:
    """Join each ability cast to its round, side and agent.

    Returns rows in the ``casts`` column order:
    series_id, game_id, player_id, round_number, t_ms, ability, slot, x, y,
    aim_x, aim_y, in_grid, charges, team_id, agent, side
    """
    casts: list = []
    if not path.is_file():
        return casts
    decompressor = zstandard.ZstdDecompressor()
    windows: dict[str, list] = {}
    for gid, items in rounds_by_game.items():
        starts = sorted((r["start_ms"], r["end_ms"] or 10**15, r["round_number"]) for r in items if r["start_ms"])
        windows[gid] = starts
    with open(path, "rb") as handle:
        for line in io.BufferedReader(decompressor.stream_reader(handle)):
            if not line.strip():
                continue
            record = orjson.loads(line)
            gid = record.get("game_id")
            occurred = iso_ms(record.get("occurred_at"))
            if not gid or occurred is None:
                continue
            number = None
            for start, end, candidate in windows.get(gid, ()):
                if start <= occurred <= end:
                    number = candidate
                    break
            if number is None:
                continue
            interpolated = record.get("interpolated") or {}
            position = interpolated.get("position") or {}
            view = interpolated.get("view") or {}
            x, y = position.get("x"), position.get("y")
            if x is None or y is None:
                continue
            buy_end = next((r["buy_end_ms"] for r in rounds_by_game[gid] if r["round_number"] == number), None)
            team_agent = roster.get(gid, {}).get(str(record.get("player_id")))
            casts.append((
                series_id, gid, str(record.get("player_id")), number,
                (occurred - buy_end) if buy_end else None,
                record.get("ability"), record.get("slot"),
                float(x), float(y), view.get("x"), view.get("y"),
                1 if record.get("in_grid") else 0,
                record.get("charges_consumed"),
                team_agent[0] if team_agent else None,
                team_agent[1] if team_agent else None,
                sides.get((gid, number), {}).get(team_agent[0]) if team_agent else None,
            ))
    return casts


def process_series(job: tuple) -> SeriesResult:
    data_dir, row, roster = job
    series_id = row["series_id"]
    try:
        result = parse_feed(data_dir / row["file"], roster)
        rounds_by_game: dict[str, list] = {}
        for r in result.rounds:
            rounds_by_game.setdefault(r[0], []).append({
                "round_number": r[1], "start_ms": r[2], "buy_end_ms": r[3], "end_ms": r[4],
            })
        side_lookup: dict[tuple[str, int], dict[str, str]] = {}
        for gid, number, team_id, side in result.sides:
            side_lookup.setdefault((gid, number), {})[team_id] = side
        supplement = row.get("ability_supplement")
        result.casts = parse_supplement(
            data_dir / supplement if supplement else Path("/nonexistent"),
            rounds_by_game, side_lookup, roster, series_id,
        )
        return result
    except Exception as exc:  # pragma: no cover - surfaced by the CLI
        return SeriesResult(series_id=series_id, error=f"{type(exc).__name__}: {exc}")


# --------------------------------------------------------------------------- #
# database build
# --------------------------------------------------------------------------- #
def insert_batch(conn, table: str, columns: list[str], rows: list[tuple], batch: int = 40_000) -> None:
    if not rows:
        return
    placeholders = ",".join("?" * len(columns))
    sql = f"INSERT OR REPLACE INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
    for i in range(0, len(rows), batch):
        conn.executemany(sql, rows[i:i + batch])


def build(limit: int | None = None, workers: int | None = None, fresh: bool = False) -> dict:
    if not (DATA_DIR / "val" / "series.csv").is_file():
        raise SystemExit(f"GRID data not found at {DATA_DIR}. Set STL_DATA_DIR.")
    if fresh and DB_PATH.exists():
        for suffix in ("", "-wal", "-shm"):
            Path(str(DB_PATH) + suffix).unlink(missing_ok=True)
    conn = db.connect(DB_PATH)
    db.init_db(conn)

    start = time.time()
    series_rows = read_csv(DATA_DIR / "val" / "series.csv")
    series_rows = [r for r in series_rows if (DATA_DIR / r["file"]).is_file()]
    if limit:
        series_rows = series_rows[:limit]
    series_ids = {r["series_id"] for r in series_rows}

    games = [g for g in read_csv(DATA_DIR / "meta" / "games.csv")
             if g["title"] == "val" and g["series_id"] in series_ids
             and (g.get("session_valid") or "True").lower() == "true"]
    valid_game_ids = {g["game_id"] for g in games}
    valid_series_ids = {g["series_id"] for g in games}
    series_rows = [r for r in series_rows if r["series_id"] in valid_series_ids]

    rosters = [r for r in read_csv(DATA_DIR / "meta" / "rosters.csv")
               if r["title"] == "val" and r["game_id"] in valid_game_ids]

    roster_lookup: dict[str, dict[str, tuple[str, str]]] = {}
    for r in rosters:
        roster_lookup.setdefault(r["game_id"], {})[r["player_id"]] = (r["team_id"], r["character_name"])

    teams: dict[str, dict] = {}
    for g in games:
        for tid, tname in ((g["team1_id"], g["team1_name"]), (g["team2_id"], g["team2_name"])):
            entry = teams.setdefault(tid, {"name": tname, "games": 0, "series": set()})
            entry["games"] += 1
            entry["series"].add(g["series_id"])

    insert_batch(conn, "series", ["series_id", "event", "stage", "scheduled_start", "teams_label"],
                 [(r["series_id"], r["event"], r["stage"], r["scheduled_start"], r["teams"]) for r in series_rows])
    insert_batch(conn, "games",
                 ["game_id", "series_id", "game_number", "map", "patch", "started_at", "winner_team_id",
                  "team1_id", "team1_name", "team1_side", "team2_id", "team2_name", "team2_side",
                  "team1_score", "team2_score", "event"],
                 [(g["game_id"], g["series_id"], int(g["game_number"]), g["map"], g["patch"], g["started_at"],
                   g["winner_team_id"], g["team1_id"], g["team1_name"], g["team1_side"], g["team2_id"],
                   g["team2_name"], g["team2_side"], int(g["team1_score"] or 0), int(g["team2_score"] or 0),
                   next((s["event"] for s in series_rows if s["series_id"] == g["series_id"]), None))
                  for g in games])
    insert_batch(conn, "game_players", ["game_id", "player_id", "player_name", "team_id", "team_name", "side", "agent"],
                 [(r["game_id"], r["player_id"], r["player_name"], r["team_id"], r["team_name"], r["side"], r["character_name"])
                  for r in rosters])
    insert_batch(conn, "teams", ["team_id", "name", "games", "series"],
                 [(tid, e["name"], e["games"], len(e["series"])) for tid, e in teams.items()])
    conn.commit()

    jobs = [(DATA_DIR, row, roster_lookup) for row in series_rows]
    n_workers = workers or max(1, (os.cpu_count() or 4))
    processed = errors = 0
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        futures = {pool.submit(process_series, job): job[1]["series_id"] for job in jobs}
        for done, future in enumerate(as_completed(futures), 1):
            res = future.result()
            if res.error:
                errors += 1
                print(f"  ! {res.series_id}: {res.error}", file=sys.stderr)
                continue
            insert_batch(conn, "rounds",
                         ["game_id", "round_number", "start_ms", "buy_end_ms", "end_ms", "winner_team_id",
                          "win_type", "plant_x", "plant_y", "plant_team_id", "plant_player_id"], res.rounds)
            insert_batch(conn, "round_sides", ["game_id", "round_number", "team_id", "side"], res.sides)
            insert_batch(conn, "setups",
                         ["game_id", "round_number", "player_id", "player_name", "team_id", "side", "agent",
                          "x", "y", "weapon", "has_operator"], res.setups)
            insert_batch(conn, "kills",
                         ["game_id", "round_number", "t_ms", "killer_id", "killer_name", "killer_team_id",
                          "killer_side", "weapon", "victim_id", "victim_name", "victim_team_id", "victim_side",
                          "x", "y", "victim_x", "victim_y", "is_first"], res.kills)
            insert_batch(conn, "casts",
                         ["series_id", "game_id", "player_id", "round_number", "t_ms", "ability", "slot",
                          "x", "y", "aim_x", "aim_y", "in_grid", "charges", "team_id", "agent", "side"], res.casts)
            insert_batch(conn, "mapinfo", ["map", "min_x", "min_y", "max_x", "max_y"], res.mapinfo)
            processed += 1
            conn.commit()
            if done % 25 == 0 or done == len(jobs):
                rate = done / max(time.time() - t0, 1e-6)
                eta = (len(jobs) - done) / max(rate, 1e-6)
                print(f"  {done}/{len(jobs)} series  {rate:.1f}/s  eta {eta/60:.1f} min", flush=True)

    print("denormalising map ...", flush=True)
    for table in ("casts", "setups", "kills"):
        conn.execute(
            f"UPDATE {table} SET map = (SELECT g.map FROM games g WHERE g.game_id = {table}.game_id)"
        )
    conn.commit()

    from .zones import compute_sites_and_mapinfo
    compute_sites_and_mapinfo(conn)
    db.build_indexes(conn)
    db.set_meta(conn, "built_at", datetime.now().isoformat(timespec="seconds"))
    db.set_meta(conn, "series_count", str(processed))
    db.set_meta(conn, "series_errors", str(errors))
    conn.commit()

    counts = {table: conn.execute(f"SELECT COUNT(*) c FROM {table}").fetchone()["c"]
              for table in ("games", "rounds", "setups", "kills", "casts", "sites")}
    counts["seconds"] = round(time.time() - start, 1)
    counts["errors"] = errors
    conn.close()
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the SkyScout database from GRID data")
    parser.add_argument("--limit", type=int, default=None, help="only the first N series (smoke tests)")
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--fresh", action="store_true", help="delete an existing database first")
    args = parser.parse_args(argv)
    print(f"data: {DATA_DIR}")
    print(f"db:   {DB_PATH}")
    counts = build(limit=args.limit, workers=args.workers, fresh=args.fresh)
    print("done:", counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
