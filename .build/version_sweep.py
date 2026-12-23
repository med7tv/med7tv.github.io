#!/usr/bin/env python3
"""Keep the style.css / app.js version parameter the same on every page.

Usage:
    python3 version_sweep.py                  # report; exit 1 if pages disagree
    python3 version_sweep.py --check          # the same report, spelled out
    python3 version_sweep.py --dry-run 80 70  # say how many pages it would touch, write nothing
    python3 version_sweep.py 80 70            # rewrite every page to style 80, app 70

There is no --check mode that writes. On 23 Dec 2026 `version_sweep.py --check` was read as a
test and rewrote all 377 pages with `style.css?v=--check`. A check must never write; the
rewrite has to be asked for by giving the two numbers.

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

args = [a for a in sys.argv[1:] if a.strip()]
dry = '--dry-run' in args
args = [a for a in args if a != '--dry-run']

if not args or args[0] in ('--check', '-c'):
    print('pages', len(pages), '| in agreement' if not bad else '| PAGES DISAGREE')
    sys.exit(1 if bad else 0)

want = dict(zip(ASSETS, args[:2]))
if len(want) != len(ASSETS):
    print('usage: version_sweep.py [--dry-run|--check] [STYLE APP]')
    sys.exit(2)

would = 0
plan = []
for p in pages:
    s = open(p, encoding='utf8').read()
    new = s
    for a, v in want.items():
        new = re.sub(re.escape(a) + r'\?v=\d+', f'{a}?v={v}', new)
    if new != s:
        would += 1
        plan.append(os.path.basename(p))
        if not dry:
            open(p, 'w', encoding='utf8').write(new)

if dry:
    print('dry run: would rewrite %d of %d pages to %s; nothing written'
          % (would, len(pages), want))
    if plan:
        print('  ' + ', '.join(plan[:8]) + (' ...' if len(plan) > 8 else ''))
else:
    print('rewrote %d of %d pages to %s' % (would, len(pages), want))
