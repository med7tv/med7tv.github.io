#!/usr/bin/env python3
"""Refresh the «قد يهمك» block on every story page from one file.

The block used to be written into each page when that page was built, so a story
published today never appeared in the block of a story published last week: the
section's own pages renewed, the block inside the stories did not. Drissi, 15 Dec
2026: "when a news item lands it renews in its section".

Now the pages keep their static block as a fallback, and app.js replaces it from
related.js, which this script rewrites on every publish. Same markup, same classes.

Usage:
    python3 gen_related.py
"""
import json
import os

SITE = os.environ.get('MED7_SITE', '.') + '/'

SEC = {'tangier.html': 'c-tangier', 'politics.html': 'c-politics',
       'economy.html': 'c-economy', 'sports.html': 'c-sports',
       'culture.html': 'c-culture', 'world.html': 'c-world',
       'society.html': 'c-society', 'health.html': 'c-health',
       'tech.html': 'c-tech'}
NAME = {'c-tangier': 'طنجة', 'c-politics': 'سياسة', 'c-economy': 'اقتصاد',
        'c-sports': 'رياضة', 'c-culture': 'ثقافة وفن', 'c-world': 'حول العالم',
        'c-society': 'مجتمع', 'c-health': 'صحة', 'c-tech': 'علوم وتكنولوجيا'}
KEEP = 12

rows = json.load(open(SITE + '.build/rows.json', encoding='utf8'))
clips = {c['u']: c for c in json.load(open(SITE + '.build/clips.json', encoding='utf8'))}
imgs = {r['u']: r.get('img', '') for r in rows['rows'].values()}

out = {}
missing = 0
for page, cls in SEC.items():
    sec = rows['sections'].get(page) or {}
    items = []
    for u in sec.get('order', [])[:KEEP]:
        c = clips.get(u)
        if not c:
            missing += 1
            continue
        items.append({'u': u, 't': c['t'], 'd': c['d'],
                      'img': imgs.get(u, ''), 'cls': cls, 'k': NAME[cls]})
    out[page] = items

# A block nobody can refresh is a frozen block. Every page that carries «قد يهمك» must
# also load app.js, which is what pulls related.js in; if one does not, the build stops.
import glob
bare = []
for p in sorted(glob.glob(SITE + '*.html')):
    s = open(p, encoding='utf8').read()
    if 'class="rel"' in s and 'app.js' not in s:
        bare.append(os.path.basename(p))
if bare:
    print('FAIL %d page(s) carry the related block without app.js, so it can never refresh: %s'
          % (len(bare), ', '.join(bare[:5])))
    raise SystemExit(1)
for page, items in out.items():
    if len(items) < 3:
        print('FAIL %s has only %d story(ies) to fill the block with' % (page, len(items)))
        raise SystemExit(1)

js = 'window.MED7_REL=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
open(SITE + 'related.js', 'w', encoding='utf8').write(js)
print('related.js: %d bytes, %d items over %d sections%s'
      % (len(js), sum(len(v) for v in out.values()), len(out),
         (', %d story page(s) had no clip row and are left out' % missing) if missing else ''))
