"""Generate the HYERI KIM logotype as a single SVG path.

The letterforms are drawn from scratch on a 132-unit cap height grid:
heavy condensed stems (~20.5u), softly rounded outer corners, bottom-heavy E,
wedge diagonals. Run:  python tools/make_logo.py  -> writes assets/logo.svg
"""

from __future__ import annotations

import math
from pathlib import Path

CAP = 132.0
R_OUT = 4.8  # convex corner radius
R_IN = 2.0  # concave corner radius
GAP = 8.0  # space between letters
WORD = 26.0  # space between words


def fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def rounded_polygon(pts, radius_override=None) -> str:
    """Closed polygon path with every corner rounded (quadratic corners).

    pts: list of (x, y) or (x, y, r). Polygon must be clockwise (screen coords).
    """
    n = len(pts)
    P = [(p[0], p[1]) for p in pts]
    out = []
    corners = []
    for i in range(n):
        x0, y0 = P[i - 1]
        x1, y1 = P[i]
        x2, y2 = P[(i + 1) % n]
        ax, ay = x0 - x1, y0 - y1
        bx, by = x2 - x1, y2 - y1
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        # cross of incoming edge and outgoing edge -> convex if > 0 (clockwise, y down)
        cross = (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)
        if len(pts[i]) > 2:
            r = pts[i][2]
        else:
            r = R_OUT if cross > 0 else R_IN
        r = min(r, la * 0.45, lb * 0.45)
        a = (x1 + ax / la * r, y1 + ay / la * r)
        b = (x1 + bx / lb * r, y1 + by / lb * r)
        corners.append((a, (x1, y1), b))
    out.append(f"M{fmt(corners[0][2][0])} {fmt(corners[0][2][1])}")
    for i in range(1, n + 1):
        a, c, b = corners[i % n]
        out.append(f"L{fmt(a[0])} {fmt(a[1])}Q{fmt(c[0])} {fmt(c[1])} {fmt(b[0])} {fmt(b[1])}")
    out.append("Z")
    return "".join(out)


def shift(path_pts, dx):
    return [(p[0] + dx, p[1], *p[2:]) for p in path_pts]


def bezier(p0, p1, p2, p3, steps=18):
    pts = []
    for s in range(1, steps + 1):
        t = s / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y, 0.0))
    return pts


def ellipse(cx, cy, rx, ry) -> str:
    # counter-clockwise subpath so nonzero fill punches a hole
    return (
        f"M{fmt(cx)} {fmt(cy - ry)}"
        f"A{fmt(rx)} {fmt(ry)} 0 0 0 {fmt(cx)} {fmt(cy + ry)}"
        f"A{fmt(rx)} {fmt(ry)} 0 0 0 {fmt(cx)} {fmt(cy - ry)}Z"
    )


S = 20.5  # stem width

GLYPHS = {
    "H": (61.6, [[(0, 0), (S, 0), (S, 46), (41.1, 46), (41.1, 0), (61.6, 0), (61.6, CAP),
                  (41.1, CAP), (41.1, 69), (S, 69), (S, CAP), (0, CAP)]]),
    "Y": (63.0, [[(0, 0), (S, 0), (31.5, 33), (42.5, 0), (63.0, 0), (42.0, 72), (42.0, CAP),
                  (21.0, CAP), (21.0, 72)]]),
    "E": (52.0, [[(0, 0), (52, 0), (52, 22), (S, 22), (S, 40.5), (47.6, 40.5), (47.6, 63.5),
                  (S, 63.5), (S, 88), (52, 88), (52, CAP), (0, CAP)]]),
    "I": (S, [[(0, 0), (S, 0), (S, CAP), (0, CAP)]]),
    "K": (64.9, [[(0, 0), (20.2, 0), (20.2, 39.6), (34.8, 39.6), (44.7, 0), (64.9, 0),
                  (50.6, 62.3), (64.9, CAP), (44.0, CAP), (34.8, 85.1), (20.2, 85.1),
                  (20.2, CAP), (0, CAP)]]),
    "M": (84.0, [[(0, 0), (22.4, 0), (42, 27), (61.6, 0), (84, 0), (84, CAP), (63.5, CAP),
                  (63.5, 53), (42, 80), (S, 53), (S, CAP), (0, CAP)]]),
}


def glyph_R(dx: float) -> str:
    pts = [(0, 0), (33, 0, 0.0)]
    pts += bezier((33, 0), (53, 0), (65.3, 16), (65.3, 47.5))[:-1]
    pts.append((65.3, 47.5, 0.0))
    pts += bezier((65.3, 47.5), (65.3, 66), (60.5, 79), (52.2, 87.5))[:-1]
    pts += [(52.2, 87.5, R_IN), (65.3, CAP), (44.0, CAP), (33.2, 99.5), (S, 99.5), (S, CAP), (0, CAP)]
    outer = rounded_polygon(shift(pts, dx))
    hole = ellipse(dx + 31.8, 42.4, 11.0, 20.4)
    return outer + hole


def build(text: str = "HYERI KIM"):
    """Return (viewBox width, [one path per letter])."""
    x = 0.0
    letters = []
    for ch in text:
        if ch == " ":
            x += WORD - GAP
            continue
        if ch == "R":
            w = 65.3
            d = glyph_R(x)
        else:
            w, polys = GLYPHS[ch]
            d = "".join(rounded_polygon(shift(poly, x)) for poly in polys)
        letters.append(d)
        x += w + GAP
    return x - GAP, letters


def main():
    width, letters = build()
    root = Path(__file__).resolve().parent.parent
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(width)} {fmt(CAP)}">'
        f'<path fill="#FF2E31" d="{"".join(letters)}"/></svg>\n'
    )
    out = root / "assets" / "logo.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    # favicon: the H glyph on a rounded red tile
    h = rounded_polygon(shift(GLYPHS["H"][1][0], 0))
    fav = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-35 -16 132 164">'
        '<rect x="-35" y="-16" width="132" height="164" rx="28" fill="#FF2E31"/>'
        f'<path fill="#fff" d="{h}"/></svg>\n'
    )
    (root / "assets" / "favicon.svg").write_text(fav, encoding="utf-8")
    print(f"wrote logo.svg ({len(svg)} bytes, width {fmt(width)}) and favicon.svg")


if __name__ == "__main__":
    main()
