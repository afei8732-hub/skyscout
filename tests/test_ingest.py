"""The feed format has traps (round numbers inside full states reset to 1).
These tests lock the parsing behaviour down with a synthetic GRID series.
"""
from __future__ import annotations

import json
import zstandard

from skyscout.ingest import iso_ms, parse_feed, parse_supplement, pick_primary


def _envelope(ts: str, events: list) -> bytes:
    return json.dumps({"occurredAt": ts, "events": events}).encode() + b"\n"


def _round_delta(game_id: str, number: int, finished: bool = False, won_by: str | None = None):
    seg = {
        "id": f"round-{number}", "type": "round", "sequenceNumber": number,
        "started": not finished, "finished": finished,
        "startedAt": "2026-01-01T00:00:00.000Z",
    }
    if won_by:
        seg["teams"] = [{"id": won_by, "won": True, "winType": "elimination"}]
    return {"games": [{"id": game_id, "segments": [seg]}]}


def _full_state(game_id: str):
    players = [
        {"id": "p1", "name": "Alpha", "position": {"x": 100.0, "y": 100.0},
         "inventory": {"items": [{"id": "vandal"}]}, "character": {"name": "jett"}},
        {"id": "p2", "name": "Bravo", "position": {"x": 120.0, "y": 110.0},
         "inventory": {"items": [{"id": "operator"}, {"id": "classic"}]}, "character": {"name": "chamber"}},
    ]
    away = [
        {"id": "p3", "name": "Charlie", "position": {"x": 900.0, "y": 900.0},
         "inventory": {"items": [{"id": "phantom"}]}, "character": {"name": "omen"}},
    ]
    return {
        "games": [{
            "id": game_id,
            "map": {"name": "ascent", "bounds": {"min": {"x": 0, "y": 0}, "max": {"x": 1000, "y": 1000}}},
            "segments": [{"id": "round-1", "type": "round", "sequenceNumber": 1}],
            "teams": [
                {"id": "t1", "side": "attacker", "players": players},
                {"id": "t2", "side": "defender", "players": away},
            ],
        }]
    }


def test_iso_ms():
    assert iso_ms("2026-01-01T00:00:01.000Z") == 1767225601000
    assert iso_ms(None) is None
    assert iso_ms("nonsense") is None


def test_pick_primary_prefers_operator():
    assert pick_primary(["classic", "operator", "melee"]) == "operator"
    assert pick_primary(["melee", "phantom", "classic"]) == "phantom"
    assert pick_primary(["melee"]) is None


def test_parse_feed_tracks_real_rounds(tmp_path):
    game_id = "g1"
    lines = [
        _envelope("2026-01-01T00:00:00.000Z", [
            {"type": "game-started-round", "seriesStateDelta": _round_delta(game_id, 1)}]),
        _envelope("2026-01-01T00:00:30.000Z", [
            {"type": "round-ended-freezetime", "includesFullState": True, "seriesState": _full_state(game_id)}]),
        _envelope("2026-01-01T00:00:40.000Z", [
            {"type": "player-killed-player", "actor": {"id": "p2", "state": {
                "name": "Bravo", "teamId": "t1", "side": "attacker",
                "game": {"position": {"x": 120.0, "y": 110.0}, "weaponKills": {"operator": 1}}}},
             "target": {"id": "p3", "state": {
                 "name": "Charlie", "teamId": "t2", "side": "defender",
                 "game": {"position": {"x": 900.0, "y": 900.0}}}}}]), 
        _envelope("2026-01-01T00:00:50.000Z", [
            {"type": "player-completed-plantBomb", "actor": {"id": "p1", "state": {
                "teamId": "t1", "side": "attacker", "game": {"position": {"x": 210.0, "y": 500.0}}}}}]), 
        _envelope("2026-01-01T00:01:30.000Z", [
            {"type": "team-won-round", "seriesStateDelta": _round_delta(game_id, 1, won_by="t1")}]),
        _envelope("2026-01-01T00:01:31.000Z", [
            {"type": "game-ended-round", "seriesStateDelta": _round_delta(game_id, 1, finished=True)}]),
        # round 2 starts; the full state's inner segment number is still 1
        _envelope("2026-01-01T00:02:00.000Z", [
            {"type": "game-started-round", "seriesStateDelta": _round_delta(game_id, 2)}]),
        _envelope("2026-01-01T00:02:30.000Z", [
            {"type": "round-ended-freezetime", "includesFullState": True, "seriesState": _full_state(game_id)}]),
    ]
    path = tmp_path / "events_1_grid.jsonl.zst"
    raw = b"".join(lines)
    path.write_bytes(zstandard.ZstdCompressor().compress(raw))

    roster = {game_id: {"p1": ("t1", "jett"), "p2": ("t1", "chamber"),
                        "p3": ("t2", "omen")}}
    result = parse_feed(path, roster)

    assert len(result.rounds) == 2, "both rounds must survive the full-state seq=1 trap"
    rounds = {(r[1]): r for r in result.rounds}
    assert rounds[1][5] == "t1" and rounds[1][7] == 210.0 and rounds[1][8] == 500.0
    assert len(result.setups) == 6  # 3 players x 2 buy-end snapshots
    assert {s[1] for s in result.setups} == {1, 2}
    assert rounds[2][3] == iso_ms("2026-01-01T00:02:30.000Z")
    assert len(result.kills) == 1
    kill = result.kills[0]
    assert kill[7] == "operator" and kill[1] == 1
    assert result.mapinfo[0][0] == "ascent"

    # supplement joins by timestamp and carries side/team/agent
    sup_line = json.dumps({
        "series_id": "1", "game_id": game_id, "player_id": "p2",
        "occurred_at": "2026-01-01T00:00:45.000Z", "ability": "trademark",
        "slot": "GRENADE", "charges_consumed": 1, "in_grid": True,
        "interpolated": {"position": {"x": 300.0, "y": 400.0}, "view": {"x": 0.7, "y": 0.7}},
    }).encode() + b"\n"
    sup_path = tmp_path / "1.jsonl.zst"
    sup_path.write_bytes(zstandard.ZstdCompressor().compress(sup_line))
    by_game = {game_id: [{"round_number": r[1], "start_ms": r[2], "buy_end_ms": r[3], "end_ms": r[4]}
                         for r in result.rounds]}
    sides = {(game_id, 1): {"t1": "attacker", "t2": "defender"},
             (game_id, 2): {"t1": "attacker", "t2": "defender"}}
    casts = parse_supplement(sup_path, by_game, sides, roster, "1")
    assert len(casts) == 1
    cast = casts[0]
    assert cast[3] == 1 and cast[13] == "t1" and cast[14] == "chamber" and cast[15] == "attacker"
    assert cast[4] == 15_000
