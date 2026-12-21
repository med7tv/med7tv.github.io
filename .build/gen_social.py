#!/usr/bin/env python3
"""Put the Mawja7 WhatsApp channel in the two places Drissi asked for, and nowhere else.

21 Dec 2026 (main, from Drissi): the channel https://whatsapp.com/channel/0029VbEjUf4Fsn0pHCud3t0r
is the real one. It goes in the footer as a social link labelled «واتساب» opening in a new
tab, and at the end of every article as one line «تابعونا على واتساب» inside the share
block, same styling as the rest of it. No banner, no popup, no floating button.

    python3 .build/gen_social.py          # write
    python3 .build/gen_social.py --check  # report only, exit 1 when a page is missing it

Idempotent: a page that already carries the link is left alone, so this can run after any
build without stacking copies.
"""
import glob
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
CHANNEL = 'https://whatsapp.com/channel/0029VbEjUf4Fsn0pHCud3t0r'

FOOT = ('<b class="mt">تابعونا</b>'
        '<a class="socwa" href="%s" target="_blank" rel="noopener">واتساب</a>' % CHANNEL)
FOOT_ANCHOR = '<b class="mt">التطبيقات</b><span>قريباً</span>'

FOLLOW = ('<p class="follow" dir="auto"><a class="wa" href="%s" target="_blank" '
          'rel="noopener">تابعونا على واتساب</a></p>' % CHANNEL)

CHECK = '--check' in sys.argv
STRIP = '--strip' in sys.argv


def footer(s):
    """The social row goes in the footer's last column, after the apps line."""
    if 'class="socwa"' in s:
        return s, 'had it'
    if FOOT_ANCHOR not in s:
        return s, 'no footer anchor'
    return s.replace(FOOT_ANCHOR, FOOT_ANCHOR + FOOT, 1), 'footer'


def article(s):
    """The follow line ends the article, just before the «قد يهمك» cards."""
    if 'class="follow"' in s:
        return s, 'had it'
    if '<div class="rel">' not in s:
        return s, 'not an article'
    return s.replace('<div class="rel">', FOLLOW + '<div class="rel">', 1), 'article'


if STRIP:
    # Undo both insertions exactly, so the tree can go back to a stories-only batch when
    # the account refuses the big one. style.css is tracked, so its CSS comes back with
    # `git checkout -- style.css`.
    n = 0
    for path in sorted(glob.glob(SITE + '*.html')):
        s = open(path, encoding='utf8').read()
        t = s.replace(FOOT, '').replace(FOLLOW, '')
        if t != s:
            open(path, 'w', encoding='utf8').write(t)
            n += 1
    print('strip: %d page(s) cleaned' % n)
    sys.exit(0)

written = foot = art = 0
missing = []
for path in sorted(glob.glob(SITE + '*.html')):
    s = open(path, encoding='utf8').read()
    before = s
    s, f = footer(s)
    s, a = article(s)
    if s != before:
        written += 1
        foot += f == 'footer'
        art += a == 'article'
        if not CHECK:
            open(path, 'w', encoding='utf8').write(s)
    elif CHANNEL not in s and os.path.basename(path) != 'offline.html':
        missing.append(os.path.basename(path))

print('%s: %d page(s) changed (%d footer, %d article)'
      % ('check' if CHECK else 'write', written, foot, art))
if missing:
    print('%d page(s) carry neither the footer link nor the follow line: %s'
          % (len(missing), ', '.join(missing[:6])))
    sys.exit(1)
