#!/usr/bin/env python3
"""Prove the homepage carries the newest news, not a day that has aged out.

The original rule (17 December) was: every story dated the newest date in
.build/articles/ must be referenced somewhere on the homepage, because two society
stories that day reached rows.json and no part of the homepage and a reader could not
see them at all.

24 December 2026: the guard still read .build/articles/*.json. That directory stops at
21 دجنبر and its rows carry a "date" key the story JSONs written since do not, so the
guard kept grading the homepage against a three-day-old day and failed on stories that
had legitimately aged out behind newer news. Main's ruling: a guard that fails on a
story which simply aged out is worse than no guard.

The rule now, read from the pages themselves the way gen_brief reads them:
  - the three newest published stories must each be referenced somewhere on the homepage
    (hero, strip, band, blocks or cards). A story that has aged out is not graded.
  - the hero must be one of those three. A homepage leading with a story older than the
    third newest published story is stale and fails.
Nothing older than the third newest is graded at all.

Usage:
    python3 .build/check_home_registry.py [--home index.html]
"""
import rows_registry
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
          'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']
LIST_PAGES = {'index.html', 'brief.html', 'audio.html', 'radio.html', 'credits.html',
              'published.html', 'search.html'}

ap = argparse.ArgumentParser()
ap.add_argument('--home', default=SITE + 'index.html')
args = ap.parse_args()

stories = []
for f in os.listdir(SITE):
    if not f.endswith('.html') or f in LIST_PAGES:
        continue
    try:
        t = open(SITE + f, encoding='utf8').read()
    except OSError:
        continue
    if 'class="isart"' not in t:
        continue
    m = re.search(r'<div class="dates"><b>نُشر:</b>\s*(\d{1,2})\s+(\S+)\s+(\d{4})', t)
    if not m or m.group(2) not in MONTHS:
        continue
    iso = '%04d-%02d-%02d' % (int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1)))
    stories.append((iso, f))

if not stories:
    print('home registry ok: no dated article pages to check')
    sys.exit(0)

stories.sort(key=lambda s: (s[0], s[1]), reverse=True)
newest3 = stories[:3]

try:
    home = open(args.home, encoding='utf8').read()
except OSError:
    print('home registry FAIL: cannot read the homepage at %s' % args.home)
    sys.exit(1)

missing = [u for _, u in newest3 if u not in home]
if missing:
    print('home registry FAIL: %d of the 3 newest stories are nowhere on the homepage:' % len(missing))
    for u in missing:
        print('  -', u)
    sys.exit(1)

hero = re.search(r'<div class="hlayer[^"]*"[^>]*>\s*<div class="wrap hc">\s*<a href="([^"]+)"', home)
if not hero:
    hero = re.search(r'class="hlayer[^"]*"[^>]*>.*?<a href="([^"]+)"', home, re.S)
hero_u = hero.group(1) if hero else None
hero_iso = dict((u, d) for d, u in stories).get(hero_u)
oldest_allowed = newest3[-1][0]
if hero_u is None:
    print('home registry FAIL: the homepage has no hero slide')
    sys.exit(1)
if hero_iso is None:
    print('home registry FAIL: the hero links to %s, which is not a dated article page' % hero_u)
    sys.exit(1)
if hero_iso < oldest_allowed:
    print('home registry FAIL: the hero leads with %s dated %s; the three newest stories are '
          'dated %s, %s and %s, so the homepage is stale'
          % (hero_u, hero_iso, newest3[0][0], newest3[1][0], newest3[2][0]))
    sys.exit(1)

print('home registry ok: hero %s (%s); all three newest stories on the homepage '
      '(%s, %s, %s)' % (hero_u, hero_iso, newest3[0][1], newest3[1][1], newest3[2][1]))
