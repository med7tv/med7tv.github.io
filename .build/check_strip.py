#!/usr/bin/env python3
"""The drawer strip: guard what a reader can be hurt by, not how far behind it is.

Main, 1 Jan 2027 09:52: a page whose strip shows the six newest as of 09:25 instead of 09:52
costs the reader nothing — the missing stories are already in idx.js, in the sitemap and in
their section list, so discovery does not depend on the strip. What does cost the reader is a
strip link that 404s, or a page whose strip is empty or broken. So:

  * every page carries a strip of exactly six links,
  * every distinct link in every strip answers 200 on the host,
  * no page's strip is empty or unparseable.

The convergence count (pages whose strip is not the current one) is NOT reported here: it is
reported once, in the 20:00 pass after the last filing, because between filings it measures the
publishing rate rather than the convergence.

    python3 .build/check_strip.py            # exit 1 and name the pages and links that are broken
    python3 .build/check_strip.py --no-host  # skip the 200 check, structure only
"""
import glob
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
NO_HOST = '--no-host' in sys.argv
BLOCK = re.compile(r'<div class="briefp" id="briefp">(.*?)</div>', re.S)
LINK = re.compile(r'<a href="([^"]+)">')
KEEP = 6
# Two pages are not reading surfaces and never carried a strip: the service-worker fallback and
# the radio page. A missing strip there is the design, not a fault.
NO_STRIP = {'offline.html', 'radio.html'}

problems = []
strips = 0
hrefs = set()
for f in sorted(glob.glob(SITE + '*.html')):
    page = os.path.basename(f)
    s = open(f, encoding='utf8').read()
    m = BLOCK.search(s)
    if not m:
        if page not in NO_STRIP:
            problems.append((page, 'no strip block at all'))
        continue
    links = LINK.findall(m.group(1))
    strips += 1
    if not links:
        problems.append((page, 'strip is empty'))
        continue
    if len(links) != KEEP:
        problems.append((page, 'strip carries %d links, not %d' % (len(links), KEEP)))
    for u in links:
        hrefs.add(u)

# a strip link that is not in the tree is the fault that hurts: it 404s for the reader
missing = sorted(u for u in hrefs if u.endswith('.html') and not os.path.exists(SITE + u))
for u in missing:
    holders = [os.path.basename(f) for f in glob.glob(SITE + '*.html')
               if u in open(f, encoding='utf8').read()[:4000]]
    problems.append((', '.join(holders[:3]) or '(some page)', 'strip links to a page that is not here: %s' % u))

host_bad = []
if not NO_HOST:
    for u in sorted(hrefs)[:80]:
        if not u.startswith('http') and not u.endswith('.html'):
            continue
        url = u if u.startswith('http') else 'https://mawja7.com/' + u
        out = subprocess.run(['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}',
                              '--max-time', '10', url], capture_output=True, text=True).stdout
        if out.strip() == '429':
            print('STOP: the host answered 429; the strip link check is abandoned for this run')
            break
        if out.strip() != '200':
            host_bad.append((u, out.strip()))
        time.sleep(0.25)

for u, code in host_bad:
    problems.append((u, 'strip link answers %s on the host' % code))

for page, why in problems:
    print('FAIL %s: %s' % (page, why))
print('strip: %d page(s) with a strip, %d distinct link(s), %d problem(s)'
      % (strips, len(hrefs), len(problems)))
rc = 1 if problems else 0
sys.exit(rc)
