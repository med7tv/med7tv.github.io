#!/usr/bin/env python3
"""Keep the style.css / app.js version parameter the same on every page.

Usage:
    python3 version_sweep.py            # report; exit 1 if pages disagree
    python3 version_sweep.py 80 70      # rewrite every page to style 80, app 70

Every page loads the same two files, so the parameter is only a cache key, but
a page left on an old key serves a stale stylesheet to a returning reader.
"""
import re, sys, glob, os

SITE = os.environ.get('MED7_SITE', '.') + '/'
ASSETS = ('style.css', 'app.js')

pages = sorted(glob.glob(SITE + '*.html'))
found = {a: {} for a in ASSETS}
for p in pages:
    s = open(p, encoding='utf8').read()
    for a in ASSETS:
        for v in set(re.findall(re.escape(a) + r'\?v=(\d+)', s)):
            found[a].setdefault(v, []).append(os.path.basename(p))

bad = False
for a in ASSETS:
    print(a, {v: len(f) for v, f in sorted(found[a].items())})
    if len(found[a]) > 1:
        bad = True
        for v, files in sorted(found[a].items()):
            print('   v' + v, len(files), 'pages, e.g.', files[:3])

if len(sys.argv) == 1:
    print('pages', len(pages), '| in agreement' if not bad else '| PAGES DISAGREE')
    sys.exit(1 if bad else 0)

want = dict(zip(ASSETS, sys.argv[1:3]))
changed = 0
for p in pages:
    s = open(p, encoding='utf8').read()
    new = s
    for a, v in want.items():
        new = re.sub(re.escape(a) + r'\?v=\d+', f'{a}?v={v}', new)
    if new != s:
        open(p, 'w', encoding='utf8').write(new)
        changed += 1
print('rewrote', changed, 'of', len(pages), 'pages to', want)
