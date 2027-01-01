#!/usr/bin/env python3
"""Build every section page's row list from .build/rows.json and the article pages.

Usage:
    python3 .build/gen_rows.py            # write the row lists
    python3 .build/gen_rows.py --check    # compare with what is in the pages, change nothing

One source: .build/rows.json holds, for each section, the order of its rows and each row's
own line, image and label. A section whose page carries a lead (`"lead": 1`) draws that lead
from the top of the same order, so the row list starts at the second item and the story is
never printed twice on one page. Title and date come from the article page unless the row
overrides them. The script refuses to write a row it cannot fill completely, rather than
leaving a blank in the page.
"""
# main, 31 Dec 2026: a page enters picks.json, home.json, rows.json or any other list only
# when its URL answers 200 on the served site - never when the item is built, approved or
# scheduled. Every dead link on the site came from that one habit. The guard for it is a
# check that every URL in these registries answers 200 before a push; this comment is the why.

import rows_registry
import re, json, os, sys

REG = '.build/rows.json'
CHECK = '--check' in sys.argv


def article(u):
    if not os.path.exists(u):
        return None
    s = open(u, encoding='utf8').read()
    h1 = re.search(r'<h1>(.*?)</h1>', s, re.S)
    dt = re.search(r'<b>نُشر:</b>\s*([^<·]*)', s)
    return {'title': re.sub(r'<[^>]+>', '', h1.group(1)).strip() if h1 else '',
            'date': dt.group(1).strip() if dt else ''}


# 31 Dec 2026: a row's picture may be a CC BY / CC BY-SA frame, and that licence obliges the
# credit to travel with the work. The row prints author, Commons and the licence name as plain
# text (no link: a nested anchor breaks the row parsers), and the story page carries the deed.
CREDITS_ROW = {}
try:
    CREDITS_ROW = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'credits.json'), encoding='utf8'))
except Exception:
    pass
_CC = re.compile(r'CC[ -]BY', re.I)


def credit_chip(img):
    """Nothing. Drissi, 1 Jan 2027 (01:05): no credit text under any picture, on any page.

    A row's picture carried author, «ويكيميديا كومنز» and the licence. That text is gone from
    the row, and the attribution lives on credits.html, which carries a complete row for every
    CC frame (author, title, source, licence, deed). The function stays because row_html calls
    it and an empty string is the honest answer.
    """
    return ''
    m = re.search(r'src="([^"]+)"', img or '')
    if not m:
        return ''
    f = os.path.basename(m.group(1).replace('https://mawja7.com/', ''))
    row = CREDITS_ROW.get(f) or CREDITS_ROW.get(re.sub(r'[tbc]\.jpg$', '.jpg', f)) or {}
    lic = (row.get('licence') or '').strip()
    if not _CC.search(lic):
        return ''
    who = (row.get('photographer') or '').strip()
    return '<span class="cred">%s</span>' % '، '.join([x for x in (who, 'ويكيميديا كومنز', lic) if x])


def row_html(u, r):
    a = article(u) or {}
    title = r.get('title') or a.get('title') or ''
    date = r.get('date') or a.get('date') or ''
    dek = r.get('dek') or ''
    chip = r.get('chip') or ''
    label = r.get('k') or ''
    cls = r.get('cls') or ''
    missing = [k for k, v in (('title', title), ('date', date), ('dek', dek), ('chip', chip), ('k', label), ('cls', cls)) if not v]
    if missing:
        return None, missing
    img = r.get('img') or ''
    if not img:
        # no picture: the row is its text, with no empty picture panel beside it
        return ('<a class="row nopic" href="%s">'
                '<div><span class="k">%s</span><h3>%s</h3><small>%s</small></div></a>'
                % (u, label, title, date)), []
    return ('<a class="row" href="%s"><div class="ph %s">%s<span>%s</span>%s</div>'
            '<div><span class="k">%s</span><h3>%s</h3><small>%s</small></div></a>'
            % (u, cls, img, chip, credit_chip(img), label, title, date)), []


def main():
    reg = rows_registry.load()
    problems, changed = [], 0
    for page, spec in reg['sections'].items():
        if not os.path.exists(page):
            problems.append(f'{page}: missing page')
            continue
        blocks = []
        # the page's lead shows the first item of the order, so the row list starts after it
        for u in spec['order'][spec.get('lead', 0):]:
            r = reg['rows'].get('%s|%s' % (page, u))
            if r is None:
                problems.append(f'{page}: {u} has no row data')
                continue
            html, missing = row_html(u, r)
            if html is None:
                problems.append(f'{page}: {u} cannot be filled ({", ".join(missing)})')
                continue
            blocks.append(html)
        if problems:
            continue
        # keep the page's container structure: same number of rows per group, in order
        s = open(page, encoding='utf8').read()
        ms = list(re.finditer(r'<a class="row(?: nopic)?" href="[^"]+">.*?</a>', s, re.S))
        groups = []
        cur = [ms[0]]
        for a, b in zip(ms, ms[1:]):
            if s[a.end():b.start()].strip() == '':
                cur.append(b)
            else:
                groups.append(cur)
                cur = [b]
        groups.append(cur)
        page_groups = [len(g) for g in groups]
        if page_groups != spec['groups']:
            if CHECK:
                problems.append(f'{page}: page has {page_groups} rows per block, registry says {spec["groups"]}')
                continue
            if len(page_groups) != len(spec['groups']):
                problems.append(f'{page}: page has {len(page_groups)} blocks, registry says {len(spec["groups"])}')
                continue
        sizes = [len(g) for g in groups] if CHECK else spec['groups']
        segs, pos = [], 0
        for n in sizes:
            segs.append(''.join(blocks[pos:pos + n]))
            pos += n
        out = s
        for g, seg in zip(reversed(groups), reversed(segs)):
            out = out[:g[0].start()] + seg + out[g[-1].end():]
        # main, 31 Dec 00:39: «المزيد» closes the grid, pointing at the section's own archive.
        # The foot link stays where it is. Inserted after the last row, in both modes, so the
        # check and the writer see the same page.
        arc = page.replace('.html', '-archive.html')
        chip = (reg['rows'].get('%s|%s' % (page, spec['order'][0])) or {}).get('chip') or ''
        more = ''
        if os.path.exists(arc) and chip:
            more = ('<p class="morel" style="text-align:center;margin:16px 0 6px">'
                    '<a href="%s" style="display:inline-block;border:1px solid #d9dde3;'
                    'border-radius:999px;padding:9px 20px;font-weight:700;color:#111;'
                    'text-decoration:none">المزيد من %s</a></p>' % (arc, chip))
        out = re.sub(r'<p class="morel".*?</p>', '', out, flags=re.S)
        if more:
            last = list(re.finditer(r'<a class="row(?: nopic)?" href="[^"]+">.*?</a>', out, re.S))[-1]
            out = out[:last.end()] + more + out[last.end():]

        if CHECK:
            if out != s:
                problems.append(f'{page}: generated rows differ from the page')
            continue
        if out != s:
            open(page, 'w', encoding='utf8').write(out)
            changed += 1
    if problems:
        for p in problems:
            print('FAIL', p)
        return 1
    print(('rows match the registry on every section page' if CHECK else f'section pages rewritten: {changed}'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
