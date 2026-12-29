#!/usr/bin/env python3
"""JSON-LD for every page: NewsArticle on stories, WebSite on the homepage, CollectionPage on
a section, and a BreadcrumbList wherever there is a trail.

The blocks are written into the page itself, between two markers, so a rebuild replaces them
instead of stacking a second copy. `check_structured.py` is the test that they are still there
and still say the right thing.

Usage:
    from structured import blocks_for_article, blocks_for_home, blocks_for_section, inject
"""
import html
import json
import re

SITE = 'https://mawja7.com/'
NAME = 'موجة 7'
EDITOR = 'هيئة تحرير موجة 7'
LOGO = SITE + 'logo-600.png'
LOGO_W, LOGO_H = 600, 179
START, END = '<!--ld-->', '<!--/ld-->'
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6,
          'يوليوز': 7, 'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}

BULLETIN_NAME = 'دقيقة مع موجة 7'

ORG = {'@type': 'Organization', 'name': NAME,
       'logo': {'@type': 'ImageObject', 'url': LOGO, 'width': LOGO_W, 'height': LOGO_H}}


def txt(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).strip()


def iso_date(ar):
    """«16 دجنبر 2026» -> «2026-12-16»; '' when the line is not a date."""
    m = re.search(r'(\d{1,2})\s+(\S+)\s+(20\d\d)', ar or '')
    if not m:
        return ''
    day, month, year = m.group(1), MONTHS.get(m.group(2), 0), m.group(3)
    if not month:
        return ''
    return '%s-%02d-%02d' % (year, month, int(day))


def page_facts(page):
    """What a page says about itself, read from the markup that is already there."""
    def one(pat, flags=0):
        m = re.search(pat, page, flags)
        return txt(m.group(1)) if m else ''
    f = {
        'url': one(r'<meta property="og:url" content="([^"]+)"'),
        'title': one(r'<h1>(.*?)</h1>', re.S),
        'dek': one(r'<meta property="og:description" content="([^"]+)"'),
        'image': one(r'<meta property="og:image" content="([^"]+)"'),
        'section': one(r'<span class="chip">(.*?)</span>'),
        'date': '', 'modified': '',
        'article': '<main class="wrap artw">' in page,
    }
    # «نُشر: 6 دجنبر 2026 · عُدّل: 7 دجنبر 2026» - the second date is the modification
    d = re.search(r'<div class="dates">(.*?)</div>', page, re.S)
    if d:
        inner = d.group(1)
        pub = re.search(r'نُشر:</b>\s*([^<·]+)', inner)
        mod = re.search(r'عُدّل:</b>\s*([^<·]+)', inner)
        f['date'] = iso_date(pub.group(1) if pub else inner)
        f['modified'] = iso_date(mod.group(1)) if mod else f['date']
    m = re.search(r'<nav class="bc"><a href="index.html">[^<]*</a>\s*&#8250;\s*<a href="([^"]+)">([^<]+)</a>', page)
    f['section_page'] = m.group(1) if m else ''
    f['section_name'] = txt(m.group(2)) if m else f['section']
    return f


def article_blocks(f):
    article = {
        '@context': 'https://schema.org',
        '@type': 'NewsArticle',
        'headline': f['title'],
        'description': f['dek'],
        'datePublished': f['date'],
        'dateModified': f['modified'] or f['date'],
        'author': {'@type': 'Organization', 'name': EDITOR},
        'publisher': ORG,
        'image': [f['image']],
        'mainEntityOfPage': {'@type': 'WebPage', '@id': f['url']},
        'url': f['url'],
        'articleSection': f['section'] or f['section_name'],
        'inLanguage': 'ar',
        'isAccessibleForFree': True,
    }
    trail = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية', 'item': SITE + 'index.html'},
            {'@type': 'ListItem', 'position': 2, 'name': f['section_name'],
             'item': SITE + f['section_page']},
            {'@type': 'ListItem', 'position': 3, 'name': f['title'], 'item': f['url']},
        ],
    }
    return [article, trail]


def home_blocks(f):
    site = {
        '@context': 'https://schema.org',
        '@type': 'WebSite',
        'name': NAME,
        'url': SITE,
        'inLanguage': 'ar',
        'publisher': ORG,
        'potentialAction': {
            '@type': 'SearchAction',
            'target': {'@type': 'EntryPoint',
                       'urlTemplate': SITE + 'search.html?q={search_term_string}'},
            'query-input': 'required name=search_term_string',
        },
    }
    return [site]


def section_blocks(page, f):
    """A section page: the collection, its newest stories, and the trail back to the front."""
    m = re.search(r'<nav class="bc"><a href="index.html">[^<]*</a>\s*&#8250;\s*<b>([^<]+)</b>', page)
    name = txt(m.group(1)) if m else ''
    if not name:
        m2 = re.search(r'<title>([^|<]+)', page)
        name = txt(m2.group(1)) if m2 else NAME
    items = []
    # the lead card is «sfeat», the rest are «row» cards: both are stories on this page
    for n, m3 in enumerate(re.finditer(r'<a class="(?:sfeat|row)" href="([^"]+)"', page), 1):
        items.append({'@type': 'ListItem', 'position': n, 'url': SITE + m3.group(1)})
        if n >= 10:
            break
    coll = {
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        'name': name,
        'url': f['url'],
        'inLanguage': 'ar',
        'isPartOf': {'@type': 'WebSite', 'name': NAME, 'url': SITE},
    }
    if items:
        coll['mainEntity'] = {'@type': 'ItemList', 'itemListElement': items}
    trail = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية', 'item': SITE + 'index.html'},
            {'@type': 'ListItem', 'position': 2, 'name': name, 'item': f['url']},
        ],
    }
    return [coll, trail]


def bulletin_edition_blocks(f):
    """A bulletin edition is an Article, not a news story: it is a daily round-up of stories we
    already published, dated with its own edition date (main, 29 Dec 2026)."""
    art = {
        '@context': 'https://schema.org',
        '@type': 'Article',
        'headline': f['title'],
        'description': f['dek'],
        'datePublished': f['date'],
        'dateModified': f['modified'] or f['date'],
        'author': {'@type': 'Organization', 'name': EDITOR},
        'publisher': ORG,
        'image': [f['image']],
        'mainEntityOfPage': {'@type': 'WebPage', '@id': f['url']},
        'url': f['url'],
        'articleSection': f['section'] or f['section_name'],
        'inLanguage': 'ar',
        'isAccessibleForFree': True,
    }
    trail = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية', 'item': SITE + 'index.html'},
            {'@type': 'ListItem', 'position': 2, 'name': f['section_name'] or BULLETIN_NAME,
             'item': SITE + 'bulletin.html'},
            {'@type': 'ListItem', 'position': 3, 'name': f['title'], 'item': f['url']},
        ],
    }
    return [art, trail]


def bulletin_index_blocks(page, f):
    """The bulletin's front page: a collection of editions, not a story."""
    items = []
    for n, m in enumerate(re.finditer(r'<a class="bcard" href="([^"]+)"', page), 1):
        items.append({'@type': 'ListItem', 'position': n, 'url': SITE + m.group(1)})
    coll = {
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        'name': BULLETIN_NAME,
        'description': f['dek'] or '',
        'url': f['url'],
        'inLanguage': 'ar',
        'isPartOf': {'@type': 'WebSite', 'name': NAME, 'url': SITE},
    }
    if items:
        coll['mainEntity'] = {'@type': 'ItemList', 'itemListElement': items}
    trail = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية', 'item': SITE + 'index.html'},
            {'@type': 'ListItem', 'position': 2, 'name': BULLETIN_NAME, 'item': f['url']},
        ],
    }
    return [coll, trail]


def render(blocks):
    # one <script> per object: a single script may hold one JSON value, not two
    parts = ['<script type="application/ld+json">\n%s\n</script>'
             % json.dumps(b, ensure_ascii=False, separators=(',', ':')) for b in blocks]
    return '%s\n%s\n%s' % (START, '\n'.join(parts), END)


def inject(page, blocks):
    """Put the blocks in the head, replacing any block a previous build left there."""
    block = render(blocks)
    if START in page and END in page:
        return re.sub(re.escape(START) + r'.*?' + re.escape(END), lambda m: block, page, flags=re.S)
    if '</head>' not in page:
        raise SystemExit('no </head> to put the JSON-LD in')
    return page.replace('</head>', block + '\n</head>', 1)
