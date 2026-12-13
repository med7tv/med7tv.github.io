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

from concurrent.futures import ThreadPoolExecutor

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


BASE = 'https://mawja7.com/'
UA = {'User-Agent': 'Mozilla/5.0 (med7 link check)'}


def _status(url):
    import urllib.request, urllib.error
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return 'ERR %s' % type(e).__name__


def _get(url):
    import urllib.request
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode('utf8', 'ignore')
    except Exception:
        return ''


def live_check():
    """Ask the live host for every internal target the live pages link to.

    A page can be right on disk and still be served old, or link to a file removed
    after the last deploy; only the host itself settles that.
    """
    pages_live = pages()
    targets, where = set(), {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        fetched = dict(zip(pages_live, ex.map(lambda p: _get(BASE + p), pages_live)))
    for p in pages_live:
        html = fetched[p]
        if not html:
            targets.add(p)
            where.setdefault(p, set()).add('<page did not load>')
            continue
        for href in set(re.findall(r'href="([^"#:]+\.html)(?:#[^"]*)?"', html)):
            targets.add(href)
            where.setdefault(href, set()).add(p)
    with ThreadPoolExecutor(max_workers=8) as ex:
        codes = dict(zip(sorted(targets), ex.map(lambda t: _status(BASE + t), sorted(targets))))
    bad = {t: c for t, c in codes.items() if c != 200}
    if bad:
        for t, c in sorted(bad.items()):
            print('LIVE FAIL %s -> %s (linked from %s)' % (t, c, ', '.join(sorted(where.get(t, []))[:3])))
        print('%d live link(s) failing across %d page(s)' % (len(bad), len(pages_live)))
        return 1
    print('live links ok: %d targets answer 200 across %d live pages' % (len(targets), len(pages_live)))
    return 0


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
    if '--live' in sys.argv:
        sys.exit(live_check())
    sys.exit(main())
