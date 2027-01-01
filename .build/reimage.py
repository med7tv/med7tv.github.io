#!/usr/bin/env python3
"""Change one article's photograph everywhere it appears, from the data file.

Usage:
    python3 .build/reimage.py <slug>

Edit the image block (url, credit, licence, crop) and the alt in
.build/articles/<slug>.json, then run this. It rewrites, from that one file:

  - the figure on the article page: the credit above the image, the picture, the alt
  - og:image and twitter:image in the page head
  - the homepage card, the section row and the clip thumbnail in the registries

Then run the generators and the preflight. Doing this by hand is how a page ends up
with a new picture credited to the old photographer.
"""
import rows_registry
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('b', os.path.join(HERE, 'build_article.py'))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
SITE = b.SITE
sys.path.insert(0, HERE)
import article_schema as schema  # noqa: E402


def main(argv):
    if len(argv) < 2:
        print('usage: reimage.py <slug>')
        return 2
    slug = argv[1]
    data_path = SITE + '.build/articles/%s.json' % slug
    if not os.path.exists(data_path):
        print('no data file for %s' % slug)
        return 1
    d = json.load(open(data_path, encoding='utf8'))
    page = slug + '.html'
    if not os.path.exists(SITE + page):
        print('%s is not published' % page)
        return 1

    errors, _ = schema.validate(d)
    errors = [e for e in errors if 'slug' not in e]  # the page exists by definition here
    if errors:
        for e in errors:
            print('FAIL:', e)
        return 1

    sec_page, sec_cls = schema.SECTIONS[d['section']]
    crop = d['image'].get('crop') or 'top'
    big = b.sized(d['image']['url'], 1200, 620, crop)
    th = b.thumb(d['image']['url'], 400, 207, crop)
    credit = b.credit_line(d['image'])

    s = open(SITE + page, encoding='utf8').read()
    fig = b.figure_html(d, sec_cls, big, credit)
    s, n = re.subn(r'<figure class="fig">.*?</figure>', lambda m: fig, s, count=1, flags=re.S)
    assert n == 1, 'no figure on %s' % page
    s = re.sub(r'(<meta property="og:image" content=")[^"]*(">)', lambda m: m.group(1) + big + m.group(2), s, count=1)
    s = re.sub(r'(<meta name="twitter:image" content=")[^"]*(">)', lambda m: m.group(1) + big + m.group(2), s, count=1)
    open(SITE + page, 'w', encoding='utf8').write(s)

    for reg in ('.build/home.json', '.build/rows.json', '.build/clips.json'):
        path = SITE + reg
        data = json.load(open(path, encoding='utf8'))
        hit = 0
        if reg.endswith('home.json'):
            for it in data['stories']:
                if it['u'] == page:
                    it['img'] = big
                    hit += 1
        elif reg.endswith('rows.json'):
            key = '%s|%s' % (sec_page, page)
            if key in data['rows']:
                # the whole-frame rule travels with the registry entry too (19 Dec): a
                # story shown whole on its page must not be cover-cropped on a card.
                data['rows'][key]['img'] = '<img src="%s" alt="%s" loading="lazy"%s>' % (
                    big, d['alt'],
                    ' style="object-fit:contain"' if d.get('fit') == 'full' else '')
                hit += 1
        else:
            for r in data:
                if r['u'] == page:
                    r['img'] = th
                    hit += 1
        json.dump(data, open(path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        if hit != 1:
            print('warn: %s had %d rows for %s' % (reg, hit, page))

    print('page     ', page)
    print('credit   ', credit)
    print('picture  ', big)
    print('alt      ', d['alt'])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
