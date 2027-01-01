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


ALL_CHIP = re.compile(r'<span class="cred">(?:(?!</span>).)*?</span>', re.S)


def main(argv):
    """Retired as a writer: a page carries no credit chip under a picture any more.

    Drissi, 1 Jan 2027 (01:05), relayed by main at 01:06: no credit text under any picture, on
    any page - not the chip, not the author, not the licence, not a deed link. The chip this
    script used to add is exactly that text, so the script now only takes chips out, and it is
    idempotent: a page with no chip is not rewritten.

    deed() is still imported from here by gen_credits.py, which links each row's licence to its
    deed on credits.html. That page is where the attribution lives now, and the licence
    obligation is met there rather than under the picture.
    """
    check = '--check' in argv
    n = 0
    for path in sorted(glob.glob(SITE + '*.html')):
        if os.path.basename(path) == 'credits.html':
            continue
        s0 = open(path, encoding='utf8').read()
        s1 = ALL_CHIP.sub('', s0)
        if s1 != s0:
            n += 1
            if not check:
                open(path, 'w', encoding='utf8').write(s1)
    print('credit chips %s: %d page(s)' % ('still present in' if check else 'stripped from', n))
    return 1 if (check and n) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
