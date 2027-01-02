#!/usr/bin/env python3
"""Build the «اختيارات التحرير» box on each section page from that section's own rows.

Main, 2 Jan 2027 (10:56): the box was cross-section by construction - a per-page editorial
list from picks.json, seeded at different times and drifting - so a reader on tech.html could
find two economy stories about mandarins and no tech story at all. A section front should lead
a reader deeper into that section. So the picks are now computed from the section's own rows,
in the publish path, and picks.json is written from them rather than read as the source.

Two rules the box refuses:
  * a pick whose section is not the page's section
  * the same story twice, counting a story and its reel as one story

Usage:
    python3 .build/gen_picks.py            # compute, write picks.json, render the boxes
    python3 .build/gen_picks.py --check    # compare the pages with the computed list
"""
import rows_registry
import re, json, sys, os

REG = '.build/picks.json'
CHECK = '--check' in sys.argv
PICKS_PER_PAGE = 3
# the section each front owns, by the prefix its story slugs carry
PREFIX = {'tangier.html': 'tan', 'politics.html': 'pol', 'economy.html': 'eco',
          'sports.html': 'sport', 'culture.html': 'cul', 'world.html': 'world',
          'society.html': 'soc', 'health.html': 'health', 'tech.html': 'sci'}
LABEL = {'tangier.html': 'طنجة', 'politics.html': 'سياسة', 'economy.html': 'اقتصاد',
         'sports.html': 'رياضة', 'culture.html': 'ثقافة وفن', 'world.html': 'حول العالم',
         'society.html': 'مجتمع', 'health.html': 'صحة', 'tech.html': 'علوم وتكنولوجيا'}


def page_title(url):
    if not os.path.exists(url):
        return ''
    s = open(url, encoding='utf8').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def story_key(url):
    """A story and its reel are one story for the purpose of not repeating it."""
    return re.sub(r'-reel$', '', url[:-5] if url.endswith('.html') else url)


def compute(rows):
    out, problems = {}, []
    for page, pref in PREFIX.items():
        order = (rows['sections'].get(page) or {}).get('order') or []
        own = [u for u in order if u.startswith(pref + '-')]
        lead = own[0] if own else None
        picks, seen = [], set()
        for u in own:
            if u == lead:            # the front already leads with this one
                continue
            key = story_key(u)
            if key in seen:
                continue
            seen.add(key)
            picks.append({'u': u, 'n': len(picks) + 1, 'k': LABEL[page], 'title': page_title(u)})
            if len(picks) == PICKS_PER_PAGE:
                break
        if not picks:
            problems.append('%s: no story of its own section to pick' % page)
        out[page] = picks
    # a list that carries the same story twice is refused, not rendered
    for page, items in out.items():
        keys = [story_key(i['u']) for i in items]
        if len(keys) != len(set(keys)):
            problems.append('%s: the picks carry the same story twice' % page)
        for i in items:
            if not i['u'].startswith(PREFIX[page] + '-'):
                problems.append('%s: pick %s is not from this section' % (page, i['u']))
    return out, problems


def main():
    rows = rows_registry.load()
    computed, problems = compute(rows)
    if problems:
        for p in problems:
            print('FAIL', p)
        return 1
    reg = {'picks': computed}
    if not CHECK:
        json.dump(reg, open(REG, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    changed = 0
    for page, items in reg['picks'].items():
        s = open(page, encoding='utf8').read()
        m = re.search(r'<aside class="mr-box">.*?</aside>', s, re.S)
        if not m:
            problems.append('%s: no picks box' % page)
            continue
        html = []
        for it in items:
            miss = [k for k in ('u', 'n', 'k', 'title') if not it.get(k)]
            if miss:
                problems.append('%s: pick %s cannot be filled (%s)' % (page, it.get('u'), ','.join(miss)))
                break
            html.append('<a class="pk" href="%s"><b>%s</b><div><span class="k">%s</span>%s</div></a>'
                        % (it['u'], it['n'], it['k'], it['title']))
        else:
            new = ('<aside class="mr-box"><div class="stt sm"><h2>اختيارات التحرير</h2></div>'
                   + ''.join(html) + '</aside>')
            if new != m.group(0):
                if CHECK:
                    problems.append('%s: picks differ from the registry' % page)
                else:
                    open(page, 'w', encoding='utf8').write(s[:m.start()] + new + s[m.end():])
                    changed += 1
    if problems:
        for p in problems:
            print('FAIL', p)
        return 1
    print('picks match the registry on every section page' if CHECK else 'picks rewritten: %d' % changed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
