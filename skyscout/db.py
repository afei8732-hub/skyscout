"""SQLite schema and access helpers."""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS series (
    series_id       TEXT PRIMARY KEY,
    event           TEXT,
    stage           TEXT,
    scheduled_start TEXT,
    teams_label     TEXT
);

CREATE TABLE IF NOT EXISTS games (
    game_id       TEXT PRIMARY KEY,
    series_id     TEXT,
    game_number   INTEGER,
    map           TEXT,
    patch         TEXT,
    started_at    TEXT,
    winner_team_id TEXT,
    team1_id      TEXT,
    team1_name    TEXT,
    team1_side    TEXT,
    team2_id      TEXT,
    team2_name    TEXT,
    team2_side    TEXT,
    team1_score   INTEGER,
    team2_score   INTEGER,
    event         TEXT
);

CREATE TABLE IF NOT EXISTS game_players (
    game_id     TEXT,
    player_id   TEXT,
    player_name TEXT,
    team_id     TEXT,
    team_name   TEXT,
    side        TEXT,
    agent       TEXT,
    PRIMARY KEY (game_id, player_id)
);

CREATE TABLE IF NOT EXISTS rounds (
    game_id        TEXT,
    round_number   INTEGER,
    start_ms       INTEGER,
    buy_end_ms     INTEGER,
    end_ms         INTEGER,
    winner_team_id TEXT,
    win_type       TEXT,
    plant_x        REAL,
    plant_y        REAL,
    plant_team_id  TEXT,
    plant_player_id TEXT,
    PRIMARY KEY (game_id, round_number)
);

CREATE TABLE IF NOT EXISTS round_sides (
    game_id      TEXT,
    round_number INTEGER,
    team_id      TEXT,
    side         TEXT,
    PRIMARY KEY (game_id, round_number, team_id)
);

CREATE TABLE IF NOT EXISTS setups (
    game_id      TEXT,
    round_number INTEGER,
    player_id    TEXT,
    player_name  TEXT,
    team_id      TEXT,
    side         TEXT,
    agent        TEXT,
    x            REAL,
    y            REAL,
    weapon       TEXT,
    has_operator INTEGER,
    map          TEXT,
    PRIMARY KEY (game_id, round_number, player_id)
);

CREATE TABLE IF NOT EXISTS kills (
    game_id        TEXT,
    round_number   INTEGER,
    t_ms           INTEGER,
    killer_id      TEXT,
    killer_name    TEXT,
    killer_team_id TEXT,
    killer_side    TEXT,
    weapon         TEXT,
    victim_id      TEXT,
    victim_name    TEXT,
    victim_team_id TEXT,
    victim_side    TEXT,
    x              REAL,
    y              REAL,
    victim_x       REAL,
    victim_y       REAL,
    is_first       INTEGER,
    map            TEXT
);

CREATE TABLE IF NOT EXISTS casts (
    series_id     TEXT,
    game_id       TEXT,
    player_id     TEXT,
    round_number  INTEGER,
    t_ms          INTEGER,
    ability       TEXT,
    slot          TEXT,
    x             REAL,
    y             REAL,
    aim_x         REAL,
    aim_y         REAL,
    in_grid       INTEGER,
    charges       INTEGER,
    team_id       TEXT,
    agent         TEXT,
    side          TEXT,
    map           TEXT
);

CREATE TABLE IF NOT EXISTS mapinfo (
    map     TEXT PRIMARY KEY,
    min_x   REAL,
    min_y   REAL,
    max_x   REAL,
    max_y   REAL,
    att_spawn_x REAL,
    att_spawn_y REAL,
    def_spawn_x REAL,
    def_spawn_y REAL
);

CREATE TABLE IF NOT EXISTS sites (
    map    TEXT,
    label  TEXT,
    x      REAL,
    y      REAL,
    radius REAL,
    n      INTEGER,
    PRIMARY KEY (map, label)
);

CREATE TABLE IF NOT EXISTS teams (
    team_id TEXT PRIMARY KEY,
    name    TEXT,
    games   INTEGER,
    series  INTEGER
);
"""

INDEXES = """
CREATE INDEX IF NOT EXISTS ix_casts_map_team ON casts(map, team_id, side);
CREATE INDEX IF NOT EXISTS ix_casts_player ON casts(map, player_id);
CREATE INDEX IF NOT EXISTS ix_casts_agent ON casts(map, agent);
CREATE INDEX IF NOT EXISTS ix_casts_game ON casts(game_id, round_number);
CREATE INDEX IF NOT EXISTS ix_kills_game ON kills(game_id, round_number);
CREATE INDEX IF NOT EXISTS ix_kills_weapon ON kills(weapon, killer_team_id);
CREATE INDEX IF NOT EXISTS ix_kills_map ON kills(map, killer_team_id, killer_side);
CREATE INDEX IF NOT EXISTS ix_setups_game ON setups(game_id, round_number);
CREATE INDEX IF NOT EXISTS ix_setups_team ON setups(team_id, side);
CREATE INDEX IF NOT EXISTS ix_setups_map ON setups(map, team_id, side);
CREATE INDEX IF NOT EXISTS ix_rounds_game ON rounds(game_id);
CREATE INDEX IF NOT EXISTS ix_games_series ON games(series_id);
"""


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(path or Path(__file__).resolve().parent.parent / "var" / "skyscout.sqlite")
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=60)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA cache_size = -200000")
    conn.execute("PRAGMA temp_store = MEMORY")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def build_indexes(conn: sqlite3.Connection) -> None:
    conn.executescript(INDEXES)
    conn.commit()


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def get_meta(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default
