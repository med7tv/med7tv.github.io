#!/usr/bin/env python3
"""Every image a page names must answer 200 as an image on the host.

Main, 1 Jan 2027 (11:24), after Drissi found eight pages showing broken cards that the build
had called published: the publish pushed the page and its figure and nothing else the page
names. This is the check that catches that at publish time.

    python3 .build/check_page_images.py eco-direct-support-electricity-bills-january-2027.html
    python3 .build/check_page_images.py --site          # every page in sitemap.xml
    python3 .build/check_page_images.py --page brief.html --quiet

The host is the truth, not the tree: a file present in the checkout and absent from the host
is exactly the fault this looks for. Exit 1 if any image is not 200, is not an image, or is
under 500 bytes.
"""
import concurrent.futures as cf
import re
import sys
import urllib.error
import urllib.request

BASE = 'https://mawja7.com/'
UA = {'User-Agent': 'mawja7-check/1.0'}


def image_urls(html, page_url):
    """Every image the page names: img src, srcset entries, CSS backgrounds."""
    out = set()
    for m in re.finditer(r'<img[^>]+>', html):
        tag = m.group(0)
        s = re.search(r'\ssrc="([^"]+)"', tag)
        if s:
            out.add(s.group(1))
        ss = re.search(r'\ssrcset="([^"]+)"', tag)
        if ss:
            for part in ss.group(1).split(','):
                u = part.strip().split(' ')[0]
                if u:
                    out.add(u)
    for m in re.finditer(r'background(?:-image)?\s*:\s*url\((["\']?)([^)"\']+)\1\)', html):
        out.add(m.group(2))
    fixed = set()
    for u in out:
        u = u.strip()
        if not u or u.startswith('data:'):
            continue
        if u.startswith('//'):
            u = 'https:' + u
        elif u.startswith('/'):
            u = BASE.rstrip('/') + u
        elif not u.startswith('http'):
            u = BASE + u
        fixed.add(u)
    return fixed


def probe(url):
    """(status, content-type, size) for one image, fetched fresh."""
    req = urllib.request.Request(url + ('&' if '?' in url else '?') + 'cb=chk', headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read()
            return r.status, r.headers.get('content-type', ''), len(body), url
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('content-type', ''), 0, url
    except Exception as e:
        return 0, 'error: %s' % e, 0, url


def check(page, quiet=False):
    url = page if page.startswith('http') else BASE + page.lstrip('/')
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            html = r.read().decode('utf8', 'ignore')
    except Exception as e:
        print('FAIL %s: the page itself did not answer (%s)' % (page, e))
        return 1
    urls = sorted(image_urls(html, url))
    bad = []
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        for status, ctype, size, u in ex.map(probe, urls):
            if status != 200 or not ctype.startswith('image/') or size < 500:
                bad.append((status, ctype, size, u))
    if not quiet:
        print('%-56s %3d image(s), %d bad' % (page, len(urls), len(bad)))
    for status, ctype, size, u in bad:
        print('  FAIL %s  %s  %d B  %s' % (status, ctype, size, u))
    return 1 if bad else 0


def main(argv):
    if '--site' in argv:
        with urllib.request.urlopen(urllib.request.Request(BASE + 'sitemap.xml', headers=UA),
                                    timeout=30) as r:
            pages = re.findall(r'<loc>([^<]+)</loc>', r.read().decode('utf8', 'ignore'))
        rc = 0
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            for r in ex.map(lambda p: check(p, quiet=True), pages):
                rc = rc or r
        print('check_page_images: %d page(s) scanned, %s'
              % (len(pages), 'OK' if not rc else 'FAILED'))
        return rc
    pages = [a for a in argv[1:] if not a.startswith('--')]
    if not pages:
        print(__doc__)
        return 2
    rc = 0
    for p in pages:
        rc = check(p, quiet='--quiet' in argv) or rc
    print('check_page_images: %s' % ('OK' if not rc else 'FAILED'))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
