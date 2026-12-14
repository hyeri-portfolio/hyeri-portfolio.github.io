"""Build the static site into dist/.

    python build.py            # build once
    python build.py --serve    # build, then serve on http://localhost:4321

Everything you normally edit lives in content.json (text, projects, images,
links). Images and videos go in assets/img/ and are referenced from there.
Only the Python standard library is used: no installs needed.

The site is built twice: in English at the root and in Korean under ko/.
content.ko.json maps each English text of the content to Korean (the top bar,
hero, footer and labels stay in English), and an image with a Korean copy beside
it (assets/img/work/x/ko/01.webp) is swapped in.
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
# Korean pages: DM Sans keeps the Latin letters, Pretendard draws the Hangul
PRETENDARD = (
    "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/"
    "pretendardvariable-dynamic-subset.min.css"
)

# English is the default, at the site root; every other language lives in /<code>/
LANGS = ("en", "ko")
LANG_NAMES = {"en": "English", "ko": "한국어"}
LOCALES = {"en": "en_US", "ko": "ko_KR"}
# content.json fields that are never text to translate
NOT_TEXT = {"src", "poster", "url", "slug", "ratio", "focus", "fit", "shape", "og", "accent",
            "email", "phone", "type", "lang", "w", "h", "cols", "span", "colorControl"}

# Kept in English in every language: the site's frame (top bar, hero, footer, name)
# and the labels (Client, Role, Background, On Air …). Only the content is translated.
FRAME = {"home", "header", "hero", "contact"}

LANG = "en"           # the language being built
SOURCE: dict = {}     # content.json as written, in English


def up() -> str:
    """From a language's own root back to the site root, where assets/ lives."""
    return "" if LANG == "en" else "../"


def localized(src: str) -> str:
    """The image's copy for the language being built (x/ko/01.webp next to x/01.webp), if there is one."""
    if LANG != "en":
        p = Path(src)
        own = (p.parent / LANG / p.name).as_posix()
        if (ROOT / own).exists():
            return own
    return src


def translated(x, table: dict, missing: set, key: str | None = None):
    """A copy of the content with each text of the content (not the frame or a label) translated."""
    if isinstance(x, dict):
        def keep(k: str) -> bool:
            return (k in NOT_TEXT or (key is None and k in FRAME) or (key == "site" and k == "title")
                    or (key == "profile" and k in ("title", "role")) or (key == "lists" and k == "title")
                    or (key in ("blocks", "links") and k == "label"))
        return {k: v if keep(k) else translated(v, table, missing, k) for k, v in x.items()}
    if isinstance(x, list):
        if key in ("meta", "facts"):  # [label, value] rows: the label stays
            return [[r[0], *(translated(v, table, missing) for v in r[1:])] if isinstance(r, list) else r for r in x]
        return [translated(v, table, missing, key) for v in x]
    if isinstance(x, str):
        if x not in table and re.search(r"[A-Za-z]", x):
            missing.add(x)
        return table.get(x, x)
    return x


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


def small_of(src: str) -> str | None:
    """The 960px-wide copy made next to big WebP images, when there is one."""
    if not src.lower().endswith(".webp"):
        return None
    small = src[:-5] + "-960.webp"
    return small if (ROOT / small).exists() else None


def media(item: dict, prefix: str, eager: bool = False, sizes: str = "100vw") -> str:
    """prefix leads from the page to its language's root (the home page)."""
    root = up() + prefix
    own = localized(item["src"])
    src = root + own
    alt = e(item.get("alt", ""))
    if src.lower().endswith(VIDEO_EXT):
        poster = f' poster="{e(root + localized(item["poster"]))}"' if item.get("poster") else ""
        return f'<video muted loop playsinline preload="none" data-src="{e(src)}"{poster} aria-label="{alt}"></video>'
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    attrs = f' width="{item["w"]}" height="{item["h"]}"' if item.get("w") and item.get("h") else ""
    small = small_of(own)
    if small and item.get("w"):
        attrs += f' srcset="{e(root + small)} 960w, {e(src)} {item["w"]}w" sizes="{sizes}"'
    if item.get("focus"):
        attrs += f' style="object-position:{e(item["focus"])}"'
    return f'<img src="{e(src)}" alt="{alt}"{attrs} {load} decoding="async">'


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
        f'<span class="pill pill--tag">{e(p.get("tag") or p.get("tagline", ""))}</span></div>'
        f'<span class="pill pill--arrow">{ARROW}</span></div>'
    )


def card(p: dict, ratio: str, prefix: str, *, intro: bool = False, delay: float = 0.0, single: bool = False) -> str:
    cls = "card is-intro" if intro else "card"
    attrs = f' style="--ratio:{ratio}' + (f';--d:{delay}s"' if intro else '"')
    reveal = "" if intro else " data-reveal"
    sizes = "100vw" if single else "(max-width: 809px) 100vw, 50vw"
    tag = p.get("tag") or p.get("tagline", "")
    return (
        f'<a class="{cls}" href="{prefix}projects/{e(p["slug"])}/"{attrs}{reveal}>'
        f'<div class="card__media"{gl(p["cover"])}>{media(p["cover"], prefix, eager=intro, sizes=sizes)}</div>'
        f'{pills(p)}<span class="sr-only">{e(p["title"])}: {e(tag)}</span></a>'
    )


def chapter(ch: dict, prefix: str, n: int, total: int) -> str:
    """One piece of work inside a project: its slide text on the left, its images on the right."""
    blocks = ""
    for b in ch.get("blocks", []):
        label = f'<h3 class="chapter__label">{e(b["label"])}</h3>' if b.get("label") else ""
        lead = f'<strong class="chapter__lead">{e(b["lead"])}</strong> ' if b.get("lead") else ""
        body = "<br>".join(e(x) for x in b["lines"]) if b.get("lines") else e(b.get("text", ""))
        blocks += f'<div class="chapter__block">{label}<p>{lead}{body}</p></div>'
    highlight = f'<p class="chapter__highlight">{e(ch["highlight"])}</p>' if ch.get("highlight") else ""
    notes = "".join(f'<p class="chapter__note">{e(x)}</p>' for x in ch.get("notes", []))
    role = f'<p class="chapter__role">{e(ch["role"])}</p>' if ch.get("role") else ""
    links = "".join(
        f'<a class="pill pill--link" href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}{ARROW}</a>'
        for l in ch.get("links", [])
    )
    links = f'<div class="chapter__links">{links}</div>' if links else ""
    count = f"<span>{n:02d}/{total:02d}</span>" if total > 1 else ""
    cols = ch.get("cols", 2)
    figs = []
    for m in ch["media"]:
        span = min(m.get("span", 1), cols)
        sizes = f"(max-width: 809px) 100vw, {max(12, round(66 * span / cols))}vw"
        ratio = m.get("ratio") or ch.get("ratio") or f'{m["w"]} / {m["h"]}'
        cap = f'<figcaption>{e(m["caption"])}</figcaption>' if m.get("caption") else ""
        figs.append(
            f'<figure style="--span:{span}" data-reveal><div class="media" style="--r:{ratio}"{gl(m)}>'
            f'{media(m, prefix, sizes=sizes)}</div>{cap}</figure>'
        )
    return (
        f'<section class="chapter" aria-labelledby="ch-{n}"><div class="chapter__text" data-reveal>'
        f'<p class="chapter__eyebrow">{count}{e(ch.get("eyebrow", ""))}</p>'
        f'<h2 class="chapter__title" id="ch-{n}">{e(ch["title"])}</h2>'
        f'{blocks}{highlight}{notes}{role}{links}</div>'
        f'<div class="chapter__media" style="--cols:{cols}">{"".join(figs)}</div></section>'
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


def page_hrefs(prefix: str, path: str) -> dict[str, str]:
    """The same page in each language. path is the page's place under a language root, e.g. projects/x/."""
    root = up() + prefix
    return {code: (root + ("" if code == "en" else code + "/") + path) or "./" for code in LANGS}


def lang_switch(hrefs: dict[str, str]) -> str:
    """KO / EN: links to this page in the other language."""
    links = []
    for code in ("ko", "en"):
        here = ' aria-current="true"' if code == LANG else ""
        links.append(
            f'<a href="{e(hrefs[code])}" hreflang="{code}" lang="{code}" aria-label="{e(LANG_NAMES[code])}"{here}>'
            f"{code.upper()}</a>"
        )
    return f'<div class="lang" role="group" aria-label="Language">{"<i>/</i>".join(links)}</div>'


def nav(c: dict, profile_href: str, switch: str, contact_href: str = "#contact", current: str = "") -> str:
    """Right side of the top bar: the language switch, a Profile link and a solid Contact button."""
    h = c["header"]
    here = ' aria-current="page"' if current == "profile" else ""
    return (
        f'<nav class="topbar__nav" aria-label="Site">{switch}'
        f'<a class="topbar__link" href="{e(profile_href)}"{here}>{e(h.get("profile", "Profile"))}</a>'
        f'<a class="btn-cta" href="{e(h.get("rightUrl", contact_href))}">{e(h["right"])}{ARROW}</a></nav>'
    )


def contact(c: dict) -> str:
    links = "".join(
        f'<li><a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}</a></li>'
        for l in c.get("links", []) if l.get("url") not in (None, "", "#")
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
    """path is the page's place under its language root; prefix leads from the page to that root."""
    site_root = site.get("url", "").rstrip("/") + "/" if site.get("url") else ""
    home_of = {code: site_root + ("" if code == "en" else code + "/") for code in LANGS}
    url = home_of[LANG] + path if site_root else ""
    og = [
        f'<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(description)}">',
        f'<meta property="og:locale" content="{LOCALES[LANG]}">',
        f'<meta name="twitter:card" content="summary_large_image">',
    ]
    if url:
        og.append(f'<meta property="og:url" content="{e(url)}">')
        og.append(f'<link rel="canonical" href="{e(url)}">')
        if page != "404":
            og += [f'<link rel="alternate" hreflang="{code}" href="{e(home_of[code] + path)}">' for code in LANGS]
            og.append(f'<link rel="alternate" hreflang="x-default" href="{e(home_of["en"] + path)}">')
    # link previews need a raster image: a project's own cover when it is a photo,
    # otherwise the shared card made by tools/make_og.py
    if not image or image.lower().endswith((".svg",) + VIDEO_EXT):
        image = OG_IMAGE if (ROOT / OG_IMAGE).exists() else None
    elif image != OG_IMAGE:
        image = localized(image)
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
    lang = site.get("lang", "en") if LANG == "en" else LANG
    fonts = [FONTS] + ([PRETENDARD] if LANG == "ko" else [])
    font_links = "".join(
        f'<link rel="preload" as="style" href="{f}" onload="this.onload=null;this.rel=\'stylesheet\'">'
        f'<noscript><link rel="stylesheet" href="{f}"></noscript>' for f in fonts
    )
    if LANG == "ko":
        font_links = '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>' + font_links
    assets = (prefix if page == "404" else up() + prefix) + "assets/"
    return f"""<!doctype html>
<html lang="{e(lang)}" data-page="{page}" style="--accent:{e(site_accent)}"{tune}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="theme-color" content="{e(accent)}">
{''.join(og)}
<link rel="icon" href="{assets}favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
{font_links}
<style>{css}</style>
<script>{HEAD_SCRIPT}</script>
<script src="{assets}main.js" defer></script>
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
    bar = topbar(f'<span>{e(h["left"])}</span>', e(h["center"]),
                 nav(c, "profile/", lang_switch(page_hrefs(prefix, ""))))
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
                f'<div><h2>{e(l["title"])}</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in l["items"])}</ul></div>'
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
                f'<div class="row row--single">{card(projects[row["item"]], row["ratio"], prefix, intro=(i == 0), single=True)}</div>'
            )
    body = (f'{bar}<main>{hero}<section class="works" aria-label="Selected work">{"".join(rows)}</section>'
            f'</main>{contact(c["contact"])}')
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
    path = f'projects/{p["slug"]}/'
    bar = topbar(f'<a href="{prefix}">{e(c["hero"]["name"])}</a>', f"{idx + 1:02d}/{total:02d}",
                 nav(c, f"{prefix}profile/", lang_switch(page_hrefs(prefix, path))))
    h_item = p.get("hero") or p["cover"]
    ratio = h_item.get("ratio")
    natural = ratio == "natural"
    if natural:  # a wide strip keeps its shape on phones too
        ratio = f'{h_item["w"]} / {h_item["h"]}'
    style = f' style="--hero-ratio:{ratio}' + (f';--hero-ratio-m:{ratio}"' if natural else '"') if ratio else ""
    img = media(h_item, prefix, eager=True)
    if h_item.get("fit") == "contain":  # a portrait image shown whole, centred in the frame
        fit = f'{h_item["w"]} / {h_item["h"]}'
        h_media = (f'<div class="media media--contain"><div class="media__fit" style="aspect-ratio:{fit}"'
                   f'{gl(h_item)}>{img}</div></div>')
    else:
        h_media = f'<div class="media"{gl(h_item)}>{img}</div>'
    tag = p.get("tag") or p.get("tagline", "")
    hero = (
        f'<section class="p-hero is-intro"{style}>{h_media}'
        f'<div class="card__info"><div class="pills"><h1 class="pill pill--name">{e(p["title"])}</h1>'
        f'<span class="pill pill--tag">{e(tag)}</span></div></div></section>'
    )
    meta_rows = p.get("meta") or [
        ("Client", p.get("client")), ("Year", p.get("year")),
        ("Deliverables", "\n".join(p.get("deliverables", []))), ("Role", p.get("role")),
    ]
    meta = "".join(
        f"<div><dt>{e(k)}</dt><dd>{e(v).replace(chr(10), '<br>')}</dd></div>" for k, v in meta_rows if v
    )
    info = (
        f'<section class="p-info"><div class="overview" data-reveal><p class="overview__label">Overview</p>'
        f'<p class="overview__text words">{words(p["overview"])}</p></div>'
        f'<div class="meta" data-reveal><dl>{meta}</dl>'
        f'<a class="meta__back u-line" href="{prefix}">↳ All projects</a></div></section>'
    )
    chapters = p.get("chapters", [])
    works = "".join(chapter(ch, prefix, k + 1, len(chapters)) for k, ch in enumerate(chapters))
    works = f'<div class="chapters">{works}</div>' if works else ""
    gallery = "".join(
        f'<figure class="{"is-wide" if g.get("shape") == "wide" else ""}" data-reveal>'
        f'<div class="media"{gl(g)}>{media(g, prefix)}</div></figure>'
        for g in p.get("gallery", [])
    )
    others = [o for o in c["projects"] if o["slug"] != p["slug"]]
    def preview(o: dict) -> str:
        cov = o["cover"]
        if cov["src"].lower().endswith(VIDEO_EXT):
            src = localized(cov["poster"]) if cov.get("poster") else None
        else:
            own = localized(cov["src"])
            src = small_of(own) or own
        return f'<img src="{e(up() + prefix + src)}" alt="" loading="lazy" decoding="async">' if src else "<i></i>"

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
        f'{bar}<main>{hero}{info}{works}{f'<section class="p-gallery">{gallery}</section>' if gallery else ""}{other}</main>'
        f'{contact(c["contact"])}'
    )
    return document(
        title=f'{p["title"]} — {c["hero"]["name"]}', description=p["overview"][:160],
        accent=p.get("accent", site["accent"]), body=body, prefix=prefix, site=site, css=css,
        path=path, image=p.get("og"),
    )


def build_profile(c: dict, css: str) -> str:
    """profile/: the CV in the site's own type and cards."""
    site, prefix = c["site"], "../"
    pf = c["profile"]
    name = c["hero"]["name"]
    bar = topbar(f'<a href="{prefix}">{e(name)}</a>', e(c["header"]["center"]),
                 nav(c, "./", lang_switch(page_hrefs(prefix, "profile/")), current="profile"))
    titles = {p["slug"]: p["title"] for p in c["projects"]}

    role = " + ".join(f"<span>({e(r.strip())})</span>" for r in pf["role"].split("+"))
    based = dict(SOURCE["profile"].get("facts", [])).get("Based in", "")  # the intro stays in English
    intro = (
        f'<section class="pf-intro is-intro"><p class="pf-eyebrow"><span>({e(pf.get("title", "Profile"))})</span>'
        f'<span>{e(based)}</span></p><h1 class="pf-name">{e(name)}</h1><p class="pf-role">{role}</p></section>'
    )

    facts = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in pf.get("facts", []))
    summary = (
        f'<section class="p-info pf-summary"><div class="overview" data-reveal>'
        f'<p class="overview__label">Summary</p>'
        f'<p class="overview__text words">{words(pf["summary"])}</p></div>'
        f'<div class="meta" data-reveal><dl>{facts}</dl>'
        f'<a class="meta__back u-line" href="{prefix}">↳ Selected work</a></div></section>'
    )

    stats = "".join(
        f'<div class="pf-stat" data-reveal style="--d:{i * 0.08:.2f}s"><p class="pf-stat__note">{e(st.get("note", ""))}</p>'
        f'<p class="pf-stat__value">{e(st["value"])}</p><p class="pf-stat__label">{e(st["label"])}</p></div>'
        for i, st in enumerate(pf.get("stats", []))
    )
    stats = f'<section class="pf-stats" aria-label="Highlights">{stats}</section>' if stats else ""

    ex = pf["experience"]
    items = ""
    for i, it in enumerate(ex["items"]):
        points = "".join(f"<li>{e(x)}</li>" for x in it.get("points", []))
        links = "".join(
            f'<a class="pill pill--link" href="{prefix}projects/{e(l["slug"])}/">'
            f'{e(l.get("label") or titles.get(l["slug"], l["slug"]))}{ARROW}</a>'
            for l in it.get("links", []) if l["slug"] in titles
        )
        links = f'<div class="chapter__links">{links}</div>' if links else ""
        items += (
            f'<article class="pf-job" data-reveal><header class="pf-job__head">'
            f'<p class="pf-job__kind"><span>{i + 1:02d}</span>{e(it["kind"])}</p>'
            f'<p class="pf-job__period">{e(it["period"])}</p>'
            f'<h3 class="pf-job__title">{e(it["title"])}</h3></header>'
            f'<ul class="pf-job__points">{points}</ul>{links}</article>'
        )
    experience = (
        f'<section class="chapter pf-exp" aria-labelledby="pf-exp"><div class="chapter__text" data-reveal>'
        f'<p class="chapter__eyebrow">Experience</p>'
        f'<h2 class="pf-exp__company" id="pf-exp">{e(ex["company"])}</h2>'
        f'<p class="pf-exp__role">{e(ex["role"])}</p>'
        f'<p class="chapter__role">{e(ex["period"])}<br>{e(ex.get("place", ""))}</p>'
        f'<p class="pf-exp__about">{e(ex.get("about", ""))}</p></div>'
        f'<div class="pf-jobs">{items}</div></section>'
    )

    def tags(xs):
        return "".join(f'<li class="pill pf-tag">{e(x)}</li>' for x in xs)

    awards = "".join(
        f'<li><p class="pf-row__title">{e(a["title"])}</p><p class="pf-row__org">{e(a["org"])}</p>'
        f'<p class="pf-row__date">{e(a["date"])}</p></li>' for a in pf.get("awards", [])
    )
    edu = "".join(
        f'<li><p class="pf-row__title">{e(a["title"])}</p><p class="pf-row__org">{e(a["detail"])}</p>'
        f'<p class="pf-row__date">{e(a["date"])}</p></li>' for a in pf.get("education", [])
    )
    langs = "".join(f'<li><span>{e(k)}</span><span>{e(v)}</span></li>' for k, v in pf.get("languages", []))
    def card_of(label: str, inner: str, half: bool = False) -> str:
        cls = "pf-card pf-card--half" if half else "pf-card"
        return f'<div class="{cls}" data-reveal><h2 class="pf-card__label">{e(label)}</h2>{inner}</div>'

    caps = (
        f'<section class="pf-caps" aria-label="Skills, awards and education">'
        + card_of("Skills", f'<ul class="pf-tags">{tags(pf.get("skills", []))}</ul>', half=True)
        + card_of("Software", f'<ul class="pf-tags">{tags(pf.get("software", []))}</ul>', half=True)
        + card_of("Awards", f'<ul class="pf-rows">{awards}</ul>', half=True)
        + card_of("Education", f'<ul class="pf-rows">{edu}</ul>')
        + card_of("Languages", f'<ul class="pf-langs">{langs}</ul>')
        + "</section>"
    )
    body = f'{bar}<main class="pf">{intro}{summary}{stats}<div class="chapters">{experience}</div>{caps}</main>{contact(c["contact"])}'
    return document(
        title=f'{pf.get("title", "Profile")} — {name}', description=pf["summary"][:160], accent=site["accent"],
        body=body, prefix=prefix, site=site, css=css, path="profile/", page="profile",
    )


def build_404(c: dict, css: str) -> str:
    site = c["site"]
    # GitHub Pages serves 404.html from any depth, so use absolute-from-site links via <base>-free root URL
    home = site.get("url") or "/"
    root = home.rstrip("/") + "/"
    bar = topbar(f'<a href="{e(home)}">{e(c["hero"]["name"])}</a>', "404",
                 nav(c, root + "profile/", lang_switch({"en": root, "ko": root + "ko/"}), root + "#contact"))
    body = (
        f'{bar}<main class="notfound"><h1>This page wandered off.</h1>'
        f'<a class="u-line" href="{e(home)}">↳ Back to the portfolio</a></main>'
    )
    doc = document(title=f'Not found — {c["hero"]["name"]}', description=site["description"],
                   accent=site["accent"], body=body, prefix=home if home != "/" else "/", site=site, css=css,
                   page="404")
    return doc


def write_pages(c: dict, css: str, out_dir: Path) -> int:
    """One language's pages: home, a page per project and the profile."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(build_home(c, css), encoding="utf-8")
    for i, p in enumerate(c["projects"]):
        out = out_dir / "projects" / p["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(build_project(c, i, css), encoding="utf-8")
    if c.get("profile"):
        (out_dir / "profile").mkdir(exist_ok=True)
        (out_dir / "profile" / "index.html").write_text(build_profile(c, css), encoding="utf-8")
    return 1 + len(c["projects"]) + bool(c.get("profile"))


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

    global LANG, SOURCE
    SOURCE = content
    pages = 0
    for code in LANGS:
        LANG = code
        c, out_dir = content, DIST
        if code != "en":
            path = ROOT / f"content.{code}.json"
            if not path.exists():
                continue
            table = {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if not k.startswith("//")}
            missing: set[str] = set()
            c, out_dir = translated(content, table, missing), DIST / code
            if missing:
                shown = "; ".join(sorted(missing)[:5])
                print(f"{code}: {len(missing)} text(s) have no entry in {path.name} and stay in English: {shown}")
        pages += write_pages(c, css, out_dir)
    LANG = "en"
    (DIST / "404.html").write_text(build_404(content, css), encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    size = (DIST / "index.html").stat().st_size
    print(f"built {pages + 1} pages into dist/ (index.html {size / 1024:.1f} KB, main.js {len(js) / 1024:.1f} KB)")

    if "--serve" in sys.argv:
        import functools
        import http.server

        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST))
        print("serving on http://localhost:4321  (Ctrl+C to stop)")
        http.server.ThreadingHTTPServer(("", 4321), handler).serve_forever()


if __name__ == "__main__":
    main()
