#!/usr/bin/env python3
"""Check that every internal page link on the site resolves to a file that exists.

Usage:
    python3 .build/check_links.py

Walks the main pages and every article page, collects the local `.html` targets they link
to (ignoring `#anchors`, external URLs and mailto), and names the ones with no file. The
daily check runs it before anything else: a dead link is the kind of thing a reader finds
before we do.
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'

MAIN = ['index.html', 'brief.html', 'video.html', 'about.html', 'audio.html', 'radio.html',
        'search.html', 'published.html', 'tangier.html', 'politics.html', 'economy.html',
        'sports.html', 'culture.html', 'world.html', 'society.html', 'health.html', 'tech.html']


def pages():
    out = [p for p in MAIN if os.path.exists(SITE + p)]
    for f in glob.glob(SITE + '*.html'):
        u = os.path.basename(f)
        if u in out:
            continue
        if '<b>نُشر:</b>' in open(f, encoding='utf8').read():
            out.append(u)
    return out


def main():
    broken = {}
    for p in pages():
        s = open(SITE + p, encoding='utf8').read()
        for href in set(re.findall(r'href="([^"#:]+\.html)(?:#[^"]*)?"', s)):
            if not os.path.exists(SITE + href):
                broken.setdefault(href, set()).add(p)
    if broken:
        for href, where in sorted(broken.items()):
            print('FAIL %s is linked from %s' % (href, ', '.join(sorted(where)[:4])))
        print('%d dead link(s)' % len(broken))
        return 1
    print('links ok: every internal .html link resolves (%d pages checked)' % len(pages()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
