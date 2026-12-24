#!/usr/bin/env python3
"""Fetch every page from the host and compare its «الأخبار باختصار» drawer with the canonical one.

A count of pages pushed is a claim. This is the fact: it reads the served HTML of every page
and prints the pages whose drawer block differs from index.html's, or which carry no drawer.

    python3 .build/sweep_drawer.py            # list every page still on an older drawer
    python3 .build/sweep_drawer.py --quiet    # exit 1 with just the count

24 Dec 2026: written after a 389-page drawer push, so the end of a push is a sweep rather than
a number. Allow a minute or two after the last commit: GitHub Pages serves the old file until
the deploy finishes, which looks exactly like a failed upload.
"""
import concurrent.futures as cf
import re
import sys
import urllib.request

HOST = 'https://mawja7.com/'
DRAWER = re.compile(r'<div class="briefp" id="briefp">(.*?)</div>', re.S)
QUIET = '--quiet' in sys.argv
# pages that carry no footer drawer by design
EXPECTED = {'offline.html', 'radio.html'}


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'med7-drawer-sweep/1'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf8', 'replace')


def drawer(html):
    m = DRAWER.search(html)
    return m.group(1) if m else None


def main():
    pages = re.findall(r'<loc>https://mawja7\.com/([^<]+)</loc>', get(HOST + 'sitemap.xml'))
    pages = [p for p in pages if p.endswith('.html')]
    canon = drawer(get(HOST + 'index.html'))
    if canon is None:
        print('FAIL: index.html serves no drawer; nothing to compare against')
        return 1
    bad, missing = [], []
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(get, HOST + p): p for p in pages}
        for f in cf.as_completed(futs):
            p = futs[f]
            try:
                d = drawer(f.result())
            except Exception as e:
                missing.append('%s (%s)' % (p, e))
                continue
            if d is None:
                if p not in EXPECTED:
                    missing.append(p)
            elif d != canon:
                bad.append(p)
    if not QUIET:
        print('sweep: %d page(s) in the sitemap, canonical drawer %d bytes'
              % (len(pages), len(canon)))
        for p in sorted(bad):
            print('OLD DRAWER  ' + p)
        for p in sorted(missing):
            print('NO DRAWER   ' + p)
    print('sweep: %d page(s) on an older drawer, %d with no drawer, of %d'
          % (len(bad), len(missing), len(pages)))
    return 1 if (bad or missing) else 0


if __name__ == '__main__':
    sys.exit(main())
