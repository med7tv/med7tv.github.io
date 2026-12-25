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
import json, os, re, sys
from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HOST = 'https://mawja7.com/'
SIZES = {'t': (400, 207), 'b': (800, 415)}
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


def make(url, kind):
    """Write the variant if it is missing. Returns 1 when a file was written."""
    if not url.startswith(HOST):
        return 0
    rel = url[len(HOST):].split('?')[0]
    src = SITE + rel
    dst = SITE + re.sub(r'\.jpg$', kind + '.jpg', rel)
    if not os.path.isfile(src) or os.path.exists(dst):
        return 0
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


def rewrite_blocks():
    """The static «قد يهمك» cards in the pages, on the variant the rule asks for.

    The registries were rewritten on 16 Dec, but the block written into each page when it
    was built kept whatever the page was built with: pages built after that date ask for
    the thumbnail, the archive still asks for the 1200px file. 25 Dec 2026: 275 pages,
    698 cards, 130.5 MB of pictures where the thumbnails are 12.1 MB. Only the block is
    touched, and only where the variant already exists.
    """
    global made, switched
    import glob
    block = re.compile(r'(<div class="rel">.*?</div></div></div>)', re.S)
    img = re.compile(r'<div class="ph ([a-z0-9 -]*)"><img src="(https://mawja7\.com/[^"]+\.jpg)"')
    changed = 0

    def one(m):
        global made, switched
        url = m.group(2)
        new = variant(url, 't')
        if new != url:
            made += make(url, 't')
            switched += 1
        return '<div class="ph %s"><img src="%s"' % (m.group(1), new)

    for path in sorted(glob.glob(SITE + '*.html')):
        s = open(path, encoding='utf8').read()
        m = block.search(s)
        if not m:
            continue
        fresh = img.sub(one, m.group(1))
        if fresh != m.group(1):
            open(path, 'w', encoding='utf8').write(s[:m.start(1)] + fresh + s[m.end(1):])
            changed += 1
    print('related blocks rewritten: %d page(s) | thumbs written: %d | cards switched: %d'
          % (changed, made, switched))


if '--blocks' in sys.argv:
    rewrite_blocks()
    raise SystemExit(0)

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
