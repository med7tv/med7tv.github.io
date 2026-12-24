#!/usr/bin/env python3
"""TEMPORARY: the page's own drawer against the list related.js refills it from.

The «الأخبار باختصار» drawer is written into every page as <div class="briefp" id="briefp">,
built from the newest stories. `related.js` also carries `window.MED7_BRIEF`, built from the
clip registry, and an IIFE that empties #briefp and refills it from that list on every page
load. So the served HTML can be current while the rendered drawer is older: on 24 Dec 2026 the
pages opened with a 24 دجنبر story and the script replaced it with a 23 دجنبر clip list, and
no page-level check could see it because the HTML was right.

This check compares the two records, page by page, and fails when they disagree. It is
temporary: when the publisher removes the MED7_BRIEF block and its IIFE, the drawer the builder
writes is the only drawer, `check_brief.py` is repointed at #briefp, and this file goes away.
Until then it is the guard that would have caught it.

Usage:
    python3 .build/check_brief_drawer.py [site-dir]     # exit 1 and name the pages
"""
import json
import os
import re
import sys

SITE = (sys.argv[1] if len(sys.argv) > 1 else '.') + '/'


def norm(v):
    return re.sub(r'\s+', ' ', (v or '')).strip()


rel = open(SITE + 'related.js', encoding='utf8').read()
m = re.search(r'window\.MED7_BRIEF=(\[.*?\]);', rel, re.S)
if not m:
    print('brief drawer ok: related.js carries no MED7_BRIEF list, so the page drawer is the only one')
    sys.exit(0)
try:
    refill = json.loads(m.group(1))
except Exception as exc:                                   # noqa: BLE001
    print('FAIL related.js: MED7_BRIEF is not readable JSON (%s)' % exc)
    sys.exit(1)
refill_seq = [(norm(it.get('u')), norm(it.get('d'))) for it in refill]
has_iife = 'MED7_BRIEF||[]' in rel or 'getElementById(\'briefp\')' in rel

pages, disagree = 0, []
for f in sorted(os.listdir(SITE)):
    if not f.endswith('.html'):
        continue
    s = open(SITE + f, encoding='utf8').read()
    d = re.search(r'<div class="briefp" id="briefp">(.*?)</div>', s, re.S)
    if not d:
        continue
    pages += 1
    page_seq = [(norm(a), norm(b)) for a, b in
                re.findall(r'<a href="([^"]+)"><small>([^<]*)</small>', d.group(1))]
    if page_seq != refill_seq:
        first = next((i for i, (x, y) in enumerate(zip(page_seq, refill_seq)) if x != y),
                     min(len(page_seq), len(refill_seq)))
        disagree.append('%s (page %d rows, list %d rows, first difference at %d: page %s vs list %s)'
                        % (f, len(page_seq), len(refill_seq), first + 1,
                           page_seq[first] if first < len(page_seq) else '-',
                           refill_seq[first] if first < len(refill_seq) else '-'))

if disagree:
    print('FAIL: %d of %d page(s) carry a drawer the script will overwrite with a different list%s'
          % (len(disagree), pages, '' if has_iife else ' (the refilling script is gone from related.js, so this list is dead weight)'))
    for d in disagree[:5]:
        print('  ' + d)
    sys.exit(1)
print('brief drawer ok: %d page(s) carry the same drawer related.js would refill them with' % pages)
