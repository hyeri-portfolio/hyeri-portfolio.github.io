"""Render the link-preview image (assets/og.png) used by og:image / twitter:image.

The logo comes from make_logo.py and the subtitle from content.json, so the card
always matches the site. It is drawn as a small HTML page and captured with a
headless Chrome or Edge at 2x (2400 x 1260 px for a 1200 x 630 card).

    python tools/make_og.py
"""
from __future__ import annotations

import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_logo import CAP, build, fmt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
W, H, SCALE = 1200, 630, 2
LOGO_W = 880        # px on the 1200 x 630 card: large, but clear of edge crops
SUB_SIZE = 26       # px; still legible when the card is shown ~500px wide
GAP = 48            # logo -> subtitle

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
]


def find_browser() -> str:
    for b in BROWSERS:
        if os.path.isfile(b) or shutil.which(b):
            return b
    sys.exit("No Chrome/Edge found; install one or edit BROWSERS in tools/make_og.py")


def page() -> str:
    c = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
    accent = c["site"].get("accent", "#FF2E31")
    width, letters = build(c["hero"]["name"].upper())
    sub = "<br>".join(html.escape(s) for s in c["hero"]["subtitle"])
    paths = "".join(f'<path d="{d}"/>' for d in letters)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@500&display=block">
<style>
  html, body {{ margin: 0; width: {W}px; height: {H}px; background: #fff; overflow: hidden; }}
  body {{ display: grid; place-content: center; justify-items: center; gap: {GAP}px; color: {accent}; }}
  svg {{ display: block; width: {LOGO_W}px; height: auto; fill: {accent}; }}
  p {{ margin: 0; font: 500 {SUB_SIZE}px/1.25 "DM Mono", monospace; letter-spacing: -.01em;
       text-transform: uppercase; text-align: center; }}
</style></head><body>
<svg viewBox="0 0 {fmt(width)} {fmt(CAP)}">{paths}</svg>
<p>{sub}</p>
</body></html>"""


def main():
    out = ROOT / "assets" / "og.png"
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "og.html"
        src.write_text(page(), encoding="utf-8")
        subprocess.run([
            find_browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--no-first-run", "--no-default-browser-check", f"--user-data-dir={Path(tmp) / 'profile'}",
            f"--window-size={W},{H}", f"--force-device-scale-factor={SCALE}",
            "--virtual-time-budget=10000", f"--screenshot={out}", src.as_uri(),
        ], check=True, capture_output=True, timeout=120)
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
