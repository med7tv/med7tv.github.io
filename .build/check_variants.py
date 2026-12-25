#!/usr/bin/env python3
"""Every card asks for the variant its slot should take, not the 1200px original.

card_thumbs.py's rule: rows, clips, home cards and «قد يهمك» cards take `<name>t.jpg`
(400x207), the homepage's big cards take `<name>b.jpg` (800x415), and only the article's
own figure and the hero are full size. The registries were rewritten on 16 Dec 2026 but
the static «قد يهمك» block written into each page when it was built kept whatever the page
was built with, so on 25 Dec 2026 the archive carried 698 cards on full-size files across
275 pages: 130.5 MB of pictures where the thumbnails are 12.1 MB.

This check counts that debt. It reads the static blocks and the card slots in the checkout,
never the browser. DEBT is the number of cards still allowed on a full-size file: it was
698 when the check was written, it drops to 0 when the sweep that rewrites the blocks has
landed, and from then on any card on the wrong variant fails the preflight.

Usage:
    python3 .build/check_variants.py [site-dir]   # note while DEBT > 0, fail after
"""
import glob
import os
import re
import sys

SITE = (sys.argv[1] if len(sys.argv) > 1 else '.') + '/'
DEBT = 0                   # the 25 Dec 2026 sweep fixed the archive; any card on the wrong variant now fails
WHOLE = {'king-official-portrait-2026.jpg', 'king-council-ministers-districts-2026.jpg'}
REL = re.compile(r'(<div class="rel">.*?</div></div></div>)', re.S)
CARD = re.compile(r'<div class="ph ([a-z0-9 -]*)"><img src="https://mawja7\.com/([^"?]+\.jpg)"')

heavy = []          # (page, referenced file, variant it should take, full bytes, variant bytes)
full_bytes = variant_bytes = 0

for path in sorted(glob.glob(SITE + '*.html')):
    page = os.path.basename(path)
    s = open(path, encoding='utf8').read()
    m = REL.search(s)
    if not m:
        continue
    for _cls, rel in CARD.findall(m.group(1)):
        if rel.endswith('t.jpg') or rel.endswith('b.jpg') or rel in WHOLE:
            continue
        base = rel[:-4]
        cand = base + 't.jpg'
        if not os.path.exists(SITE + cand):
            continue
        heavy.append((page, rel, cand))
        full_bytes += os.path.getsize(SITE + rel)
        variant_bytes += os.path.getsize(SITE + cand)

if heavy:
    print('note: %d card(s) on %d page(s) ask for the full-size file where the card variant '
          'exists: %.1f MB of pictures instead of %.1f MB (%s, %s, ...)'
          % (len(heavy), len({h[0] for h in heavy}), full_bytes / 1e6, variant_bytes / 1e6,
             heavy[0][1], heavy[1][1] if len(heavy) > 1 else '-'))
if len(heavy) > DEBT:
    print('FAIL: %d card(s) on the wrong variant, %d allowed' % (len(heavy), DEBT))
    sys.exit(1)
if DEBT and heavy:
    print('variants: %d card(s) of known debt, none above the %d allowed' % (len(heavy), DEBT))
elif not heavy:
    print('variants ok: every card asks for the variant its slot takes')
