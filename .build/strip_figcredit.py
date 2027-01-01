#!/usr/bin/env python3
"""No credit text under a picture, on any page (Drissi, 1 Jan 2027, 01:05; main 01:06).

The chip (span.cred), the deed link, «ويكيميديا كومنز», «رخصة CC BY-SA 4.0» and the older
«الصورة: <author>، ويكيميديا كومنز، رخصة ...» sentence inside a fignote all come off the
page. The attribution itself is not dropped: it lives in credits.html, which carries a
complete row for every CC frame (author, title, source, licence, deed).

Two shapes are removed, and nothing else:
  - every <span class="cred">...</span> anywhere in a page;
  - a credit sentence at the end of a fignote, from «الصورة:» or «تصوير:» to the end of the
    note. The description before it is left exactly as it was.

credits.html is never touched: it is the page the licence rests on.

    python3 .build/strip_figcredit.py --dry
    python3 .build/strip_figcredit.py
"""
import glob
import os
import re
import sys

DRY = '--dry' in sys.argv
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'

CHIP = re.compile(r'<span class="cred">(?:(?!</span>).)*?</span>', re.S)
NOTE = re.compile(r'(<p class="fignote"[^>]*>)(.*?)(</p>)', re.S)
CREDIT_TAIL = re.compile(r'\s*(?:الصورة|تصوير|Photo)\s*:.*$', re.S)


def clean_note(m):
    head, body, tail = m.group(1), m.group(2), m.group(3)
    if not CREDIT_TAIL.search(body):
        return m.group(0)
    fixed = CREDIT_TAIL.sub('', body).rstrip(' ،,؛')
    return head + fixed + tail


def main():
    chips = notes = pages = 0
    for path in sorted(glob.glob(SITE + '*.html')):
        name = os.path.basename(path)
        if name == 'credits.html':
            continue
        s0 = open(path, encoding='utf8').read()
        s1, n_chip = CHIP.subn('', s0)
        s2, n_note = NOTE.subn(clean_note, s1)
        changed = s2 != s0
        if changed:
            pages += 1
            chips += n_chip
            notes += n_note
            if not DRY:
                open(path, 'w', encoding='utf8').write(s2)
    print('%s: %d page(s), %d chip(s), %d fignote(s) rewritten'
          % ('dry run' if DRY else 'written', pages, chips, notes))
    return 0


if __name__ == '__main__':
    sys.exit(main())
