#!/usr/bin/env python3
"""Every story of the newest day must be on the homepage, not only in its section rows.

check_registry.py covers rows.json: a story missing there can never reach its section.
This is the other half. On 17 December five stories went up: three reached the homepage
(hero, economy block, ticker) and the two picture-less society stories did not, because
they were added to rows.json and to no part of the homepage registry. A reader opening
mawja7.com could not see them at all.

The rule: every article dated the newest date in .build/articles/ must be referenced
somewhere in .build/home.json (hero, blocks, stories, tline or ticker). Older days drop
out of the rule by themselves, because the homepage is a window on the newest news.

Usage:
    python3 .build/check_home_registry.py            # exit 1 and name what is missing
    python3 .build/check_home_registry.py --home /tmp/home.json
"""
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'

ap = argparse.ArgumentParser()
ap.add_argument('--home', default=SITE + '.build/home.json')
args = ap.parse_args()

articles = []
for path in glob.glob(SITE + '.build/articles/*.json'):
    try:
        d = json.load(open(path, encoding='utf8'))
    except Exception:
        continue
    if d.get('date') and d.get('slug'):
        articles.append((d['date'], d['slug'] + '.html'))
if not articles:
    print('home registry ok: no dated article data to check')
    sys.exit(0)

newest = max(d for d, _ in articles)
today = sorted(u for d, u in articles if d == newest)

home = json.load(open(args.home, encoding='utf8'))


def strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)
    elif isinstance(o, str):
        yield o


seen = set()
for s in strings(home):
    for part in s.replace('"', ' ').replace('(', ' ').split():
        if part.endswith('.html'):
            seen.add(part.rsplit('/', 1)[-1])

missing = [u for u in today if u not in seen]
if missing:
    print('home registry FAIL: %d of %d stories dated %s are not on the homepage:' % (len(missing), len(today), newest))
    for u in missing:
        print('  -', u)
    sys.exit(1)

print('home registry ok: all %d stories dated %s are on the homepage' % (len(today), newest))
