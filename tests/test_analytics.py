import pytest

from skyscout import analytics, brief
from skyscout.analytics import Filters
from tests.conftest import TEAM_A, TEAM_B


def make_filters(**kw):
    base = dict(map="ascent", team_id=TEAM_A)
    base.update(kw)
    return Filters(**base)


@pytest.mark.usefixtures("sample_db")
def test_heatmap_bins_and_zones():
    heat = analytics.heatmap(make_filters(side="attacker"))
    assert heat["n"] == 4
    assert heat["rounds"] == 1
    assert heat["mapinfo"]["max_x"] == 1000
    assert heat["sites"][0]["label"] in {"A", "B"}
    zones = {z["zone"]: z for z in heat["zones"]}
    assert zones["A Site"]["n"] == 3
    assert zones["B Site"]["n"] == 1
    assert abs(zones["A Site"]["pct"] - 75.0) < 0.01
    assert sum(n for _, _, n in heat["cells"]) == 4
    assert heat["zone_abilities"]["A Site"][0]["ability"] in {"trapwire", "updraft"}


@pytest.mark.usefixtures("sample_db")
def test_heatmap_filters_are_applied():
    heat = analytics.heatmap(make_filters(side="attacker", ability="trapwire"))
    assert heat["n"] == 2
    late = analytics.heatmap(make_filters(side="attacker", phase="late"))
    assert late["n"] == 1  # only the 80 s updraft


@pytest.mark.usefixtures("sample_db")
def test_heatmap_other_team_side():
    defence = analytics.heatmap(make_filters(team_id=TEAM_B, side="defender"))
    assert defence["n"] == 1
    assert defence["zones"][0]["zone"] == "B Site"


@pytest.mark.usefixtures("sample_db")
def test_operator_profile():
    op = analytics.operator_profile(make_filters(side="attacker"))
    assert op["stats"]["op_rounds"] == 1
    assert op["stats"]["op_kills"] == 1
    assert op["stats"]["kills_per_op_round"] == 1.0
    assert op["stats"]["median_kill_distance"] > 0
    assert op["players"][0]["key"] == "Bravo"
    assert op["hold_zones"][0]["zone"] == "A Site"
    line = op["sightlines"][0]
    assert (line["x"], line["vx"]) == (210.0, 800.0)


@pytest.mark.usefixtures("sample_db")
def test_attack_sites_and_conversion():
    attack = analytics.attack_sites(Filters(map="ascent", team_id=TEAM_A))
    assert attack["total"] == 1
    assert attack["sites"][0]["site"] == "A"
    assert attack["sites"][0]["pct"] == 100.0
    assert attack["sites"][0]["won_pct"] == 100.0


@pytest.mark.usefixtures("sample_db")
def test_pace():
    pace = analytics.pace(make_filters(side="attacker"))
    assert pace["first_utility_median_s"] == 5.0
    assert pace["first_contact_median_s"] == 45.0


@pytest.mark.usefixtures("sample_db")
def test_options():
    opts = analytics.options(make_filters(side="attacker"))
    assert {a["key"] for a in opts["agents"]} == {"cypher", "chamber", "jett"}
    assert {p["name"] for p in opts["players"]} == {"Alpha", "Bravo", "Delta"}


@pytest.mark.usefixtures("sample_db")
def test_team_overview():
    overview = analytics.team_overview(TEAM_A)
    assert overview["team"]["name"] == "Sentinels"
    sides = {s["side"]: s for s in overview["sides"]}
    assert sides["attacker"]["pct"] == 50.0  # won 1 of 2


@pytest.mark.usefixtures("sample_db")
def test_compare():
    data = analytics.compare("ascent", "defender", TEAM_A, TEAM_B)
    assert data["a"]["casts"] == 0
    assert data["b"]["casts"] == 1
    assert data["zones"]


@pytest.mark.usefixtures("sample_db")
def test_brief_is_grounded():
    data = brief.build(TEAM_A, "ascent", "attacker")
    assert data["team"]["name"] == "Sentinels"
    assert data["sample"]["rounds"] == 1
    assert data["findings"], "brief must produce findings"
    assert any("A Site" in f["text"] or "A" in f["text"] for f in data["findings"])
    assert data["counters"]
    for finding in data["findings"]:
        assert finding["n"] >= 0
        assert finding["confidence"] in {"low", "medium", "high", "high"}


@pytest.mark.usefixtures("sample_db")
def test_brief_handles_empty_slice():
    data = brief.build(TEAM_A, "ascent", "defender")  # no Sentinels defensive casts
    assert data["sample"]["rounds"] == 0
    assert data["counters"]
    assert "not enough" in data["headline"]


@pytest.mark.usefixtures("sample_db")
def test_personnel():
    crew = analytics.personnel(make_filters(side="attacker"))
    by_name = {p["name"]: p for p in crew}
    assert set(by_name) == {"Alpha", "Bravo", "Delta"}
    assert by_name["Alpha"]["casts"] == 2
    assert by_name["Alpha"]["agent"] == "cypher"
    assert by_name["Alpha"]["zone"] == "A Site"
    assert by_name["Bravo"]["op_rounds"] == 1
    assert by_name["Bravo"]["op_zone"] == "A Site"
