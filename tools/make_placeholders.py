"""Generate abstract placeholder artwork (SVG) for every project in content.json.

Each project gets a cover and gallery images in its own palette, so the layout
looks finished until real work is dropped in. Real images (jpg/webp/png/mp4)
simply replace the paths in content.json; this script never overwrites files
that are not placeholders it created.

Run:  python tools/make_placeholders.py
"""

from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img" / "placeholder"

PALETTES = [
    ("#F3E3CF", "#FF2E31", "#1E1B1B", "#F7B5A8"),
    ("#0F3D2E", "#42D366", "#EAF7E9", "#A6E6B8"),
    ("#E8ECFF", "#2E5BFF", "#0E1433", "#9DB2FF"),
    ("#FFE9D6", "#FF7A1A", "#2B1608", "#FFC08F"),
    ("#1C1430", "#9B6BFF", "#F1EBFF", "#5B3DB3"),
    ("#E3F6F4", "#00A99A", "#062B28", "#7FD9CF"),
    ("#FFE6F1", "#FF4FA3", "#2E0A1C", "#FFA9D1"),
    ("#F2F0E6", "#1E1E1E", "#D9372B", "#B9B39A"),
    ("#FFF5CC", "#F2B400", "#1D1A0F", "#FFE07A"),
    ("#E9EEF2", "#3D5A73", "#0D1720", "#A9BCCB"),
]


def r(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def art(w: int, h: int, pal, seed: int, label: str) -> str:
    bg, a, ink, soft = pal
    rnd = random.Random(seed)
    m = min(w, h)
    shapes: list[str] = []
    kind = seed % 5
    if kind == 0:  # sun + slab
        cx, cy = w * rnd.uniform(0.35, 0.65), h * rnd.uniform(0.35, 0.55)
        shapes.append(f'<circle cx="{r(cx)}" cy="{r(cy)}" r="{r(m * 0.32)}" fill="{a}"/>')
        shapes.append(
            f'<rect x="{r(w * 0.12)}" y="{r(cy + m * 0.12)}" width="{r(w * 0.76)}" height="{r(m * 0.26)}" rx="{r(m * 0.13)}" fill="{ink}"/>'
        )
        shapes.append(f'<circle cx="{r(cx + m * 0.2)}" cy="{r(cy - m * 0.18)}" r="{r(m * 0.07)}" fill="{soft}"/>')
    elif kind == 1:  # arches
        n = 4
        bw = w * 0.76 / n
        for i in range(n):
            x = w * 0.12 + i * bw
            top = h * rnd.uniform(0.22, 0.5)
            col = [a, ink, soft, a][i % 4]
            shapes.append(
                f'<path d="M{r(x + 4)} {r(h * 0.86)}V{r(top + bw / 2)}a{r(bw / 2 - 4)} {r(bw / 2 - 4)} 0 0 1 {r(bw - 8)} 0V{r(h * 0.86)}Z" fill="{col}"/>'
            )
    elif kind == 2:  # rings
        cx, cy = w * 0.5, h * 0.5
        for i, col in enumerate([a, bg, ink, bg, soft, bg]):
            shapes.append(f'<circle cx="{r(cx)}" cy="{r(cy)}" r="{r(m * (0.42 - i * 0.065))}" fill="{col}"/>')
        shapes.append(f'<rect x="0" y="{r(cy - 2)}" width="{w}" height="4" fill="{ink}" opacity=".5"/>')
    elif kind == 3:  # diagonal bands
        step = m * 0.16
        for i in range(-6, 14):
            col = a if i % 3 == 0 else (soft if i % 3 == 1 else bg)
            x = i * step
            shapes.append(
                f'<path d="M{r(x)} {h}L{r(x + h * 0.6)} 0h{r(step)}L{r(x + step)} {h}Z" fill="{col}"/>'
            )
        shapes.append(
            f'<rect x="{r(w * 0.3)}" y="{r(h * 0.3)}" width="{r(w * 0.4)}" height="{r(h * 0.4)}" rx="{r(m * 0.04)}" fill="{ink}"/>'
        )
    else:  # pill grid
        cols, rows = 5, 3
        pw, ph = w * 0.8 / cols, h * 0.6 / rows
        for i in range(cols):
            for j in range(rows):
                col = rnd.choice([a, a, ink, soft])
                x, y = w * 0.1 + i * pw, h * 0.2 + j * ph
                shapes.append(
                    f'<rect x="{r(x + 6)}" y="{r(y + 6)}" width="{r(pw - 12)}" height="{r(ph - 12)}" rx="{r(min(pw, ph) / 2 - 6)}" fill="{col}"/>'
                )
    fs = max(14, m * 0.035)
    text = (
        f'<text x="{r(w * 0.04)}" y="{r(h - h * 0.05)}" font-family="ui-monospace,Menlo,Consolas,monospace" '
        f'font-size="{r(fs)}" font-weight="600" letter-spacing="1" fill="{ink}" opacity=".7">{label}</text>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice">'
        f'<rect width="{w}" height="{h}" fill="{bg}"/>{"".join(shapes)}{text}</svg>\n'
    )


SIZES = {
    "tall": (1600, 1810),
    "landscape": (1600, 1130),
    "video": (1920, 1080),
    "a4": (1600, 1130),
    "square": (1200, 1210),
    "wide": (2000, 980),
}


def main():
    content = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    count = 0
    for i, p in enumerate(content["projects"]):
        pal = PALETTES[i % len(PALETTES)]
        jobs = [(p["cover"]["src"], p["cover"].get("shape", "landscape"))]
        jobs += [(g["src"], g.get("shape", "wide")) for g in p.get("gallery", [])]
        for k, (src, shape) in enumerate(jobs):
            if "placeholder/" not in src:
                continue  # real asset, leave it alone
            w, h = SIZES.get(shape, SIZES["landscape"])
            label = f"HYERI KIM — {p['title'].upper()}"
            svg = art(w, h, pal, seed=i * 7 + k * 3 + (0 if k == 0 else i), label=label)
            (ROOT / src).write_text(svg, encoding="utf-8")
            count += 1
    print(f"wrote {count} placeholder images to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
