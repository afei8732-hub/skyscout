"""Developer tool: render one schematic per map so site letters can be checked.

Run after `python -m skyscout.ingest`:
    python scripts/map_diagnostics.py
Writes docs/map-diagnostics.html and a PNG screenshot (requires playwright).
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skyscout.config import DB_PATH  # noqa: E402


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    maps = [r["map"] for r in conn.execute("SELECT DISTINCT map FROM games ORDER BY map")]
    panels = []
    for map_name in maps:
        info = conn.execute("SELECT * FROM mapinfo WHERE map=?", (map_name,)).fetchone()
        if not info:
            continue
        sites = conn.execute("SELECT * FROM sites WHERE map=?", (map_name,)).fetchall()
        setups = conn.execute(
            "SELECT s.x, s.y FROM setups s WHERE s.map=? AND s.x IS NOT NULL", (map_name,)
        ).fetchall()
        plants = conn.execute(
            "SELECT r.plant_x x, r.plant_y y FROM rounds r JOIN games g ON g.game_id=r.game_id "
            "WHERE g.map=? AND r.plant_x IS NOT NULL", (map_name,)
        ).fetchall()
        minx, miny, maxx, maxy = info["min_x"], info["min_y"], info["max_x"], info["max_y"]
        w, h = maxx - minx, maxy - miny

        def nx(x): return (x - minx) / w * 300
        def ny(y): return (y - miny) / h * 300

        dots = "".join(
            f'<circle cx="{nx(r["x"]):.1f}" cy="{ny(r["y"]):.1f}" r=".7" fill="#2f6bff" opacity=".28"/>'
            for r in setups[:: max(1, len(setups) // 2500)]
        )
        pl = "".join(
            f'<circle cx="{nx(r["x"]):.1f}" cy="{ny(r["y"]):.1f}" r="1.6" fill="#ff5f6d" opacity=".7"/>'
            for r in plants
        )
        site_svg = ""
        for s in sites:
            site_svg += (
                f'<circle cx="{nx(s["x"]):.1f}" cy="{ny(s["y"]):.1f}" r="{s["radius"] / w * 300:.1f}" '
                f'fill="none" stroke="#f5b944" stroke-width=".9" stroke-dasharray="3 2"/>'
                f'<text x="{nx(s["x"]):.1f}" y="{ny(s["y"]) + 4:.1f}" fill="#f5b944" font-size="12" '
                f'text-anchor="middle" font-family="monospace">{s["label"]}</text>'
            )
        spawn = ""
        if info["att_spawn_x"] is not None:
            spawn = (f'<circle cx="{nx(info["att_spawn_x"]):.1f}" cy="{ny(info["att_spawn_y"]):.1f}" '
                     f'r="4" fill="#3ddc97"/>')
        panels.append(f"""
        <div class="panel">
          <h3>{map_name} <span>n={len(setups)} · plants={len(plants)}</span></h3>
          <svg viewBox="0 0 300 300">
            <rect width="300" height="300" fill="#080d16"/>
            <g>{dots}</g><g>{pl}</g>{site_svg}{spawn}
          </svg>
          <div class="meta">min=({minx:.0f},{miny:.0f}) max=({maxx:.0f},{maxy:.0f})</div>
        </div>""")
    conn.close()
    html = f"""<!doctype html><meta charset="utf-8"><style>
    body{{background:#05080f;color:#dbe6f7;font:12px system-ui;margin:0;padding:18px}}
    h2{{font-size:14px;letter-spacing:.1em;text-transform:uppercase;color:#38bdf8}}
    .grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
    .panel{{border:1px solid #1d2839;border-radius:10px;padding:8px}}
    .panel h3{{margin:0 0 6px;font-size:12px}} .panel h3 span{{color:#5a6a80;font-weight:400}}
    svg{{width:100%;height:auto;border-radius:6px}}
    .meta{{color:#5a6a80;font-size:10px;margin-top:4px;font-family:monospace}}
    </style>
    <h2>Map diagnostics — blue = buy-end positions, red = plants, green = attacker spawn</h2>
    <div class="grid">{''.join(panels)}</div>"""
    out = Path(__file__).resolve().parent.parent / "docs"
    out.mkdir(exist_ok=True)
    (out / "map-diagnostics.html").write_text(html, encoding="utf-8")
    print(out / "map-diagnostics.html")

    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1600, "height": 1400})
            page.goto((out / "map-diagnostics.html").as_uri())
            page.screenshot(path=str(out / "map-diagnostics.png"), full_page=True)
            browser.close()
        print(out / "map-diagnostics.png")
    except Exception as exc:  # pragma: no cover
        print("screenshot skipped:", exc)


if __name__ == "__main__":
    main()
