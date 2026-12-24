#!/usr/bin/env python3
"""Check the two «بالمختصر» surfaces that nothing else reads: the footer panel and the card dates.

`.build/check_clips_agree.py` owns the registry side of this section: clip files, counts,
duplicates, the audio rows, the radio list and the brief page's lead. This check covers what
it cannot see:

  - the footer panel in `related.js` (`window.MED7_BRIEF`), the «الأخبار باختصار» list every
    page prints at the bottom. It is built by `gen_related.py` from the same clips, so a
    renewal that forgets that generator leaves the panel on an older list or an older date
    while the brief page, the audio page and the radio are already right.
  - the date printed on each `brief.html` card. The card prints the clip date, not the story
    date, so a card can carry a day the story no longer says.

21 Dec 2026: the publisher re-dated three stories to 21 دجنبر and rebuilt the registry,
brief.html and radio.js, but not related.js, so every page still printed 20 دجنبر in the
footer panel. Nothing compared the panel against the registry.

Usage:
    python3 .build/check_brief.py [site-dir]     # exit 1 and name the fault
"""
import json
import os
import re
import sys

SITE = (sys.argv[1] if len(sys.argv) > 1 else '.') + '/'

problems = []

clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
reg = {c['u']: c for c in clips}
visible = [c for c in clips if not c.get('hidden')]
newest = max(visible, key=lambda c: c['n']) if visible else None


def norm(v):
    return re.sub(r'\s+', ' ', (v or '')).strip()


panel_src = open(SITE + 'related.js', encoding='utf8').read()
m = re.search(r'window\.MED7_BRIEF=(\[.*?\]);', panel_src, re.S)
panel = json.loads(m.group(1)) if m else None

brief = open(SITE + 'brief.html', encoding='utf8').read()
cards = re.findall(r'<a class="card" href="([^"]+)">.*?<small>([^<]*)</small>', brief, re.S)

print('panel %s | brief cards %d | newest clip %s'
      % (len(panel) if panel is not None else 'missing', len(cards),
         ('%d (%s)' % (newest['n'], newest['u'])) if newest else '-'))

if panel is None:
    problems.append('related.js has no window.MED7_BRIEF: the footer panel is gone')
elif not panel:
    problems.append('the footer panel is empty')
else:
    if newest and panel[0]['u'] != newest['u']:
        problems.append('the footer panel leads with %s; the newest clip %d belongs to %s'
                        % (panel[0]['u'], newest['n'], newest['u']))
    seen = {}
    for it in panel:
        seen[it['u']] = seen.get(it['u'], 0) + 1
    dup = sorted(u for u, n in seen.items() if n > 1)
    if dup:
        problems.append('the footer panel lists the same story twice: %s' % dup[:5])
    for it in panel:
        u = it['u']
        c = reg.get(u)
        if c is None:
            problems.append('the footer panel points at %s, which carries no clip' % u)
            continue
        if not os.path.exists(SITE + u):
            problems.append('the footer panel points at a page that does not exist: %s' % u)
        if norm(it.get('d')) != norm(c.get('d')):
            problems.append('the footer panel dates %s %r; the registry says %r'
                            % (u, it.get('d'), c.get('d')))

for u, d in cards:
    c = reg.get(u)
    if c is not None:
        if norm(d) != norm(c.get('d')):
            problems.append('brief.html dates %s %r; the registry says %r' % (u, d, c.get('d')))
        continue
    # 24 Dec 2026: brief.html is built from the article pages, not from clips.json, so a
    # pictured story without audio belongs there. Its card date must still match the page
    # it links to.
    page = SITE + u
    if not os.path.exists(page):
        problems.append('brief.html shows %s, which does not exist' % u)
        continue
    m = re.search(r'<b>نُشر:</b>\s*(\d{1,2}\s+[^\s<]+\s+\d{4})',
                  open(page, encoding='utf8').read())
    if m and norm(d) != norm(m.group(1)):
        problems.append('brief.html dates %s %r; its page prints %r' % (u, d, m.group(1)))

if problems:
    print('FAIL: the brief surfaces disagree with the registry (%d)' % len(problems))
    for p in problems:
        print('  ' + p)
    sys.exit(1)
print('brief ok: the footer panel leads with the newest clip and every panel and card date '
      'matches the registry')
