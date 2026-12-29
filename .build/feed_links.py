#!/usr/bin/env python3
"""Put the feed autodiscovery links in every page head.

    python3 .build/feed_links.py           # write the links
    python3 .build/feed_links.py --check   # report only; exit 1 if any page is missing them

Every page points at feed.xml. A section front also points at its own feed, marked with a
title so a reader can tell the two apart. The link goes immediately before </head> and is
removed first if it is already there, so running the script twice changes nothing.
"""
import glob, os, re, sys

SITE = os.environ.get('MED7_SITE', '.') + '/'
SITE_FEED = '<link rel="alternate" type="application/rss+xml" title="موجة 7" href="https://mawja7.com/feed.xml">'
SECTION = {'tangier.html': 'tangier.xml', 'politics.html': 'politics.xml', 'economy.html': 'economy.xml',
           'sports.html': 'sports.xml', 'culture.html': 'culture.xml', 'world.html': 'world.xml',
           'society.html': 'society.xml', 'health.html': 'health.xml', 'tech.html': 'tech.xml'}
TITLES = {'tangier.html': 'طنجة', 'politics.html': 'سياسة', 'economy.html': 'اقتصاد',
          'sports.html': 'رياضة', 'culture.html': 'ثقافة', 'world.html': 'العالم',
          'society.html': 'مجتمع', 'health.html': 'صحة', 'tech.html': 'تقنية'}
MARK = 'rel="alternate" type="application/rss+xml"'
check = '--check' in sys.argv
changed = missing = 0
for p in sorted(glob.glob(SITE + '*.html')):
    name = os.path.basename(p)
    s = open(p, encoding='utf8').read()
    want = [SITE_FEED]
    if name in SECTION:
        want.append(f'<link rel="alternate" type="application/rss+xml" title="{TITLES[name]} — موجة 7" '
                    f'href="https://mawja7.com/{SECTION[name]}">')
    if '</head>' not in s:
        print('NO </head>:', name); missing += 1; continue
    stripped = re.sub(r'<link[^>]*' + re.escape(MARK) + r'[^>]*>', '', s)
    new = stripped.replace('</head>', ''.join(want) + '</head>', 1)
    if new == s:
        continue
    changed += 1
    if not check:
        open(p, 'w', encoding='utf8').write(new)
print(f'feed_links: {changed} page(s) needing the link, {missing} without a head' + ('' if check else ' — written'))
if check and (changed or missing):
    sys.exit(1)
