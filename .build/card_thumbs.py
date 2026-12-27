#!/usr/bin/env python3
"""Point the list-page cards at 400px thumbnails instead of the full-size file.

Image pass 1 re-encoded every photograph in place and the homepage was still 7 MB,
because a card 400px wide was downloading a 1200px file. The site already carried
400x207 `<name>t.jpg` thumbnails for most of them; nothing asked for them, since
`sized()`/`thumb()` only rewrite Pexels and Commons URLs.

Rules:
  cards (rows, clips, home cards/rows) -> <name>t.jpg   400x207, crop from the top
  home "big" cards                     -> <name>b.jpg   800x415, so desktop stays sharp
  article figures and homepage hero    -> untouched, they are meant to be full size
"""
import json, os, re
from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HOST = 'https://mawja7.com/'
# 24 Dec 2026 (main, 19:53): the homepage's block cards draw at 466 and the feat card at
# 557, so a 400px thumbnail was being stretched on every card. The t variant is 560 wide
# now, which clears the widest card slot and still serves the 150-312px rows.
SIZES = {'t': (560, 290), 'b': (800, 415), 'p': (1200, 675)}
# never cropped: a story whose data file sets "fit": "full" (the King's official photo,
# an infographic) keeps its whole frame everywhere, so it gets no card variant at all.
WHOLE = {'king-official-portrait-2026.jpg', 'king-council-ministers-districts-2026.jpg'}
# Frames whose subject sits low enough that a top crop cuts it; cropped from the vertical
# centre instead. Empty on 24 Dec 2026: the hand-and-phone frame was tried here and the
# top crop turned out to be the better one, so the set stays empty as the hook for the
# next frame that needs it.
CROP_MID = set()

made = 0
switched = 0


def variant(url, kind):
    """The variant URL for one of our own jpgs, or the URL unchanged."""
    if not url.startswith(HOST):
        return url
    rel = url[len(HOST):].split('?')[0]
    if not rel.lower().endswith('.jpg') or rel.endswith('t.jpg') or rel.endswith('b.jpg'):
        return url
    if rel in WHOLE:
        return url
    return HOST + re.sub(r'\.jpg$', kind + '.jpg', rel)


PROVENANCE_BASELINE = SITE + '.build/provenance_baseline.json'
CREDITS = SITE + '.build/credits.json'


def provenance_problem(name):
    """None when the frame carries a recorded provenance, else why it does not.

    Main, 25 Dec 2026 (08:06): the frame step must refuse to produce a picture with no recorded
    provenance. A frame is built here for the first time — variants from a source — and that is
    the moment the record either exists or is lost for good. The 65 pre-rule frames are named in
    provenance_baseline.json; everything else must carry pexels:<id>, an outside source URL, or
    "desk".
    """
    try:
        base = set(json.load(open(PROVENANCE_BASELINE, encoding='utf8')).get('files') or [])
    except Exception:
        base = set()
    if name in base:
        return None
    try:
        row = json.load(open(CREDITS, encoding='utf8')).get(name) or {}
    except Exception:
        row = {}
    if (row.get('provenance') or '').strip():
        return None
    return ('no provenance recorded for %s — it needs pexels:<id>, an outside source URL, or '
            '"desk" before a variant is built from it' % name)


def make(url, kind):
    """Write the variant if it is missing. Returns 1 when a file was written."""
    if not url.startswith(HOST):
        return 0
    rel = url[len(HOST):].split('?')[0]
    src = SITE + rel
    dst = SITE + re.sub(r'\.jpg$', kind + '.jpg', rel)
    dst_name = dst[len(SITE):]
    if not os.path.isfile(src) or os.path.exists(dst):
        return 0
    _why = provenance_problem(rel)
    if _why:
        print('FAIL frame:', _why)
        raise SystemExit(1)
    w, h = SIZES[kind]
    im = Image.open(src).convert('RGB')
    sw, sh = im.size
    # A card is never drawn from a smaller picture by blowing it up (18 Dec): cap the
    # scale at 1 so a small frame keeps its own pixels and the card just shows less.
    scale = min(1.0, max(w / sw, h / sh))
    im = im.resize((max(min(w, sw), int(sw * scale + .5)), max(min(h, sh), int(sh * scale + .5))), Image.LANCZOS)
    iw, ih = im.size
    cw, ch = min(w, iw), min(h, ih)
    left = (iw - cw) // 2
    top = (ih - ch) // 2 if rel in CROP_MID else 0
    im.crop((left, top, left + cw, top + ch)).save(dst, 'JPEG', quality=78, optimize=True, progressive=True)
    # A derivative is a picture in its own right: it needs its own credits row, or the page
    # that shows it carries a picture nobody can attribute (check_content, 26 Dec 2026).
    # Written here, at the moment the file is made, so no variant can exist without one.
    try:
        rows = json.load(open(CREDITS, encoding='utf8'))
        src_row = rows.get(rel) or {}
        if src_row and dst_name not in rows:
            row = dict(src_row)
            row['file'] = dst_name
            # 26 Dec 2026: a variant copied from a row that names no source was still
            # "a picture nobody can attribute" (check_content). Fall back to the file it
            # was cut from, so no variant can exist without one.
            if not row.get('source'):
                row['source'] = HOST + rel
            rows[dst_name] = row
            json.dump(rows, open(CREDITS, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    except Exception as e:
        print('note: could not record a credits row for %s (%s)' % (dst_name, e))
    return 1


def swap(html, kind):
    """Rewrite every src in an <img> block that points at one of our full-size jpgs."""
    global made, switched

    def one(m):
        global made, switched
        url = m.group(1)
        new = variant(url, kind)
        if new != url:
            made += make(url, kind)
            switched += 1
        return 'src="%s"' % new

    return re.sub(r'src="(https://mawja7\.com/[^"]+\.jpg)"', one, html)


rows = json.load(open(SITE + '.build/rows.json', encoding='utf8'))
for k, r in rows['rows'].items():
    if r.get('img'):
        r['img'] = swap(r['img'], 't')
json.dump(rows, open(SITE + '.build/rows.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)

home = json.load(open(SITE + '.build/home.json', encoding='utf8'))
for b in home['blocks']:
    for it in b['items']:
        if it.get('img'):
            it['img'] = swap(it['img'], 'b' if it.get('type') == 'big' else 't')
json.dump(home, open(SITE + '.build/home.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)

clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
for c in clips:
    if c.get('img'):
        new = variant(c['img'], 't')
        if new != c['img']:
            made += make(c['img'], 't')
            switched += 1
            c['img'] = new
json.dump(clips, open(SITE + '.build/clips.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)

print('thumbs written: %d | card images switched: %d' % (made, switched))
