#!/usr/bin/env python3
"""Rewrite the related-card block on every article page so its imgs are the 400px variant.

Same expression the generator now uses (build_article._card_img), applied to pages that
were already built. Not a sweep of the output: the generator is the fix, this is the
catch-up. Prints how many cards changed and how many pages.
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card_thumbs

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rows = {r['u']: r for r in json.load(open(SITE + '.build/clips.json', encoding='utf8'))}
BLOCK = re.compile(r'(<div class="g3">)(.*?)(</div></div></div>)', re.S)
IMG = re.compile(r'<img src="([^"]+)"')

pages = changed = cards = 0
for p in sorted(glob.glob(SITE + '*.html')):
    s = open(p, encoding='utf8').read()
    m = BLOCK.search(s)
    if not m:
        continue
    block = m.group(2)
    n = 0
    def sub(mm):
        global n
        url = mm.group(1)
        v = card_thumbs.variant(url, 't')
        if v != url:
            n += 1
        return '<img src="%s"' % v
    newblock = IMG.sub(sub, block)
    if newblock != block:
        s = s[:m.start(2)] + newblock + s[m.end(2):]
        open(p, 'w', encoding='utf8').write(s)
        changed += 1
        cards += n
    pages += 1
print('fix_cards: %d pages carry a related block, %d pages rewritten, %d card imgs moved to the -t variant' % (pages, changed, cards))
