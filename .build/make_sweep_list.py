#!/usr/bin/env python3
"""Write the drawer sweep list from the SERVED site, not from a stored list.

Twice on 26 Dec a page fell outside the sweep because the list was hand-built: first the
reader-facing pages, then search.html and 404.html. The set here is every page this
checkout publishes (local *.html), each compared against the served canonical drawer,
so a page that exists in the tree cannot be missing from the sweep by construction.

    python3 .build/make_sweep_list.py [outfile]      default /tmp/drawer_a.txt
    python3 .build/make_sweep_list.py --print        list to stdout, write nothing

Exit 0 always: this writes a list, it does not judge. sweep_drawer.py is what says zero.
"""
import concurrent.futures as cf
import glob
import os
import re
import sys
import urllib.error
import urllib.request

HOST = 'https://mawja7.com/'
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
DRAWER = re.compile(r'<div class="briefp" id="briefp">(.*?)</div>', re.S)
EXPECTED = {'offline.html', 'radio.html'}          # no footer drawer by design
args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = args[0] if args else '/tmp/drawer_a.txt'
TO_STDOUT = '--print' in sys.argv


def fetch(url):
    """Return (status, body). A page is only a page when the host says 200.

    26 Dec: a name that answers with the 404 page was listed as stale, so a phantom
    survived the evening. Non-200 responses are reported as not-a-page, never as stale."""
    req = urllib.request.Request(url, headers={'User-Agent': 'med7-sweep-list/1',
                                               'Cache-Control': 'no-cache'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.getcode(), r.read().decode('utf8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf8', 'replace')


def drawer(html):
    m = DRAWER.search(html)
    return m.group(1) if m else None


pages = sorted(os.path.basename(p) for p in glob.glob(SITE + '*.html'))
# The canonical drawer is the one OUR index.html carries, not the served copy: a stale
# cached index made every other page look wrong on 26 Dec (index served without the newest
# story while the rest of the site had it). The question this answers is "is the page on
# the drawer we publish", and the tree is the only honest source for that.
canon = drawer(open(SITE + 'index.html', encoding='utf8').read())
if canon is None:
    print('FAIL: index.html serves no drawer; nothing to compare against')
    sys.exit(1)

stale, missing_page = [], []
with cf.ThreadPoolExecutor(max_workers=12) as ex:
    futs = {ex.submit(fetch, HOST + p + '?cb=%d' % os.getpid()): p for p in pages}
    for f in cf.as_completed(futs):
        p = futs[f]
        try:
            status, body = f.result()
        except Exception:
            missing_page.append('%s (no answer)' % p)   # not published, not ours to sweep
            continue
        if status != 200:
            missing_page.append('%s (HTTP %d)' % (p, status))
            continue
        d = drawer(body)
        if d is None:
            if p not in EXPECTED:
                stale.append((p, status))
        elif d != canon:
            stale.append((p, status))

stale.sort()
if TO_STDOUT:
    for p, st in stale:
        print('%s\tHTTP %d' % (p, st))
else:
    open(OUT, 'w', encoding='utf8').write(''.join(p + '\n' for p, st in stale))
    for p, st in stale:
        print('STALE  %s  (HTTP %d)' % (p, st))
    print('sweep list: %d page(s) on the served site still on an older drawer, written to %s'
          % (len(stale), OUT))
    for m in sorted(missing_page):
        print('NOT A PAGE  ' + m)
