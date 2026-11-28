"""Record a silent 1080p screen walkthrough of SkyScout.

This captures the real product (Gemini cannot record a local app). Add the
voiceover from VIDEO_SCRIPT.md and the Gemini-made intro/outro and music in
post-production.

    python scripts/record_demo.py --team Sentinels --map lotus --side defender
Output: var/media/*.webm, converted to var/media/skyscout-demo-raw.mp4
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "var" / "media"

CURSOR = """
() => {
  if (document.getElementById('__cursor')) return;
  const c = document.createElement('div');
  c.id = '__cursor';
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;width:16px;height:16px;' +
    'border-radius:50%;background:rgba(56,189,248,.9);border:2px solid #fff;' +
    'box-shadow:0 0 18px rgba(56,189,248,.9);pointer-events:none;transform:translate(-8px,-8px);' +
    'transition:left .06s linear,top .06s linear';
  document.body.appendChild(c);
  document.addEventListener('mousemove', (e) => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  const ring = document.createElement('div');
  ring.id = '__ring';
  ring.style.cssText = 'position:fixed;z-index:2147483646;width:10px;height:10px;border-radius:50%;' +
    'border:2px solid rgba(56,189,248,.9);pointer-events:none;opacity:0;transform:translate(-50%,-50%)';
  document.body.appendChild(ring);
  document.addEventListener('mousedown', (e) => {
    ring.style.left = e.clientX + 'px'; ring.style.top = e.clientY + 'px';
    ring.style.opacity = 1; ring.animate([{transform:'translate(-50%,-50%) scale(1)',opacity:1},
      {transform:'translate(-50%,-50%) scale(4)',opacity:0}], {duration:420});
  }, true);
}
"""


def centre(page, selector: str):
    box = page.locator(selector).first.bounding_box()
    if not box:
        return None
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def move(page, selector: str, steps: int = 24):
    point = centre(page, selector)
    if point:
        page.mouse.move(point[0], point[1], steps=steps)


def tab(page, name: str, pause: float = 2.5):
    page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
    page.wait_for_timeout(800)
    locator = page.locator(f'#tabs button[data-tab="{name}"]')
    box = locator.bounding_box()
    if box:
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=18)
        page.wait_for_timeout(250)
    locator.click()
    page.wait_for_timeout(int(pause * 1000))


def click(page, selector: str, pause: float = 0.7):
    move(page, selector)
    page.wait_for_timeout(350)
    page.mouse.click(*centre(page, selector))
    page.wait_for_timeout(int(pause * 1000))


def select_text(page, selector: str, text: str):
    move(page, selector)
    page.wait_for_timeout(400)
    page.evaluate(
        """([sel, txt]) => {
            const el = document.querySelector(sel);
            const opt = Array.from(el.options).find(o => o.textContent.trim().toLowerCase().startsWith(txt.toLowerCase()));
            if (opt) { el.value = opt.value; el.dispatchEvent(new Event('change', {bubbles:true})); }
        }""", [selector, text],
    )
    page.wait_for_timeout(1200)


def scroll(page, dy: int, pause: float = 1.2):
    page.mouse.wheel(0, dy)
    page.wait_for_timeout(int(pause * 1000))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--team", default="Sentinels")
    parser.add_argument("--map", default="lotus")
    parser.add_argument("--side", default="defender")
    parser.add_argument("--agent", default="astra")
    parser.add_argument("--url", default="http://127.0.0.1:8760")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    video_dir = OUT / "raw"
    if video_dir.exists():
        shutil.rmtree(video_dir)

    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(video_dir),
            record_video_size={"width": 1920, "height": 1080},
        )
        page = context.new_page()
        page.goto(args.url, wait_until="networkidle")
        page.wait_for_selector(".hero", timeout=30000)
        page.evaluate(CURSOR)
        page.mouse.move(1200, 500, steps=10)
        page.wait_for_timeout(9000)  # 0:00 hook

        select_text(page, "#team", args.team)      # 0:10
        page.wait_for_timeout(900)
        page.evaluate(
            """(m) => {
                const el = document.querySelector('#map');
                const o = Array.from(el.options).find(x => x.value === m);
                if (o) { el.value = o.value; el.dispatchEvent(new Event('change', {bubbles:true})); }
            }""", args.map)
        page.wait_for_timeout(1200)
        click(page, f'#side button[data-v="{args.side}"]', 2.5)
        page.wait_for_selector(".finding", timeout=30000)

        move(page, ".hero h1")                    # 0:26
        page.wait_for_timeout(2500)
        scroll(page, 420, 2.0)                     # findings
        scroll(page, 420, 2.0)
        scroll(page, 320, 2.0)
        move(page, ".counter")                     # counter sheet
        page.wait_for_timeout(2500)

        tab(page, "utility", 3.0)   # 1:20
        page.wait_for_selector(".mapwrap svg", timeout=30000)
        select_text(page, "#agent", args.agent)
        page.wait_for_timeout(2000)
        click(page, '#phase button[data-v="early"]', 2.0)
        # hover a few map cells
        box = centre(page, ".mapwrap svg")
        if box:
            for dx, dy in ((-260, -120), (-160, -40), (-40, 60), (120, 120)):
                page.mouse.move(box[0] + dx, box[1] + dy, steps=18)
                page.wait_for_timeout(1200)
        page.wait_for_timeout(1500)

        tab(page, "setups", 3.0)    # 1:46
        page.wait_for_selector(".mapwrap svg", timeout=30000)
        box = centre(page, ".mapwrap svg")
        if box:
            for dx, dy in ((-120, -60), (30, 40), (150, 90)):
                page.mouse.move(box[0] + dx, box[1] + dy, steps=18)
                page.wait_for_timeout(1000)
        scroll(page, 300, 1.6)

        tab(page, "operator", 3.0)   # 2:04
        page.wait_for_selector(".mapwrap svg", timeout=30000)
        box = centre(page, ".mapwrap svg")
        if box:
            for dx, dy in ((-80, -30), (60, 50), (180, -20)):
                page.mouse.move(box[0] + dx, box[1] + dy, steps=16)
                page.wait_for_timeout(1200)

        tab(page, "compare", 3.0)    # 2:28
        page.wait_for_timeout(2500)

        tab(page, "dossier", 2.0)
        page.wait_for_timeout(6000)
        context.close()
        browser.close()

    webm = sorted(video_dir.glob("*.webm"))[-1]
    mp4 = OUT / "skyscout-demo-raw.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(webm), "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-r", "30", "-crf", "20", "-movflags", "+faststart", str(mp4),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"recorded {time.time() - t0:.1f}s -> {mp4}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
