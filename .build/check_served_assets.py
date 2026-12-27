#!/usr/bin/env python3
"""Check every asset the served page will actually try to load, not the ones we remember to look for.

    python3 .build/check_served_assets.py <page> [page ...]
    python3 .build/check_served_assets.py --batch /tmp/batch_root.txt

Why this exists (main, 27 Dec 2026): three faults in one week came from the same place — a scanner
that matched the patterns we thought of. `src=`/`href=` missed a CSS `url()` topic circle, and the
homepage 404'd for two minutes. So this guard starts from the served HTML: it parses the document
the host returns, takes every reference a browser would try to load (src, href, srcset, poster,
data-src, data-href, and every `url(...)` in the markup), keeps the ones on our own host, and asks
each one for a status. A pattern we have not thought of is still in the HTML, so it is still checked.

Prints the count it got and names every reference that did not answer 200, with the page it came
from. Exits 1 when anything is not 200, 2 when it could not read a page at all.
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

HOST = 'mawja7.com'
UA = {'User-Agent': 'mawja7-served-assets/1'}
ATTRS = ('src', 'href', 'poster', 'data-src', 'data-href', 'data-background', 'srcset')
URL_IN_TEXT = re.compile(r'url\(\s*[\'"]?([^\'")]+)', re.I)


class Refs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if not value:
                continue
            if name in ATTRS:
                if name == 'srcset':
                    for part in value.split(','):
                        cand = part.strip().split(' ')[0]
                        if cand:
                            self.found.append(cand)
                else:
                    self.found.append(value)
            for m in URL_IN_TEXT.finditer(value):
                self.found.append(m.group(1))

    def handle_data(self, data):
        if 'url(' in data:
            for m in URL_IN_TEXT.finditer(data):
                self.found.append(m.group(1))


def get(url, timeout=25):
    return urlopen(Request(url, headers=UA), timeout=timeout)


def status(url):
    try:
        r = get(url)
        return r.status, r.headers.get('content-length')
    except Exception as e:
        code = getattr(e, 'code', None)
        return code or 0, None


def refs_of(page_url):
    body = get(page_url).read().decode('utf8', 'replace')
    p = Refs()
    p.feed(body)
    out = []
    for ref in p.found:
        ref = ref.strip()
        if not ref or ref.startswith(('#', 'mailto:', 'tel:', 'data:', 'javascript:')):
            continue
        absolute = urljoin(page_url, ref)
        if urlsplit(absolute).netloc != HOST:
            continue
        out.append(absolute.split('#')[0])
    return out


def main(argv):
    pages = []
    if '--batch' in argv:
        i = argv.index('--batch')
        listing = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
        for line in open(listing, encoding='utf8'):
            name = line.strip()
            if name.endswith('.html'):
                pages.append(name)
    pages += [a for a in argv if a.endswith('.html')]
    if not pages:
        print('served assets: no page given; nothing checked')
        return 2

    page_urls = [urljoin('https://%s/' % HOST, p) for p in pages]
    wanted = {}
    unreadable = []
    for page, url in zip(pages, page_urls):
        try:
            for ref in refs_of(url):
                wanted.setdefault(ref, set()).add(page)
        except Exception as e:
            unreadable.append('%s (%s)' % (page, e))
    if unreadable:
        for u in unreadable:
            print('UNREADABLE %s' % u)
        print('served assets: FAILED — %d of %d page(s) could not be read' % (len(unreadable), len(pages)))
        return 2
    if not wanted:
        print('served assets: FAILED — 0 reference(s) found in %d page(s); a page with no assets is not a pass'
              % len(pages))
        return 1

    bad = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = dict(zip(wanted, pool.map(status, wanted)))
    for ref, (code, size) in sorted(results.items()):
        if code != 200:
            bad.append('%s -> %s (asked for by %s)' % (ref, code or 'no answer', ', '.join(sorted(wanted[ref])[:2])))

    if bad:
        for b in bad:
            print('BAD %s' % b)
        print('served assets: FAILED — %d of %d reference(s) in %d page(s) did not answer 200'
              % (len(bad), len(wanted), len(pages)))
        return 1
    print('served assets: OK — %d reference(s), %d unique, all 200, across %d page(s)'
          % (sum(len(v) for v in wanted.values()), len(wanted), len(pages)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
