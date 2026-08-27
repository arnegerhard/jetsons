#!/usr/bin/env python3
"""Parse the phpMyAdmin dump of jetsons_wordpress into clean JSON content
files. Fixes the latin1/utf8 double encoding on the way."""
import json, os, re, sys

SQL = "/Users/arne/Code/jetsons.info/archive/jetsons_wordpress.sql"
OUT = "/Users/arne/Code/jetsons.info/archive/site-rescue/content"
os.makedirs(OUT, exist_ok=True)


def fix_enc(s):
    if not isinstance(s, str):
        return s
    try:
        fixed = s.encode("latin-1").decode("utf-8")
        # only accept if it didn't create replacement chars
        return fixed
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def split_rows(values_blob):
    """Split the VALUES part of an INSERT into rows of fields."""
    rows, row, field = [], [], []
    i, n = 0, len(values_blob)
    in_str = False
    depth = 0
    while i < n:
        c = values_blob[i]
        if in_str:
            if c == "\\" and i + 1 < n:
                esc = values_blob[i + 1]
                field.append({"n": "\n", "r": "\r", "t": "\t", "0": "\0",
                              "'": "'", '"': '"', "\\": "\\"}.get(esc, esc))
                i += 2
                continue
            if c == "'":
                if i + 1 < n and values_blob[i + 1] == "'":
                    field.append("'")
                    i += 2
                    continue
                in_str = False
                i += 1
                continue
            field.append(c)
            i += 1
            continue
        if c == "'":
            in_str = True
            row.append(None)  # placeholder: mark string start
            i += 1
            continue
        if c == "(":
            if depth == 0:
                row, field = [], []
            depth += 1
            i += 1
            continue
        if c == ")" or c == ",":
            # close current field if any pending
            pass
        if c == ")":
            depth -= 1
            if depth == 0:
                _flush(row, field)
                rows.append(_finalize(row))
                row, field = [], []
            i += 1
            continue
        if c == "," and depth == 1:
            _flush(row, field)
            field = []
            i += 1
            continue
        if depth >= 1 and not c.isspace():
            field.append(c)
        i += 1
    return rows


def _flush(row, field):
    val = "".join(field)
    if row and row[-1] is None:
        row[-1] = ("STR", val)
    elif field or val:
        row.append(("RAW", val))


def _finalize(row):
    out = []
    for item in row:
        if item is None:
            out.append("")
        elif item[0] == "STR":
            out.append(item[1])
        else:
            v = item[1]
            if v == "NULL":
                out.append(None)
            else:
                try:
                    out.append(int(v))
                except ValueError:
                    try:
                        out.append(float(v))
                    except ValueError:
                        out.append(v)
    return out


def _flush_fix(rows):
    return [[fix_enc(f) for f in r] for r in rows]


def parse_tables(wanted):
    text = open(SQL, encoding="utf-8", errors="replace").read()
    tables = {}
    # column order from CREATE TABLE
    cols = {}
    for m in re.finditer(r"CREATE TABLE `(\w+)` \((.*?)\)\s*ENGINE", text, re.S):
        t, body = m.group(1), m.group(2)
        cols[t] = re.findall(r"^\s*`(\w+)`", body, re.M)
    for m in re.finditer(r"INSERT INTO `(\w+)`(?: \([^)]*\))? VALUES\s*(.*?);\n", text, re.S):
        t = m.group(1)
        if t not in wanted:
            continue
        rows = _flush_fix(split_rows(m.group(2)))
        tables.setdefault(t, []).extend(
            dict(zip(cols[t], r)) for r in rows
        )
    return tables


WANTED = ["wp_posts", "wp_comments", "wp_ngg_gallery", "wp_ngg_pictures",
          "wp_ngg_album", "wp_users", "cs_posts", "cs_comments"]
tables = parse_tables(WANTED)

for t, rows in tables.items():
    print(f"{t}: {len(rows)} rows, {len(rows[0])} cols")

# --- sanity checks -------------------------------------------------------
posts = [p for p in tables["wp_posts"]
         if p.get("post_status") == "publish" and p.get("post_type") in ("page", "post")]
print(f"\npublished pages+posts: {len(posts)} (expect ~325)")
galleries = tables["wp_ngg_gallery"]
pics = tables["wp_ngg_pictures"]
print(f"galleries: {len(galleries)}, pictures: {len(pics)}")
comments = [c for c in tables["wp_comments"] if c.get("comment_approved") in (1, "1")]
print(f"approved comments/guestbook: {len(comments)}")

json.dump(tables, open(os.path.join(OUT, "db_tables.json"), "w"),
          ensure_ascii=False, indent=1, default=str)
print(f"\nwritten to {OUT}/db_tables.json")
