#!/usr/bin/env python3
"""Put the «آخر تحديث» line on the two reader-facing index pages, last in the chain.

gen_fresh builds index.html and gen_brief builds brief.html, but other generators rewrite
both afterwards, so the line is applied here, at the end, by whoever runs the build.
On index.html the heading sits inside the hero slide's link, so the line goes just under
the hero section instead, where it reads as a page stamp and not as part of the slide.
Idempotent: it replaces the line it finds instead of adding a second one.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stamp

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'


def place(f, s):
    s = stamp.PAT.sub('', s, count=1)
    ln = stamp.line()
    if f == 'brief.html':
        m = re.search(r'</h1>', s)
        return s[:m.end()] + ln + s[m.end():] if m else s
    m = re.search(r'</section>', s)
    return s[:m.end()] + ln + s[m.end():] if m else s


for f in ('index.html', 'brief.html'):
    p = SITE + f
    s = open(p, encoding='utf8').read()
    t = place(f, s)
    if t != s:
        open(p, 'w', encoding='utf8').write(t)
        print('%s: line written (%s)' % (f, stamp.line()))
    else:
        print('%s: line already current' % f)
