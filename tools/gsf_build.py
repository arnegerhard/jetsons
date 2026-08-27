#!/usr/bin/env python3
"""Convert the GSF thread 'Gruß an den Süden' (raw crawl) into a static,
monthly-paged archive under site/public/gsf/."""
import html as htmllib
import json, os, re, sys, time, urllib.request
from collections import OrderedDict

RAW = '/Users/arne/Code/jetsons.info/archive/gsf-archiv/raw'
OUT = '/Users/arne/Code/jetsons.info/site/public/gsf'
AVA_DIR = os.path.join(OUT, 'avatare')
THREAD_URL = 'https://www.germanscooterforum.de/topic/1892-gru%C3%9F-an-den-s%C3%BCden/'

MONTHS = ['', 'Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli',
          'August', 'September', 'Oktober', 'November', 'Dezember']

def div_block(txt, start):
    """Return inner html of the div starting at `start` (index of '<div')."""
    i = txt.index('>', start) + 1
    depth = 1
    for m in re.finditer(r'<div\b|</div\s*>', txt[i:]):
        depth += 1 if m.group(0).startswith('<div') else -1
        if depth == 0:
            return txt[i:i + m.start()]
    return txt[i:]

MEDIA_MAP = {k: v for k, v in json.load(
    open('/Users/arne/Code/jetsons.info/archive/gsf-archiv/media_map.json')).items() if v}
# the forum CDN moved emoticons around over the years; match those by filename
GSF_BASENAMES = {k.split('/')[-1].lower(): v for k, v in MEDIA_MAP.items()
                 if 'germanscooterforum' in k}

def localize_media(url):
    u = htmllib.unescape(url)
    hit = MEDIA_MAP.get(u) or MEDIA_MAP.get(u.split('?')[0])
    if not hit and 'germanscooterforum' in u:
        hit = GSF_BASENAMES.get(u.split('?')[0].split('/')[-1].lower())
    return f'/gsf/media/{hit}' if hit else url

def clean(content):
    content = re.sub(r'<script\b.*?</script>', '', content, flags=re.S)
    # use the locally archived copies of images/attachments
    content = re.sub(r'\b(src|href)="(https?://[^"]+)"',
                     lambda m: f'{m.group(1)}="{localize_media(m.group(2))}"',
                     content)
    # quote boxes -> simple blockquote with cite
    def quote(m):
        return f'<blockquote><cite>{htmllib.escape(m.group(1))} schrieb:</cite>'
    content = re.sub(r'<blockquote[^>]*data-ipsquote-username="([^"]*)"[^>]*>', quote, content)
    content = re.sub(r'<blockquote[^>]*>', '<blockquote>', content)
    content = re.sub(r'<div[^>]*class="ipsQuote_citation"[^>]*>.*?</div>', '', content, flags=re.S)
    # strip noisy attributes but keep src/href/alt/title
    content = re.sub(r'\s(?:data-[\w-]+|class|style|rel|loading|width|height|dir|contenteditable)="[^"]*"', '', content)
    content = re.sub(r"\s(?:data-[\w-]+|class|style|rel)='[^']*'", '', content)
    content = content.replace('<img ', '<img loading="lazy" ')
    return content.strip()

posts = {}
avatars = {}
files = sorted(f for f in os.listdir(RAW) if f.endswith('.html'))
print(f"parsing {len(files)} pages …", flush=True)
for f in files:
    h = open(os.path.join(RAW, f), encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'<article\b[^>]*id="elComment_(\d+)"', h):
        cid = int(m.group(1))
        if cid in posts:
            continue
        end = h.find('</article>', m.start())
        a = h[m.start():end]
        t = re.search(r"<time datetime='([^']+)'", a)
        u = re.search(r'class="ipsUsername"[^>]*>([^<]+)</a>', a)
        if not t or not u:
            continue
        user = htmllib.unescape(u.group(1))
        av = re.search(r'<img src="(https://cdn\.germanscooterforum\.de/static/profile-photos/[^"]+)"', a)
        if av and user not in avatars:
            avatars[user] = av.group(1)
        ci = a.find('data-role="commentContent"')
        if ci == -1:
            continue
        di = a.rfind('<div', 0, ci)
        posts[cid] = {
            'id': cid,
            'user': user,
            'dt': t.group(1),
            'html': clean(div_block(a, di)),
        }
print(f"posts parsed: {len(posts)}", flush=True)

# ----------------------------------------------------------------- avatars
os.makedirs(AVA_DIR, exist_ok=True)
ava_local = {}
for user, url in avatars.items():
    fn = re.sub(r'[^A-Za-z0-9._-]', '_', url.split('/')[-1])
    dst = os.path.join(AVA_DIR, fn)
    if not os.path.isfile(dst):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            data = urllib.request.urlopen(req, timeout=15).read()
            open(dst, 'wb').write(data)
            time.sleep(0.2)
        except Exception:
            continue
    ava_local[user] = f'/gsf/avatare/{fn}'
print(f"avatars: {len(ava_local)}/{len(avatars)}", flush=True)

# ------------------------------------------------------------- month pages
by_month = OrderedDict()
for p in sorted(posts.values(), key=lambda p: p['dt']):
    by_month.setdefault(p['dt'][:7], []).append(p)
months = list(by_month)
print(f"months with posts: {len(months)}")

CSS = """
:root{--paper:#f5f1e8;--card:#fffdf7;--ink:#1c1a15;--muted:#6f6a5e;--accent:#bf3a2b;
--accent-dark:#93291d;--line:#ddd6c6;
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
.post{background:var(--card);border:1px solid var(--line);border-radius:5px;
margin:.8rem 0;padding:.8rem 1rem}
.post .meta{display:flex;align-items:center;gap:.6rem;margin-bottom:.4rem}
.post .meta img{width:2.2rem;height:2.2rem;border-radius:50%;object-fit:cover}
.post .meta strong{color:var(--accent-dark)}.post .meta time{color:var(--muted);font-size:.85rem}
blockquote{border-left:4px solid var(--line);margin:.6rem 0;padding:.2rem .9rem;
background:#f2ecdf;border-radius:3px;font-size:.95rem}
blockquote cite{display:block;font-style:normal;font-weight:600;color:var(--muted);font-size:.85rem}
nav.pager{display:flex;justify-content:space-between;gap:1rem;margin:1.2rem 0}
h1{font-size:1.6rem}.muted{color:var(--muted)}
ol.legends{list-style:none;padding:0;display:grid;gap:.8rem}
ol.legends li{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);
border-radius:4px;padding:.7rem 1rem}
ol.legends a{text-decoration:none}
ol.legends strong{font-size:1.05rem}
ol.legends small{margin-left:.5rem;color:var(--muted)}
ol.legends p{margin:.3rem 0 0;color:var(--ink);font-size:.95rem}
ol.legends p.acts{margin-top:.45rem;font-size:.9rem}
.gads-logo{float:right;width:11rem;margin:0 0 .8rem 1rem;border:1px solid var(--line);
border-radius:5px}
@media(max-width:540px){.gads-logo{width:8rem}}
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
    '<nav>' + ''.join(
        f'<a href="{h}"{" class=\"active\"" if h == "/gsf/" else ""}>{l}</a>'
        for h, l in NAV) + '</nav></header>')

def page_shell(title, body):
    return (f'<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title} – Gruß an den Süden – Jetsons Lambretta Club</title>'
            f'<style>{CSS}</style></head><body>'
            f'<script>document.addEventListener("error",function(e){{var t=e.target;'
            f't.tagName==="IMG"&&(t.style.display="none")}},!0);</script>'
            f'{HEADER}'
            f'<main>{body}</main></body></html>')

for i, month in enumerate(months):
    y, mo = month.split('-')
    label = f"{MONTHS[int(mo)]} {y}"
    items = []
    for p in by_month[month]:
        ava = ava_local.get(p['user'])
        ava_html = f'<img src="{ava}" alt="" loading="lazy">' if ava else ''
        d = p['dt'][:10].split('-')
        items.append(
            f'<div class="post" id="p{p["id"]}"><div class="meta">{ava_html}'
            f'<strong>{htmllib.escape(p["user"])}</strong>'
            f'<time>{d[2]}.{d[1]}.{d[0]}, {p["dt"][11:16]}</time></div>'
            f'<div class="body">{p["html"]}</div></div>')
    prev_m = months[i-1] if i > 0 else None
    next_m = months[i+1] if i < len(months)-1 else None
    def link(mth, arrow):
        if not mth: return '<span></span>'
        yy, mm = mth.split('-')
        return f'<a href="/gsf/{yy}/{mm}/">{arrow} {MONTHS[int(mm)]} {yy}</a>' if arrow == '←' \
            else f'<a href="/gsf/{yy}/{mm}/">{MONTHS[int(mm)]} {yy} {arrow}</a>'
    pager = f'<nav class="pager">{link(prev_m,"←")}{link(next_m,"→")}</nav>'
    body = (f'<h1>{label}</h1><p class="muted">{len(items)} Beiträge</p>'
            + pager + ''.join(items) + pager)
    d = os.path.join(OUT, y, mo)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page_shell(label, body))

# --------------------------------------------------------------- index page
LEGENDS_FILE = '/Users/arne/Code/jetsons.info/archive/gsf-archiv/legends.json'
legends_html = ''
if os.path.isfile(LEGENDS_FILE):
    legends = sorted(json.load(open(LEGENDS_FILE)), key=lambda l: (l["year"], l["anchor"]))
    def legend_li(l):
        acts = ''
        if l.get('acts'):
            acts = ('<p class="acts">' + ' &middot; '.join(
                f'<a href="{a["anchor"]}">{a["label"]}</a>' for a in l['acts']) + '</p>')
        return (f'<li><a href="{l["anchor"]}"><strong>{l["title"]}</strong>'
                f'<small>{l["year"]}</small></a>'
                f'<p>{l["teaser"]}</p>{acts}</li>')
    cards = ''.join(legend_li(l) for l in legends)
    legends_html = (
        '<h2 id="legends">Legendäre Momente</h2>'
        '<p class="muted">Handverlesene Sternstunden aus 24 Jahren Thread.</p>'
        f'<ol class="legends">{cards}</ol>')
years = OrderedDict()
for month in months:
    years.setdefault(month[:4], []).append(month)
sections = []
for y, ms in years.items():
    n = sum(len(by_month[m]) for m in ms)
    links = ' · '.join(f'<a href="/gsf/{m[:4]}/{m[5:]}/">{MONTHS[int(m[5:])]}</a>' for m in ms)
    sections.append(f'<h2>{y} <small class="muted">({n} Beiträge)</small></h2><p>{links}</p>')
intro = (
    f'<img class="gads-logo" src="/gsf/gads-logo.jpg" '
    f'alt="GADS-Aufkleber: Gruß an den Süden" '
    f'title="Der GADS-Aufkleber, enthüllt von Kelle zur Seite 1000 (Dezember 2007)">'
    f'<h1>Gruß an den Süden</h1>'
    f'<p>Über zwei Jahrzehnte Clubgeschichte in einem einzigen Forums-Thread: '
    f'{len(posts)} Beiträge von {len(avatars) or "vielen"} Scooteristen, '
    f'gayschrieben von 2001 bis {months[-1][:4]} im '
    f'<a href="{THREAD_URL}" rel="noopener">German Scooter Forum</a> '
    f'(Bereich „Grüße&#8220;). „200 Seiten Schwachsinn&#8220;? Von wegen: 1.653. '
    f'Durchaus literarisch (oder so). Hier als Archiv, Monat für Monat.</p>')
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(
    page_shell('Übersicht', intro + legends_html + ''.join(sections)))
print("done: index + month pages written to", OUT)
