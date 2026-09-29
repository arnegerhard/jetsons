#!/usr/bin/env python3
"""Resurrect the 2009 Customshow/Teilemarkt microsite (second WP install,
`cs_` tables in the same dump) as static pages under site/public/customshow/.

Same idea as gsf_build.py: a slim HTML shell matching the main site's header,
content straight from the DB dump, galleries as lightboxed grids."""
import html
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_db import parse_tables, fix_enc

SRC_WP = '/Users/arne/Code/jetsons.info/archive/jetsons-archive/public_html/customshow/wp-content'
DST = '/Users/arne/Code/jetsons.info/site/public/customshow'

T = parse_tables(["cs_posts", "cs_comments", "cs_ngg_gallery", "cs_ngg_pictures"])
posts = [p for p in T["cs_posts"] if p.get("post_status") == "publish"]
galleries = {g["gid"]: g for g in T["cs_ngg_gallery"]}
pics_by_gid = {}
for p in T["cs_ngg_pictures"]:
    if not int(p.get("exclude") or 0):
        pics_by_gid.setdefault(p["galleryid"], []).append(p)
comments_by_post = {}
for c in T["cs_comments"]:
    if c.get("comment_approved") in (1, "1"):
        comments_by_post.setdefault(c["comment_post_ID"], []).append(c)

# ------------------------------------------------------------------ media
if os.path.isdir(DST):
    shutil.rmtree(DST)
for sub in ("gallery", "uploads"):
    src = os.path.join(SRC_WP, sub)
    for root, _, files in os.walk(src):
        for f in files:
            if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                rel = os.path.relpath(os.path.join(root, f), SRC_WP)
                d = os.path.join(DST, 'wp-content', rel)
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copy2(os.path.join(root, f), d)

# ------------------------------------------------------------------ shell
CSS = """
:root{--paper:#f5f1e8;--card:#fffdf7;--ink:#1c1a15;--muted:#6f6a5e;--accent:#bf3a2b;
--accent-dark:#93291d;--line:#ddd6c6;--wm-size:5%;--wm-inset:3%;--wm-opacity:.92;
--display:'Futura','Avenir Next Condensed','Helvetica Neue','Arial Narrow',sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);
font:1rem/1.6 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}
a{color:var(--accent-dark)}img{max-width:100%;height:auto}
.site-head{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem 2rem;
padding:.9rem clamp(1rem,4vw,2.5rem);border-bottom:3px solid var(--ink);background:var(--card)}
.brand{display:flex;align-items:center;gap:.7rem;text-decoration:none;color:var(--ink)}
.brand-mark{height:3.6rem;width:auto;display:block}
.brand-text{display:flex;flex-direction:column;line-height:1.15}
.brand-text strong{font-family:var(--display);font-size:1.35rem;text-transform:uppercase;letter-spacing:.06em}
.brand-text small{color:var(--muted)}
.site-head nav{display:flex;flex-wrap:wrap;gap:.1rem .2rem;margin-left:auto}
.site-head nav a{padding:.35rem .7rem;text-decoration:none;color:var(--ink);
font-family:var(--display);text-transform:uppercase;letter-spacing:.05em;font-size:.95rem;
border-bottom:3px solid transparent}
.site-head nav a.active,.site-head nav a:hover{border-bottom-color:var(--accent);color:var(--accent-dark)}
main{max-width:52rem;margin:0 auto;padding:1.2rem}
.breadcrumbs{font-size:.9rem;color:var(--muted);margin-bottom:1rem}
.breadcrumbs a{color:var(--muted)}
h1{font-size:1.8rem;font-family:var(--display);text-transform:uppercase}.muted{color:var(--muted)}
.content img{border:1px solid var(--line);border-radius:3px;background:#fff;padding:3px}
.archive-note{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);
border-radius:4px;padding:.6rem 1rem;font-size:.92rem;color:var(--muted);margin:1rem 0}
.child-list{list-style:none;padding:0;display:grid;gap:.5rem;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr))}
.child-list a{display:block;padding:.7rem .9rem;background:var(--card);border:1px solid var(--line);
border-left:4px solid var(--accent);border-radius:3px;text-decoration:none;font-family:var(--display);color:var(--ink)}
.child-list a:hover{background:#fff;color:var(--accent-dark)}
.child-list small{display:block;color:var(--muted);font-family:-apple-system,sans-serif}
.gallery-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(7.5rem,1fr));gap:.5rem;margin:1rem 0}
.gallery-grid a{display:block;aspect-ratio:1;overflow:hidden;border:1px solid var(--line);border-radius:3px;background:#fff}
.gallery-grid img{width:100%;height:100%;object-fit:cover;display:block;border:0;padding:0}
.comments{margin-top:2.5rem;border-top:2px solid var(--line);padding-top:1rem}
.comment{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:.7rem 1rem;margin:.7rem 0}
.comment .meta{font-size:.85rem;color:var(--muted);margin-bottom:.3rem}
#lightbox{position:fixed;inset:0;background:rgba(15,13,10,.93);z-index:50;display:none;
flex-direction:column;align-items:center;justify-content:center;overflow:hidden}
#lightbox.open{display:flex;touch-action:pinch-zoom;overscroll-behavior:contain}
#lightbox img{max-width:94vw;max-height:82vh;border:0;background:transparent;padding:0}
#lightbox .lb-track{position:relative;width:100vw;height:82vh;will-change:transform}
#lightbox .lb-track.anim{transition:transform .28s cubic-bezier(.2,.7,.3,1)}
#lightbox .lb-slide{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
#lightbox .lb-s-prev{transform:translateX(-100%)}#lightbox .lb-s-next{transform:translateX(100%)}
#lightbox img:not([src]),#lightbox img[src=""]{visibility:hidden}
#lightbox .wm{position:relative;display:inline-block;max-width:100%;line-height:0}
#lightbox .wm::after{content:"";position:absolute;top:var(--wm-inset);left:var(--wm-inset);
width:clamp(22px,var(--wm-size),110px);aspect-ratio:603/950;
background:url(/logo-crest-mark.png) center/contain no-repeat;opacity:var(--wm-opacity);pointer-events:none;
filter:drop-shadow(0 0 1px rgba(0,0,0,.6)) drop-shadow(0 1px 2px rgba(0,0,0,.35))}
#lightbox .lb-caption{color:#ddd;padding:.6rem 1rem;text-align:center;max-width:80ch}
#lightbox button{position:absolute;background:none;border:0;color:#fff;font-size:2.2rem;cursor:pointer;padding:1rem;opacity:.8;z-index:2}
#lightbox button:hover{opacity:1}
#lightbox .lb-close{top:.5rem;right:.8rem}
#lightbox .lb-prev{left:.3rem;top:50%;transform:translateY(-50%)}
#lightbox .lb-next{right:.3rem;top:50%;transform:translateY(-50%)}
"""

# same header/nav as the Astro layout (keep in sync with src/layouts/Base.astro)
NAV = [('/club/', 'Club'), ('/on-the-run/', 'Treffen'), ('/projekte/', 'Projekte & Tipps'),
       ('/aktuell/', 'News & Events'), ('/galerie/', 'Galerie'), ('/videos/', 'Videos'),
       ('/aktuell/presseclub/', 'In der Presse'), ('/gsf/', 'GADS Archiv'),
       ('/scooterist/', 'scooterist.com Archiv'), ('/kontakt/', 'Kontakt')]
HEADER = (
    '<header class="site-head"><a class="brand" href="/">'
    '<img class="brand-mark" src="/logo.png" alt="Jetsons Lambretta Club Logo"><span class="brand-text">'
    '<strong>Jetsons</strong><small>Lambretta Club · seit 1990</small></span></a>'
    '<nav>' + ''.join(f'<a href="{h}">{l}</a>' for h, l in NAV) + '</nav></header>')

NOTE = ('<p class="archive-note">Archivierte Event-Seite: Customshow &amp; Teilemarkt, '
        '7. Februar 2009 im Backstage M&uuml;nchen &ndash; konserviert wie damals hinterlassen.</p>')


def page_shell(title, body, crumb):
    return (f'<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(title)} – Customshow 2009 – Jetsons Lambretta Club</title>'
            f'<style>{CSS}</style></head><body>{HEADER}<main>'
            f'<p class="breadcrumbs"><a href="/">Start</a> / <a href="/customshow/">Customshow 2009</a>'
            f'{crumb}</p>{body}</main>'
            f'<script src="/lightbox.js?v=10" defer></script></body></html>')


def ngg_grid(gid):
    g = galleries.get(gid)
    if not g:
        return ''
    path = fix_enc(g["path"]).strip('/')
    out = []
    for p in sorted(pics_by_gid.get(gid, []), key=lambda x: (x.get("sortorder") or 0, x["pid"])):
        fn = p["filename"]
        cap = html.escape(fix_enc(p.get("description") or p.get("alttext") or "").strip())
        if re.search(r'\.(jpe?g|png|gif)$', cap, re.I):
            cap = ""
        full = f'/customshow/{path}/{fn}'
        thumb = f'/customshow/{path}/thumbs/thumbs_{fn}'
        out.append(f'<a href="{full}" data-lb="g{gid}" data-caption="{cap}">'
                   f'<img src="{thumb}" alt="{cap}" loading="lazy"></a>')
    return '<div class="gallery-grid">' + ''.join(out) + '</div>'


def wpautop(txt):
    parts = re.split(r'\n\s*\n', txt.strip())
    return ''.join(p if p.strip().startswith('<') and not p.strip().startswith('<a')
                   else f'<p>{p}</p>' for p in parts if p.strip())


def clean(p):
    txt = fix_enc(p.get("post_content") or "")
    txt = re.sub(r'\[gallery=(\d+)\]', lambda m: ngg_grid(int(m.group(1))), txt)
    txt = txt.replace('http://www.jetsons.info/customshow/wp-content', '/customshow/wp-content')
    txt = txt.replace('http://jetsons.info/customshow/wp-content', '/customshow/wp-content')
    txt = txt.replace('http://www.jetsons.info/customshow', '/customshow')

    # resized embeds -> link the original (runtime lightbox picks them up)
    def link_orig(m):
        pre, tag, src = m.group(1), m.group(2), m.group(3)
        if pre:
            return m.group(0)
        orig = re.sub(r'-\d{2,4}x\d{2,4}(\.[a-z]+)$', r'\1', src, flags=re.I)
        if orig == src or not os.path.isfile(DST + orig[len('/customshow'):]):
            return m.group(0)
        return f'<a href="{orig}">{tag}</a>'
    txt = re.sub(r'(<a\s[^>]*>\s*)?(<img\s[^>]*src="(/customshow/[^"]+)"[^>]*>)', link_orig, txt)
    return wpautop(txt)


def comments_html(pid):
    cs = comments_by_post.get(pid, [])
    if not cs:
        return ''
    out = ['<section class="comments"><h2>Kommentare von damals</h2>']
    for c in cs:
        author = html.escape(fix_enc(c.get("comment_author") or "anonym"))
        date = str(c.get("comment_date"))[:10]
        body = wpautop(html.escape(fix_enc(c.get("comment_content") or "")))
        out.append(f'<div class="comment"><div class="meta">{author} · {date}</div>{body}</div>')
    out.append('</section>')
    return ''.join(out)


pages = sorted([p for p in posts if p["post_type"] == "page"],
               key=lambda p: (p.get("menu_order") or 0, p["ID"]))
news = sorted([p for p in posts if p["post_type"] == "post"],
              key=lambda p: str(p["post_date"]), reverse=True)

# ------------------------------------------------------------- subpages
for p in pages + news:
    slug = p["post_name"]
    title = fix_enc(p["post_title"])
    date = str(p["post_date"])[:10]
    body = f'<h1>{html.escape(title)}</h1>'
    if p["post_type"] == "post":
        body += f'<p class="muted">{date}</p>'
    body += f'<div class="content">{clean(p)}</div>' + comments_html(p["ID"])
    d = os.path.join(DST, slug)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w').write(
        page_shell(title, body, f' / {html.escape(title)}'))

# ---------------------------------------------------------------- index
about = next(p for p in pages if p["post_name"] == "about")
sections = {
    'Anmeldung (2009)': ['roller-anmelden', 'privater-stand', 'handler-stand'],
    'Informationen': ['location', 'allnighter', 'customshow'],
}
body = ['<h1>Customshow | Teilemarkt</h1>',
        '<p class="muted">am 7. Februar 2009 im Backstage M&uuml;nchen</p>', NOTE,
        f'<div class="content">{clean(about)}</div>']
by_slug = {p["post_name"]: p for p in pages}
for heading, slugs in sections.items():
    body.append(f'<h2>{heading}</h2><ul class="child-list">')
    for s in slugs:
        if s in by_slug:
            body.append(f'<li><a href="/customshow/{s}/">{html.escape(fix_enc(by_slug[s]["post_title"]))}</a></li>')
    body.append('</ul>')
body.append('<h2>News Blogg</h2><ul class="child-list">')
for p in news:
    body.append(f'<li><a href="/customshow/{p["post_name"]}/">'
                f'{html.escape(fix_enc(p["post_title"]))}<small>{str(p["post_date"])[:10]}</small></a></li>')
body.append('</ul>')
body.append(f'<p><a href="/customshow/kontakt/">Kontakt (historisch)</a></p>')
open(os.path.join(DST, 'index.html'), 'w').write(
    page_shell('Customshow | Teilemarkt', ''.join(body), ''))

n_files = sum(len(f) for _, _, f in os.walk(DST))
print(f"customshow: {len(pages)} Seiten, {len(news)} Posts, "
      f"{sum(len(v) for v in pics_by_gid.values())} Galeriebilder, {n_files} Dateien -> {DST}")
