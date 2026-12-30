#!/usr/bin/env python3
"""Refuse a page whose figure and its data file disagree.

Main, 25 Dec 2026: an alt is only true if someone looked, and one alt string cannot serve two
pictures. build_article writes the card's alt from the same d['alt'] the figure uses, so a card
and a figure only stay honest together while they show the same file. When a data file's image is
swapped and the page is not rebuilt, the two records drift; when the page is rebuilt and the alt
is not rewritten, the page shows a picture nobody described.

This check reads both records and names every disagreement. Read-only; exit 1 while any remain.
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
FIG = re.compile(r'<div class="ph[^>]*><img src="([^"]*)" alt="([^"]*)"')
bad = 0
for path in sorted(glob.glob(HERE + '/articles/*.json')):
    slug = os.path.basename(path)[:-5]
    page = SITE + slug + '.html'
    if not os.path.exists(page):
        continue
    try:
        d = json.load(open(path, encoding='utf8'))
    except Exception as e:
        print('FAIL data: %s unreadable (%s)' % (slug, e)); bad += 1; continue
    img = (d.get('image') or {}).get('url') or ''
    alt = (d.get('alt') or '').strip()
    if not img:
        continue
    html = open(page, encoding='utf8').read()
    m = FIG.search(html)
    if not m:
        print('FAIL figure: %s page has no figure but the data file has %s' % (slug, img.split('/')[-1])); bad += 1; continue
    pimg, palt = m.group(1), m.group(2).strip()
    if pimg.split('/')[-1] != img.split('/')[-1]:
        # main, 26 Dec 2026: the article figure asks for the 1200px variant while the data file
        # keeps the base frame as the source, so <name>p.jpg on the page for <name>.jpg in the
        # record is the rule working. main, 30 Dec 2026: teach the guard that class and leave
        # every other disagreement red — a guard that is red for a reason nobody acts on hides
        # the next real fault behind a number everybody already expects to see.
        _p, _d = pimg.split('/')[-1], img.split('/')[-1]
        if not (_p.endswith('p.jpg') and re.sub(r'p\.jpg$', '.jpg', _p) == _d):
            print('FAIL image: %s page shows %s, data file says %s' % (slug, _p, _d)); bad += 1
    if palt != alt:
        print('FAIL alt: %s page says %r, data file says %r' % (slug, palt[:40], alt[:40])); bad += 1
if bad:
    print('page-vs-data: FAILED, %d disagreement(s)' % bad)
    sys.exit(1)
print('page-vs-data: ok, every page shows the picture and the words its data file records')
