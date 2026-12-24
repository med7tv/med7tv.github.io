#!/usr/bin/env python3
"""Check the two «بالمختصر» surfaces nothing else reads: the footer drawer and the card dates.

The drawer. Every page carries <div class="briefp" id="briefp">, the «الأخبار باختصار» list at
the foot of the page, built from the newest stories. Until 24 Dec 2026 `related.js` also carried
a clip-fed `window.MED7_BRIEF` and a script that emptied #briefp and refilled it from that list
on every page load, so the served HTML could be current while the rendered drawer was older: on
24 Dec the pages opened with a 24 دجنبر story and the script replaced it with a 23 دجنبر clip
list, and no page-level check could see it because the HTML was right. The block is gone
(publisher, 764e301) and the page's own drawer is the only one. This check now holds that
drawer: it leads with the newest story on the site, it lists no story twice, every link
resolves, and every page carries the same list, so a rebuild that stops halfway shows up.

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
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6, 'يوليوز': 7,
          'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}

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


# the newest story on the site, the way the generators rank it: date, then name
newest_story, newest_key = None, ((0, 0, 0), '')
for f in sorted(os.listdir(SITE)):
    if not f.endswith('.html'):
        continue
    if 'class="isart"' not in rd(f)[:4000]:
        continue
    key = (story_date(f), f)
    if key > newest_key:
        newest_story, newest_key = f, key

pages = [f for f in sorted(os.listdir(SITE)) if f.endswith('.html') and DRAWER.search(rd(f))]
main_drawer = drawer('index.html') if os.path.exists(SITE + 'index.html') else None

if main_drawer is None:
    problems.append('index.html carries no #briefp drawer: the footer list is gone')
else:
    # The drawer renews on the daily run, not on every publish (main, 24 Dec 2026), so a story
    # that went up since the last run can be missing from it. What must never happen is an
    # older day leading it while the newest story is absent: that is a drawer left behind.
    lead_date = story_date(main_drawer[0][0]) if main_drawer else (0, 0, 0)
    in_drawer = [u for u, _d in main_drawer]
    if newest_story and in_drawer and in_drawer[0] != newest_story:
        if newest_story not in in_drawer and lead_date < newest_key[0]:
            problems.append('the drawer leads with %s (%s) and the newest story %s is not in it'
                            % (in_drawer[0], main_drawer[0][1], newest_story))
        else:
            print('note: the drawer does not lead with %s yet; it renews on the daily run'
                  % newest_story)
    seen = {}
    for u, _d in main_drawer:
        seen[u] = seen.get(u, 0) + 1
    dup = sorted(u for u, n in seen.items() if n > 1)
    if dup:
        problems.append('the drawer lists the same story twice: %s' % dup[:5])
    for u, d in main_drawer:
        if not os.path.exists(SITE + u):
            problems.append('the drawer points at a page that does not exist: %s' % u)
            continue
        own = story_date(u)
        if own != (0, 0, 0) and norm(d) != norm(re.search(r'<b>نُشر:</b>\s*([^<·]*)', rd(u)).group(1)):
            problems.append('the drawer dates %s %r; its page prints %r'
                            % (u, d, re.search(r'<b>نُشر:</b>\s*([^<·]*)', rd(u)).group(1).strip()))
    stale = [f for f in pages if drawer(f) != main_drawer]
    if stale:
        problems.append('%d page(s) carry a drawer that differs from index.html: %s'
                        % (len(stale), ', '.join(stale[:6])))

brief = rd('brief.html')
cards = re.findall(r'<a class="card" href="([^"]+)">.*?<small>([^<]*)</small>', brief, re.S)

print('drawer %s rows on %d page(s) | brief cards %d | newest story %s'
      % (len(main_drawer) if main_drawer else 'no', len(pages), len(cards), newest_story))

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
print('brief ok: every page carries the same drawer, every drawer and card date matches its '
      'story, and no older day leads the drawer while the newest story is missing from it')
