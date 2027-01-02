#!/usr/bin/env python3
"""Rebuild a story's record from the page it published, and refuse if the page is silent.

Main, 2 Jan 2027: sixteen pages stamped today have no record because their data files died in
the environment wipe. Declaring them debt would gut the record guard on its first day, and a
record that says "we do not know" is not the same as no record. So the record is rebuilt from
what the page itself says: the title, the summary box, the body, the date, and the attribution
the page prints. A page that names no source at all is NOT given an invented one - it stops
here and is reported, because that silence is a finding about the page, not an excuse.

    python3 .build/record_from_page.py <slug> [slug...]
    python3 .build/record_from_page.py --dry <slug> [slug...]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import article_schema as schema  # noqa: E402

SECTION = {'tan': 'طنجة', 'pol': 'سياسة', 'eco': 'اقتصاد', 'sport': 'رياضة',
           'cul': 'ثقافة وفن', 'world': 'حول العالم', 'soc': 'مجتمع', 'health': 'صحة',
           'sci': 'علوم وتكنولوجيا'}
txt = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def build(slug):
    page = slug + '.html'
    if not os.path.exists(page):
        return None, 'no page'
    html = open(page, encoding='utf8').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
    if not m:
        return None, 'no h1'
    title = txt(m.group(1))
    body_block = re.search(r'<div class="txt">(.*?)</div>', html, re.S)
    if not body_block:
        return None, 'no body block'
    body = [txt(p) for p in re.findall(r'<p[^>]*>(.*?)</p>', body_block.group(1), re.S)]
    body = [p for p in body if p]
    sumbox = re.search(r'<div class="sumbox">(.*?)</div>', html, re.S)
    summary = ''
    if sumbox:
        ps = [txt(p) for p in re.findall(r'<p[^>]*>(.*?)</p>', sumbox.group(1), re.S)]
        summary = ps[0] if ps else txt(sumbox.group(1)).replace('الخلاصة', '').strip()
    date = ''
    d = re.search(r'<div class="dates"><b>نُشر:</b>\s*([^<]+)</div>', html)
    if d:
        date = txt(d.group(1))
    srcs = []
    for blk in re.findall(r'<p class="srcs"[^>]*>(.*?)</p>', html, re.S):
        t = txt(blk).replace('المصدر:', '').replace('المصادر:', '').strip()
        if t and t not in srcs:
            srcs.append(t)
    if not srcs:
        return None, 'the page names no source'
    keys = []
    ul = re.search(r'<ul[^>]*>(.*?)</ul>', html, re.S)
    if ul:
        keys = [txt(k) for k in re.findall(r'<li[^>]*>(.*?)</li>', ul.group(1), re.S)]
        keys = [k for k in keys if k][:5]
    prefix = slug.split('-')[0]
    rec = {'section': SECTION.get(prefix, ''), 'title': title, 'short': title,
           'dek': summary, 'body': body, 'summary': summary, 'keys': keys,
           'sources': [{'name': s, 'outlet': '', 'url': '', 'date': 'undated'} for s in srcs],
           'slug': slug, 'date': date,
           'record_rebuilt': 'rebuilt from the served page on 2 Jan 2027: the desk data file '
                             'died in the environment wipe. Sources are the page\'s own words.'}
    errs, _warns = schema.validate(rec)
    # the page exists: this is a rebuild of its record, not a new item
    errs = [e for e in errs if 'already exists; a new item needs its own name' not in e]
    if errs:
        return None, 'schema refused it: ' + '; '.join(errs[:3])
    return rec, None


def main(argv):
    dry = '--dry' in argv
    slugs = [a for a in argv[1:] if not a.startswith('--')]
    bad = 0
    for slug in slugs:
        rec, why = build(slug)
        if rec is None:
            print('STOP  %s: %s' % (slug, why))
            bad += 1
            continue
        if dry:
            print('ok    %s: %d paragraph(s), %d source(s)' % (slug, len(rec['body']), len(rec['sources'])))
            continue
        out = '.build/articles/%s.json' % slug
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump(rec, open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        print('wrote %s (%d paragraph(s), %d source(s))' % (out, len(rec['body']), len(rec['sources'])))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
