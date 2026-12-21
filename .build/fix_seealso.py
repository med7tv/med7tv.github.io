#!/usr/bin/env python3
"""No article may repeat a link inside its own «اقرأ أيضا» run.

21 Dec 2026: the Tangier health page carried the same related link twice (lines 2 and 4 of
the block) and it was live on the day's lead story. The cause is a data file whose seealso
list names the same target twice; the renderer printed whatever the list held.

    python3 .build/fix_seealso.py --check   # count pages with a repeat, change nothing
    python3 .build/fix_seealso.py           # dedupe the data file and rewrite the run

Both records move together: the page's lines are rebuilt from the deduped data file, so the
data and the page cannot drift. Idempotent.
"""
import glob
import json
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
CHECK = '--check' in sys.argv

ALSO = re.compile(r'(?:<p class="also" dir="auto"[^>]*>.*?</p>\s*)+', re.S)
HREF = re.compile(r'href="([^"]+)"')


def line(x):
    return ('<p class="also" dir="auto" style="font-size:15px;padding:8px 0 0">'
            'اقرأ أيضا: <a href="%s">%s</a></p>' % (x['u'], x['t']))


def dedupe(items):
    seen, out = set(), []
    for x in items:
        u = (x.get('u') or '').strip()
        if not u or u in seen:
            continue
        seen.add(u)
        out.append(x)
    return out


bad = []
fixed = 0
for path in sorted(glob.glob(SITE + '*.html')):
    s = open(path, encoding='utf8').read()
    m = ALSO.search(s)
    if not m:
        continue
    hrefs = HREF.findall(m.group(0))
    if len(hrefs) == len(set(hrefs)):
        continue
    bad.append((os.path.basename(path), len(hrefs) - len(set(hrefs))))
    if CHECK:
        continue
    slug = os.path.basename(path)[:-5]
    # The page is the fuller record here: a data file that was deduped on its own lost the
    # distinct links the page still carried. Keep the page's order, drop only the repeats,
    # then write that list back into the data file so the two records agree.
    seen, keep = set(), []
    for block in re.findall(r'<p class="also" dir="auto"[^>]*>.*?</p>', m.group(0), re.S):
        h = HREF.search(block)
        t = re.search(r'>([^<]*)</a>', block)
        if h and h.group(1) not in seen:
            seen.add(h.group(1))
            keep.append({'u': h.group(1), 't': (t.group(1) if t else '')})
    dpath = SITE + '.build/articles/%s.json' % slug
    if keep and os.path.exists(dpath):
        d = json.load(open(dpath, encoding='utf8'))
        d['seealso'] = keep
        json.dump(d, open(dpath, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    run = ''.join(line(x) for x in keep)
    s = s[:m.start()] + run + s[m.end():]
    open(path, 'w', encoding='utf8').write(s)
    fixed += 1

if CHECK:
    print('seealso check: %d page(s) repeat a link inside «اقرأ أيضا»' % len(bad))
    for name, n in bad[:12]:
        print('  %-55s %d repeat(s)' % (name, n))
    sys.exit(1 if bad else 0)

print('seealso fix: %d page(s) repaired, %d repeat(s) removed' % (fixed, sum(n for _, n in bad)))
for name, n in bad[:12]:
    print('  %-55s %d' % (name, n))
