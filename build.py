import html
import re
import shutil
import tomllib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"

try:
    from PIL import Image
except Exception:
    Image = None


def esc(s):
    return html.escape(str(s or ""), quote=True)


def load_toml(name):
    with open(CONTENT / name, "rb") as f:
        return tomllib.load(f)


def inline(text):
    t = esc(text)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: link_html(m.group(1), m.group(2)), t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", t)
    return t


def link_html(label, url):
    url = html.unescape(url)
    external = url.startswith("http")
    attrs = ' rel="noopener" target="_blank"' if external else ""
    hint = '<span class="visually-hidden"> (opens in a new tab)</span>' if external else ""
    return f'<a href="{esc(url)}"{attrs}>{label}{hint}</a>'


def markdown(text, base_level=2):
    out, para, items = [], [], []

    def flush():
        nonlocal para, items
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para = []
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items = []

    for raw in (text or "").splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush()
            continue
        m = re.match(r"^(#{2,3})\s+(.*)$", line)
        if m:
            flush()
            level = base_level + len(m.group(1)) - 2
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
        elif re.match(r"^\s*-\s+", line):
            if para:
                flush()
            items.append(re.sub(r"^\s*-\s+", "", line))
        elif items and line.startswith("  "):
            items[-1] += " " + line.strip()
        else:
            if items:
                flush()
            para.append(line.strip())
    flush()
    return "\n".join(out)


def parse_project(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^\+\+\+\s*\n(.*?)\n\+\+\+\s*\n?(.*)$", raw, re.S)
    if not m:
        raise SystemExit(f"{path.name}: missing +++ settings block")
    data = tomllib.loads(m.group(1))
    data["body"] = m.group(2)
    data["slug"] = path.stem
    data.setdefault("categories", [])
    data.setdefault("links", [])
    data.setdefault("gallery", [])
    data.setdefault("publications", [])
    data.setdefault("related", [])
    data.setdefault("order", 999)
    return data


def image_size(src):
    p = OUT / src
    if Image and p.exists():
        try:
            with Image.open(p) as im:
                return im.width, im.height
        except Exception:
            return None
    return None


def img_tag(img, prefix, sizes="100vw", lazy=True, cls=""):
    if not img or not img.get("src"):
        return ""
    w, h = img.get("width"), img.get("height")
    if not (w and h):
        dims = image_size(img["src"])
        if dims:
            w, h = dims
    wh = f' width="{w}" height="{h}"' if w and h else ""
    loading = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    c = f' class="{cls}"' if cls else ""
    style = f' style="object-position: {esc(img["position"])}"' if img.get("position") else ""
    src = img["src"] if img["src"].startswith("http") else prefix + img["src"]
    fb = ""
    if img.get("fallback"):
        fb = f' onerror="this.onerror=null;this.src=\'{esc(prefix + img["fallback"])}\'"'
    return f'<img src="{esc(src)}" alt="{esc(img.get("alt", ""))}"{wh} sizes="{sizes}"{loading}{c}{style}{fb}>'


SITE = load_toml("site.toml")
TRAINING = load_toml("training.toml")
BEYOND = load_toml("beyond.toml")
CATS = {c["slug"]: c for c in SITE["categories"]}
PROJECTS = sorted(
    (parse_project(p) for p in (CONTENT / "projects").glob("*.md")
     if not p.name.startswith("_")),
    key=lambda p: (p["order"], p["title"]),
)
BY_SLUG = {p["slug"]: p for p in PROJECTS}

for p in PROJECTS:
    for c in p["categories"]:
        if c not in CATS:
            raise SystemExit(f"{p['slug']}: unknown category '{c}'")
    for r in p["related"]:
        if r not in BY_SLUG:
            raise SystemExit(f"{p['slug']}: related project '{r}' does not exist")

STATUS_LABELS = SITE["status_labels"]
RESUME = SITE.get("resume", {})
RESUME_ON = bool(RESUME.get("available")) and (OUT / RESUME.get("file", "")).exists()
BASE_PATH = SITE.get("base_path", "/")
SITE_URL = SITE.get("site_url", "").rstrip("/") + "/"
YEAR = date.today().year


NAV = [
    ("Home", "index.html", "home"),
    ("Work", "work.html", "work"),
    ("About", "about.html", "about"),
    ("Beyond Work", "beyond-work.html", "beyond"),
    ("Contact", "contact.html", "contact"),
]


def resume_link(prefix, cls="button button--quiet"):
    if not RESUME_ON:
        return ""
    return (f'<a class="{cls}" href="{prefix}{esc(RESUME["file"])}" download>'
            f'Download résumé <span class="file-meta">(PDF)</span></a>')


def page(*, title, description, body, prefix, current, path, og_image=None,
         jsonld=None, body_class=""):
    full_title = title if title == SITE["name"] else f"{title} | {SITE['name']}"
    body = re.sub(r">([^<]*)<", lambda m: ">" + m.group(1).replace("™", '<sup class="tm">™</sup>') + "<", body)
    nav_items = "".join(
        f'<li><a href="{prefix}{href}"{" aria-current=\"page\"" if key == current else ""}>{label}</a></li>'
        for label, href, key in NAV
    )
    if RESUME_ON:
        nav_items += f'<li><a class="nav-resume" href="{prefix}{esc(RESUME["file"])}" download>Résumé <span class="file-meta">(PDF)</span></a></li>'
    canonical = SITE_URL + path if SITE_URL.startswith("http") else ""
    og = og_image or SITE.get("og_image", "")
    og_abs = (SITE_URL + og) if (og and SITE_URL.startswith("http")) else ""
    meta = [
        f'<meta name="description" content="{esc(description)}">',
        f'<meta property="og:title" content="{esc(full_title)}">',
        f'<meta property="og:description" content="{esc(description)}">',
        '<meta property="og:type" content="website">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    if canonical:
        meta += [f'<link rel="canonical" href="{esc(canonical)}">',
                 f'<meta property="og:url" content="{esc(canonical)}">']
    if og_abs:
        meta.append(f'<meta property="og:image" content="{esc(og_abs)}">')
    ld = f'<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    disclaimer = esc(SITE["footer_disclaimer"])
    html_out = f"""<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
{chr(10).join(meta)}
<meta name="theme-color" content="#3D5F84">
<link rel="icon" href="{prefix}favicon.ico" sizes="32x32">
<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png">
<link rel="preload" href="{prefix}assets/fonts/outfit-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{prefix}assets/fonts/public-sans-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{prefix}assets/css/main.css">
<script>document.documentElement.classList.replace('no-js','js')</script>
{ld}
</head>
<body class="{body_class}">
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap site-header__inner">
    <a class="wordmark" href="{prefix}index.html" aria-label="{esc(SITE['name'])}, home">{esc(SITE['name'])}</a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
    <nav class="site-nav" id="site-nav" aria-label="Main">
      <ul>{nav_items}</ul>
    </nav>
  </div>
</header>
<main id="main" tabindex="-1">
{body}
</main>
<footer class="site-footer">
  <div class="wrap site-footer__inner">
    <p class="site-footer__name">{esc(SITE['name'])}{f" <span>({esc(SITE['formal_name'])})</span>" if SITE['formal_name'] != SITE['name'] else ""}</p>
    <ul class="site-footer__links">
      <li><a href="{prefix}work.html">Work</a></li>
      <li><a href="{prefix}about.html">About</a></li>
      <li><a href="{prefix}contact.html">Contact</a></li>
      {f'<li><a href="{esc(SITE["contact"]["blog"])}" rel="noopener" target="_blank">Blog<span class="visually-hidden"> (opens in a new tab)</span></a></li>' if SITE["contact"].get("blog") else ""}
    </ul>
    <p class="site-footer__disclaimer">{disclaimer}</p>
    <p class="site-footer__copy">© {YEAR} {esc(SITE['formal_name'])}</p>
  </div>
</footer>
<script src="{prefix}assets/js/main.js" defer></script>
</body>
</html>
"""
    return html_out


def years_of(p):
    return p.get("years", "")


def years_span(p):
    y = years_of(p)
    if p.get("status") == "ongoing":
        m = re.match(r"\d{4}", y.strip())
        y = m.group(0) if m else y
    label = STATUS_LABELS.get(p.get("status", ""), "")
    if not y or y.strip().lower() == label.strip().lower():
        return ""
    return f"<span>{esc(y)}</span>"


def type_panel(p, size="m"):
    tone = p.get("tone", "forest")
    first_cat = CATS[p["categories"][0]]["short"] if p["categories"] else ""
    return (f'<div class="type-panel type-panel--{esc(tone)} type-panel--{size}" aria-hidden="true">'
            f'<span class="type-panel__cat">{esc(first_cat)}</span>'
            f'<span class="type-panel__title">{esc(p.get("panel_title", p["title"]))}</span>'
            f'<span class="type-panel__years">{esc(years_of(p))}</span></div>')


def media(p, prefix, size="m", lazy=True, sizes="(min-width: 60em) 40vw, 100vw"):
    img = p.get("image")
    if img and img.get("src"):
        fit = img.get("fit", "contain")
        return (f'<div class="media media--{esc(fit)} media--{size}">'
                f'{img_tag(img, prefix, sizes=sizes, lazy=lazy)}</div>')
    return type_panel(p, size)


def card(p, prefix, size="m", heading="h3", lazy=True):
    cats = " ".join(p["categories"])
    status = p.get("status", "")
    status_html = (f'<span class="card__status">{esc(STATUS_LABELS.get(status, status))}</span>'
                   if status in ("ongoing", "pending", "submitted", "paused") else "")
    return f"""<article class="card card--{size}" data-cats="{esc(cats)}">
  <a class="card__link" href="{prefix}projects/{p['slug']}.html">
    {media(p, prefix, size, lazy=lazy)}
    <div class="card__text">
      <{heading} class="card__title">{esc(p.get('card_title') or p['title'])}</{heading}>
      {f'<p class="card__subtitle">{esc(p["subtitle"])}</p>' if p.get("subtitle") else ""}
      <p class="card__summary">{esc(p.get('summary', ''))}</p>
      <p class="card__meta">{years_span(p)}{status_html}</p>
    </div>
  </a>
</article>"""


def link_buttons(links):
    if not links:
        return ""
    out = []
    for l in links:
        url = l["url"]
        external = url.startswith("http")
        attrs = ' rel="noopener" target="_blank"' if external else ""
        hint = '<span class="visually-hidden"> (opens in a new tab)</span>' if external else ""
        note = f' <span class="file-meta">({esc(l["note"])})</span>' if l.get("note") else ""
        out.append(f'<li><a class="button" href="{esc(url)}"{attrs}>{esc(l["label"])}{note}{hint}</a></li>')
    return '<ul class="link-list">' + "".join(out) + "</ul>"


def gallery(items, prefix, title="Gallery"):
    if not items:
        return ""
    figs = []
    for i, g in enumerate(items):
        figs.append(
            f'<li><figure><a class="gallery__link" href="{prefix}{esc(g["src"])}" '
            f'data-caption="{esc(g.get("caption", ""))}">'
            f'{img_tag(g, prefix, sizes="(min-width: 60em) 30vw, 50vw")}'
            f'<span class="visually-hidden">Open larger image</span></a>'
            f'<figcaption>{inline(g.get("caption", ""))}</figcaption></figure></li>')
    return (f'<section class="gallery" aria-labelledby="gallery-h"><h2 id="gallery-h">{esc(title)}</h2>'
            f'<ul class="gallery__grid">{"".join(figs)}</ul></section>')


def publications_table(pubs):
    if not pubs:
        return ""
    rows = []
    for pub in pubs:
        st = STATUS_LABELS.get(pub.get("status", ""), pub.get("status", ""))
        title = inline(pub["title"])
        if pub.get("url"):
            title = link_html(esc(pub["title"]), pub["url"])
        rows.append(
            f'<tr><th scope="row">{title}</th><td>{esc(pub.get("year", ""))}</td>'
            f'<td>{esc(pub.get("role", ""))}</td><td>{esc(st)}</td></tr>')
    return ('<div class="table-scroll" role="region" aria-labelledby="pubs-h" tabindex="0">'
            '<table class="pub-table"><caption id="pubs-h">Publications in this collection</caption>'
            '<thead><tr><th scope="col">Title</th><th scope="col">Year</th>'
            '<th scope="col">My role</th><th scope="col">Status</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def render_home():
    prefix = ""
    hero = SITE["hero"]
    collage = hero.get("collage", [])
    collage_html = ""
    if collage:
        imgs = []
        for i, c in enumerate(collage[:2]):
            imgs.append(f'<figure class="collage__item collage__item--{i + 1}">{img_tag(c, prefix, sizes="(min-width: 64em) 35vw, 90vw", lazy=False)}</figure>')
        collage_html = f'<div class="collage">{"".join(imgs)}</div>'

    band = "".join(
        f'<li><a href="work.html?category={esc(d["category"])}"><span class="band__name">{esc(d["short"])}</span>'
        f'<span class="band__years">{esc(d["years"])}</span></a></li>' for d in SITE["disciplines"])

    highlights = "".join(f"<li>{inline(h)}</li>" for h in SITE["highlights"])

    featured = [BY_SLUG[s] for s in SITE["featured"]]
    spans = ["w6", "w6", "w4", "w4", "w4", "w4", "w4", "w4"]
    feat_cards = "".join(
        f'<div class="feature-grid__item feature-grid__item--{spans[i] if i < len(spans) else "w4"}">{card(p, prefix, "m", lazy=i > 2)}</div>'
        for i, p in enumerate(featured))

    research = BY_SLUG.get("migration-research-collection")
    pubs_html = ""
    if research:
        rows = []
        for pub in research["publications"]:
            st = STATUS_LABELS.get(pub.get("status", ""), "")
            title = link_html(esc(pub["title"]), pub["url"]) if pub.get("url") else esc(pub["title"])
            rows.append(f'<li><span class="pub__year">{esc(pub["year"])}</span><span class="pub__title">{title}</span>'
                        f'<span class="pub__status pub__status--{esc(pub.get("status", ""))}">{esc(st)}</span></li>')
        pubs_html = f"""
<section class="section section--band" aria-labelledby="pub-h">
  <div class="wrap">
    <div class="section__head">
      <div><p class="eyebrow">Research, data, and publications</p><h2 id="pub-h" class="section__title">Migration research</h2></div>
      <a class="section__more" href="projects/migration-research-collection.html">About the research <span aria-hidden="true">→</span></a>
    </div>
    <ul class="pub-list">{"".join(rows)}</ul>
  </div>
</section>"""

    journey = "".join(
        f'<li><span class="journey__dates">{esc(e["dates"])}</span>'
        f'<span class="journey__title">{esc(e["title"])}</span>'
        f'<span class="journey__unit">{esc(e["unit_short"])}</span></li>'
        for e in SITE["experience"])

    beyond_items = "".join(
        f'<li><a href="beyond-work.html#{esc(b["id"])}">{esc(b["title"])}</a>'
        f'<span>{esc(b["kind"])}</span></li>' for b in BEYOND["projects"])

    resume_hero = (f'<a class="text-link" href="{prefix}{esc(RESUME["file"])}" download>Download résumé <span aria-hidden="true">↓</span></a>'
                   if RESUME_ON else "")

    body = f"""
<section class="hero" aria-labelledby="hero-h">
  <div class="wrap hero__inner">
    <div class="hero__text">
      <p class="eyebrow">{esc(SITE['current_role']['title'])}</p>
      <h1 id="hero-h" class="hero__title">{esc(hero['headline'])}</h1>
      <p class="hero__name">{esc(SITE['name'])}</p>
      <p class="hero__org">{esc(SITE['employer'])}</p>
      <div class="hero__intro">{markdown(hero['intro'])}</div>
      <div class="hero__actions">
        <a class="button button--solid" href="work.html">Explore my work</a>
        {resume_hero}
      </div>
    </div>
    {collage_html}
  </div>
  <nav class="band" aria-label="Browse by discipline">
    <ul class="wrap band__list">{band}</ul>
  </nav>
</section>

<section class="section wrap" aria-labelledby="sel-h">
  <div class="section__head">
    <div><p class="eyebrow">Selected work</p><h2 id="sel-h" class="section__title">Projects and contributions</h2></div>
    <a class="section__more" href="work.html">View all {len(PROJECTS)} projects <span aria-hidden="true">→</span></a>
  </div>
  <div class="feature-grid">{feat_cards}</div>
</section>

<section class="section section--paper wrap" aria-labelledby="hl-h">
  <p class="eyebrow">At a glance</p>
  <h2 id="hl-h" class="section__title">Highlights</h2>
  <ul class="highlights__list">{highlights}</ul>
</section>
{pubs_html}
<section class="section wrap journey" aria-labelledby="j-h">
  <div class="section__head">
    <div><p class="eyebrow">Professional journey</p><h2 id="j-h" class="section__title">{esc(SITE['employer'])}, 2020 to present</h2></div>
    <a class="section__more" href="about.html#experience">Full experience <span aria-hidden="true">→</span></a>
  </div>
  <ol class="journey__list">{journey}</ol>
</section>

<section class="section section--paper wrap beyond-teaser" aria-labelledby="b-h">
  <div class="beyond-teaser__text">
    <p class="eyebrow">Beyond work</p>
    <h2 id="b-h" class="section__title">Writing, worlds, and handmade things</h2>
    <p>{esc(BEYOND['intro'])}</p>
    <a class="button button--quiet" href="beyond-work.html">See personal projects</a>
  </div>
  <ul class="beyond-teaser__list">{beyond_items}</ul>
</section>

<section class="section section--dark" id="contact" aria-labelledby="c-h">
  <div class="wrap contact-band">
    <div>
      <p class="eyebrow eyebrow--light">Contact</p>
      <h2 id="c-h" class="section__title">Let's talk</h2>
      <p>{esc(SITE['contact_intro'])}</p>
    </div>
    {contact_list(prefix)}
  </div>
</section>
"""
    jsonld = person_jsonld()
    return page(title=SITE["name"], description=SITE["description"], body=body,
                prefix=prefix, current="home", path="", jsonld=jsonld, body_class="page-home")


def contact_list(prefix):
    c = SITE["contact"]
    items = []
    if c.get("email"):
        items.append(f'<li><span>Personal email</span><a href="mailto:{esc(c["email"])}">{esc(c["email"])}</a></li>')
    if c.get("work_email"):
        items.append(f'<li><span>Work email</span><a href="mailto:{esc(c["work_email"])}">{esc(c["work_email"])}</a></li>')
    if c.get("phone"):
        tel = re.sub(r"[^0-9+]", "", c["phone"].split(" loc")[0])
        items.append(f'<li><span>Office phone</span><a href="tel:{esc(tel)}">{esc(c["phone"])}</a></li>')
    if c.get("linkedin"):
        items.append(f'<li><span>LinkedIn</span><a href="{esc(c["linkedin"])}" rel="noopener" target="_blank">{esc(c["linkedin"].split("//")[-1])}<span class="visually-hidden"> (opens in a new tab)</span></a></li>')
    if c.get("github"):
        items.append(f'<li><span>GitHub</span><a href="{esc(c["github"])}" rel="noopener" target="_blank">{esc(c["github"].split("//")[-1])}<span class="visually-hidden"> (opens in a new tab)</span></a></li>')
    if RESUME_ON:
        items.append(f'<li><span>Résumé</span><a href="{prefix}{esc(RESUME["file"])}" download>Download PDF</a></li>')
    return '<ul class="contact-list">' + "".join(items) + "</ul>"


def person_jsonld():
    import json
    c = SITE["contact"]
    same = [u for u in (c.get("github"), c.get("linkedin")) if u]
    data = {
        "@context": "https://schema.org", "@type": "Person",
        "name": SITE["formal_name"],
        "jobTitle": SITE["current_role"]["title"],
        "worksFor": {"@type": "GovernmentOrganization", "name": SITE["employer"]},
        "sameAs": same,
    }
    if SITE["name"] != SITE["formal_name"]:
        data["alternateName"] = SITE["name"]
    if SITE_URL.startswith("http"):
        data["url"] = SITE_URL
    return json.dumps(data, ensure_ascii=False)


def render_work():
    prefix = ""
    filters = "".join(
        f'<li><button type="button" class="filter" data-filter="{esc(c["slug"])}" aria-pressed="false">{esc(c["name"])}</button></li>'
        for c in SITE["categories"])
    cards = "".join(f"<li>{card(p, prefix, 'm', heading='h2')}</li>" for p in PROJECTS)
    body = f"""
<section class="page-head wrap">
  <h1 class="page-head__title">Work</h1>
  <p class="page-head__lead">{esc(SITE['work_intro'])}</p>
</section>
<section class="wrap work" aria-label="Project archive">
  <div class="filters" hidden>
    <p id="filter-label" class="filters__label">Filter by area</p>
    <ul class="filters__list" aria-labelledby="filter-label">
      <li><button type="button" class="filter" data-filter="all" aria-pressed="true">All</button></li>
      {filters}
    </ul>
    <p class="filters__count" aria-live="polite"></p>
  </div>
  <ul class="work-grid">{cards}</ul>
</section>
"""
    return page(title="Work", description="Projects in information systems, statistics, research, "
                "digital services, institutional development and independent web work.",
                body=body, prefix=prefix, current="work", path="work.html")


def render_project(p):
    prefix = "../"
    status = STATUS_LABELS.get(p.get("status", ""), p.get("status", ""))
    cat_links = ", ".join(f'<a href="../work.html?category={c}">{esc(CATS[c]["name"])}</a>' for c in p["categories"])
    meta_rows = [("Timeframe", esc(p.get("period", p.get("years", "")))),
                 ("Organization", esc(p.get("organization", "")).replace("\n", "<br>")),
                 ("My role", esc(p.get("role", ""))),
                 ("Status", esc(status) + (f' <span class="meta-note">{inline(p["status_note"])}</span>' if p.get("status_note") else "")),
                 ("Areas", cat_links)]
    meta = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in meta_rows if v)
    competencies = ""
    if p.get("competencies"):
        competencies = ('<section class="competencies" aria-labelledby="comp-h"><h2 id="comp-h">Skills this shows</h2><ul>'
                        + "".join(f"<li>{esc(c)}</li>" for c in p["competencies"]) + "</ul></section>")
    links = ""
    if p["links"]:
        links = f'<section class="project-links" aria-labelledby="links-h"><h2 id="links-h">Links</h2>{link_buttons(p["links"])}</section>'
    related = ""
    if p["related"]:
        related = ('<section class="related section--stone" aria-labelledby="rel-h"><div class="wrap">'
                   '<h2 id="rel-h" class="section__title">Related work</h2><div class="related__grid">'
                   + "".join(card(BY_SLUG[r], prefix, "s") for r in p["related"]) + "</div></div></section>")
    hero_media = media(p, prefix, "hero", lazy=False, sizes="(min-width: 60em) 45vw, 100vw")
    body = f"""
<article class="project">
  <header class="project__head wrap">
    <p class="project__back"><a href="../work.html">All work</a></p>
    <h1 class="project__title">{esc(p['title'])}</h1>
    <p class="project__summary">{esc(p.get('summary', ''))}</p>
  </header>
  <div class="project__top wrap">
    <dl class="project__meta">{meta}</dl>
    <div class="project__media">{hero_media}</div>
  </div>
  <div class="project__body wrap">
    <div class="prose">
      {markdown(p['body'])}
      {publications_table(p['publications'])}
    </div>
    <aside class="project__aside">
      {links}
      {competencies}
    </aside>
  </div>
  <div class="wrap">{gallery(p['gallery'], prefix, p.get('gallery_title', 'Gallery'))}</div>
</article>
{related}
<dialog class="lightbox" aria-label="Image viewer">
  <figure><img alt=""><figcaption></figcaption></figure>
  <div class="lightbox__controls">
    <button type="button" class="lightbox__prev">Previous</button>
    <button type="button" class="lightbox__next">Next</button>
    <button type="button" class="lightbox__close">Close</button>
  </div>
</dialog>
"""
    og = p.get("image", {}).get("src") if p.get("image") else None
    return page(title=p["title"], description=p.get("summary", ""), body=body, prefix=prefix,
                current="work", path=f"projects/{p['slug']}.html", og_image=og, body_class="page-project")


def portrait_html(prefix, cls="portrait"):
    src = SITE.get("portrait", "")
    if not src or not (OUT / src).exists():
        return ""
    img = {"src": src, "alt": SITE.get("portrait_alt", "")}
    return f'<figure class="{cls}">{img_tag(img, prefix, sizes="(min-width: 48em) 22rem, 70vw", lazy=False)}</figure>'


def render_about():
    prefix = ""
    a = SITE["about"]
    exp = []
    for e in SITE["experience"]:
        points = "".join(f"<li>{inline(x)}</li>" for x in e.get("focus", []))
        current = ' <span class="tag-current">Current</span>' if e.get("current") else ""
        exp.append(f"""<li class="timeline__item">
  <p class="timeline__dates">{esc(e['dates'])}</p>
  <div class="timeline__body">
    <h3>{esc(e['title'])}{current}</h3>
    <p class="timeline__unit">{(esc(e['unit']) + ', ' + esc(SITE['employer'])) if e.get('unit') and e['unit'] != SITE['employer'] else esc(SITE['employer'])}</p>
    <ul>{points}</ul>
  </div>
</li>""")
    concurrent = "".join(f'<li><strong>{esc(r["role"])}</strong>, {esc(r["dates"])}. {inline(r.get("note", ""))}</li>'
                         for r in SITE["concurrent_roles"])
    comp = []
    for g in SITE["competencies"]:
        links = ", ".join(f'<a href="projects/{s}.html">{esc(BY_SLUG[s].get("short_title", BY_SLUG[s]["title"]))}</a>' for s in g["projects"])
        comp.append(f'<div class="comp"><dt>{esc(g["name"])}</dt><dd>{inline(g["evidence"])} <span class="comp__links">See: {links}</span></dd></div>')
    edu = ""
    if SITE.get("education"):
        edu_items = "".join(f'<li><strong>{esc(e["degree"])}</strong>{", " + esc(e["school"]) if e.get("school") else ""}{", " + esc(e["years"]) if e.get("years") else ""}{". " + esc(e["note"]) if e.get("note") else ""}</li>' for e in SITE["education"])
        edu = f'<section class="section section--paper" aria-labelledby="edu-h"><h2 id="edu-h" class="section__title">Education</h2><ul class="plain-list">{edu_items}</ul></section>'
    acc = []
    for grp in TRAINING["groups"]:
        def tr_row(t):
            org = f'<span class="tr__org">{inline(t["org"])}</span>' if t.get("org") else ""
            date = f'<span class="tr__date"><span class="visually-hidden">Date: </span>{esc(t["date"])}</span>' if t.get("date") else '<span class="tr__date"></span>'
            hours = f'<span class="tr__hours"><span class="visually-hidden">Length: </span>{esc(t["hours"])}</span>' if t.get("hours") else '<span class="tr__hours"></span>'
            return f'<li><span class="tr__main"><span class="tr__title">{esc(t["title"])}</span>{org}</span>{date}{hours}</li>'
        rows = "".join(tr_row(t) for t in grp["items"])
        acc.append(f'<details class="accordion"><summary><span>{esc(grp["name"])}</span>'
                   f'<span class="accordion__count">{len(grp["items"])}</span></summary>'
                   f'<ul class="tr-list">{rows}</ul></details>')
    body = f"""
<section class="page-head wrap{' page-head--portrait' if portrait_html(prefix) else ''}">
  <div class="page-head__text">
    <h1 class="page-head__title">About</h1>
    <div class="page-head__lead prose">{markdown(a['intro'])}</div>
    <div class="hero__actions">{resume_link(prefix, "button button--solid")}<a class="button button--quiet" href="contact.html">Contact</a></div>
  </div>
  {portrait_html(prefix)}
</section>
<div class="wrap about">
  <section class="section" id="experience" aria-labelledby="exp-h">
    <h2 id="exp-h" class="section__title">Experience</h2>
    <ol class="timeline">{"".join(exp)}</ol>
  </section>
  <section class="section section--paper" aria-labelledby="con-h">
    <h2 id="con-h" class="section__title">Concurrent roles</h2>
    <ul class="plain-list">{concurrent}</ul>
  </section>
  <section class="section section--tint" aria-labelledby="comp-h">
    <h2 id="comp-h" class="section__title">What I do, with evidence</h2>
    <dl class="comp-list">{"".join(comp)}</dl>
  </section>
  {edu}
  <section class="section" aria-labelledby="pd-h">
    <h2 id="pd-h" class="section__title">Professional development</h2>
    <p class="section__note">{esc(TRAINING['note'])}</p>
    <div class="accordions">{"".join(acc)}</div>
  </section>
</div>
"""
    return page(title="About", description=f"Experience, competencies and professional development of {SITE['formal_name']}.",
                body=body, prefix=prefix, current="about", path="about.html")


def render_beyond():
    prefix = ""
    items = []
    for b in BEYOND["projects"]:
        img = img_tag(b.get("image"), prefix, sizes="(min-width: 60em) 30vw, 100vw", cls="is-" + b["image"].get("fit", "cover")) if b.get("image") else (
            f'<div class="type-panel type-panel--{esc(b.get("tone", "stone"))} type-panel--m" aria-hidden="true">'
            f'<span class="type-panel__cat">{esc(b["kind"])}</span><span class="type-panel__title">{esc(b["title"])}</span>'
            f'<span class="type-panel__years">{esc(b.get("years", ""))}</span></div>')
        links = link_buttons(b.get("links", []))
        items.append(f"""<article class="beyond-item beyond-item--{esc(b.get('shape', 'regular'))}" id="{esc(b['id'])}">
  <div class="beyond-item__media">{img}</div>
  <div class="beyond-item__text">
    <h2>{esc(b['title'])}</h2>
    <p class="beyond-item__kind">{esc(b['kind'])}{', ' + esc(b['years']) if b.get('years') else ''}</p>
    {markdown(b['description'])}
    {links}
  </div>
</article>""")
    body = f"""
<section class="page-head wrap">
  <h1 class="page-head__title">Beyond work</h1>
  <p class="page-head__lead">{esc(BEYOND['intro'])}</p>
</section>
<div class="wrap beyond">{"".join(items)}</div>
<section class="section wrap">
  <p class="section__note">Independent web projects such as TAYA. and Golden Hour are listed with my work: <a href="work.html?category=independent">see independent technical projects</a>.</p>
</section>
"""
    return page(title="Beyond Work", description="Creative writing, worldbuilding, design and craft projects by Darlene May San Juan.",
                body=body, prefix=prefix, current="beyond", path="beyond-work.html", body_class="page-beyond")


def render_contact():
    prefix = ""
    body = f"""
<section class="page-head wrap">
  <h1 class="page-head__title">Contact</h1>
  <p class="page-head__lead">{esc(SITE['contact_intro'])}</p>
</section>
<section class="wrap section contact-page">
  {portrait_html(prefix, "portrait portrait--small")}
  {contact_list(prefix)}
</section>
"""
    return page(title="Contact", description=f"How to reach {SITE['name']}.", body=body,
                prefix=prefix, current="contact", path="contact.html", body_class="page-contact")


def render_404():
    prefix = BASE_PATH if BASE_PATH.endswith("/") else BASE_PATH + "/"
    body = f"""
<section class="page-head wrap">
  <h1 class="page-head__title">This page isn't here</h1>
  <p class="page-head__lead">The link may be out of date, or the page may have moved. Try the <a href="{prefix}work.html">work archive</a> or go back to the <a href="{prefix}index.html">home page</a>.</p>
</section>
"""
    return page(title="Page not found", description="Page not found.", body=body, prefix=prefix,
                current="", path="404.html")


def render_sitemap():
    if not SITE_URL.startswith("http"):
        return None
    paths = ["", "work.html", "about.html", "beyond-work.html", "contact.html"] + [f"projects/{p['slug']}.html" for p in PROJECTS]
    urls = "".join(f"<url><loc>{esc(SITE_URL + u)}</loc></url>" for u in paths)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'


def write(rel, text):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    proj_dir = OUT / "projects"
    if proj_dir.exists():
        shutil.rmtree(proj_dir)
    write("index.html", render_home())
    write("work.html", render_work())
    write("about.html", render_about())
    write("beyond-work.html", render_beyond())
    write("contact.html", render_contact())
    write("404.html", render_404())
    for p in PROJECTS:
        write(f"projects/{p['slug']}.html", render_project(p))
    sm = render_sitemap()
    robots = "User-agent: *\nAllow: /\n"
    if sm:
        write("sitemap.xml", sm)
        robots += f"Sitemap: {SITE_URL}sitemap.xml\n"
    write("robots.txt", robots)
    write(".nojekyll", "")
    print(f"Built {len(PROJECTS)} project pages and 6 site pages into docs/")
    if not RESUME_ON:
        print("Note: résumé links are hidden. Add the PDF and set resume.available = true in content/site.toml.")


if __name__ == "__main__":
    main()
