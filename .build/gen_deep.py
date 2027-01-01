#!/usr/bin/env python3
"""Continuation and archive for every section front.

Main, 28 Dec 2026 (23:48), from him via the comparison: a section front dead-ends — no page 2,
no archive, no way back to an older month. The fronts already carry every story in the registry
(reconciled 29 Dec 05:02: 451 article pages, all 451 in exactly one section order, none missing),
so this is about shape, not about finding lost stories.

What it writes:
  <sec>-2.html, -3.html …   the stories after the first 50, in 50s, in the section's own shell
  <sec>-archive.html        every story of the section, grouped by month
  the front's pager         a labelled row: «صفحة أقدم» and «أرشيف القسم»
and it adds every page it writes to sitemap.xml.

Usage:
    python3 .build/gen_deep.py --check [--only politics.html]
    python3 .build/gen_deep.py --write [--only politics.html]
"""
import rows_registry
import html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_rows  # row_html, article

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
REG = SITE + '.build/rows.json'
PER = 50
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت', 'شتنبر',
          'أكتوبر', 'نونبر', 'دجنبر']
AR = re.compile(r'<div class="dates"><b>نُشر:</b>\s*(\d{1,2})\s+(\S+)\s+(\d{4})')


def wr(name, s):
    open(SITE + name, 'w', encoding='utf8').write(s)


def rd(name):
    return open(SITE + name, encoding='utf8').read()


def section_name(page):
    s = rd(page)
    m = re.search(r'<h1 class="sh">(.*?)</h1>', s, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else page[:-5]


def date_of(u):
    m = AR.search(rd(u))
    if not m:
        return ''
    d, mon, y = int(m.group(1)), m.group(2), int(m.group(3))
    if mon not in MONTHS:
        return ''
    return '%04d-%02d-%02d' % (y, MONTHS.index(mon) + 1, d)


def rows_for(reg, page, items):
    out, missing = [], []
    for u in items:
        r = reg['rows'].get('%s|%s' % (page, u))
        if r is None:
            missing.append(u)
            continue
        h, miss = gen_rows.row_html(u, r)
        if h is None:
            missing.append('%s (%s)' % (u, ','.join(miss)))
            continue
        out.append(h)
    return ''.join(out), missing


def pager(prev_href, prev_text, next_href, next_text, arch_href, arch_text):
    parts = []
    if prev_href:
        parts.append('<a href="%s">&#8250; %s</a>' % (prev_href, prev_text))
    if next_href:
        parts.append('<a href="%s">%s &#8249;</a>' % (next_href, next_text))
    parts.append('<a href="%s">%s</a>' % (arch_href, arch_text))
    return '<nav class="bc pgnav">%s</nav>' % ' &middot; '.join(parts)


def page_shell(front, title, crumb_html, body_html, canon):
    s = rd(front)
    s = re.sub(r'<title>.*?</title>', '<title>%s | موجة 7</title>' % html.escape(title), s, count=1, flags=re.S)
    s = re.sub(r'<link rel="canonical" href="[^"]*">',
               '<link rel="canonical" href="https://mawja7.com/%s">' % canon, s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">',
               '<meta property="og:url" content="https://mawja7.com/%s">' % canon, s, count=1)
    for attr in ('property="og:title"', 'name="twitter:title"'):
        s = re.sub(r'<meta %s content="[^"]*">' % re.escape(attr),
                   '<meta %s content="%s">' % (attr, html.escape(title + ' | موجة 7', quote=True)), s, count=1)
    # main, 30 Dec 2026 19:16: a page may inherit what is identical on every page, and must
    # write everything that names the page itself. The front this copies names itself in its
    # description, its social image and its structured data, so all three are written here.
    desc = '%s: أخبار القسم على موجة 7.' % title
    for attr in ('property="og:description"', 'name="twitter:description"'):
        s = re.sub(r'<meta %s content="[^"]*">' % re.escape(attr),
                   '<meta %s content="%s">' % (attr, html.escape(desc, quote=True)), s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*">',
               '<meta name="description" content="%s">' % html.escape(desc, quote=True), s, count=1)
    for attr in ('property="og:image"', 'name="twitter:image"'):
        s = re.sub(r'<meta %s content="[^"]*">' % re.escape(attr),
                   '<meta %s content="https://mawja7.com/icon-512.png">' % attr, s, count=1)
    ld = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, re.S)
    if ld:
        try:
            j = json.loads(ld.group(2))
        except Exception:
            j = None
        if isinstance(j, dict):
            j['url'] = 'https://mawja7.com/' + canon
            j['name'] = title
            if isinstance(j.get('mainEntityOfPage'), dict):
                j['mainEntityOfPage']['@id'] = 'https://mawja7.com/' + canon
            s = s[:ld.start(2)] + json.dumps(j, ensure_ascii=False) + s[ld.end(2):]
    body = ('<main class="wrap"><h1 class="sh">%s</h1><nav class="bc">%s</nav>%s</main>'
            % (html.escape(title), crumb_html, body_html))
    m = re.search(r'<main class="wrap">.*?</main>', s, re.S)
    assert m, 'no main in %s' % front
    return s[:m.start()] + body + s[m.end():]


def build_section(reg, page, write, problems):
    sec = section_name(page)
    spec = reg['sections'][page]
    front_list = spec['order']            # what the front page carries (capped)
    front = front_list
    order = front_list + spec.get('older', [])  # everything the section has, newest first
    lead = spec.get('lead', 0)
    front_rows = front[lead:]
    rest = order[len(front_list):]
    made = []
    # continuation pages
    chunks = [rest[i:i + PER] for i in range(0, len(rest), PER)]
    for i, chunk in enumerate(chunks, start=2):
        name = '%s-%d.html' % (page[:-5], i)
        body, missing = rows_for(reg, page, chunk)
        if missing:
            problems.append('%s: %d row(s) cannot be filled: %s' % (name, len(missing), ', '.join(missing[:3])))
            continue
        nxt = ('%s-%d.html' % (page[:-5], i + 1), 'صفحة أقدم') if i <= len(chunks) else (None, None)
        prv = ('%s.html' % page[:-5], 'الأحدث') if i == 2 else ('%s-%d.html' % (page[:-5], i - 1), 'الأحدث')
        pg = pager(prv[0], prv[1], nxt[0], nxt[1], '%s-archive.html' % page[:-5], 'أرشيف القسم')
        crumb = ('<a href="index.html">الرئيسية</a> &#8250; <a href="%s">%s</a> &#8250; صفحة %d'
                 % (page, html.escape(sec), i))
        out = page_shell(page, '%s — صفحة %d' % (sec, i), crumb, body + pg, name)
        made.append(name)
        if write:
            wr(name, out)
    # the archive, by month
    dated = [(date_of(u), u) for u in order]
    by_month = {}
    for d, u in dated:
        key = d[:7] if d else '0000-00'
        by_month.setdefault(key, []).append(u)
    parts = []
    for key in sorted(by_month, reverse=True):
        if key == '0000-00':
            label = 'بلا تاريخ'
        else:
            y, m = key.split('-')
            label = '%s %s' % (MONTHS[int(m) - 1], y)
        body, missing = rows_for(reg, page, by_month[key])
        if missing:
            problems.append('%s-archive: %d row(s) cannot be filled' % (page[:-5], len(missing)))
        parts.append('<div class="stt sm"><h2>%s</h2></div>%s' % (html.escape(label), body))
    arch = '%s-archive.html' % page[:-5]
    crumb = '<a href="index.html">الرئيسية</a> &#8250; <a href="%s">%s</a> &#8250; أرشيف' % (page, html.escape(sec))
    pg = pager('%s.html' % page[:-5], 'أحدث الأخبار', None, None, arch, 'هذه الصفحة')
    out = page_shell(page, 'أرشيف %s' % sec, crumb,
                     ''.join(parts) + pg, arch)
    made.append(arch)
    if write:
        wr(arch, out)
    # the front: cap its rows at 50 and give it the labelled pager
    front = rd(page)
    pg_front = pager(None, None, ('%s-2.html' % page[:-5]) if chunks else None, 'صفحة أقدم',
                     arch, 'أرشيف القسم')
    if 'class="bc pgnav"' in front:
        front = re.sub(r'<nav class="bc pgnav">.*?</nav>', pg_front, front, count=1, flags=re.S)
    else:
        front = front.replace('</main>', pg_front + '</main>', 1)
    if write:
        wr(page, front)
    print('%-16s order %3d | front %2d | pages %s | archive %s'
          % (page, len(order), len(front_list),
             ', '.join(made[:-1]) or '-', made[-1]))
    return made + [page]


def sitemap(pages, write, problems):
    s = rd('sitemap.xml')
    have = set(re.findall(r'<loc>https://mawja7\.com/([^<]+)</loc>', s))
    add = [p for p in pages if p not in have]
    if not add:
        print('sitemap: already lists every page this pass writes')
        return
    assert s.rstrip().endswith('</urlset>'), 'sitemap: no </urlset> at the tail'
    today = '2026-12-29'
    block = ''.join('  <url>\n    <loc>https://mawja7.com/%s</loc>\n    <lastmod>%s</lastmod>\n'
                    '    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>\n'
                    % (p, today) for p in add)
    s2 = s.replace('</urlset>', block + '</urlset>', 1)
    print('sitemap: %d new url(s)' % len(add))
    if write:
        wr('sitemap.xml', s2)


def main(argv):
    write = '--write' in argv
    only = None
    if '--only' in argv:
        only = argv[argv.index('--only') + 1]
    reg = json.load(open(REG, encoding='utf8'))
    problems, new = [], []
    for page in reg['sections']:
        if only and page != only:
            continue
        new += build_section(reg, page, write, problems)
    if not only:
        sitemap(sorted(set(new)), write, problems)
    if problems:
        for p in problems:
            print('FAIL', p)
        return 1
    print('%s: %d page(s)' % ('written' if write else 'checked', len(set(new))))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
