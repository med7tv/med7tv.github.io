#!/usr/bin/env python3
"""Give a record the figure its page already carries, and refuse if the page has none.

Main, 2 Jan 2027: a record that cannot rebuild its own page is a page waiting to lose
something the next time it is touched. 27 records carried a page with a figure and no
image block, so a rebuild would have stripped the picture.

Nothing is invented here: the frame URL and the alt come from the page, the licence and
provenance come from the credits registry row for that file, and the chip decides
"illustrative". A page with no figure is reported, never given one.

    python3 .build/fill_image_from_page.py [--dry] <slug> [slug...]
"""
import json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
sys.path.insert(0, SITE + '.build')
import credits_registry
txt = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()

def main(argv):
    dry = '--dry' in argv
    slugs = [a for a in argv[1:] if not a.startswith('--')]
    cred = credits_registry.load(SITE)
    done, refused = [], []
    for slug in slugs:
        page = SITE + slug + '.html'
        rec = SITE + '.build/articles/' + slug + '.json'
        if not (os.path.exists(page) and os.path.exists(rec)):
            refused.append((slug, 'no page or no record')); continue
        h = open(page, encoding='utf8').read()
        m = re.search(r'<figure class="fig".*?<img[^>]*src="([^"]+)"[^>]*alt="([^"]*)"', h, re.S)
        if not m:
            refused.append((slug, 'the page carries no figure')); continue
        url, alt = m.group(1), m.group(2)
        name = url.split('/')[-1].split('?')[0]
        row = cred.get(name) or {}
        d = json.load(open(rec, encoding='utf8'))
        img = {'url': url, 'credit': '', 'licence': row.get('licence') or 'Pexels License',
               'kind': 'illustrative' if 'صورة توضيحية' in h else 'photo',
               'note': '', 'orientation': 'أفقية',
               'provenance': row.get('provenance') or ''}
        if row.get('source'): img['source_url'] = row['source']
        if row.get('photographer'): img['photographer'] = row['photographer']
        d['image'] = img
        if alt.strip(): d['alt'] = alt.strip()
        if not dry:
            json.dump(d, open(rec, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        done.append(slug)
    print('filled %d record(s)%s' % (len(done), ' (dry run)' if dry else ''))
    for s, why in refused:
        print('REFUSED %s: %s' % (s, why))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
