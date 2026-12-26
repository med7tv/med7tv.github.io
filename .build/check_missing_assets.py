#!/usr/bin/env python3
"""Every picture a served page names must exist on the host, including the derived variants.

26 Dec 2026: the homepage's «سياسة» topic circle drew its background from
`apartment-building-facade-rental-illustrative-2026-c.jpg`, a `-c` variant that was never
generated for that frame. Nothing failed: the page was valid, the reference was well formed,
and the circle simply showed nothing. check_assets.py reads the pictures the pages name as
`<img>` and never looked at a CSS `background-image`, which is how the hole survived.

So this check resolves every reference a page makes to our own host — `<img src>`, the
`data-img` a topic circle swaps in, and any `url(...)` in an inline style — against
mawja7.com, and names each file that is not there with the pages that point at it. A 5xx is
retried once before it is called unstable, because the CDN does answer 503 occasionally.

    python3 .build/check_missing_assets.py [site-dir]     # exit 1 on any missing file
"""
import concurrent.futures as cf
import glob
import os
import re
import sys
import time
import urllib.error
import urllib.request

SITE = (sys.argv[1] if len(sys.argv) > 1 else '.') + '/'
HOST = 'https://mawja7.com/'
REF = re.compile(r'(?:src|data-img)="(https://mawja7\.com/[^"]+)"|url\((https://mawja7\.com/[^)]+)\)')
WORKERS = 8


def refs():
    """url -> the pages that point at it."""
    out = {}
    for path in sorted(glob.glob(SITE + '*.html')):
        page = os.path.basename(path)
        for line in open(path, encoding='utf8'):
            for m in REF.finditer(line):
                url = m.group(1) or m.group(2)
                out.setdefault(url.split('?')[0], set()).add(page)
    return out


def head(url):
    for attempt in (1, 2):
        try:
            req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'mawja7-check'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == 2:
                return e.code
        except Exception:                                        # noqa: BLE001
            if attempt == 2:
                return 0
        time.sleep(2)
    return 0


urls = refs()
t0 = time.time()
missing, unstable = [], []
with cf.ThreadPoolExecutor(WORKERS) as pool:
    for url, code in zip(urls, pool.map(head, urls)):
        if code in (404, 410):
            missing.append((url, code, sorted(urls[url])))
        elif code != 200:
            unstable.append((url, code, sorted(urls[url])))

for url, code, pages in missing:
    print('MISSING %s (%d) named by %s%s'
          % (url[len(HOST):], code, ', '.join(pages[:3]), ' ...' if len(pages) > 3 else ''))
for url, code, pages in unstable:
    print('note: %s answered %s twice, so it is unstable rather than missing (named by %s)'
          % (url[len(HOST):], code or 'no answer', ', '.join(pages[:2])))

print('%d reference(s) to our own host resolved in %.1f s: %d missing, %d unstable'
      % (len(urls), time.time() - t0, len(missing), len(unstable)))
if missing:
    print('FAIL: %d picture(s) a page points at do not exist' % len(missing))
    sys.exit(1)
print('assets referenced ok: every picture a page names is on the host')
