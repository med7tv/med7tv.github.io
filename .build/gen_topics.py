#!/usr/bin/env python3
"""Point the seven homepage circles at the newest story in each section.

The strip under the header (index.html, `<div class="tcs" id="tcs">`) was written once and
never regenerated, so on 16 Dec all seven circles were still showing 8-10 December stories
after fourteen stories had been published that day. Drissi raised it four times.

This runs on every publish and rewrites the whole block from the pages themselves: for each
of the seven sections it takes the story with the newest date, and the clip number and the
list order break a tie. Running it twice changes nothing the second time.

Usage: python3 .build/gen_topics.py [check]
"""
import html, json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'write'

MONTHS = {m: i + 1 for i, m in enumerate(
    ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت', 'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر'])}
SECTIONS = ['سياسة', 'حول العالم', 'مجتمع', 'طنجة', 'صحة', 'اقتصاد', 'رياضة']
LIST_PAGES = {'index.html', 'economy.html', 'society.html', 'tangier.html', 'politics.html', 'sports.html',
              'culture.html', 'world.html', 'video.html', 'health.html', 'tech.html', 'audio.html',
              'radio.html', 'search.html', 'about.html', 'credits.html', 'brief.html', 'published.html'}

rd = lambda f: open(SITE + f, encoding='utf8').read()


def story(page):
    """Section, date, headline and picture of one article page, or None."""
    s = rd(page)
    if '<main class="wrap artw">' not in s:
        return None
    chip = re.search(r'<span class="chip">([^<]+)</span>', s)
    date = re.search(r'<div class="dates"><b>[^<]*</b>\s*(\d{1,2})\s+([^\s<]+)\s+(\d{4})</div>', s)
    h1 = re.search(r'<h1>(.*?)</h1>', s, re.S)
    fig = re.search(r'<figure class="fig">.*?<img src="([^"]+)"', s, re.S)
    if not (chip and date and h1):
        return None
    m = MONTHS.get(date.group(2))
    if not m:
        return None
    return {'page': page, 'section': chip.group(1).strip(),
            'date': '%s-%02d-%02d' % (date.group(3), m, int(date.group(1))),
            'h': html.unescape(re.sub(r'<[^>]+>', '', h1.group(1))).strip(),
            'img': fig.group(1) if fig else ''}


CIRCLE_PX = 160        # the box is 72px round; 160 keeps it crisp on a 2x screen
HOST = 'https://mawja7.com/'


def ensure_credits_row(out, rel):
    """Give the circle its own registry row, copied from the frame it was cut from.

    gen_topics has always cut <name>-c.jpg and written nothing, so 154 circles sat on the
    host with no attribution at all. The registry keeps one row per FILE (that is the
    record); gen_credits prints one line per PHOTOGRAPH, so this row never changes what a
    reader sees. 27 Dec 2026, main's sequence: grouping first, then this backfill.
    """
    path = SITE + '.build/credits.json'
    try:
        rows = json.load(open(path, encoding='utf8'))
    except Exception:
        return
    if out in rows or rel not in rows:
        return                      # already recorded, or nothing honest to copy
    row = dict(rows[rel])
    row['file'] = out
    rows[out] = row
    json.dump(rows, open(path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)


def thumb(url):
    """The circle's own picture: <name>-c.jpg, a 160px square, made here when it is missing.

    Not the card t.jpg (400x207): a round avatar wants a square crop, and a t.jpg for the
    King's portrait would make every card crop a picture Drissi's rule keeps whole. On
    16 Dec three circles were loading 246 KB, 247 KB and 88 KB originals into a 72px box.
    """
    rel = url.replace(HOST, '')
    if not rel.lower().endswith('.jpg'):
        return url
    out = re.sub(r'\.jpg$', '-c.jpg', rel)
    if not os.path.isfile(SITE + out) and os.path.isfile(SITE + rel):
        from PIL import Image
        im = Image.open(SITE + rel).convert('RGB')
        w, h = im.size
        side = min(w, h)
        left, top = (w - side) // 2, (h - side) // 2
        px = min(CIRCLE_PX, side)   # never blow a small frame up for the circle (18 Dec)
        im = im.crop((left, top, left + side, top + side)).resize((px, px), Image.LANCZOS)
        im.save(SITE + out, 'JPEG', quality=78, optimize=True, progressive=True)
    ensure_credits_row(out, rel)
    return HOST + out


pages = [f for f in sorted(os.listdir(SITE)) if f.endswith('.html') and f not in LIST_PAGES]
clips = {r['u']: r['n'] for r in json.load(open(SITE + '.build/clips.json', encoding='utf8'))}
try:
    order = list(json.load(open(SITE + '.build/rows.json', encoding='utf8'))['rows'].keys())
except Exception:
    order = []
rank = {}
for i, k in enumerate(order):
    rank[k.split('|')[-1]] = i

# A circle is a picture, so a story with no picture cannot be one: the newest story that
# has a picture takes the circle, and a picture-less story never blanks it (17 Dec 2026).
stories = [x for x in (story(p) for p in pages) if x and x['section'] in SECTIONS and x['img']]
newest = {}
for x in stories:
    key = (x['date'], clips.get(x['page'], 0), rank.get(x['page'], 0))
    if x['section'] not in newest or key > newest[x['section']][0]:
        newest[x['section']] = (key, x)

missing = [s for s in SECTIONS if s not in newest]
if missing:
    print('FAIL: no story at all for %s' % ', '.join(missing))
    sys.exit(1)

# The ring pool behind each circle: the section's newest stories, in the same order and
# from the same scan as the circle itself, so the picture, the link and the viewer can
# never disagree. Written once by hand until 16 Dec, which is why the circles looked
# alive while the stories behind them were days old (Drissi, 16 Dec).
pools = {}
for x in stories:
    pools.setdefault(x['section'], []).append(x)
for sec in pools:
    pools[sec].sort(key=lambda x: (x['date'], clips.get(x['page'], 0), rank.get(x['page'], 0)), reverse=True)
    pools[sec] = pools[sec][:3]


def card_img(url):
    """The viewer's picture: the card thumbnail, as the block carried before.

    Only when that thumbnail is actually in the checkout: a whole-frame picture gets no card
    variant by design, and pointing at one that was never made is a 404 in the circles viewer
    (found 19 Dec 2026 by sweeping every asset a page references).
    """
    rel = url.replace(HOST, '')
    if not rel.lower().endswith('.jpg'):
        return url
    thumb_rel = re.sub(r'\.jpg$', 't.jpg', rel)
    return HOST + thumb_rel if os.path.exists(thumb_rel) else url


rings = [{'s': sec, 'a': [{'u': x['page'], 't': x['h'], 'i': card_img(x['img'])} for x in pools[sec]]}
         for sec in SECTIONS if sec in pools]
ring_js = '<script id="ringdata">window.MED7_RINGS=' + json.dumps(rings, ensure_ascii=False) + '</script>'

block = ''.join(
    '<button type="button" class="tc" data-img="%s" data-h="%s" data-href="%s">'
    '<i style="background-image:url(%s)"></i><span>%s</span></button>'
    % (html.escape(newest[s][1]['img'], quote=True), html.escape(newest[s][1]['h'], quote=True),
       newest[s][1]['page'], thumb(newest[s][1]['img']), s)
    for s in SECTIONS)

cur = rd('index.html')
m = re.search(r'(<div class="tcs" id="tcs">)(.*?)(</div>)', cur, re.S)
if not m:
    print('FAIL: index.html has no <div class="tcs" id="tcs"> block')
    sys.exit(1)
r = re.search(r'(<script id="ringdata">)(.*?)(</script>)', cur, re.S)
if not r:
    print('FAIL: index.html has no <script id="ringdata"> block')
    sys.exit(1)
if MODE == 'check':
    strip_ok = m.group(2) == block
    ring_ok = r.group(2) == ring_js[len('<script id="ringdata">'):-len('</script>')]
    print('strip is %s, rings are %s' % ('current' if strip_ok else 'STALE', 'current' if ring_ok else 'STALE'))
    sys.exit(0 if (strip_ok and ring_ok) else 1)

out = cur[:m.start(2)] + block + cur[m.end(2):]
m = re.search(r'(<div class="tcs" id="tcs">)(.*?)(</div>)', out, re.S)
r = re.search(r'(<script id="ringdata">)(.*?)(</script>)', out, re.S)
out = out[:r.start(2)] + ring_js[len('<script id="ringdata">'):-len('</script>')] + out[r.end(2):]
if out != cur:
    open(SITE + 'index.html', 'w', encoding='utf8').write(out)
    print('rewritten: %d circles, %d ring pools' % (len(SECTIONS), len(rings)))
else:
    print('already current: %d circles, %d ring pools' % (len(SECTIONS), len(rings)))
for s in SECTIONS:
    print('  %-12s %s  %s' % (s, newest[s][1]['date'], newest[s][1]['page']))
