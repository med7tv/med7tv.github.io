#!/usr/bin/env python3
"""Every published story must be in a section's rows or on that section's archive.

The publisher adds a story to sitemap.xml, idx.js and published.html at publish time, and
to rows.json, which is the only list the renewal engine reads. Eleven stories had landed in
the first three and not in rows.json: each one was a page a reader could reach only through
search or the sitemap, never through its section, and no homepage block could ever pick it.

29 Dec 2026: the section fronts are capped (28-50 stories each) and everything older moved
to a <section>-archive.html, so a story is listed when it is in a section order OR linked
from an archive page. The archive is checked too: it must be reachable from its own section
page and present in the sitemap, because an archive nobody can walk to is the same fault as
a story in no list.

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
bulletins = set()
for f in sorted(glob.glob(SITE + '*.html')):
    s = open(f, encoding='utf8').read()
    if '<b>نُشر:</b>' in s:
        name = os.path.basename(f)
        # 29 Dec 2026: a «دقيقة مع موجة 7» bulletin is a page with a date line but it is not a
        # section story - it renews from bulletin.html, not from a section order. It still has
        # to be reachable: in the sitemap and linked from the homepage or bulletin.html.
        (bulletins if name.startswith('bulletin-') else published).add(name)

norow = []
for page, spec in reg['sections'].items():
    for u in spec['order']:
        if not reg['rows'].get('%s|%s' % (page, u)):
            norow.append((page, u))

archived = set()
archive_pages = {}
for f in sorted(glob.glob(SITE + '*-archive*.html')):
    name = os.path.basename(f)
    t = open(f, encoding='utf8').read()
    links = set(re.findall(r'href="([a-z][a-z0-9-]*-[^"/]+?\.html)"', t))
    links = {u for u in links if u in published}
    archive_pages[name] = links
    archived |= links

adrift = sorted(published - inorder - archived)
ghosts = sorted(u for u in inorder if u not in published)
archive_only = sorted(archived - inorder)

# A bulletin has to be reachable too: in the sitemap, and linked from the homepage or the
# bulletin page. One that is in neither is a page only the address bar knows about.
unreachable = []
sitemap_text = open(SITE + 'sitemap.xml', encoding='utf8').read() if os.path.exists(SITE + 'sitemap.xml') else ''
index_text = open(SITE + 'index.html', encoding='utf8').read() if os.path.exists(SITE + 'index.html') else ''
bullet_text = open(SITE + 'bulletin.html', encoding='utf8').read() if os.path.exists(SITE + 'bulletin.html') else ''
for b in sorted(bulletins):
    if sitemap_text and b not in sitemap_text:
        unreachable.append('%s is not in sitemap.xml' % b)
    if b not in index_text and b not in bullet_text:
        unreachable.append('%s is linked from neither index.html nor bulletin.html' % b)

# An archive has to be reachable: linked from its own section page and listed in the sitemap.
sitemap = open(SITE + 'sitemap.xml', encoding='utf8').read() if os.path.exists(SITE + 'sitemap.xml') else ''
for name in archive_pages:
    section = name.replace('-archive.html', '.html')
    if os.path.exists(SITE + section):
        st = open(SITE + section, encoding='utf8').read()
        if name not in st:
            unreachable.append('%s is not linked from %s' % (name, section))
    if sitemap and name not in sitemap:
        unreachable.append('%s is not in sitemap.xml' % name)

if bulletins:
    print('note: %d bulletin page(s) sit outside the section lists and are reachable from the '
          'homepage and the sitemap' % len(bulletins))
if archive_only:
    print('note: %d published story(ies) are on an archive page rather than the section front'
          % len(archive_only))
if unreachable:
    print('FAIL %d archive or bulletin page(s) a reader cannot walk to:' % len(unreachable))
    for u in unreachable[:20]:
        print('   ', u)
if adrift:
    print('FAIL %d published story(ies) are in no section list and on no archive page, so no '
          'list can renew them:' % len(adrift))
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
if adrift or ghosts or norow or unreachable:
    print('the article pages are the truth; .build/rows.json has drifted from them')
    sys.exit(1)

print('registry ok: all %d published stories sit in a section list or on an archive page '
      '(%d on an archive), %d bulletin(s) are reachable, and every archive is linked from its '
      'section and in the sitemap'
      % (len(published), len(archive_only), len(bulletins)))
