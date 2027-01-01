#!/usr/bin/env python3
"""Put a published page into the lists that make it findable, deriving the entry from the page.

Main, 1 Jan 2027 07:27: ten story pages and the 07:00 edition answered 200, sat in the sitemap,
and were in no other list: search (idx.js) could not find them, five were in no section order,
and the edition was in no audio row. The build writes those entries when it publishes a page;
a page that reached the site another way has to be given them afterwards.

This reads the page itself (h1, dek, chip, breadcrumb, date line, body, figure) and writes:
  idx.js        the search entry, placed by its publication stamp
  .build/rows.json   its section's order and row (only when the section does not already list it)
  .build/published_at.json   a stamp, when the page has none (the drawer needs one to order it)

It refuses to invent: a field the page does not carry is a stop, not a default.

    python3 .build/repair_registry.py --dry  <slug> [slug...]
    python3 .build/repair_registry.py        <slug> [slug...]
"""
import rows_registry
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
sys.path.insert(0, HERE)
import build_article as BA  # noqa: E402

rd = lambda f: open(SITE + f, encoding='utf8').read()
wr = lambda f, s: open(SITE + f, 'w', encoding='utf8').write(s)
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت', 'شتنبر',
          'أكتوبر', 'نونبر', 'دجنبر']
DRY = '--dry' in sys.argv
slugs = [a for a in sys.argv[1:] if not a.startswith('--')]


def ar_date(epoch):
    d = datetime.datetime.utcfromtimestamp(int(epoch))
    return '%d %s %d' % (d.day, MONTHS[d.month - 1], d.year)


def field(pat, s, what, page):
    m = re.search(pat, s, re.S)
    if not m:
        raise SystemExit('repair: %s carries no %s' % (page, what))
    return m.group(1).strip()


def entry_for(page):
    s = rd(page)
    title = field(r'<h1[^>]*>(.*?)</h1>', s, 'h1', page)
    title = re.sub(r'<[^>]+>', '', title).strip()
    m = re.search(r'<p class="dek">(.*?)</p>', s, re.S)
    if not m:
        # some pages carry no dek line; the page's own description is its summary
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
    if not m:
        raise SystemExit('repair: %s carries no dek and no description' % page)
    dek = re.sub(r'<[^>]+>', '', m.group(1)).strip()
    m = re.search(r'class="chip"[^>]*>([^<]*)<', s)
    if m:
        chip, bc = m.group(1).strip(), field(r'(<nav class="bc">.*?</nav>)', s, 'breadcrumb', page)
        sec_page = re.findall(r'href="([a-z]+\.html)"', bc)[-1]
    elif page.startswith('bulletin-'):
        # an edition is not a section story: check_registry gives it its own class, reachable
        # from bulletin.html. It still belongs in search, so it gets an entry with the
        # programme's own name and no section order.
        chip, sec_page = 'دقيقة مع موجة 7', None
    else:
        raise SystemExit('repair: %s carries no section chip' % page)
    # the body, without the pieces that are not the story: breadcrumb, date line, headline,
    # dek, figure and its note, the related block and the follow line
    body = field(r'</h1>(.*?)(?:<div class="seealso"|<div class="rel|<footer)', s, 'body', page)
    body = re.sub(r'<(figure|figcaption|nav|div class="fignote").*?</\1>', ' ', body, flags=re.S)
    text = re.sub(r'<[^>]+>', ' ', body)
    text = re.sub(r'\s+', ' ', text).strip()
    fig = re.search(r'<figure[^>]*>.*?<img[^>]*src="([^"]+)"', s, re.S)
    img = fig.group(1) if fig else ''
    return {'t': title, 'u': page, 's': chip, 'd': dek, 'x': text,
            'sec_page': sec_page, 'img': img}


def main():
    st = json.load(open(SITE + '.build/published_at.json', encoding='utf8'))
    reg = rows_registry.load()
    idx_raw = rd('idx.js')
    head = 'window.IDX=['
    assert idx_raw.startswith(head), 'idx.js does not start with the expected head'
    arr, _ = json.JSONDecoder().raw_decode(idx_raw[len(head) - 1:])
    have = {e.get('u') for e in arr}
    stamp_of = lambda u: st.get(u, 0)
    added_idx = []
    for page in slugs:
        e = entry_for(page)
        if page not in st:
            # a page with no stamp takes its date from its own name when it carries one
            # (an edition is named bulletin-YYYY-MM-DD-HH), and never from a file mtime:
            # a fresh clone stamps every file with the checkout time.
            m = re.match(r'.*-(\d{4})-(\d{2})-(\d{2})(?:-\d+)?\.html$', page)
            if not m:
                raise SystemExit('repair: %s has no publication stamp and no date in its name'
                                 % page)
            st[page] = int(datetime.datetime(int(m.group(1)), int(m.group(2)),
                                             int(m.group(3)), 12, 0).timestamp())
            print('stamp    %s  %s' % (page, ar_date(st[page])))
        e['dt'] = ar_date(st[page])
        # the search entry goes where its stamp puts it: before the first older entry
        if page not in have:
            pos = len(arr)
            for i, old in enumerate(arr):
                if stamp_of(old.get('u')) < st[page]:
                    pos = i
                    break
            arr.insert(pos, {'t': e['t'], 'u': page, 's': e['s'], 'd': e['d'], 'dt': e['dt'],
                             'x': e['x']})
            added_idx.append(page)
        # the section order and its row
        if e['sec_page'] is None:
            print('section  %s  (an edition: no section order by design)' % page)
            continue
        sec = reg['sections'].get(e['sec_page'])
        if sec is None:
            raise SystemExit('repair: %s names a section page not in rows.json: %s'
                             % (page, e['sec_page']))
        if page not in sec['order']:
            sec['order'].insert(0, page)
            if sec.get('groups'):
                sec['groups'][0] += 1
            reg['rows']['%s|%s' % (e['sec_page'], page)] = {
                'u': page, 'dek': e['d'],
                'img': ('<img src="%s" alt="%s" loading="lazy">'
                        % (BA.thumb(e['img'], 400, 207, 'top'), e['t'].replace('"', '')))
                if e['img'] else '',
                'chip': e['s'], 'k': e['s'], 'cls': 'th'}
            print('section  %s  -> %s (position 1)' % (page, e['sec_page']))
        print('idx      %s  %s' % (page, 'added' if page in added_idx else 'already there'))
    if DRY:
        print('dry run: nothing written (%d idx entries, %d stamps)' % (len(added_idx), len(slugs)))
        return 0
    wr('idx.js', head + json.dumps(arr, ensure_ascii=False)[1:-1] + '];')
    json.dump(reg, open(SITE + '.build/rows.json', 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)
    rows_registry.split(reg)
    json.dump(st, open(SITE + '.build/published_at.json', 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)
    print('written: idx.js %d entries, rows.json, published_at.json' % len(arr))
    return 0


if __name__ == '__main__':
    sys.exit(main())
