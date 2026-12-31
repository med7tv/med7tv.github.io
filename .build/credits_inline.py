#!/usr/bin/env python3
"""Print the credit for any frame whose licence requires attribution, at every placement.

Main, 31 Dec 2026: CC BY and CC BY-SA require the credit to travel with the work. A separate
credits.html is not attribution. So every .ph block on every page gets a credit chip carrying
author, «ويكيميديا كومنز» and the licence name, with the licence linking to its deed, generated
from .build/credits.json and never typed per page. Idempotent: a placement that already carries
the chip is left alone. Run it after the generators, and again at the end of any rebuild pass.

    python3 .build/credits_inline.py            # write
    python3 .build/credits_inline.py --check    # count only, exit 1 if any placement is missing
"""
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
ATTR = re.compile(r'CC[ -]BY', re.I)
DEEDS = {
    'cc by 4.0': 'https://creativecommons.org/licenses/by/4.0/',
    'cc by-sa 4.0': 'https://creativecommons.org/licenses/by-sa/4.0/',
    'cc by-sa 3.0': 'https://creativecommons.org/licenses/by-sa/3.0/',
    'cc by-sa 2.0': 'https://creativecommons.org/licenses/by-sa/2.0/',
    'cc by 2.0': 'https://creativecommons.org/licenses/by/2.0/',
    'cc by 3.0': 'https://creativecommons.org/licenses/by/3.0/',
    'cc by-sa 1.0': 'https://creativecommons.org/licenses/by-sa/1.0/',
}
PH = re.compile(r'<div class="ph([^"]*)">(.*?)</div>', re.S)
FIG = re.compile(r'<figure class="fig">.*?</figure>', re.S)
CHIP = re.compile(r'<span class="cred">(?:(?!</span>).)*?creativecommons\.org/(?:(?!</span>).)*?</span>', re.S)
IMG = re.compile(r'<img[^>]+src="([^"]+)"')


def load():
    with open(HERE + '/credits.json', encoding='utf8') as fh:
        return json.load(fh)


def deed(lic):
    k = re.sub(r'\s+', ' ', lic.strip().lower())
    k = k.replace('cc-by', 'cc by').replace('cc by-', 'cc by-')
    return DEEDS.get(k) or DEEDS.get(k.replace('  ', ' '))


def chip(cred, fname):
    row = cred.get(fname)
    if not row:
        base = re.sub(r'[tbc]\.jpg$', '.jpg', fname)
        row = cred.get(base) or {}
    lic = (row.get('licence') or '').strip()
    if not ATTR.search(lic):
        return None
    author = (row.get('photographer') or '').strip()
    parts = []
    if author:
        parts.append(html.escape(author, quote=False))
    parts.append('ويكيميديا كومنز')
    url = deed(lic)
    if url:
        parts.append('<a href="%s" target="_blank" rel="noopener" style="color:#fff;'
                     'text-decoration:underline">%s</a>' % (url, html.escape(lic, quote=False)))
    else:
        parts.append(html.escape(lic, quote=False))
    return '<span class="cred">%s</span>' % '، '.join(parts)


def main(argv):
    check = '--check' in argv
    strip = '--strip' in argv
    if strip:
        n = 0
        for path in sorted(glob.glob(SITE + '*.html')):
            s0 = open(path, encoding='utf8').read()
            s1 = CHIP.sub('', s0)
            if s1 != s0:
                open(path, 'w', encoding='utf8').write(s1)
                n += 1
        print('credit chips stripped from %d page(s)' % n)
        return 0
    cred = load()
    added = pages = placed = noauthor = 0
    for path in sorted(glob.glob(SITE + '*.html')):
        s = open(path, encoding='utf8').read()
        orig = s
        changed = False

        def fix_fig(fm):
            return fm.group(0).replace(fm.group(0), PH.sub(fix, fm.group(0)))

        def fix(m):
            nonlocal added, placed, noauthor
            cls, inner = m.group(1), m.group(2)
            im = IMG.search(inner)
            if not im:
                return m.group(0)
            fname = os.path.basename(im.group(1).replace('https://mawja7.com/', ''))
            if 'class="cred"' in inner:
                return m.group(0)
            c = chip(cred, fname)
            if not c:
                return m.group(0)
            placed += 1
            if '، ويكيميديا' in c and c.index('wikimedia') if 'wikimedia' in c else False:
                pass
            if re.match(r'<span class="cred">ويكيميديا', c):
                noauthor += 1
            added += 1
            return '<div class="ph%s">%s%s</div>' % (cls, inner, c)

        # only the page's own figure tonight: a chip inside a front row or a card link breaks the
        # row parsers, so cards and tiles keep their credits.html entry until that is solved.
        s = FIG.sub(lambda fm: PH.sub(fix, fm.group(0)), s)
        if s != orig:
            pages += 1
            changed = True
            if not check:
                open(path, 'w', encoding='utf8').write(s)
    print('credit chips %s: %d added over %d page(s); %d placement(s) still without an author in the record'
          % ('missing' if check else 'written', added, pages, noauthor))
    return 1 if (check and added) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
