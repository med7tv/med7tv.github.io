#!/usr/bin/env python3
"""Ask the host for the page you just published, and compare it with the file on disk.

Usage:
    python3 .build/verify_live.py <slug>.html [<slug>.html ...]

Main, 24 Dec 2026: "a build that says published without asking the host whether the page is
there is the same trust problem in a different place." The uploader returns the same
"clicked, committed" whether it wrote the file or not, so the only proof of publication is
the host's answer. This fetches the served page, compares its bytes with the local file, and
exits 1 unless they are identical. Run it after every upload, before reporting anything live.
"""
import hashlib
import sys
import time
import urllib.request

BASE = 'https://mawja7.com/'
UA = {'User-Agent': 'Mozilla/5.0 (med7 live check)'}


def fetch(url, tries=6, wait=12):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url + ('?cb=%d' % time.time()), headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.status, r.read()
        except Exception as e:
            last = e
            time.sleep(wait)
    return None, str(last).encode()


def main(argv):
    if len(argv) < 2:
        print('usage: verify_live.py <page.html> [...]')
        return 2
    bad = 0
    for page in argv[1:]:
        try:
            local = open(page, 'rb').read()
        except OSError as e:
            print('FAIL %s: cannot read the local file (%s)' % (page, e))
            bad += 1
            continue
        status, body = fetch(BASE + page)
        if status != 200:
            print('FAIL %s: the host answered %s' % (page, status))
            bad += 1
        elif body != local:
            print('FAIL %s: served bytes differ from the checkout (%d vs %d)'
                  % (page, len(body), len(local)))
            bad += 1
        else:
            print('ok %s: served %d bytes, identical to the checkout, md5 %s'
                  % (page, len(body), hashlib.md5(body).hexdigest()[:12]))
    if bad:
        print('verify_live: %d page(s) not proved live' % bad)
        return 1
    print('verify_live: every page asked for is served byte-identical')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
