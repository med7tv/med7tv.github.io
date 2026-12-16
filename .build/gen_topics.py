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
        im = im.crop((left, top, left + side, top + side)).resize((CIRCLE_PX, CIRCLE_PX), Image.LANCZOS)
        im.save(SITE + out, 'JPEG', quality=78, optimize=True, progressive=True)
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

stories = [x for x in (story(p) for p in pages) if x and x['section'] in SECTIONS]
newest = {}
for x in stories:
    key = (x['date'], clips.get(x['page'], 0), rank.get(x['page'], 0))
    if x['section'] not in newest or key > newest[x['section']][0]:
        newest[x['section']] = (key, x)

missing = [s for s in SECTIONS if s not in newest]
if missing:
    print('FAIL: no story at all for %s' % ', '.join(missing))
    sys.exit(1)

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
if MODE == 'check':
    print('strip is %s' % ('current' if m.group(2) == block else 'STALE'))
    sys.exit(0 if m.group(2) == block else 1)

if m.group(2) != block:
    open(SITE + 'index.html', 'w', encoding='utf8').write(cur[:m.start(2)] + block + cur[m.end(2):])
    print('strip rewritten: %d circles' % len(SECTIONS))
else:
    print('strip already current: %d circles' % len(SECTIONS))
for s in SECTIONS:
    print('  %-12s %s  %s' % (s, newest[s][1]['date'], newest[s][1]['page']))
