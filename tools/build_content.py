#!/usr/bin/env python3
"""Transform the rescued WordPress database into clean content for the new
static site: content.json + copied image assets.

- fixes mojibake with ftfy
- resolves NextGEN gallery embeds (shortcodes + NGG 2.x placeholders)
- rewrites internal links to new paths, keeps /wp-content/* asset paths
- collects referenced asset files and copies them into site/public/
"""
import base64, html, json, os, re, shutil, sys
import ftfy

ARCHIVE = "/Users/arne/Code/jetsons.info/archive"
PUBLIC_HTML = f"{ARCHIVE}/jetsons-archive/public_html"
SITE = "/Users/arne/Code/jetsons.info/site"
sys.path.insert(0, f"{ARCHIVE}/site-rescue")
from parse_db import parse_tables

fix = lambda s: ftfy.fix_text(s) if isinstance(s, str) else s

print("parsing SQL dump …", flush=True)
T = parse_tables(["wp_posts", "wp_postmeta", "wp_comments", "wp_ngg_gallery",
                  "wp_ngg_pictures", "wp_users"])

# ---------------------------------------------------------------- pages/posts
published = [p for p in T["wp_posts"]
             if p["post_status"] == "publish" and p["post_type"] in ("page", "post")]
by_id = {p["ID"]: p for p in T["wp_posts"]}

def page_path(p):
    parts = []
    cur = p
    while cur and cur.get("post_name"):
        parts.append(cur["post_name"])
        cur = by_id.get(cur.get("post_parent") or 0)
    return "/" + "/".join(reversed(parts)) + "/"

def post_path(p):
    d = str(p["post_date"])[:10].split("-")
    return f"/{d[0]}/{d[1]}/{d[2]}/{p['post_name']}/"

paths = {}
for p in published:
    paths[p["ID"]] = page_path(p) if p["post_type"] == "page" else post_path(p)

slug_to_path = {}
for p in published:
    slug_to_path.setdefault(p["post_name"], paths[p["ID"]])

# ------------------------------------------------------- gallery definitions
# curated titles for galleries whose NGG title is a raw folder name
GALLERY_TITLES = {
    "twin": "Twin-Motor",
    "inderwelle": "Indische Kurbelwellen",
    "custom-ried08": "Customshow Ried 2008",
    "stutti-nighter-08": "Stuttgart Scooterists Nighter 2008",
    "rides-of-march-2008": "Rides of March 2008",
    "charity_rideout_08": "Charity Rideout 2008",
    "fis-2008": "FIS – Hidden Power S.C. 2008",
    "runandrace08": "Run & Race 2008",
    "boesel-2008": "Tortured Maniacs S.C., Bösel 2008",
    "emmerich": "Fun Run des Monsun S.C. 2008",
    "eferding": "Eferdinger Vespatreffen 2004",
    "ochtrup-torch": "The Torch S.C. Weekend, Ochtrup 2008",
    "scooterist-springbreak-2004": "Scooterist Spring Break 2004",
    "summer_run_2008": "Summer Run 2008, Paderborn",
    "dive-08": "Scooter Dive 19, Übach-Palenberg 2008",
    "wotox_2008": "Wotox Customshow 2008",
    "cs-muenchen_2009": "Customshow München 2009",
    "antwerpen-customshow_2009": "Customshow Antwerpen 2009",
    "archive": "High Rollers Weekend, Las Vegas 2009",
    "eurolambretta_gb_fuel": "Eurolambretta 2009, England – Fuelboys Bilder",
    "filthy-sly-2009": "SCK Classic Day / Filthy & Sly 2009",
    "cs_ried_2010": "Customshow Ried 2010",
    "his_2010": "Holiday im Sauerland 2010",
    "luebeck_92": "Lübeck, VSRC, Pfingsten 1992",
    "jetsons-jamboree-2010": "Jetsons Jamboree 2010 – 20 Jahre",
    "sx150_spring_grey": "SX 150 in Spring Grey",
    "rd350": "Yamaha RD350",
    "mindelheim-2013": "Clubtreffen Mindelheim 2013",
    "s-type": "Lambretta S-Type",
    "mersea-island-2013": "Mersea Island Scooter Rally 2013",
    "tortured-maniacs_2013": "Tortured Maniacs S.C., Barnstorf 2013",
    "tv175-supermonza": "TV175 Supermonza",
    "workshop": "Workshop (Archiv)",
    "workshop-2": "Workshop",
    "werkstattparty-13": "Werkstattparty Saisonabschluss 2013",
    "scooterist-meltdown-2014": "Scooterist Meltdown, Kalkar 2014",
    "ried2014": "Customshow Ried 2014",
    "kru-251": "KRU 251 – Jimmys Quadrophenia Lambretta",
    "scooter-dive-2014": "Scooter Dive 23, Dreisbach 2014",
    "motor-j-type": "J-Type Motor",
    "meltdown-2015": "Meltdown, Kalkar 2015",
    "jlc-ss": "Jetsons Silver Special 2015",
}
EXCLUDE_GALLERIES = {"testgallerieneu_1"}   # test gallery, no real content

# nicer titles for pages whose WP title is a raw file/folder name
PAGE_TITLE_OVERRIDES = {
    "sx150_spring_grey": "SX 150 in Spring Grey – Bilder",
    "sx150-spring-grey": "SX 150 in Spring Grey",
    "1811-2": "Holiday im Sauerland 2010 – Bilder",
}

galleries = {}
gal_dir = f"{PUBLIC_HTML}/wp-content/gallery"
for g in T["wp_ngg_gallery"]:
    folder = (g["path"] or "").rstrip("/").split("/")[-1]
    fpath = os.path.join(gal_dir, folder)
    if not os.path.isdir(fpath) or folder in EXCLUDE_GALLERIES:
        continue
    pics = sorted((p for p in T["wp_ngg_pictures"] if p["galleryid"] == g["gid"]),
                  key=lambda p: (p.get("sortorder") or 0, p["pid"]))
    images = []
    for p in pics:
        if str(p.get("exclude")) == "1":
            continue
        fn = p["filename"]
        fabs = os.path.join(fpath, fn)
        if not os.path.isfile(fabs) or os.path.getsize(fabs) == 0:
            continue
        cap = fix(p.get("description") or p.get("alttext") or "")
        if cap.strip().lower() in (fn.lower(), os.path.splitext(fn)[0].lower()):
            cap = ""
        images.append({"file": fn, "thumb": f"thumbs/thumbs_{fn}",
                       "caption": cap.strip()})
    if images:
        galleries[g["gid"]] = {
            "gid": g["gid"],
            "title": GALLERY_TITLES.get(folder) or fix(g.get("title") or folder),
            "folder": folder,
            "images": images,
        }
print(f"galleries usable: {len(galleries)}")

# NGG 2.x displayed_gallery id -> gallery gids
meta_by_post = {}
for m in T["wp_postmeta"]:
    meta_by_post.setdefault(m["post_id"], {})[m["meta_key"]] = m["meta_value"]
dg_to_gids = {}
for p in T["wp_posts"]:
    if p["post_type"] != "displayed_gallery":
        continue
    m = meta_by_post.get(p["ID"], {})
    raw = m.get("container_ids")
    if not raw:
        continue
    try:
        ids = json.loads(base64.b64decode(raw))
        dg_to_gids[p["ID"]] = [int(i) for i in ids]
    except Exception:
        pass

# ------------------------------------------------------------- html cleanup
ASSETS = set()   # /wp-content/... paths to copy

BLOCK = r"(?:p|div|ul|ol|li|h[1-6]|blockquote|pre|table|thead|tbody|tr|td|th|figure|figcaption|hr|iframe|object|embed|img|center)"

def wpautop(text):
    """Minimal wpautop: double newlines become paragraphs."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    chunks = re.split(r"\n{2,}", text)
    out = []
    for c in chunks:
        c = c.strip()
        if not c:
            continue
        if re.match(rf"^<{BLOCK}[ >/]", c, re.I) or re.match(r"^<!--", c):
            out.append(c)
        else:
            c = re.sub(r"\n", "<br>\n", c)
            out.append(f"<p>{c}</p>")
    return "\n".join(out)

# basename index of uploads for repairing wrong-path links
_basename_index = {}
for _root, _dirs, _files in os.walk(f"{PUBLIC_HTML}/wp-content/uploads"):
    for _f in _files:
        _basename_index.setdefault(_f.lower(), os.path.join(_root, _f)[len(PUBLIC_HTML):])

def collect_asset(path):
    path = re.sub(r"[?#].*$", "", path)
    src = PUBLIC_HTML + path
    if os.path.isfile(src):
        ASSETS.add(path)
        return path
    alt = _basename_index.get(os.path.basename(path).lower())
    if alt:
        ASSETS.add(alt)
        return alt
    return None

# dead external images recovered from the Wayback Machine
_ext_map_file = f"{ARCHIVE}/site-rescue/content/external_map.json"
EXTERNAL_MAP = json.load(open(_ext_map_file)) if os.path.isfile(_ext_map_file) else {}

def rewrite_url(url):
    """Map an old URL to a new-site URL; collect assets."""
    u = html.unescape(url.strip())
    if u in EXTERNAL_MAP:
        return EXTERNAL_MAP[u]
    m = re.match(r"^(?:https?:)?//(?:www\.)?jetsons\.info(/.*)?$", u)
    if m:
        u = m.group(1) or "/"
    if u.startswith("/wp-content/"):
        return collect_asset(u) or u
    if u.startswith("wp-content/"):
        return collect_asset("/" + u) or ("/" + u)
    if u.startswith("/www."):
        return "https:/" + u
    if u.startswith("/"):
        # internal page link: resolve by final slug
        slug = u.rstrip("/").split("/")[-1]
        slug = re.sub(r"^\?.*", "", slug)
        if slug in slug_to_path:
            return slug_to_path[slug]
        # links to WP attachment pages -> the image file itself
        if slug in attachment_slugs:
            resolved = collect_asset(attachment_slugs[slug])
            if resolved:
                return resolved
        m = re.search(r"[?&](?:page_id|p)=(\d+)", u)
        if m and int(m.group(1)) in paths:
            return paths[int(m.group(1))]
        return u
    return url

# attachment slug -> file path (for links to old WP attachment pages)
attachment_slugs = {}
for a in T["wp_posts"]:
    if a["post_type"] == "attachment" and a.get("post_name") and a.get("guid"):
        m = re.search(r"jetsons\.info(/wp-content/[^\"']+)", a["guid"])
        if m:
            attachment_slugs[a["post_name"]] = m.group(1)

ngg_pic_by_id = {p["pid"]: p for p in T["wp_ngg_pictures"]}
ngg_gal_by_id = {g["gid"]: g for g in T["wp_ngg_gallery"]}
attachments = {}
for a in T["wp_posts"]:
    if a["post_type"] == "attachment" and (a["post_mime_type"] or "").startswith("image/"):
        attachments.setdefault(a["post_parent"] or 0, []).append(a)

def clean_content(p):
    txt = fix(p["post_content"] or "")
    gids = []

    def sc(m):
        gid = int(m.group(1))
        if gid in galleries:
            gids.append(gid)
            return f'<!--GALLERY:{gid}-->'
        return ""
    txt = re.sub(r'\[nggallery[^\]]*id\s*=\s*"?(\d+)"?[^\]]*\]', sc, txt, flags=re.I)
    # NextGEN 1.x syntax: [gallery=38]
    txt = re.sub(r'\[gallery\s*=\s*(\d+)\s*\]', sc, txt, flags=re.I)

    # WP-core [gallery] of images attached to this post
    def core_gallery(m):
        imgs = sorted(attachments.get(p["ID"], []),
                      key=lambda a: (a.get("menu_order") or 0, a["ID"]))
        out = ['<div class="gallery-grid">']
        for a in imgs:
            u = rewrite_url(a["guid"] or "")
            if not u or not u.startswith("/wp-content/"):
                continue
            cap = fix(a.get("post_excerpt") or a.get("post_title") or "")
            out.append(f'<a href="{u}" data-lb="att{p["ID"]}" data-caption="{html.escape(cap)}">'
                       f'<img src="{u}" alt="{html.escape(cap)}" loading="lazy"></a>')
        out.append("</div>")
        return "".join(out) if len(out) > 2 else ""
    txt = re.sub(r'\[gallery(?!\s*=)[^\]]*\]', core_gallery, txt, flags=re.I)

    # [singlepic id=N ...] -> plain image
    def singlepic(m):
        pic = ngg_pic_by_id.get(int(m.group(1)))
        if not pic:
            return ""
        gal = ngg_gal_by_id.get(pic["galleryid"])
        if not gal:
            return ""
        folder = (gal["path"] or "").rstrip("/").split("/")[-1]
        u = collect_asset(f"/wp-content/gallery/{folder}/{pic['filename']}")
        if not u:
            return ""
        cap = html.escape(fix(pic.get("description") or pic.get("alttext") or ""))
        return f'<img src="{u}" alt="{cap}">'
    txt = re.sub(r'\[singlepic[^\]]*id\s*=\s*"?(\d+)"?[^\]]*\]', singlepic, txt, flags=re.I)
    txt = re.sub(r'\[singlepic\s*=\s*(\d+)[^\]]*\]', singlepic, txt, flags=re.I)

    # [photopress:FILE,thumb,pp_image] -> thumbnail linked to the full image
    def photopress(m):
        fn = m.group(1).strip()
        full = collect_asset(f"/wp-content/photos/{fn}")
        if not full:
            return ""
        thumb = collect_asset(f"/wp-content/photos/thumb_{fn}") or full
        return (f'<a href="{full}" data-lb="pp{p["ID"]}" data-caption="">'
                f'<img src="{thumb}" alt="" loading="lazy"></a>')
    txt = re.sub(r'\[photopress:([^,\]]+)[^\]]*\]', photopress, txt)

    # [caption caption="text"]<img/>[/caption]  (old WP syntax)
    txt = re.sub(
        r'\[caption[^\]]*?caption="([^"]*)"[^\]]*\]\s*(.*?)\s*\[/caption\]',
        r'<figure class="img-caption">\2<figcaption>\1</figcaption></figure>',
        txt, flags=re.S | re.I)
    # [caption]<img/> text[/caption]  (newer WP syntax: caption text inline)
    txt = re.sub(
        r'\[caption[^\]]*\]\s*(<a\b.*?</a>|<img[^>]*/?>)\s*(.*?)\s*\[/caption\]',
        r'<figure class="img-caption">\1<figcaption>\2</figcaption></figure>',
        txt, flags=re.S | re.I)

    def ph(m):
        dg = int(m.group(1))
        out = []
        for gid in dg_to_gids.get(dg, []):
            if gid in galleries:
                gids.append(gid)
                out.append(f'<!--GALLERY:{gid}-->')
        return "".join(out)
    txt = re.sub(r'<img[^>]*nextgen-attach_to_post/preview/id--(\d+)[^>]*/?>', ph, txt)

    # kill leftover ngg placeholders / editor junk / flash embeds
    txt = re.sub(r'<img[^>]*ngg_displayed_gallery[^>]*/?>', "", txt)
    txt = re.sub(r'<img[^>]*wpgallery/img/t\.gif[^>]*/?>', "", txt)
    txt = re.sub(r'<(?:object|embed)[^>]*imagerotator[^>]*>.*?</(?:object|embed)>', "", txt, flags=re.S | re.I)

    # rewrite src/href
    def attr(m):
        return f'{m.group(1)}="{rewrite_url(m.group(2))}"'
    txt = re.sub(r'\b(href|src)\s*=\s*"([^"]+)"', attr, txt)
    txt = re.sub(r"\b(href|src)\s*=\s*'([^']+)'", lambda m: f'{m.group(1)}="{rewrite_url(m.group(2))}"', txt)

    # bare resized/thumbnail embeds -> lightbox link to the full-size original
    def link_original(m):
        prefix, img_tag, src = m.group(1), m.group(2), m.group(3)
        if prefix:                      # already wrapped in a link
            return m.group(0)
        orig = re.sub(r'-\d{2,4}x\d{2,4}(\.[a-z]+)$', r'\1', src, flags=re.I)
        orig = re.sub(r'\.thumbnail(\.[a-z]+)$', r'\1', orig, flags=re.I)
        if orig == src:
            return m.group(0)
        resolved = collect_asset(orig)
        if not resolved:
            return m.group(0)
        return f'<a href="{resolved}" data-lb="p{p["ID"]}" data-caption="">{img_tag}</a>'
    txt = re.sub(
        r'(<a\s[^>]*>\s*)?(<img\s[^>]*src="(/wp-content/[^"]+)"[^>]*>)',
        link_original, txt)

    # every remaining plain link to an image file -> lightbox (gallery style)
    IMG_EXT = re.compile(r'\.(?:jpe?g|png|gif|webp)(?:\?[^"]*)?$', re.I)
    # old-editor junk: self-closed / empty anchors (invisible duplicates)
    txt = re.sub(r'<a\b[^>]*/>', '', txt, flags=re.I)
    txt = re.sub(r'<a\b[^>]*>(?:\s|&nbsp;)*</a>', '', txt, flags=re.I)
    def lightboxify(m):
        open_tag, inner = m.group(1), m.group(2)
        if 'data-lb=' in open_tag or open_tag.endswith('/>'):
            return m.group(0)
        href = re.search(r'href="([^"]+)"', open_tag)
        if not href or not IMG_EXT.search(href.group(1)):
            return m.group(0)
        cap = ""
        im = re.search(r'<img\b[^>]*>', inner)
        if im:
            for att in ("alt", "title"):
                v = re.search(rf'\b{att}="([^"]*)"', im.group(0))
                if v and v.group(1).strip():
                    cap = v.group(1).strip()
                    break
        elif re.sub(r'<[^>]+>', '', inner).strip():
            cap = re.sub(r'<[^>]+>', '', inner).strip()
        if re.search(r'\.(?:jpe?g|png|gif|webp)$', cap, re.I):
            cap = ""                      # bare filenames are no captions
        return (open_tag[:-1] + f' data-lb="p{p["ID"]}" data-caption="{html.escape(cap, quote=True)}">'
                + inner + '</a>')
    txt = re.sub(r'(<a\s[^>]*>)(.*?)</a>', lightboxify, txt, flags=re.S | re.I)

    # captions from [caption] figures win over alt text
    def figcap(m):
        a_tag, rest, cap = m.group(1), m.group(2), re.sub(r'<[^>]+>', '', m.group(3)).strip()
        if 'data-lb=' in a_tag and cap:
            a_tag = re.sub(r'data-caption="[^"]*"', f'data-caption="{html.escape(cap, quote=True)}"', a_tag)
        return m.group(0)[:m.start(1) - m.start(0)] + a_tag + rest + '<figcaption>' + m.group(3) + '</figcaption></figure>'
    txt = re.sub(r'<figure class="img-caption">\s*(<a\s[^>]*>)(.*?)<figcaption>(.*?)</figcaption></figure>',
                 figcap, txt, flags=re.S | re.I)

    return wpautop(txt), sorted(set(gids), key=gids.index)

# restore attachment images on pages whose galleries broke on the old site
RESTORE_ATT = {"kostum-show-lubeck", "schmied", "gonzo", "schwaben-200er",
               "neue-oanlong", "seite-1"}

def attachment_grid(page, existing_html):
    imgs = sorted(attachments.get(page["ID"], []),
                  key=lambda a: (a.get("menu_order") or 0, a["ID"]))
    out = []
    for a in imgs:
        u = rewrite_url(a["guid"] or "")
        if not u or not u.startswith("/wp-content/"):
            continue
        if os.path.basename(u) in existing_html:
            continue  # already visible on the page
        cap = fix(a.get("post_excerpt") or a.get("post_title") or "")
        if re.search(r'\.(?:jpe?g|png|gif|webp)$', cap, re.I):
            cap = ""                      # bare filenames are no captions
        out.append(f'<a href="{u}" data-lb="att{page["ID"]}" data-caption="{html.escape(cap)}">'
                   f'<img src="{u}" alt="{html.escape(cap)}" loading="lazy"></a>')
    if not out:
        return ""
    return ('<h2>Bilder aus dem Archiv</h2>'
            '<p class="muted">Diese Bilder gehörten hierher, waren aber jahrelang '
            'abgeraucht – jetzt ausm Archiv zurückgeholt.</p>'
            '<div class="gallery-grid">' + "".join(out) + "</div>")

# ------------------------------------------------------------------ comments
comments_by_post = {}
for c in T["wp_comments"]:
    if c.get("comment_approved") not in (1, "1"):
        continue
    comments_by_post.setdefault(c["comment_post_ID"], []).append({
        "author": fix(c.get("comment_author") or "anonym"),
        "date": str(c.get("comment_date"))[:10],
        "html": wpautop(fix(c.get("comment_content") or "")),
    })

# ---------------------------------------------------------------- assemble
pages, posts, videos = [], [], []
YT = re.compile(r'(?:youtube\.com/(?:watch\?v=|embed/|v/)|youtu\.be/)([\w-]{6,})')

for p in sorted(published, key=lambda x: (x["post_type"], x.get("menu_order") or 0, str(x["post_date"]))):
    html_clean, gids = clean_content(p)
    if p["post_name"] in RESTORE_ATT:
        html_clean += attachment_grid(p, html_clean)
    rec = {
        "id": p["ID"],
        "type": p["post_type"],
        "title": PAGE_TITLE_OVERRIDES.get(p["post_name"]) or fix(p["post_title"]) or "(ohne Titel)",
        "slug": p["post_name"],
        "path": paths[p["ID"]],
        "parent": p.get("post_parent") or 0,
        "menu_order": p.get("menu_order") or 0,
        "date": str(p["post_date"])[:10],
        "html": html_clean,
        "galleries": gids,
        "comments": comments_by_post.get(p["ID"], []),
    }
    for vid in YT.findall(p["post_content"] or ""):
        videos.append({"yt": vid, "source": rec["title"], "path": rec["path"], "date": rec["date"]})
    (pages if p["post_type"] == "page" else posts).append(rec)

# cover image + teaser for card listings
def _first_img(h):
    for m in re.finditer(r'<img[^>]+src="(/[^"]+)"', h):
        src = m.group(1)
        if re.search(r'gsf_|emoticon|smilie', src, re.I):
            continue  # forum smilies make terrible cover images
        return src
    return None

for r in pages + posts:
    cover = _first_img(r["html"])
    if not cover and r["galleries"]:
        g = galleries.get(r["galleries"][0])
        if g and g["images"]:
            cover = f"/wp-content/gallery/{g['folder']}/{g['images'][0]['thumb']}"
    r["cover"] = cover
    text = " ".join(re.sub(r"<[^>]+>", " ", r["html"]).split())
    text = re.sub(r"^Bilder aus dem Archiv.*?zurückgeholt\.\s*", "", text)
    r["teaser"] = text[:160]

# hand-picked cover images where the automatic choice is wrong
COVER_OVERRIDES = {
    "gonzo": "/wp-content/uploads/2006/12/sx-150-essen-1997-b1.jpg",
}
for r in pages:
    if r["slug"] in COVER_OVERRIDES:
        r["cover"] = COVER_OVERRIDES[r["slug"]]

# pages without own image inherit the cover of their first child (3 levels)
for _ in range(3):
    for r in pages:
        if not r["cover"]:
            kids = sorted((k for k in pages if k["parent"] == r["id"] and k["cover"]),
                          key=lambda k: (k["menu_order"], k["title"]))
            if kids:
                r["cover"] = kids[0]["cover"]

# Club page: the hand-maintained member link list duplicates the subpage
# cards — drop it and label the cards "Mitglieder" instead
club_rec = next((r for r in pages if r["path"] == "/club/"), None)
if club_rec:
    club_rec["html"] = re.sub(r"Mitglieder:\s*<p>.*?</p>", "", club_rec["html"],
                              flags=re.S)
    club_rec["children_heading"] = "Mitglieder"
    # the 2013 members portrait strip goes under the tagline instead of
    # appearing as a "Members" card; KCR gets a card via his machine page
    members_rec = next((r for r in pages
                        if r["parent"] == club_rec["id"] and r["title"] == "Members"), None)
    if members_rec and members_rec.get("cover"):
        # drop the old 2007 copy of the portrait strip at the top —
        # the 2013 version from the Members page replaces it below the tagline
        club_rec["html"] = re.sub(
            r'<p[^>]*>(?:<a[^>]*>)?<img[^>]*2007/02/the_jetsons2013\.jpg[^>]*>(?:</a>)?</p>',
            "", club_rec["html"], count=1)
        TAGLINE = '<p style="text-align: center;">Alles für den Roller, alles für den Club!</p>'
        club_rec["html"] = club_rec["html"].replace(
            TAGLINE,
            TAGLINE + f'<p style="text-align: center;">'
                      f'<img src="{members_rec["cover"]}" alt="Die Members"></p>', 1)
        club_rec["exclude_children"] = [members_rec["id"]]
    kc_rec = next((r for r in pages if r["slug"] == "kcs-schwabenblitz"), None)
    if kc_rec:
        club_rec["extra_cards"] = [{
            "title": "KCR", "path": kc_rec["path"],
            "cover": "/wp-content/uploads/2007/01/runandrace004.jpg",
            "teaser": "Von Marcello fix von der Vespa kuriert – fährt den "
                      "Schwabenpfeil, 21 PS nach der Schmach von Stockach.",
            "menu_order": 95,
        }]

# Presseclub: the Wikipedia campaign (2006-2010), rescued via Wayback + logs
presse_rec = next((r for r in pages if r["slug"] == "presseclub"), None)
if presse_rec:
    # the 2007 Spiegel piece and its Fotostrecke are still online — link them
    presse_rec["html"] = presse_rec["html"].replace(
        "Das war dem größten deutschen Onlineportal sogar ne Titelseite wert!",
        "Das war dem größten deutschen Onlineportal sogar ne Titelseite wert! "
        'Und beides gibt&#8217;s bis heute: '
        '<a href="https://www.spiegel.de/auto/aktuell/fotoband-vespas-und-lambrettas-'
        'mehr-als-ein-stueck-blech-a-472557.html" rel="noopener">der Artikel</a> und '
        '<a href="https://www.spiegel.de/fotostrecke/beziehungskisten-italienische-'
        'roller-und-ihre-fahrer-fotostrecke-20194.html" rel="noopener">die Fotostrecke '
        "„Beziehungskisten&#8220;</a> – Marcello auf Bild 8, Hut ab! Wie das "
        '<a href="/gsf/2007/03/#p1484946">Medienspektakel im GADS</a> aufschlug, '
        "ist natürlich auch konserviert.", 1)
    presse_rec["html"] += (
        '<h2>Der Wikipedia-Feldzug (2006–2010)</h2>'
        '<p>Anno 2006 haben wir der deutschen Wikipedia beigebracht, was ein '
        '„Scooterist&#8220; ist – Mods, Scooter Skins, Scooterboys, die komplette '
        'deutsche Szenegeschichte inklusive „Der Borwich is&#8217; mir '
        'Wurscht!&#8220;. Die erste Löschdiskussion 2006 wurde gewonnen, der '
        'Artikel fünfmal offiziell gesichtet – vier Jahre Bestand, dann kam 2010 '
        'ein Bischof mit E-Gitarre und löschte alles als „POV pur&#8220;. Der '
        'Nachschub unter „Scooterboy&#8220; wurde als „Falsche Sprache&#8220; '
        'entsorgt und die Seite gegen Neuanlage geschützt. Gelöscht, aber nicht '
        'vergessen – die Beweise:</p>'
        '<ul>'
        '<li><a href="https://web.archive.org/web/20080820213159/http://de.wikipedia.org/wiki/Scooterist" rel="noopener">'
        'Der Artikel „Scooterist&#8220; in voller Pracht</a> (Wayback Machine, August 2008)</li>'
        '<li><a href="https://web.archive.org/web/20060913000000/http://de.wikipedia.org/wiki/Scooterist" rel="noopener">'
        'Die Frühfassung von 2006</a> (Wayback Machine, September 2006)</li>'
        '<li><a href="https://de.wikipedia.org/wiki/Wikipedia:L%C3%B6schkandidaten/14._Februar_2006#Scooterist_(Bleibt)" rel="noopener">'
        'Löschdiskussion Februar 2006 – Ausgang: „Bleibt&#8220;</a> (gewonnen!)</li>'
        '<li><a href="https://de.wikipedia.org/wiki/Wikipedia:L%C3%B6schkandidaten/12._April_2010#Scooterist_(gel%C3%B6scht)" rel="noopener">'
        'Löschdiskussion April 2010 – Ausgang: „gelöscht&#8220;</a> (der Anfang vom Ende)</li>'
        '<li><a href="https://de.wikipedia.org/w/index.php?title=Spezial:Logbuch&page=Scooterboy" rel="noopener">'
        'Das Lösch-Logbuch zu „Scooterboy&#8220;</a> („Unsinn&#8220;, „Falsche Sprache&#8220;, Neuanlage-Schutz – alles dokumentiert)</li>'
        '</ul>')

# Treffen hub: pull the events up from the year pages, grouped by year
onrun_rec = next((r for r in pages if r["path"] == "/on-the-run/"), None)
if onrun_rec:
    onrun_rec["group_grandchildren_by_year"] = True

# the Jetsons-Events hub: drop the hand-maintained link list (it duplicated
# the subpages), list everything as Unterseiten grouped by event year instead
events_rec = next((r for r in pages if r["path"] == "/aktuell/events/"), None)

aktuell_rec = next((r for r in pages if r["path"] == "/aktuell/"), None)
if aktuell_rec:
    aktuell_rec["show_posts_archive"] = True
    if events_rec:
        # show the events inline (grouped by year) instead of a subpage card
        aktuell_rec["inline_events_of"] = events_rec["id"]
italien_rec = next((r for r in pages if r["slug"] == "italien-fahrt-august-2010"), None)
if events_rec:
    events_rec["html"] = "<p>Hier findet Ihr Events, die wir veranstaltet oder supported haben:</p>"
    events_rec["group_children_by_year"] = True
    if italien_rec:
        events_rec["extra_children"] = [italien_rec["id"]]

# gallery assets: copy entire folders (originals + thumbs)
print(f"assets referenced in content: {len(ASSETS)}")

# ------------------------------------------------- recovered orphan galleries
# folders on disk that never made it into the NextGEN DB (broken imports).
# only files whose checksum is not already in a migrated gallery are added.
import hashlib
RECOVERED = [
    ("cs_antwerpen_2011", "Customshow Antwerpen 2011 (Archivfund)"),
    ("el_gijon", "Eurolambretta Gijón 2010 (Archivfund)"),
    ("spanien_bilder", "Spanien-Bilder (Archivfund)"),
    ("customshowried08", "Customshow Ried 2008 (Archivfund)"),
    ("abrollern-2008", "Abrollern 2008 (Archivfund)"),
]
migrated_md5 = set()
for rel in ASSETS:
    if re.search(r"\.(jpe?g|png|gif)$", rel, re.I):
        migrated_md5.add(hashlib.md5(open(PUBLIC_HTML + rel, "rb").read()).hexdigest())
for g in galleries.values():
    src = os.path.join(gal_dir, g["folder"])
    for img in g["images"]:
        migrated_md5.add(hashlib.md5(open(os.path.join(src, img["file"]), "rb").read()).hexdigest())
gid_next = 9001
for folder, title in RECOVERED:
    d = os.path.join(gal_dir, folder)
    if not os.path.isdir(d):
        continue
    imgs = []
    for fn in sorted(os.listdir(d)):
        if not re.search(r"\.(jpe?g|png|gif)$", fn, re.I):
            continue
        if os.path.getsize(os.path.join(d, fn)) == 0:
            continue
        h = hashlib.md5(open(os.path.join(d, fn), "rb").read()).hexdigest()
        if h in migrated_md5:
            continue
        migrated_md5.add(h)
        imgs.append({"file": fn, "thumb": f"thumbs/thumbs_{fn}", "caption": ""})
    if imgs:
        galleries[gid_next] = {"gid": gid_next, "title": title, "folder": folder,
                               "images": imgs, "recovered": True}
        print(f"recovered gallery: {title} ({len(imgs)} Bilder)")
        gid_next += 1


# ------------------------------------------- gallery dates (EXIF/mtime/title)
import datetime
from PIL import Image as PILImage

def _gallery_date(g):
    src = os.path.join(gal_dir, g["folder"])
    dates = []
    sample = g["images"][:8] + g["images"][-4:]
    for img in sample:
        try:
            ex = PILImage.open(os.path.join(src, img["file"]))._getexif() or {}
            raw = ex.get(36867) or ex.get(306)  # DateTimeOriginal / DateTime
            if raw:
                d = datetime.datetime.strptime(str(raw)[:19], "%Y:%m:%d %H:%M:%S")
                if 1995 <= d.year <= 2020:
                    dates.append(d)
        except Exception:
            pass
    if not dates:
        try:
            mts = sorted(os.path.getmtime(os.path.join(src, i["file"])) for i in g["images"])
            dates = [datetime.datetime.fromtimestamp(mts[len(mts) // 2])]
        except OSError:
            pass
    d = sorted(dates)[len(dates) // 2] if dates else None
    m = re.search(r"\b(19|20)\d{2}\b", g["title"])
    title_year = m.group(0) if m else None
    year = title_year or (str(d.year) if d else "")
    if d and (not title_year or str(d.year) == title_year):
        sortdate = d.strftime("%Y-%m-%d")
    elif year:
        sortdate = f"{year}-07-01"   # event year known, exact day not
    else:
        sortdate = ""
    return year, sortdate

for g in galleries.values():
    g["year"], g["sortdate"] = _gallery_date(g)

content = {
    "site": {"title": "Jetsons Lambretta Club",
             "instagram": "https://www.instagram.com/jetsons.info/"},
    "pages": pages,
    "posts": posts,
    "galleries": [galleries[k] for k in sorted(galleries)],
    "videos": [dict(t) for t in {tuple(v.items()) for v in videos}],
}
# ------------------------------------------------------------- copy assets
import subprocess
copied = 0
for rel in ASSETS:
    dst = SITE + "/public" + rel
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        shutil.copy2(PUBLIC_HTML + rel, dst)
        copied += 1
for g in content["galleries"]:
    src = f"{gal_dir}/{g['folder']}"
    dst = f"{SITE}/public/wp-content/gallery/{g['folder']}"
    os.makedirs(dst, exist_ok=True)
    for img in g["images"]:
        s_full = os.path.join(src, img["file"])
        d_full = os.path.join(dst, img["file"])
        if os.path.isfile(s_full) and not os.path.exists(d_full):
            shutil.copy2(s_full, d_full)
            copied += 1
        # always generate our own 480px thumbnail from the original —
        # the old NextGEN thumbs are ~120px and look blurry in the grid
        d_thumb = os.path.join(dst, img["thumb"])
        if not os.path.exists(d_thumb):
            os.makedirs(os.path.dirname(d_thumb), exist_ok=True)
            subprocess.run(["sips", "-Z", "480", s_full, "--out", d_thumb],
                           capture_output=True)
            copied += 1
print(f"copied {copied} asset files into {SITE}/public/")

os.makedirs(f"{SITE}/src/data", exist_ok=True)
json.dump(content, open(f"{SITE}/src/data/content.json", "w"), ensure_ascii=False)
print(f"content.json: {len(pages)} pages, {len(posts)} posts, "
      f"{len(content['galleries'])} galleries, {len(content['videos'])} videos")
