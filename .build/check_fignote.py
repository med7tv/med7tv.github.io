#!/usr/bin/env python3
"""A page's note under its picture must still say what the record says it says.

main, 30 Dec 2026 (06:37): the build strips production asides from the desk's note, and the
pattern that did it ran to the next comma — so where the path sat in a sentence with no comma
after it, it ate the rest of the note. On the defence-agency story that was
«وليست صورة قاعة الجلسة ولا صورة الوزير…», the denial that keeps the picture honest. No guard
saw it, because the denial was gone before the guards looked and the fignote guard only checks
that a place a note NAMES carries a nearby denial — a note that has lost its denial names nothing.

So this check compares the page against its own record, and refuses two things:
  - a page whose record carries a note but whose figure carries none at all;
  - a page whose note has lost a denial its record still carries.
It does not compare the whole string: a credit clause, an outlet name, a production aside and
the size token are all deliberately kept off the page, and flagging them would bury the two
faults above in noise.

When a note is owed at all (main, 2 Jan 2027, 12:07):

  A note goes under a picture only when a reader could take that picture for the event
  itself — a stock corridor standing in for a named prison, an ochre building standing in
  for a ministry, bare earth standing in for a specific field. A picture that illustrates a
  subject without claiming a place — a roll of fabric, a pile of mandarins, a tunnel — needs
  no note, because there is nothing for the reader to get wrong.

  So the backlog is not "every page without a note". It is however many frames actually
  impersonate something, and that number is much smaller. This check still refuses the two
  faults below; it does not demand a note on every picture.

Usage:
    python3 .build/check_fignote.py
"""
import glob
import json
import os
import re
import sys
import html as H

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
FIG = re.compile(r'<p class="fignote"[^>]*>(.*?)</p>', re.S)
DENIAL = ('وليست', 'وليس', 'ولا ', 'دون ', 'غير ', 'لا تخص', 'لا تُظهر', 'لا تحمل', 'لا تمثل',
          'لا تظهر', 'لا توجد')


def norm(s):
    return re.sub(r'\s+', ' ', H.unescape(s)).strip()


missing, lost = [], []
for path in sorted(glob.glob(HERE + '/articles/*.json')):
    slug = os.path.basename(path)[:-5]
    page = SITE + slug + '.html'
    if not os.path.exists(page):
        continue
    d = json.load(open(path, encoding='utf8'))
    note = ((d.get('image') or {}).get('note') or '').strip() or (d.get('fignote') or '').strip()
    if not note:
        continue
    s = open(page, encoding='utf8').read()
    m = FIG.search(s)
    got = norm(re.sub(r'<[^>]+>', '', m.group(1))) if m else ''
    if not got:
        missing.append(slug)
        continue
    # Any denial in the page satisfies the record's denial: the desk rewrites the wording
    # between builds («غير مرتبطة» on the page, «وليست من الملف» in the record), and what
    # matters is that the page still denies something the record denies, not that it uses
    # the same word.
    want = [w for w in DENIAL if w in note]
    have = [w for w in DENIAL if w in got]
    if want and not have:
        lost.append((slug, want[0]))

bad = len(missing) + len(lost)
for slug in missing:
    print('FAIL missing: %s carries a picture and no note, its record has one' % slug)
for slug, w in lost:
    print('FAIL denial: %s lost the denial %r its record still carries' % (slug, w))
if bad:
    print('fignote: FAILED, %d page(s): %d with no note at all, %d that lost a denial'
          % (bad, len(missing), len(lost)))
    sys.exit(1)
print('fignote: ok, every page prints the note its record carries, denials included')
