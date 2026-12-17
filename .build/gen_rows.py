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
                '<div><span class="k">%s</span><h3>%s</h3><p>%s</p><small>%s</small></div></a>'
                % (u, label, title, dek, date)), []
    return ('<a class="row" href="%s"><div class="ph %s">%s<span>%s</span></div>'
            '<div><span class="k">%s</span><h3>%s</h3><p>%s</p><small>%s</small></div></a>'
            % (u, cls, img, chip, label, title, dek, date)), []


def main():
    reg = json.load(open(REG, encoding='utf8'))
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
