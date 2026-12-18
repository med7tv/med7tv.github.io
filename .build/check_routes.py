#!/usr/bin/env python3
"""Every published story must be reachable by every route the site has.

18 Dec 2026: ten stories were live and answering 200 while being absent from their
section pages, sitemap.xml, idx.js and related.js. A reader could reach them only by
typing the address. This is the guard that refuses the next time that happens: the
count of article pages and the count of section-order entries must agree, and every
article page must be in the sitemap, in the search index and in a section list.

Usage:
    python3 .build/check_routes.py      # exit 1 and name what is unreachable
"""
import glob, json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
reg = json.load(open(SITE + '.build/rows.json', encoding='utf8'))

published = set()
for f in sorted(glob.glob(SITE + '*.html')):
    if '<b>نُشر:</b>' in open(f, encoding='utf8').read():
        published.add(os.path.basename(f))

orders = [u for spec in reg['sections'].values() for u in spec.get('order', [])]
inorder = set(orders)

sm = open(SITE + 'sitemap.xml', encoding='utf8').read()
locs = set(re.findall(r'<loc>https://mawja7\.com/([^<]*)</loc>', sm))

idx_raw = open(SITE + 'idx.js', encoding='utf8').read()
m = re.search(r'window\.IDX=(\[.*?\]);', idx_raw, re.S)
idx = {i['u'] for i in json.loads(m.group(1))} if m else set()

problems = []
if len(published) != len(inorder):
    problems.append('article pages %d, section-order entries %d (they must be equal)'
                    % (len(published), len(inorder)))
for u in sorted(published - inorder):
    problems.append('%s is a published page in no section list' % u)
for u in sorted(inorder - published):
    problems.append('%s is in a section list with no page' % u)
for u in sorted(published - locs):
    problems.append('%s is missing from sitemap.xml' % u)
for u in sorted(published - idx):
    problems.append('%s is missing from idx.js (site search cannot find it)' % u)

if problems:
    print('FAIL routes: %d problem(s)' % len(problems))
    for p in problems[:25]:
        print('   ', p)
    sys.exit(1)
print('routes ok: %d article pages, %d section entries, all in the sitemap and the search index'
      % (len(published), len(inorder)))
