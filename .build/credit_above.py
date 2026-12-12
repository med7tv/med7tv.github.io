#!/usr/bin/env python3
"""Put the image credit above the image on every article.

Usage:
    python3 .build/credit_above.py          # move captions that sit below their image
    python3 .build/credit_above.py --count  # report only, change nothing
The caption text is left exactly as it is; only its position changes.
"""
import re, sys, glob

ART = re.compile(r'^(tan|pol|eco|sport|cul|world|health|soc|tech|live)-')
count = '--count' in sys.argv
above = below = none = 0
moved = []
for f in sorted(glob.glob('*.html')):
    if not ART.match(f):
        continue
    s = open(f, encoding='utf8').read()
    m = re.search(r'<figure class="fig">(.*?)</figure>', s, re.S)
    if not m:
        none += 1
        continue
    inner = m.group(1)
    fc = re.search(r'<figcaption>.*?</figcaption>', inner, re.S)
    if not fc:
        none += 1
        continue
    if inner.find('<figcaption') < inner.find('<img'):
        above += 1
        continue
    below += 1
    if count:
        continue
    rest = inner[:fc.start()] + inner[fc.end():]
    s = s[:m.start()] + '<figure class="fig">' + fc.group(0) + rest + '</figure>' + s[m.end():]
    open(f, 'w', encoding='utf8').write(s)
    moved.append(f)
print('articles with credit above:', above, '| below:', below, '| no figure:', none, '| moved now:', len(moved))
