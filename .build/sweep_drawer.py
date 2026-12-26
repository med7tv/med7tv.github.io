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
import urllib.error
import urllib.request

HOST = 'https://mawja7.com/'
DRAWER = re.compile(r'<div class="briefp" id="briefp">(.*?)</div>', re.S)
QUIET = '--quiet' in sys.argv
# pages that carry no footer drawer by design
EXPECTED = {'offline.html', 'radio.html'}


def fetch(url):
    """Return (status, body). A page is only a page when the host says 200.

    26 Dec: a name that answers with the 404 page was counted as a page carrying no
    drawer, so a phantom stayed on the sweep list all evening. The status is part of
    the evidence now, and every stale line prints the code it actually got."""
    req = urllib.request.Request(url, headers={'User-Agent': 'med7-drawer-sweep/1',
                                               'Cache-Control': 'no-cache'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.getcode(), r.read().decode('utf8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf8', 'replace')


def drawer(html):
    m = DRAWER.search(html)
    return m.group(1) if m else None


def main():
    sm_status, sm_body = fetch(HOST + 'sitemap.xml')
    if sm_status != 200:
        print('FAIL: sitemap.xml answered HTTP %d; nothing to sweep' % sm_status)
        return 1
    pages = re.findall(r'<loc>https://mawja7\.com/([^<]+)</loc>', sm_body)
    pages = [p for p in pages if p.endswith('.html')]
    canon_status, canon_body = fetch(HOST + 'index.html')
    canon = drawer(canon_body) if canon_status == 200 else None
    if canon is None:
        print('FAIL: index.html serves no drawer; nothing to compare against')
        return 1
    bad, missing, notpage = [], [], []
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(fetch, HOST + p): p for p in pages}
        for f in cf.as_completed(futs):
            p = futs[f]
            try:
                status, body = f.result()
            except Exception as e:
                notpage.append('%s (no answer: %s)' % (p, e))
                continue
            if status != 200:
                notpage.append('%s (HTTP %d)' % (p, status))
                continue
            d = drawer(body)
            if d is None:
                if p not in EXPECTED:
                    missing.append(p)
            elif d != canon:
                bad.append((p, status))
    if not QUIET:
        print('sweep: %d page(s) in the sitemap, canonical drawer %d bytes'
              % (len(pages), len(canon)))
        for p, st in sorted(bad):
            print('OLD DRAWER  %s  (HTTP %d)' % (p, st))
        for p in sorted(missing):
            print('NO DRAWER   ' + p)
        for p in sorted(notpage):
            print('NOT A PAGE  ' + p)
    print('sweep: %d page(s) on an older drawer, %d with no drawer, %d not a page, of %d'
          % (len(bad), len(missing), len(notpage), len(pages)))
    return 1 if (bad or missing or notpage) else 0


if __name__ == '__main__':
    sys.exit(main())
