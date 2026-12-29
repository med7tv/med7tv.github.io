#!/usr/bin/env python3
"""Every URL the sitemap advertises must answer 200 on the host.

Main, 29 Dec 2026 (05:12): six archive pages went into sitemap.xml and were never pushed, so the
sitemap advertised six 404s. The failure was reading the sitemap as evidence that its URLs exist —
one record standing in for another, the same fault as the credits row the night before. A sitemap
that points at 404s is worse than no sitemap.

Usage:
    python3 .build/check_sitemap.py            # every URL, HEAD, 4 at a time
    python3 .build/check_sitemap.py --new 13   # only the last N entries (a quick pass after a push)
Exit 0 only when every URL answers 200; prints each failure with its status.
"""
import concurrent.futures as cf
import re
import sys
import urllib.request

SITE = 'https://mawja7.com/'
SM = SITE + 'sitemap.xml'


def fetch(url, timeout=20):
    req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'mawja7-check/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # noqa: BLE001 - any failure is a failure to answer 200
        return 'ERR %s' % type(e).__name__


def main(argv):
    only_new = int(argv[argv.index('--new') + 1]) if '--new' in argv else None
    with urllib.request.urlopen(SM, timeout=30) as r:
        xml = r.read().decode('utf8', 'replace')
    urls = re.findall(r'<loc>([^<]+)</loc>', xml)
    if not urls:
        print('FAIL sitemap: no <loc> entries read from %s' % SM)
        return 1
    if only_new:
        urls = urls[-only_new:]
    print('sitemap: %d url(s) to check%s' % (len(urls), ' (the last %d)' % only_new if only_new else ''))
    bad = []
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for u, st in zip(urls, ex.map(fetch, urls)):
            if st != 200:
                bad.append((u, st))
    if bad:
        print('FAIL %d of %d url(s) do not answer 200:' % (len(bad), len(urls)))
        for u, st in bad[:20]:
            print('  %s  %s' % (st, u))
        return 1
    print('sitemap: OK — all %d url(s) answer 200' % len(urls))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
