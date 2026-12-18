#!/usr/bin/env python3
"""Refresh the «قد يهمك» block and the «الأخبار باختصار» panel from one file.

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

import re

rows = json.load(open(SITE + '.build/rows.json', encoding='utf8'))
# the audio registry still feeds the «الأخبار باختصار» brief panel below; it no longer
# decides which stories the related block can show.
clips = {c['u']: c for c in json.load(open(SITE + '.build/clips.json', encoding='utf8'))}
imgs = {r['u']: r.get('img', '') for r in rows['rows'].values()}
deks = {r['u']: r.get('dek', '') for r in rows['rows'].values()}


def page_bits(u):
    """Title and date come from the article page itself, as they do in gen_rows.

    The block used to be fed from .build/clips.json, which only holds stories that have
    audio: a section whose recent stories had no clip starved, and the build stopped with
    'has only N story(ies) to fill the block with'. A related card is a picture with a
    caption; audio has nothing to do with it (18 Dec 2026)."""
    try:
        s = open(SITE + u, encoding='utf8').read()
    except OSError:
        return None
    h1 = re.search(r'<h1>(.*?)</h1>', s, re.S)
    dt = re.search(r'<b>نُشر:</b>\s*([^<·]*)', s)
    return {'t': re.sub(r'<[^>]+>', '', h1.group(1)).strip() if h1 else '',
            'd': dt.group(1).strip() if dt else ''}

out = {}
missing = 0
for page, cls in SEC.items():
    sec = rows['sections'].get(page) or {}
    items = []
    for u in sec.get('order', [])[:KEEP]:
        bits = page_bits(u)
        if not bits or not bits['t']:
            missing += 1
            continue
        if not imgs.get(u):
            # the related cards are pictures with a caption over them; a story with no
            # picture cannot be one of them
            continue
        items.append({'u': u, 't': bits['t'], 'd': bits['d'],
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
barebrief = []
for p in sorted(glob.glob(SITE + '*.html')):
    s = open(p, encoding='utf8').read()
    if 'id="briefp"' in s and 'app.js' not in s:
        barebrief.append(os.path.basename(p))
if barebrief:
    print('FAIL %d page(s) carry the brief panel without app.js, so it can never refresh: %s'
          % (len(barebrief), ', '.join(barebrief[:5])))
    raise SystemExit(1)
for page, items in out.items():
    if len(items) < 3:
        print('FAIL %s has only %d story(ies) to fill the block with' % (page, len(items)))
        raise SystemExit(1)

# The brief panel in the footer is written into every page when the page is built, so it
# showed the briefs of the day that page was made: 231 pages carried a 3 December panel
# while the site was publishing on 15 December. related.js is reloaded by every page on
# every visit, so the panel's items travel with it and one file keeps 265 pages current.
briefs = []
for c in sorted((c for c in clips.values() if not c.get('hidden')), key=lambda c: -c['n'])[:16]:
    briefs.append({'u': c['u'], 'd': c['d'], 't': c['t']})

FILLER = """
;(function(){var L=window.MED7_BRIEF||[];if(!L.length)return;
function fill(){var p=document.getElementById('briefp');if(!p)return;
Array.prototype.slice.call(p.querySelectorAll('a')).forEach(function(a){a.parentNode.removeChild(a)});
L.forEach(function(it){var a=document.createElement('a');a.href=it.u;
var s=document.createElement('small');s.textContent=it.d;a.appendChild(s);
a.appendChild(document.createTextNode(it.t));p.appendChild(a)});}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',fill);else fill();})();
"""

js = ('window.MED7_REL=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
      + 'window.MED7_BRIEF=' + json.dumps(briefs, ensure_ascii=False, separators=(',', ':')) + ';\n'
      + FILLER)
open(SITE + 'related.js', 'w', encoding='utf8').write(js)
print('related.js: %d bytes, %d items over %d sections, %d briefs%s'
      % (len(js), sum(len(v) for v in out.values()), len(out), len(briefs),
         (', %d story page(s) had no clip row and are left out' % missing) if missing else ''))
