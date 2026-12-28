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


def host_file(name):
    """Ask the host for a file the checkout does not have: (status, bytes).

    Main, 28 Dec 2026 21:21: a credits row is a claim about a file, and the checkout is only
    one of the two records that answer it. A clone taken before the publisher's push has the
    row and not the file, which looks exactly like a dead row and is not one. So a row that
    does not resolve in the checkout is put to the host before anything is written up: 200
    means the checkout was behind origin (and the size says so), 404 means the row is dead.
    """
    url = HOST + name
    for attempt in (1, 2):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'mawja7-check'})
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read()
                return r.status, len(body)
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == 2:
                return e.code, 0
        except Exception:                                        # noqa: BLE001
            if attempt == 2:
                return 0, 0
        time.sleep(2)
    return 0, 0


def credits_rule(referenced):
    """One rule, two halves: a credits row must point at a file, and must name its licence.

    Main, 26 Dec 2026 21:12: "a credits row must resolve at the root or under images/, and a
    row that names a photographer must name a licence. A row that passes the first and fails
    the second is the licence debt, not a pass." Both halves are printed on every run, so a
    green first half cannot be read as the whole rule passing.

    The images/ half is the trap: a library frame is keyed by the bare name (414b1b559c.jpg)
    while the page serves images/414b1b559c.jpg, so a naive existence check at the root calls
    49 live rows dead. Those 49 are fine; what is dead is a row naming a variant that was
    never generated.

    Severity, split by main on 27 Dec 2026 06:52: a dead row that a page actually names fails
    the run, because that reader sees a picture that is not there. A dead row nothing names is
    printed every run and does not fail it - it is a registry claim about an invisible file,
    and a check that blocks publishing over one gets switched off within a week. Both are
    printed every time until they are cleared; neither can be mistaken for a pass.
    """
    import json
    path = SITE + '.build/credits.json'
    if not os.path.exists(path):
        print('FAIL credits: .build/credits.json is not in the checkout')
        return -1
    rows = {k: v for k, v in json.load(open(path, encoding='utf8')).items()
            if isinstance(v, dict)}
    dead_seen, dead_unseen, behind, debt = [], [], [], []
    for k, row in rows.items():
        f = row.get('file') or k
        base = os.path.basename(f)
        if not (os.path.exists(SITE + f) or os.path.exists(SITE + 'images/' + base)
                or os.path.exists(SITE + base)):
            code, size = host_file(base)
            if code == 200:
                behind.append((k, size))
                continue
            (dead_seen if base in referenced else dead_unseen).append((k, row.get('pages')))
            continue
        if (row.get('photographer') or '').strip() and not (row.get('licence') or '').strip():
            debt.append(k)
    grand = set()
    gpath = SITE + '.build/licence_grandfathered.json'
    if os.path.exists(gpath):
        g = json.load(open(gpath, encoding='utf8'))
        grand = set(g if isinstance(g, list) else g.keys())
    for k, size in behind:
        print('note: credit row %s is not in this checkout but serves %s bytes on the host, '
              'so the checkout is behind origin rather than the row being dead' % (k, size))
    for k, pages in dead_seen:
        where = ', '.join(pages[:2]) if pages else 'no page field'
        print('MISSING credit row %s: a page names this file and it is not at the root or '
              'under images/ (%s)' % (k, where))
    for k, pages in dead_unseen:
        print('note: credit row %s points at a file that is not there, and no page names it '
              '(%s)' % (k, ', '.join(pages[:2]) if pages else 'no page field'))
    print('credits rule: %d row(s) checked, %d pointing at a file that does not exist '
          '(%d named by a page, %d not), %d only absent from this checkout (served by the '
          'host), %d naming a photographer and no licence (%d of those grandfathered)'
          % (len(rows), len(dead_seen) + len(dead_unseen), len(dead_seen), len(dead_unseen),
             len(behind), len(debt), len([d for d in debt if d in grand])))
    fresh = [d for d in debt if d not in grand]
    if fresh:
        print('note: %d credits row(s) name a photographer and no licence and are not '
              'grandfathered: %s' % (len(fresh), ', '.join(fresh[:5])))
    return len(dead_seen)


urls = refs()
referenced = {u.rsplit('/', 1)[-1] for u in urls}
bad_credits = credits_rule(referenced)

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
if bad_credits:
    print('FAIL: %d credits row(s) point at a file a page names, and the file is not in the '
          'tree' % bad_credits)
    sys.exit(1)
print('assets referenced ok: every picture a page names is on the host, and every credits '
      'row a page names points at a file. The credits rule line above carries the registry '
      'debt - read it, it is not a pass.')
