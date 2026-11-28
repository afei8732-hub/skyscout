"""Local FastAPI app. Binds to 127.0.0.1 only."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from . import analytics, brief, db
from .config import DB_PATH, PROJECT_ROOT

app = FastAPI(title="SkyScout", version="0.1.0", docs_url="/api/docs", redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=800)
STATIC = PROJECT_ROOT / "skyscout" / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def _filters(map: str, team_id: str | None, side: str | None, player_id: str | None,
             agent: str | None, ability: str | None, phase: str | None,
             event: str | None, patch: str | None, weapon: str | None) -> analytics.Filters:
    if not map:
        raise HTTPException(422, "map is required")
    return analytics.Filters(map=map, team_id=team_id, side=side, player_id=player_id,
                             agent=agent, ability=ability, phase=phase, event=event,
                             patch=patch, weapon=weapon)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    if not Path(DB_PATH).exists():
        return {"ok": False, "error": "database missing; run python -m skyscout.ingest"}
    conn = db.connect(DB_PATH)
    counts = {t: conn.execute(f"SELECT COUNT(*) c FROM {t}").fetchone()["c"]
              for t in ("games", "rounds", "casts", "setups", "kills", "sites")}
    built = db.get_meta(conn, "built_at")
    conn.close()
    return {"ok": True, "db": str(DB_PATH), "built_at": built, "counts": counts}


@app.get("/api/bootstrap")
def bootstrap():
    conn = db.connect(DB_PATH)
    try:
        data = analytics.bootstrap(conn)
    finally:
        conn.close()
    return data


@app.get("/api/overview")
def overview(team_id: str):
    return analytics.team_overview(team_id)


@app.get("/api/players")
def players(team_id: str):
    conn = db.connect(DB_PATH)
    try:
        return analytics.team_players(conn, team_id)
    finally:
        conn.close()


@app.get("/api/heatmap")
def heatmap(map_name: str = Query(..., alias="map"), team_id: str | None = None, side: str | None = None,
            player_id: str | None = None, agent: str | None = None, ability: str | None = None,
            phase: str | None = None, event: str | None = None, patch: str | None = None,
            bins: int = Query(46, ge=12, le=96)):
    f = _filters(map_name, team_id, side, player_id, agent, ability, phase, event, patch, None)
    return analytics.heatmap(f, bins=bins)


@app.get("/api/options")
def options(map_name: str = Query(..., alias="map"), team_id: str | None = None, side: str | None = None,
            player_id: str | None = None, event: str | None = None, patch: str | None = None):
    return analytics.options(analytics.Filters(map=map_name, team_id=team_id, side=side,
                                               player_id=player_id, event=event, patch=patch))


@app.get("/api/personnel")
def personnel(map_name: str = Query(..., alias="map"), team_id: str | None = None,
              side: str | None = None, event: str | None = None, patch: str | None = None):
    return analytics.personnel(analytics.Filters(map=map_name, team_id=team_id, side=side,
                                                 event=event, patch=patch))


@app.get("/api/setups")
def setups(map_name: str = Query(..., alias="map"), team_id: str | None = None, side: str | None = None,
           player_id: str | None = None, agent: str | None = None,
           event: str | None = None, patch: str | None = None, weapon: str | None = None):
    f = _filters(map_name, team_id, side, player_id, agent, None, None, event, patch, weapon)
    return analytics.setups(f)


@app.get("/api/operator")
def operator(map_name: str = Query(..., alias="map"), team_id: str | None = None, side: str | None = None,
             player_id: str | None = None, event: str | None = None, patch: str | None = None):
    f = _filters(map_name, team_id, side, player_id, None, None, None, event, patch, None)
    return analytics.operator_profile(f)


@app.get("/api/attack")
def attack(map_name: str = Query(..., alias="map"), team_id: str | None = None, event: str | None = None, patch: str | None = None):
    return analytics.attack_sites(analytics.Filters(map=map_name, team_id=team_id, event=event, patch=patch))


@app.get("/api/pace")
def pace(map_name: str = Query(..., alias="map"), team_id: str | None = None, side: str | None = None,
         event: str | None = None, patch: str | None = None):
    return analytics.pace(analytics.Filters(map=map_name, team_id=team_id, side=side, event=event, patch=patch))


@app.get("/api/brief")
def scouting_brief(team_id: str, map_name: str = Query(..., alias="map"), side: str = "defender",
                   event: str | None = None, patch: str | None = None):
    return brief.build(team_id, map_name, side, event, patch)


@app.get("/api/compare")
def compare(team_a: str, team_b: str, map_name: str = Query(..., alias="map"), side: str | None = None):
    return analytics.compare(map_name, side, team_a, team_b)


@app.get("/api/brief.md", response_class=PlainTextResponse)
def brief_markdown(team_id: str, map_name: str = Query(..., alias="map"), side: str = "defender",
                   event: str | None = None, patch: str | None = None):
    data = brief.build(team_id, map_name, side, event, patch)
    lines = [
        f"# {data['team']['name']} — {data['map_label']} ({data['side']})",
        "",
        f"**{data['headline']}**",
        "",
        data["summary"],
        "",
        f"Sample: {data['sample']['rounds']} rounds · {data['sample']['casts']} casts · "
        f"confidence **{data['confidence']}**",
        "",
    ]
    for section in data["sections"]:
        lines += [f"## {section['title']}", ""]
        for finding in section["findings"]:
            lines.append(f"- {finding['text']} _(n={finding['n']}, {finding['confidence']} confidence)_")
        lines.append("")
    lines += ["## Counters", ""]
    for counter in data["counters"]:
        lines += [f"**{counter['title']}.** {counter['text']} _(n={counter['n']})_", ""]
    lines += ["---", "_Generated locally by SkyScout from official GRID data. "
              "GRID data is proprietary and used under the hackathon licence; not redistributed._"]
    return "\n".join(lines)


@app.get("/api/export")
def export_all():
    """The UI can offer a JSON snapshot for offline review (no raw events)."""
    conn = db.connect(DB_PATH)
    try:
        data = analytics.bootstrap(conn)
    finally:
        conn.close()
    return {"app": "SkyScout", "version": "0.1.0", "bootstrap": data,
            "note": "Aggregates only. Raw GRID data is never exported."}
