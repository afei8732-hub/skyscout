"""Capture product screenshots for the README and Devpost.

Requires the app running on 127.0.0.1:8760 and playwright + chromium.
    python scripts/screenshots.py [--team Sentinels] [--map lotus] [--side defender]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"


def select_by_text(page, selector: str, text: str) -> None:
    page.evaluate(
        """([sel, txt]) => {
            const el = document.querySelector(sel);
            const opt = Array.from(el.options).find(o => o.textContent.trim().toLowerCase().startsWith(txt.toLowerCase()));
            if (!opt) throw new Error('option not found: ' + txt);
            el.value = opt.value;
            el.dispatchEvent(new Event('change', { bubbles: true }));
        }""",
        [selector, text],
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--team", default="Sentinels")
    parser.add_argument("--map", default="lotus")
    parser.add_argument("--side", default="defender")
    parser.add_argument("--agent", default="astra")
    parser.add_argument("--url", default="http://127.0.0.1:8760")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1500, "height": 980}, device_scale_factor=2)
        page = context.new_page()
        page.goto(args.url, wait_until="networkidle")
        page.wait_for_selector(".hero", timeout=30000)

        select_by_text(page, "#team", args.team)
        page.wait_for_timeout(900)
        page.evaluate(
            """(mapName) => {
                const el = document.querySelector('#map');
                const opt = Array.from(el.options).find(o => o.value === mapName);
                if (opt) { el.value = opt.value; el.dispatchEvent(new Event('change', { bubbles: true })); }
            }""", args.map)
        page.wait_for_timeout(900)
        page.click(f'#side button[data-v="{args.side}"]')
        page.wait_for_timeout(2200)
        page.wait_for_selector(".finding", timeout=30000)
        page.screenshot(path=str(OUT / "screenshot-dossier.png"), full_page=False)
        page.screenshot(path=str(OUT / "screenshot-dossier-full.png"), full_page=True)
        print("dossier")

        page.click('#tabs button[data-tab="utility"]')
        page.wait_for_timeout(2200)
        page.wait_for_selector(".mapwrap svg", timeout=30000)
        page.screenshot(path=str(OUT / "screenshot-utility.png"))
        print("utility")

        select_by_text(page, "#agent", args.agent)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / "screenshot-utility-agent.png"))
        page.evaluate("""() => { const s=document.querySelector('#agent'); s.value=''; s.dispatchEvent(new Event('change',{bubbles:true})); }""")
        page.wait_for_timeout(800)

        page.click('#tabs button[data-tab="setups"]')
        page.wait_for_timeout(2200)
        page.screenshot(path=str(OUT / "screenshot-setups.png"))
        print("setups")

        page.click('#tabs button[data-tab="operator"]')
        page.wait_for_timeout(2200)
        page.screenshot(path=str(OUT / "screenshot-operator.png"))
        print("operator")

        page.click('#tabs button[data-tab="compare"]')
        page.wait_for_timeout(2200)
        page.screenshot(path=str(OUT / "screenshot-compare.png"))
        print("compare")

        context.close()
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
