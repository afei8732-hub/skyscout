import pytest

from skyscout import analytics, db

TEAM_A = "9001"   # scouted opponent
TEAM_B = "9002"   # Cloud9
GAME = "game-1"


@pytest.fixture()
def sample_db(tmp_path, monkeypatch):
    path = tmp_path / "test.sqlite"
    conn = db.connect(path)
    db.init_db(conn)
    c = conn

    c.executemany("INSERT INTO teams(team_id,name,games,series) VALUES (?,?,?,?)",
                  [(TEAM_A, "Sentinels", 1, 1), (TEAM_B, "Cloud9", 1, 1)])
    c.execute("INSERT INTO series VALUES ('s1','Test Cup','Final','2026-01-01','Sentinels vs Cloud9')")
    c.execute(
        "INSERT INTO games(game_id,series_id,game_number,map,patch,started_at,winner_team_id,"
        "team1_id,team1_name,team1_side,team2_id,team2_name,team2_side,team1_score,team2_score,event) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (GAME, "s1", 1, "ascent", "12.00", "2026-01-01T00:00:00Z", TEAM_A,
         TEAM_A, "Sentinels", "attacker", TEAM_B, "Cloud9", "defender", 2, 0, "Test Cup"),
    )
    players = [
        ("p1", "Alpha", TEAM_A, "Sentinels", "attacker", "cypher"),
        ("p2", "Bravo", TEAM_A, "Sentinels", "attacker", "chamber"),
        ("p3", "Delta", TEAM_A, "Sentinels", "attacker", "jett"),
        ("p4", "Echo", TEAM_B, "Cloud9", "defender", "omen"),
        ("p5", "Foxtrot", TEAM_B, "Cloud9", "defender", "viper"),
    ]
    c.executemany("INSERT INTO game_players VALUES (?,?,?,?,?,?,?)",
                  [(GAME, pid, name, tid, tname, side, agent)
                   for pid, name, tid, tname, side, agent in players])

    c.execute("INSERT INTO mapinfo(map,min_x,min_y,max_x,max_y,att_spawn_x,att_spawn_y,def_spawn_x,def_spawn_y) "
              "VALUES ('ascent',0,0,1000,1000,100,100,900,900)")
    c.executemany("INSERT INTO sites VALUES (?,?,?,?,?,?)", [
        ("ascent", "A", 200.0, 500.0, 150.0, 10),
        ("ascent", "B", 800.0, 500.0, 150.0, 10),
    ])
    c.executemany(
        "INSERT INTO rounds(game_id,round_number,start_ms,buy_end_ms,end_ms,winner_team_id,win_type,"
        "plant_x,plant_y,plant_team_id,plant_player_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [
            (GAME, 1, 0, 30_000, 120_000, TEAM_A, "elimination", 210.0, 500.0, TEAM_A, "p1"),
            (GAME, 2, 130_000, 160_000, 250_000, TEAM_B, "elimination", None, None, None, None),
        ],
    )
    c.executemany("INSERT INTO round_sides VALUES (?,?,?,?)", [
        (GAME, 1, TEAM_A, "attacker"), (GAME, 1, TEAM_B, "defender"),
        (GAME, 2, TEAM_A, "attacker"), (GAME, 2, TEAM_B, "defender"),
    ])
    c.executemany(
        "INSERT INTO setups(game_id,round_number,player_id,player_name,team_id,side,agent,x,y,weapon,has_operator,map) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (GAME, 1, "p1", "Alpha", TEAM_A, "attacker", "cypher", 200.0, 500.0, "vandal", 0, "ascent"),
            (GAME, 1, "p2", "Bravo", TEAM_A, "attacker", "chamber", 210.0, 510.0, "operator", 1, "ascent"),
            (GAME, 1, "p3", "Delta", TEAM_A, "attacker", "jett", 220.0, 500.0, "vandal", 0, "ascent"),
            (GAME, 1, "p4", "Echo", TEAM_B, "defender", "omen", 800.0, 500.0, "phantom", 0, "ascent"),
            (GAME, 1, "p5", "Foxtrot", TEAM_B, "defender", "viper", 810.0, 510.0, "operator", 1, "ascent"),
            (GAME, 2, "p1", "Alpha", TEAM_A, "attacker", "cypher", 210.0, 500.0, "vandal", 0, "ascent"),
            (GAME, 2, "p2", "Bravo", TEAM_A, "attacker", "chamber", 800.0, 520.0, "vandal", 0, "ascent"),
            (GAME, 2, "p3", "Delta", TEAM_A, "attacker", "jett", 205.0, 490.0, "vandal", 0, "ascent"),
            (GAME, 2, "p4", "Echo", TEAM_B, "defender", "omen", 800.0, 500.0, "phantom", 0, "ascent"),
            (GAME, 2, "p5", "Foxtrot", TEAM_B, "defender", "viper", 820.0, 500.0, "operator", 1, "ascent"),
        ],
    )
    casts = [
        ("s1", GAME, "p1", 1, 5_000, "trapwire", "GRENADE", 200.0, 500.0, 0.7, 0.7, 1, 1, TEAM_A, "cypher", "attacker", "ascent"),
        ("s1", GAME, "p1", 1, 6_000, "trapwire", "GRENADE", 210.0, 505.0, 0.7, 0.7, 1, 1, TEAM_A, "cypher", "attacker", "ascent"),
        ("s1", GAME, "p2", 1, 40_000, "slow-orb", "ABILITY_1", 800.0, 500.0, -0.7, 0.1, 1, 1, TEAM_A, "chamber", "attacker", "ascent"),
        ("s1", GAME, "p3", 1, 80_000, "updraft", "ABILITY_1", 205.0, 495.0, 0.1, 0.9, 1, 1, TEAM_A, "jett", "attacker", "ascent"),
        ("s1", GAME, "p4", 1, 50_000, "dark-cover", "ABILITY_1", 800.0, 500.0, 0.1, -0.9, 1, 1, TEAM_B, "omen", "defender", "ascent"),
    ]
    c.executemany("INSERT INTO casts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", casts)
    c.execute(
        "INSERT INTO kills(game_id,round_number,t_ms,killer_id,killer_name,killer_team_id,killer_side,"
        "weapon,victim_id,victim_name,victim_team_id,victim_side,x,y,victim_x,victim_y,is_first,map) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (GAME, 1, 45_000, "p2", "Bravo", TEAM_A, "attacker", "operator",
         "p4", "Echo", TEAM_B, "defender", 210.0, 510.0, 800.0, 500.0, 1, "ascent"),
    )
    c.commit()
    c.close()

    monkeypatch.setattr(analytics, "_conn", lambda: db.connect(path))
    return path
