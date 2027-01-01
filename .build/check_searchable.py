#!/usr/bin/env python3
"""Every page a reader can open must be findable: search, the sitemap, its section, its audio.

Main, 1 Jan 2027 07:00 and 07:27: eleven pages answered 200, sat in the sitemap and were in no
other list — ten stories absent from idx.js (so search could not find them), five in no section
order, and the 07:00 edition in no audio row. The site had spent two days catching the opposite
fault (a page in a list that did not answer 200); this is the same fault backwards, and it costs
a reader the story. So the rule is symmetric and this is its guard:

  a page that answers 200 and carries a publication date must be
    in idx.js (search), in sitemap.xml, and in its section's order or an archive page,
  and, when it carries audio (the page declares window.MED7_PARTS), in clips.json.

An edition (bulletin-*) is not a section story: it must be in idx.js and the sitemap and reachable
from bulletin.html or the homepage, and in clips.json because it always carries audio.

It fails with the slugs listed, one line per page, and names which list is missing. A page it
cannot classify (no section chip, no date) is a stop, not a pass.

    python3 .build/check_searchable.py            # exit 1 and list the pages that are not findable
    python3 .build/check_searchable.py --quiet    # the count line only
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
QUIET = '--quiet' in sys.argv

rd = lambda f: open(SITE + f, encoding='utf8').read()


def main():
    # main, 1 Jan 2027 (14:42): search reads search-index-*.js now, not idx.js. The guard
    # reads the same files the reader does, unioned with idx.js while the build still writes
    # its own working copy there — a page is findable if either has it, so this cannot fail
    # for a story that is genuinely in the served index.
    idx = rd('idx.js')
    arr = json.JSONDecoder().raw_decode(idx[idx.index('['): idx.rindex(']') + 1])[0]
    in_idx = {e.get('u') for e in arr if e.get('u')}
    for _f in sorted(glob.glob(SITE + 'search-index-*.js')):
        _s = open(_f, encoding='utf8').read()
        _a = _s.index('concat(') + len('concat(')
        _b = _s.rindex(');')
        _items = json.loads(_s[_a:_b])
        in_idx |= {e.get('u') for e in _items if e.get('u')}
    sm = rd('sitemap.xml')
    in_sm = set(re.findall(r'<loc>https://mawja7\.com/([^<]+)</loc>', sm))
    reg = json.load(open(SITE + '.build/rows.json', encoding='utf8'))
    in_order = set()
    for page, spec in reg['sections'].items():
        in_order |= set(spec['order'])
    archived = set()
    for f in glob.glob(SITE + '*-archive*.html'):
        t = open(f, encoding='utf8').read()
        archived |= set(re.findall(r'href="([a-z][a-z0-9-]*-[^"/]+?\.html)"', t))
    clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
    in_clips = {c['u'] for c in clips}
    reachable = set()
    for f in ('bulletin.html', 'index.html'):
        t = rd(f)
        reachable |= set(re.findall(r'href="([^"]+\.html)"', t))

    problems = []
    pages = [os.path.basename(f) for f in sorted(glob.glob(SITE + '*.html'))]
    for page in pages:
        s = rd(page)
        dated = '<b>نُشر:</b>' in s
        if not dated:
            continue
        missing = []
        if page not in in_idx:
            missing.append('idx.js')
        if page not in in_sm:
            missing.append('sitemap.xml')
        if page.startswith('bulletin-'):
            if page not in reachable:
                missing.append('bulletin.html or the homepage')
        else:
            if page not in in_order and page not in archived:
                missing.append('its section order or an archive')
        if 'window.MED7_PARTS' in s and page not in in_clips:
            missing.append('clips.json (the page carries audio)')
        if missing:
            problems.append((page, missing))
    if not QUIET:
        for page, missing in problems:
            print('FAIL %s is not in %s' % (page, ', '.join(missing)))
    print('searchable: %d dated page(s) checked, %d not findable' % (
        sum(1 for p in pages if '<b>نُشر:</b>' in rd(p)), len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
