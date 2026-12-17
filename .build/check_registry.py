#!/usr/bin/env python3
"""Every published story must be in a section's rows, or nothing will ever renew it.

The publisher adds a story to sitemap.xml, idx.js and published.html at publish time, and
to rows.json, which is the only list the renewal engine reads. Eleven stories had landed in
the first three and not in rows.json: each one was a page a reader could reach only through
search or the sitemap, never through its section, and no homepage block could ever pick it.

Usage:
    python3 .build/check_registry.py     # exit 1 and name the stories that are adrift
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'

reg = json.load(open(SITE + '.build/rows.json', encoding='utf8'))
inorder = set()
for page, spec in reg['sections'].items():
    inorder |= set(spec['order'])

published = set()
for f in sorted(glob.glob(SITE + '*.html')):
    s = open(f, encoding='utf8').read()
    if '<b>نُشر:</b>' in s:
        published.add(os.path.basename(f))

norow = []
for page, spec in reg['sections'].items():
    for u in spec['order']:
        if not reg['rows'].get('%s|%s' % (page, u)):
            norow.append((page, u))

adrift = sorted(published - inorder)
ghosts = sorted(u for u in inorder if u not in published)

if adrift:
    print('FAIL %d published story(ies) are in no section list, so no list can renew them:' % len(adrift))
    for u in adrift[:20]:
        print('   ', u)
if ghosts:
    print('FAIL %d section row(s) name a page that does not exist:' % len(ghosts))
    for u in ghosts[:20]:
        print('   ', u)
if norow:
    print('FAIL %d story(ies) sit in a section order with no row data, so the lead and the rows'
          ' cannot be drawn:' % len(norow))
    for page, u in norow[:20]:
        print('   %s %s' % (page, u))
if adrift or ghosts or norow:
    print('the article pages are the truth; .build/rows.json has drifted from them')
    sys.exit(1)

print('registry ok: all %d published stories sit in a section list' % len(published))
