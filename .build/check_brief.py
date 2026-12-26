#!/usr/bin/env python3
"""Check the two «بالمختصر» surfaces nothing else reads: the footer drawer and the card dates.

The drawer. Every page carries <div class="briefp" id="briefp">, the «الأخبار باختصار» list at
the foot of the page. Until 24 Dec 2026 `related.js` also carried a clip-fed `window.MED7_BRIEF`
and a script that emptied #briefp and refilled it from that list on every page load, so the
served HTML could be current while the rendered drawer was older: on 24 Dec the pages opened
with a 24 دجنبر story and the script replaced it with a 23 دجنبر clip list, and no page-level
check could see it because the HTML was right. The block is gone (publisher, 764e301) and the
page's own drawer is the only one.

The drawer is written by `gen_drawer.py`, so this check grades against that generator rather than
against one page: it asks gen_drawer for the canonical list, then holds every page to it. A page
whose list is an older canonical one is a page the last renewal has not reached yet - the drawer
renews on the daily run, not on every publish (main, 24 Dec 2026), so that is a note with a
count, never a failure. A page whose list is neither the current one nor an older one is a real
fault, and so is a list with a story twice, a dead link, or a date that is not the date its own
page prints.

The cards. `brief.html` is built from the newest stories, not from the clip registry (24 Dec
2026: a story without audio is still a brief), so a pictured story with no clip belongs there.
A card's printed date must still be the date of the story it links to.

Usage:
    python3 .build/check_brief.py [site-dir]     # exit 1 and name the fault
"""
import json
import os
import re
import sys

SITE = (sys.argv[1] if len(sys.argv) > 1 else '.') + '/'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_drawer as gd                                              # noqa: E402

MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6, 'يوليوز': 7,
          'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}
KEEP = gd.KEEP
BEHIND_LIMIT = 12          # how many renewals back we are willing to recognise

problems = []

clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
reg = {c['u']: c for c in clips}


def norm(v):
    return re.sub(r'\s+', ' ', (v or '')).strip()


def rd(name):
    return open(SITE + name, encoding='utf8').read()


def story_date(name):
    m = re.search(r'<b>نُشر:</b>\s*(\d{1,2})\s+(\S+)\s+(\d{4})', rd(name))
    if not m or m.group(2) not in MONTHS:
        return (0, 0, 0)
    return (int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))


DRAWER = re.compile(r'<div class="briefp" id="briefp">(.*?)</div>', re.S)
ROW = re.compile(r'<a href="([^"]+)"><small>([^<]*)</small>')


def drawer(name):
    m = DRAWER.search(rd(name))
    return [(u, norm(d)) for u, d in ROW.findall(m.group(1))] if m else None


def canonical_order():
    """The generator's own ranking, newest first, longer than one drawer so older ones show."""
    keep = gd.KEEP
    gd.SITE = SITE
    gd.KEEP = KEEP + BEHIND_LIMIT
    try:
        # gen_drawer.newest() rows are (key, file, brief, printed date, headline) since
        # 26 Dec 2026, when the drawer entry was split so only the date and headline sit in
        # the anchor. Take the file by position rather than unpacking, so a row that grows
        # another field does not break this check the way it did tonight.
        return [row[1] for row in gd.newest()]
    finally:
        gd.KEEP = keep


order = canonical_order()
windows = [order[k:k + KEEP] for k in range(0, min(BEHIND_LIMIT, max(1, len(order) - KEEP + 1)))]
newest_story = order[0] if order else None

pages = [f for f in sorted(os.listdir(SITE)) if f.endswith('.html') and DRAWER.search(rd(f))]
main_drawer = drawer('index.html') if os.path.exists(SITE + 'index.html') else None

if not order:
    problems.append('gen_drawer found no story to put in the drawer')
elif main_drawer is None:
    problems.append('index.html carries no #briefp drawer: the footer list is gone')
else:
    behind = {}        # renewals behind -> pages
    odd = []           # a drawer that is neither the current one nor an older one
    for f in pages:
        rows = drawer(f)
        urls = [u for u, _d in rows]
        faulted = False
        seen = {}
        for u in urls:
            seen[u] = seen.get(u, 0) + 1
        dup = sorted(u for u, n in seen.items() if n > 1)
        if dup:
            problems.append('%s lists the same story twice: %s' % (f, dup[:5]))
            faulted = True
        missing = [u for u in urls if not os.path.exists(SITE + u)]
        if missing:
            problems.append('%s points at pages that do not exist: %s' % (f, missing[:5]))
            faulted = True
        for u, d in rows:
            if u in missing:
                continue
            m = re.search(r'<b>نُشر:</b>\s*([^<·]*)', rd(u))
            if m and norm(d) != norm(m.group(1)):
                problems.append('%s dates %s %r; its page prints %r'
                                % (f, u, d, m.group(1).strip()))
                faulted = True
        if faulted:
            continue
        if urls == windows[0]:
            continue
        k = next((i for i, w in enumerate(windows) if i and urls == w), None)
        if k:
            behind.setdefault(k, []).append(f)
        else:
            odd.append((f, urls[0] if urls else '-', len(urls)))

    if odd:
        problems.append('%d page(s) carry a drawer that is neither the current one nor an older '
                        'one: %s' % (len(odd), ', '.join('%s (%s)' % (f, lead) for f, lead, _n in odd[:6])))
    if behind:
        parts = ['%d page(s) %d renewal(s) behind' % (len(v), k) for k, v in sorted(behind.items())]
        print('note: %s; the drawer renews on the daily run, so this is expected between publishes'
              % ', '.join(parts))
        leads = {}
        for f in pages:
            rows = drawer(f)
            if rows:
                leads[rows[0][0]] = leads.get(rows[0][0], 0) + 1
        top = sorted(leads.items(), key=lambda kv: -kv[1])[:2]
        print('note: the drawer leads with %s; the newest story is %s'
              % (' / '.join('%s on %d page(s)' % (u, n) for u, n in top), newest_story))

brief = rd('brief.html')
cards = re.findall(r'<a class="card" href="([^"]+)">.*?<small>([^<]*)</small>', brief, re.S)

print('drawer %s rows on %d page(s) | brief cards %d | newest story %s'
      % (len(windows[0]) if windows else 'no', len(pages), len(cards), newest_story))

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
    m = re.search(r'<b>نُشر:</b>\s*([^<·]*)', open(page, encoding='utf8').read())
    if m and norm(d) != norm(m.group(1)):
        problems.append('brief.html dates %s %r; its page prints %r' % (u, d, m.group(1).strip()))

if problems:
    print('FAIL: the brief surfaces disagree (%d)' % len(problems))
    for p in problems:
        print('  ' + p)
    sys.exit(1)
print('brief ok: every page carries the drawer gen_drawer writes or an older one, no drawer '
      'lists a story twice or points at a page that does not exist, and every drawer and card '
      'date matches its story')
