#!/usr/bin/env python3
"""Publish scooterist.com under site/public/scooterist/.

Primary source: the complete 1998 snapshot (archive/scooterist.com/).
Fallback:       the Wayback recovery (archive/scooterist-archiv/raw/) for
                any path the snapshot doesn't have.

- lowercases all internal paths (the 90s site mixed /About/ and /about/)
- rewrites absolute scooterist.com refs to /scooterist/...
- replaces the 1998 JavaScript rollovers with modern CSS
  (button swap via  a:hover img { content: url(..._h.gif) },
   main-area preview via  body:has(a:hover) img { content: url(..._pic.jpg) })
- injects a slim archive banner linking back to jetsons.info
"""
import os, re, shutil

SNAPSHOT = '/Users/arne/Code/jetsons.info/archive/scooterist.com'
WAYBACK = '/Users/arne/Code/jetsons.info/archive/scooterist-archiv/raw'
DST = '/Users/arne/Code/jetsons.info/site/public/scooterist'

JUNK = re.compile(r'(^|/)(thumbs\.db|ws_ftp\.log|copy of |\.ds_store|desktop\.ini)', re.I)

BANNER = (
    '<div style="position:sticky;top:0;z-index:9999;background:#1c1a15;color:#f5f1e8;'
    'font:13px/1.6 sans-serif;padding:4px 12px;text-align:center;">'
    'scooterist.com (anno 1999) &ndash; handgekl&ouml;ppelt, vollk&ouml;rprig konserviert &middot; '
    '<a href="/" style="color:#f0a596;">zur&uuml;ck zu jetsons.info</a></div>'
    '<script>document.addEventListener("error",function(e){var t=e.target;'
    't.tagName==="IMG"&&(t.style.display="none")},!0);</script>'
)

ROLLOVER_JS = re.compile(r'<script[^>]*>(?:(?!</script>).)*?(?:ImArray|function top|rollover)'
                         r'(?:(?!</script>).)*</script>', re.S | re.I)


def modern_rollovers(html, page_dir):
    """Replace the 1998 JS rollovers with CSS. Returns (html, css)."""
    if not ROLLOVER_JS.search(html) and 'onmouseover' not in html.lower():
        return html, ''
    html = ROLLOVER_JS.sub('', html)
    html = re.sub(r'\s+onmouse(over|out)\s*=\s*"[^"]*"', '', html, flags=re.I)
    html = re.sub(r"\s+onmouse(over|out)\s*=\s*'[^']*'", '', html, flags=re.I)
    html = re.sub(r'<p[^>]*>\s*Please enable the Browser..?s Java\s?Script\s*!?\s*</p>',
                  '', html, flags=re.I)
    html = html.replace('Please enable the Browser\'s Java Script !', '')

    html = re.sub(r'<img\s+src="empty\.gif"', '<img id="mainpic" src="empty.gif"',
                  html, count=1, flags=re.I)
    rules = []
    pics = {}
    # per-anchor: button swap and main-pic preview
    for m in re.finditer(r'<a\s[^>]*href="([^"]+)"[^>]*>\s*<img[^>]+src="([^"]+?)\.gif"',
                         html, re.I):
        href, base = m.group(1), m.group(2)
        if os.path.isfile(os.path.join(page_dir, f'{base}_h.gif')):
            rules.append(f'a:hover img[src="{base}.gif"]{{content:url("{base}_h.gif")}}')
        if (os.path.isfile(os.path.join(page_dir, f'{base}_pic.jpg'))
                and 'id="mainpic"' in html):
            rules.append(f'body:has(a[href="{href}"]:hover) #mainpic'
                         f'{{content:url("{base}_pic.jpg")}}')
            pics[href] = f'{base}_pic.jpg'
    css = '<style>/* 1998 JS rollovers, reborn as CSS */\n' + '\n'.join(dict.fromkeys(rules)) + '\n</style>' if rules else ''
    if pics:
        # 1998 detail: the preview stays on the last hovered section (the
        # original's reset was commented out) — that needs a whiff of JS
        import json as _json
        css += ('<script>addEventListener("DOMContentLoaded",()=>{'
                f'const p={_json.dumps(pics)};'
                'document.querySelectorAll("a[href]").forEach(a=>{const f=p[a.getAttribute("href")];'
                'if(f)a.addEventListener("mouseenter",()=>{document.getElementById("mainpic").src=f})})'
                '})</script>')
    return html, css


def rewrite(html, page_dir):
    html = re.sub(r'https?://(?:www\.)?scooterist\.com(?::80)?/',
                  '/scooterist/', html, flags=re.I)

    def attr(m):
        pre, q, val = m.group(1), m.group(2), m.group(3)
        if re.match(r'^(https?:|mailto:|#|javascript:)', val, re.I):
            if val.lower().startswith('/scooterist/'):
                val = val.lower()
            return f'{pre}{q}{val}{q}'
        return f'{pre}{q}{val.lower()}{q}'
    html = re.sub(r'((?:href|src|background)\s*=\s*)(["\'])([^"\'>]+)\2', attr, html, flags=re.I)
    html = re.sub(r'((?:href|src|background)\s*=\s*)()([^"\'\s>]+)()',
                  lambda m: m.group(1) + (m.group(3).lower()
                      if not re.match(r'^(https?:|mailto:|#|javascript:)', m.group(3), re.I)
                      else m.group(3)), html, flags=re.I)

    html, css = modern_rollovers(html, page_dir)
    inject = css + BANNER
    html, n = re.subn(r'(<body[^>]*>)', r'\1' + inject.replace('\\', '\\\\'), html, count=1, flags=re.I)
    if n == 0 and '<frameset' not in html.lower():
        html = inject + html
    return html


if os.path.isdir(DST):
    shutil.rmtree(DST)

# collect files: snapshot first, then wayback for missing paths
sources = []
for base, tag in ((SNAPSHOT, 'snapshot'), (WAYBACK, 'wayback')):
    for root, _, files in os.walk(base):
        for f in files:
            src = os.path.join(root, f)
            rel = os.path.relpath(src, base).lower()
            if JUNK.search(rel):
                continue
            sources.append((rel, src, tag))
seen = {}
for rel, src, tag in sources:
    if rel not in seen:
        seen[rel] = (src, tag)
counts = {'snapshot': 0, 'wayback': 0}
n_html = 0
# pass 1: assets (so the CSS builder can check _h.gif/_pic.jpg existence)
for rel, (src, tag) in sorted(seen.items()):
    if re.search(r'\.(html?|htm)$', rel):
        continue
    dst = os.path.join(DST, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    counts[tag] += 1
# pass 2: html
for rel, (src, tag) in sorted(seen.items()):
    if not re.search(r'\.(html?|htm)$', rel):
        continue
    dst = os.path.join(DST, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    txt = open(src, encoding='latin-1').read()
    open(dst, 'w', encoding='latin-1', errors='replace').write(
        rewrite(txt, os.path.dirname(dst) or DST))
    counts[tag] += 1
    n_html += 1
print(f"published: {len(seen)} files ({counts['snapshot']} snapshot, "
      f"{counts['wayback']} wayback-only), {n_html} html pages processed")

# directory-index stubs for 90s dir-style links
made = 0
for root, dirs, files in os.walk(DST):
    if 'index.html' in files or 'index.htm' in files:
        continue
    htmls = [f for f in files if f.endswith(('.html', '.htm'))]
    dirname = os.path.basename(root)
    target = (f'{dirname}.html' if f'{dirname}.html' in htmls
              else (htmls[0] if len(htmls) == 1 else None))
    if target:
        open(os.path.join(root, 'index.html'), 'w').write(
            f'<meta http-equiv="refresh" content="0;url={target}">')
        made += 1
print(f"{made} index stubs")
