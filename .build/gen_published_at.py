#!/usr/bin/env python3
"""Record when each story actually went up, so a same-day lead is the newest story.

20 Dec 2026: publish_list.py ordered stories by date and then by file name, so within
one day the homepage lead was alphabetical: at 11:45 the 08:56 story was leading while
the 10:12 one was newer, and Drissi notices exactly that kind of thing.

The record is the page's own creation time in git: one `git log --diff-filter=A` over
the branch gives every page's first commit, in one pass. A page built a moment ago has
no commit yet, so it falls back to the file's own mtime, which is the build time.

  python3 .build/gen_published_at.py          # refresh the cache, print what it added
  python3 .build/gen_published_at.py --check  # report only

Writes .build/published_at.json: {"<page>": <unix seconds>}.
"""
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
CACHE = SITE + '.build/published_at.json'
CHECK = '--check' in sys.argv

cache = {}
if os.path.exists(CACHE):
    try:
        cache = json.load(open(CACHE, encoding='utf8'))
    except Exception:                                   # noqa: BLE001
        cache = {}

pages = []
for f in glob.glob(SITE + '*.html'):
    p = os.path.basename(f)
    try:
        s = open(f, encoding='utf8').read()
    except Exception:                                   # noqa: BLE001
        continue
    if '<b>نُشر:</b>' in s:                              # an article page
        pages.append(p)

missing = [p for p in pages if p not in cache]
added = {}
if missing:
    # one pass over the branch history: "C <ts>" then the files that commit added
    r = subprocess.run(['git', '-C', SITE, 'log', 'origin/main', '--diff-filter=A',
                        '--name-only', '--format=C %ct'], capture_output=True, text=True)
    stamp = None
    first = {}
    for line in r.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith('C '):
            stamp = int(line[2:])
        elif stamp is not None and line not in first:
            first[line] = stamp
    for p in missing:
        ts = first.get(p) or int(os.path.getmtime(SITE + p))
        added[p] = ts

cache.update(added)
if added:
    print('published_at: %d page(s) added, %d in the cache' % (len(added), len(cache)))
else:
    print('published_at: nothing new, %d page(s) in the cache' % len(cache))
if not CHECK:
    json.dump(cache, open(CACHE, 'w', encoding='utf8'), indent=0, sort_keys=True)
    print('written')
