"""Site derivation must be driven by real plants, labelled by map anchors."""
from skyscout import db
from skyscout.config import SITE_ANCHORS
from skyscout.zones import classify, compute_sites_and_mapinfo, load_mapinfo, load_sites


def _db(tmp_path):
    conn = db.connect(tmp_path / "z.sqlite")
    db.init_db(conn)
    return conn


def test_sites_are_labelled_from_anchors(tmp_path):
    conn = _db(tmp_path)
    conn.execute("INSERT INTO games(game_id,map) VALUES ('g1','lotus')")
    conn.execute("INSERT INTO mapinfo(map,min_x,min_y,max_x,max_y) VALUES ('lotus',300,-5500,11000,6550)")
    offsets = [(40, -30), (-20, 60), (90, 10)]
    rows = []
    number = 0
    for dx, dy in offsets:
        for letter, (x, y) in SITE_ANCHORS["lotus"].items():
            number += 1
            rows.append(("g1", number, (x + dx) * 1.0, (y + dy) * 1.0, "t1", "p1"))
    # rounds schema: game_id, round_number, start_ms, buy_end_ms, end_ms, winner, win_type, plant_x, plant_y, plant_team, plant_player
    conn.executemany(
        "INSERT INTO rounds(game_id,round_number,plant_x,plant_y,plant_team_id,plant_player_id) "
        "VALUES (?,?,?,?,?,?)", rows)
    conn.commit()
    compute_sites_and_mapinfo(conn)
    sites = {s["label"]: s for s in load_sites(conn, "lotus")}
    assert set(sites) == {"A", "B", "C"}
    for letter, (x, y) in SITE_ANCHORS["lotus"].items():
        assert sites[letter]["x"] == x and sites[letter]["y"] == y
        assert sites[letter]["n"] == len(offsets)
        assert sites[letter]["radius"] >= 450
    conn.close()


def test_classify_site_approach_mid():
    sites = [
        {"label": "A", "x": 0.0, "y": 0.0, "radius": 400.0},
        {"label": "B", "x": 4000.0, "y": 0.0, "radius": 400.0},
    ]
    info = {"min_x": -2000, "min_y": -2000, "max_x": 6000, "max_y": 2000,
            "att_spawn_x": -1800, "att_spawn_y": 0}
    assert classify(50, 50, sites, info) == "A Site"
    assert classify(800, 0, sites, info) == "A Approach"
    assert classify(2000, 0, sites, info) == "Mid"
    assert classify(-1900, 0, sites, info) == "Attacker Spawn"
    assert classify(6000, 1900, sites, info) == "Rotate / Other"
    assert classify(0, 0, [], info) == "Unmapped"


def test_load_mapinfo(tmp_path):
    conn = _db(tmp_path)
    conn.execute("INSERT INTO mapinfo(map,min_x,min_y,max_x,max_y) VALUES ('ascent',0,0,10,10)")
    conn.commit()
    assert load_mapinfo(conn, "ascent")["max_x"] == 10
    assert load_mapinfo(conn, "nope") is None
    conn.close()
