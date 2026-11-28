from fastapi.testclient import TestClient

from skyscout import api as api_module
from tests.conftest import TEAM_A, TEAM_B


def client(sample_db, monkeypatch):
    monkeypatch.setattr(api_module, "DB_PATH", sample_db)
    return TestClient(api_module.app)


def test_health(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    body = c.get("/api/health").json()
    assert body["ok"] is True
    assert body["counts"]["casts"] == 5


def test_bootstrap(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    body = c.get("/api/bootstrap").json()
    assert {t["name"] for t in body["teams"]} == {"Sentinels", "Cloud9"}
    assert body["maps"][0]["map"] == "ascent"
    assert body["cloud9"][0]["team_id"] == TEAM_B
    assert body["coverage"]["games"] == 1


def test_heatmap_endpoint(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    r = c.get("/api/heatmap", params={"map": "ascent", "team_id": TEAM_A, "side": "attacker"})
    assert r.status_code == 200
    body = r.json()
    assert body["n"] == 4 and body["bins"] == 46
    assert len(body["sites"]) == 2


def test_heatmap_requires_map(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    assert c.get("/api/heatmap").status_code == 422


def test_brief_endpoints(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    body = c.get("/api/brief", params={"map": "ascent", "team_id": TEAM_A, "side": "attacker"}).json()
    assert body["team"]["name"] == "Sentinels"
    assert body["counters"]
    md = c.get("/api/brief.md", params={"map": "ascent", "team_id": TEAM_A, "side": "attacker"})
    assert md.status_code == 200
    assert "# Sentinels" in md.text and "## Counters" in md.text
    assert "GRID" in md.text


def test_operator_endpoint(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    body = c.get("/api/operator", params={"map": "ascent", "team_id": TEAM_A, "side": "attacker"}).json()
    assert body["stats"]["op_kills"] == 1
    assert body["sightlines"]


def test_personnel_endpoint(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    crew = c.get("/api/personnel", params={"map": "ascent", "team_id": TEAM_A, "side": "attacker"}).json()
    assert {p["name"] for p in crew} == {"Alpha", "Bravo", "Delta"}


def test_compare_and_options(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    assert c.get("/api/compare", params={"map": "ascent", "team_a": TEAM_A, "team_b": TEAM_B}).json()["zones"]
    opts = c.get("/api/options", params={"map": "ascent", "team_id": TEAM_A, "side": "attacker"}).json()
    assert len(opts["players"]) == 3


def test_index_served(sample_db, monkeypatch):
    c = client(sample_db, monkeypatch)
    r = c.get("/")
    assert r.status_code == 200
    assert "SkyScout" in r.text
