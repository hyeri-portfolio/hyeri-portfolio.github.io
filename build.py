"""Build the static site into dist/.

    python build.py            # build once
    python build.py --serve    # build, then serve on http://localhost:4321

Everything you normally edit lives in content.json (text, projects, images,
links). Images and videos go in assets/img/ and are referenced from there.
Only the Python standard library is used: no installs needed.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "tools"))

from make_logo import CAP, build as build_logo, fmt  # noqa: E402

VIDEO_EXT = (".mp4", ".webm", ".mov")
OG_IMAGE = "assets/og.png"  # made by tools/make_og.py
OG_SIZE = (2400, 1260)
FONTS = (
    "https://fonts.googleapis.com/css2?family=DM+Mono:wght@500"
    "&family=DM+Sans:opsz,wght@9..40,500;9..40,600&display=swap"
)


def e(text) -> str:
    return html.escape(str(text), quote=True)


def minify_css(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{}:;,>])\s*", r"\1", css)
    css = css.replace(";}", "}")
    return css.strip()


def minify_js(js: str) -> str:
    lines = [ln.strip() for ln in js.splitlines()]
    return "\n".join(ln for ln in lines if ln and not ln.startswith("/*") and not ln.startswith("//"))


# Runs in <head> before first paint.
# - applies an accent colour picked with the colour controller (data-tune)
# - home page: plays the splash on every load except history back/forward, and
#   holds it until the tab is actually visible (links opened in a background tab)
# - blocks scrolling while the splash plays; main.js reads the start time (data-s0)
HEAD_SCRIPT = (
    "(function(){var d=document.documentElement,D=document;d.classList.add('js');"
    "if(d.hasAttribute('data-tune'))try{var a=localStorage.getItem('hk-accent');"
    "if(/^#[0-9a-f]{6}$/i.test(a||''))d.style.setProperty('--accent',a)}catch(e){}"
    "if(d.dataset.page!=='home'||matchMedia('(prefers-reduced-motion: reduce)').matches)return;"
    "var n=performance.getEntriesByType&&performance.getEntriesByType('navigation')[0];"
    "if(n&&n.type==='back_forward')return;"
    "d.classList.add('splash');var h='scrollRestoration' in history;if(h)history.scrollRestoration='manual';scrollTo(0,0);"
    "var k={32:1,33:1,34:1,35:1,36:1,38:1,40:1},o={passive:false},ev=['wheel','touchmove','keydown'];"
    "function s(e){if(e.type!=='keydown'||k[e.keyCode])e.preventDefault()}"
    "ev.forEach(function(t){addEventListener(t,s,o)});"
    "function go(){d.classList.remove('splash-wait');d.dataset.s0=performance.now();D.dispatchEvent(new Event('splash:start'));"
    "setTimeout(function(){ev.forEach(function(t){removeEventListener(t,s,o)});if(h)history.scrollRestoration='auto'},2750)}"
    "if(D.visibilityState==='hidden'){d.classList.add('splash-wait');"
    "D.addEventListener('visibilitychange',function v(){if(D.visibilityState!=='hidden'){D.removeEventListener('visibilitychange',v);go()}})}"
    "else go()})();"
)

# Runs right after the logo is parsed: works out where the small splash logo
# sits (centred; vertically centred on narrow screens) as a transform from its
# final place, so the page never shifts.
SPLASH_SCRIPT = (
    "(function(){var d=document.documentElement;if(!d.classList.contains('splash'))return;"
    "var l=document.querySelector('.logo'),b=l.getBoundingClientRect(),vw=d.clientWidth,vh=innerHeight,m=vw<810;"
    "var w=m?vw*.69:vw*.185,s=w/b.width,h=b.height*s,x=(vw-w)/2-b.left,y=(m?(vh-h)/2:vh*.24)-b.top;"
    "l.style.setProperty('--sx',x+'px');l.style.setProperty('--sy',y+'px');l.style.setProperty('--ss',s);"
    "l.dataset.box=[b.left,b.top,w,h].join(',')})();"
)

ARROW = (
    '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M3 11 11 3M4.5 3H11v6.5" '
    'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


def media(item: dict, prefix: str, eager: bool = False) -> str:
    src = prefix + item["src"]
    alt = e(item.get("alt", ""))
    if src.lower().endswith(VIDEO_EXT):
        poster = f' poster="{e(prefix + item["poster"])}"' if item.get("poster") else ""
        return f'<video muted loop playsinline preload="none" data-src="{e(src)}"{poster} aria-label="{alt}"></video>'
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return f'<img src="{e(src)}" alt="{alt}" {load} decoding="async">'


def gl(item: dict) -> str:
    """Mark image containers for the WebGL scroll effect (videos stay plain DOM)."""
    return "" if item["src"].lower().endswith(VIDEO_EXT) else " data-gl"


def words(text: str) -> str:
    parts = text.split()
    n = max(1, len(parts) - 1)
    return " ".join(
        f'<span class="w" style="--i:{i};--p:{i / n:.3f}">{e(w)}</span>' for i, w in enumerate(parts)
    )


def pills(p: dict, *, tag: str = "span") -> str:
    return (
        f'<div class="card__info" aria-hidden="true"><div class="pills">'
        f'<{tag} class="pill pill--name">{e(p["title"])}</{tag}>'
        f'<span class="pill pill--tag">{e(p["tagline"])}</span></div>'
        f'<span class="pill pill--arrow">{ARROW}</span></div>'
    )


def card(p: dict, ratio: str, prefix: str, *, intro: bool = False, delay: float = 0.0) -> str:
    cls = "card is-intro" if intro else "card"
    attrs = f' style="--ratio:{ratio}' + (f';--d:{delay}s"' if intro else '"')
    reveal = "" if intro else " data-reveal"
    return (
        f'<a class="{cls}" href="{prefix}projects/{e(p["slug"])}/"{attrs}{reveal}>'
        f'<div class="card__media"{gl(p["cover"])}>{media(p["cover"], prefix, eager=intro)}</div>'
        f'{pills(p)}<span class="sr-only">{e(p["title"])}: {e(p["tagline"])}</span></a>'
    )


def logo_svg() -> str:
    width, letters = build_logo()
    paths = "".join(f'<path style="--i:{i}" d="{d}"/>' for i, d in enumerate(letters))
    veil = f'<rect class="logo__veil" x="-4" y="-8" width="{fmt(width + 8)}" height="{fmt(CAP + 16)}"/>'
    return (
        f'<svg class="logo" viewBox="0 0 {fmt(width)} {fmt(CAP)}" aria-hidden="true" focusable="false">'
        f"{paths}{veil}</svg><script>{SPLASH_SCRIPT}</script>"
    )


def topbar(left: str, center: str, right: str) -> str:
    return f'<header class="topbar">{left}<span>{center}</span>{right}</header>'


def contact(c: dict) -> str:
    links = "".join(
        f'<li><a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}</a></li>'
        for l in c.get("links", [])
    )
    direct = []
    if c.get("email"):
        direct.append(f'<a href="mailto:{e(c["email"])}">{e(c["email"])}</a>')
    if c.get("phone"):
        tel = re.sub(r"[^\d+]", "", c["phone"])
        direct.append(f'<a href="tel:{e(tel)}">{e(c["phone"])}</a>')
    return (
        f'<footer class="contact" id="contact" data-reveal>'
        f'<p class="contact__heading">{e(c["heading"])}</p>'
        f'<div class="contact__bottom"><ul class="contact__links">{links}</ul>'
        f'<address class="contact__direct">{"".join(direct)}</address></div></footer>'
    )


def document(*, title: str, description: str, accent: str, body: str, prefix: str, site: dict,
             path: str = "", css: str, image: str | None = None, page: str = "project") -> str:
    url = site.get("url", "").rstrip("/") + "/" + path if site.get("url") else ""
    og = [
        f'<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(description)}">',
        f'<meta name="twitter:card" content="summary_large_image">',
    ]
    if url:
        og.append(f'<meta property="og:url" content="{e(url)}">')
        og.append(f'<link rel="canonical" href="{e(url)}">')
    # link previews need a raster image: a project's own cover when it is a photo,
    # otherwise the shared card made by tools/make_og.py
    if not image or image.lower().endswith((".svg",) + VIDEO_EXT):
        image = OG_IMAGE if (ROOT / OG_IMAGE).exists() else None
    if image and site.get("url"):
        og.append(f'<meta property="og:image" content="{e(site["url"].rstrip("/") + "/" + image)}">')
        if image == OG_IMAGE:
            og.append(f'<meta property="og:image:width" content="{OG_SIZE[0]}">')
            og.append(f'<meta property="og:image:height" content="{OG_SIZE[1]}">')
        og.append(f'<meta property="og:image:alt" content="{e(site.get("title", title))}">')
    site_accent = site.get("accent", "#FF2E31")
    tune = f' data-tune="{e(site_accent)}"' if site.get("colorControl") else ""
    # pages in the site colour follow the colour controller; a project with its own colour keeps it
    own = "" if accent.lower() == site_accent.lower() else f' style="--accent:{e(accent)}"'
    return f"""<!doctype html>
<html lang="{e(site.get('lang', 'en'))}" data-page="{page}" style="--accent:{e(site_accent)}"{tune}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="theme-color" content="{e(accent)}">
{''.join(og)}
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="{FONTS}" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="{FONTS}"></noscript>
<style>{css}</style>
<script>{HEAD_SCRIPT}</script>
<script src="{prefix}assets/main.js" defer></script>
</head>
<body>
<div class="page"{own}>
{body}
</div>
</body>
</html>
"""


def build_home(c: dict, css: str) -> str:
    site, prefix = c["site"], ""
    projects = {p["slug"]: p for p in c["projects"]}
    h = c["header"]
    bar = topbar(
        f'<span>{e(h["left"])}</span>',
        e(h["center"]),
        f'<a href="{e(h.get("rightUrl", "#contact"))}">{e(h["right"])}</a>',
    )
    sub_lines = c["hero"]["subtitle"]
    sub = "<br>".join(f"<span data-line>{e(s)}</span>" for s in sub_lines)
    hero = (
        f'<section class="hero"><h1 class="sr-only">{e(c["hero"]["name"])}</h1>{logo_svg()}'
        f'<p class="hero__sub" aria-label="{e(" — ".join(sub_lines))}">{sub}</p></section>'
    )
    rows = []
    for i, row in enumerate(c["home"]):
        if row["type"] == "about":
            a = c["about"]
            lists = "".join(
                f'<div><h2>{e(l["title"])}↴</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in l["items"])}</ul></div>'
                for l in a.get("lists", [])
            )
            rows.append(
                f'<section class="about" id="about" data-reveal><p class="about__text words">{words(a["text"])}</p>'
                f'<div class="about__lists">{lists}</div></section>'
            )
        elif row["type"] == "pair":
            cards = "".join(
                card(projects[s], row["ratio"], prefix, intro=(i == 0), delay=k * 0.12)
                for k, s in enumerate(row["items"])
            )
            rows.append(f'<div class="row">{cards}</div>')
        else:
            rows.append(
                f'<div class="row row--single">{card(projects[row["item"]], row["ratio"], prefix, intro=(i == 0))}</div>'
            )
    body = f'{bar}<main>{hero}<section class="works" aria-label="Selected work">{"".join(rows)}</section></main>{contact(c["contact"])}'
    return document(
        title=site["title"], description=site["description"], accent=site["accent"], body=body,
        prefix=prefix, site=site, css=css, page="home",
        image=OG_IMAGE,
    )


def build_project(c: dict, idx: int, css: str) -> str:
    site, prefix = c["site"], "../../"
    p = c["projects"][idx]
    total = len(c["projects"])
    h = c["header"]
    bar = topbar(
        f'<a href="{prefix}">{e(c["hero"]["name"])}</a>',
        f"{idx + 1:02d}/{total:02d}",
        f'<a href="{e(h.get("rightUrl", "#contact"))}">{e(h["right"])}</a>',
    )
    hero = (
        f'<section class="p-hero is-intro"><div class="media"{gl(p["cover"])}>{media(p["cover"], prefix, eager=True)}</div>'
        f'<div class="card__info"><div class="pills"><h1 class="pill pill--name">{e(p["title"])}</h1>'
        f'<span class="pill pill--tag">{e(p["tagline"])}</span></div></div></section>'
    )
    meta_rows = [("Client", p.get("client")), ("Year", p.get("year")),
                 ("Deliverables", "<br>".join(e(d) for d in p.get("deliverables", []))), ("Role", p.get("role"))]
    meta = "".join(
        f"<div><dt>{k}</dt><dd>{v if k == 'Deliverables' else e(v)}</dd></div>" for k, v in meta_rows if v
    )
    info = (
        f'<section class="p-info"><div class="overview" data-reveal><p class="overview__label">Overview</p>'
        f'<p class="overview__text words">{words(p["overview"])}</p></div>'
        f'<div class="meta" data-reveal><dl>{meta}</dl>'
        f'<a class="meta__back u-line" href="{prefix}">↳ All projects</a></div></section>'
    )
    gallery = "".join(
        f'<figure class="{"is-wide" if g.get("shape") == "wide" else ""}" data-reveal>'
        f'<div class="media"{gl(g)}>{media(g, prefix)}</div></figure>'
        for g in p.get("gallery", [])
    )
    others = [o for o in c["projects"] if o["slug"] != p["slug"]]
    def preview(o: dict) -> str:
        cov = o["cover"]
        src = cov.get("poster") if cov["src"].lower().endswith(VIDEO_EXT) else cov["src"]
        return f'<img src="{e(prefix + src)}" alt="" loading="lazy" decoding="async">' if src else "<i></i>"

    # one child per list row, in the same order, so hover index lines up
    previews = "".join(preview(o) for o in others)
    rows = "".join(
        f'<li><a href="{prefix}projects/{e(o["slug"])}/"><span>{e(o["title"])}</span><span>{e(o["year"])}</span></a></li>'
        for o in others
    )
    other = (
        f'<section class="others" data-reveal><div class="others__preview" aria-hidden="true">{previews}</div>'
        f'<div><h2 class="others__label">Other projects</h2><ul>{rows}</ul></div></section>'
    )
    body = (
        f'{bar}<main>{hero}{info}<section class="p-gallery">{gallery}</section>{other}</main>'
        f'{contact(c["contact"])}'
    )
    return document(
        title=f'{p["title"]} — {c["hero"]["name"]}', description=p["overview"][:160], accent=p["accent"],
        body=body, prefix=prefix, site=site, css=css, path=f'projects/{p["slug"]}/', image=p["cover"]["src"],
    )


def build_404(c: dict, css: str) -> str:
    site = c["site"]
    # GitHub Pages serves 404.html from any depth, so use absolute-from-site links via <base>-free root URL
    home = site.get("url") or "/"
    h = c["header"]
    bar = topbar(f'<a href="{e(home)}">{e(c["hero"]["name"])}</a>', "404", f'<span>{e(h["right"])}</span>')
    body = (
        f'{bar}<main class="notfound"><h1>This page wandered off.</h1>'
        f'<a class="u-line" href="{e(home)}">↳ Back to the portfolio</a></main>'
    )
    doc = document(title=f'Not found — {c["hero"]["name"]}', description=site["description"],
                   accent=site["accent"], body=body, prefix=home if home != "/" else "/", site=site, css=css,
                   page="404")
    return doc


def main():
    content = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
    css = minify_css((ROOT / "assets" / "css" / "style.css").read_text(encoding="utf-8"))
    js = minify_js((ROOT / "assets" / "js" / "main.js").read_text(encoding="utf-8"))

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)

    # static assets (css/js are inlined or rewritten below)
    for item in (ROOT / "assets").iterdir():
        if item.name in ("css", "js"):
            continue
        dest = DIST / "assets" / item.name
        shutil.copytree(item, dest) if item.is_dir() else shutil.copy2(item, dest)
    (DIST / "assets" / "main.js").write_text(js, encoding="utf-8")

    (DIST / "index.html").write_text(build_home(content, css), encoding="utf-8")
    for i, p in enumerate(content["projects"]):
        out = DIST / "projects" / p["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(build_project(content, i, css), encoding="utf-8")
    (DIST / "404.html").write_text(build_404(content, css), encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    pages = 2 + len(content["projects"])
    size = (DIST / "index.html").stat().st_size
    print(f"built {pages} pages into dist/ (index.html {size / 1024:.1f} KB, main.js {len(js) / 1024:.1f} KB)")

    if "--serve" in sys.argv:
        import functools
        import http.server

        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST))
        print("serving on http://localhost:4321  (Ctrl+C to stop)")
        http.server.ThreadingHTTPServer(("", 4321), handler).serve_forever()


if __name__ == "__main__":
    main()
