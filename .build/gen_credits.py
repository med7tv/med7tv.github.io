#!/usr/bin/env python3
"""Build credits.html: the one page that carries every picture's attribution.

Drissi's rule (15 Dec 2026, voice 142158674) keeps every credit off the picture, and the
licences that require attribution are still honoured: the photographer, the licence and a
link to the source live here instead. The page is built from .build/credits.json, which
build_article.py adds to for every new item, and from .build/images.json, which knows where
each picture came from.

Usage:
    python3 .build/gen_credits.py            # write credits.html
    python3 .build/gen_credits.py --check    # report only, exit 1 when the page is stale
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
TEMPLATE = SITE + 'about.html'
OUT = SITE + 'credits.html'

INTRO = ('كل صورة ننشرها مسجلة هنا: المصور والرخصة ورابط المصدر. لا نضع أي توقيع أو عبارة '
         'على الصورة نفسها، وهذا ما يطلبه صاحب الموقع، والحقوق محفوظة لأصحابها ومذكورة في هذه '
         'الصفحة. الصور التي لا تتطلب رخصة صاحبها توقيعا لا تظهر في القائمة إلا إذا عرفنا '
         'مصدرها.')


def load():
    credits = json.load(open(SITE + '.build/credits.json', encoding='utf8'))
    images = json.load(open(SITE + '.build/images.json', encoding='utf8'))
    by_file = {}
    for key, row in images.items():
        if isinstance(row, dict) and row.get('file'):
            by_file[row['file']] = row.get('source') or (key if key.startswith('http') else '')
        elif isinstance(row, dict) and not row.get('file') and key.startswith('http'):
            pass
    by_stem = {k.split('.')[0]: v for k, v in by_file.items()}
    rows = []
    for name, row in credits.items():
        source = row.get('source') or by_file.get(name, '') or by_stem.get(name.split('.')[0], '')
        rows.append({'file': name,
                     'photographer': (row.get('photographer') or '').strip(),
                     'licence': (row.get('licence') or '').strip(),
                     'source': source})
    rows.sort(key=lambda r: (r['photographer'].lower(), r['file']))
    return rows


def rows_html(rows):
    out = []
    for r in rows:
        who = html.escape(r['photographer'] or 'غير معروف')
        lic = html.escape(r['licence'] or 'رخصة لا تتطلب توقيعا')
        if r['source'].startswith('http'):
            src = '<a href="%s" rel="nofollow noopener" target="_blank">المصدر</a>' % html.escape(r['source'])
        else:
            src = ''
        out.append('<li data-file="%s" style="padding:8px 0;border-bottom:1px solid var(--line)">'
                   '<b>%s</b> — %s %s</li>' % (html.escape(r['file']), who, lic, src))
    return '\n'.join(out)


def page(rows):
    s = open(TEMPLATE, encoding='utf8').read()
    title = 'حقوق الصور ومصادرها | موجة 7'
    s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, s, count=1, flags=re.S)
    s = re.sub(r'(<meta name="description" content=")[^"]*(">)',
               lambda m: m.group(1) + 'حقوق الصور المنشورة على موجة 7: المصور والرخصة والمصدر' + m.group(2), s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*(">)',
               lambda m: m.group(1) + 'https://mawja7.com/credits.html' + m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*(">)',
               lambda m: m.group(1) + 'https://mawja7.com/credits.html' + m.group(2), s, count=1)
    # the template is about.html, so every social field has to be given this page's own
    # words: a card that says «عن موجة 7» on the credits page is the wrong page's title
    desc = 'حقوق الصور المنشورة على موجة 7: المصور والرخصة والمصدر'
    for attr in ('property="og:title"', 'name="twitter:title"'):
        s = re.sub(r'(<meta %s content=")[^"]*(">)' % re.escape(attr),
                   lambda m: m.group(1) + title + m.group(2), s, count=1)
    for attr in ('property="og:description"', 'name="twitter:description"'):
        s = re.sub(r'(<meta %s content=")[^"]*(">)' % re.escape(attr),
                   lambda m: m.group(1) + desc + m.group(2), s, count=1)
    body = ('<div class="wrap"><nav class="bc"><a href="index.html">الرئيسية</a> &#8250; '
            'حقوق الصور</nav><h1>حقوق الصور</h1>'
            '<p class="sub">%s</p>'
            '<div class="txt"><p>%d صورة مسجلة.</p><ul style="list-style:none;padding:0">%s</ul></div></div>'
            % (INTRO, len(rows), rows_html(rows)))
    # the template's content sits between the header and the footer
    start = s.index('<main') if '<main' in s else s.index('<footer')
    if '<main' in s:
        end = s.index('</main>') + len('</main>')
    else:
        end = start
    s = s[:start] + body + s[end:]
    return s


def main():
    rows = load()
    out = page(rows)
    check = '--check' in sys.argv
    old = open(OUT, encoding='utf8').read() if os.path.exists(OUT) else ''
    if old == out:
        print('credits.html is current:', len(rows), 'pictures')
        return 0
    if check:
        print('credits.html is stale:', len(rows), 'pictures would be listed')
        return 1
    open(OUT, 'w', encoding='utf8').write(out)
    print('credits.html written:', len(rows), 'pictures')
    return 0


if __name__ == '__main__':
    sys.exit(main())
