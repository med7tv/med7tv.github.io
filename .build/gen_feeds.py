#!/usr/bin/env python3
"""Write feed.xml (site-wide, newest 50) and one feed per section front.

    python3 .build/gen_feeds.py            # write the feeds
    python3 .build/gen_feeds.py --check    # report only; exit 1 if a feed is stale or missing

A feed is a record of the pages, so it is built from the pages themselves: the title from
<title>, the summary from the description meta, the date from the JSON-LD datePublished and the
URL from the canonical link. rows.json decides which section a page belongs to; a page that is
in no section row is still eligible for the site-wide feed but never for a section feed.
"""
import glob, html, json, os, re, sys
from email.utils import format_datetime
from datetime import datetime, timezone

SITE = os.environ.get('MED7_SITE', '.') + '/'
BASE = 'https://mawja7.com/'
LIMIT = 50
FEEDS = {'tangier.html': 'tangier.xml', 'politics.html': 'politics.xml', 'economy.html': 'economy.xml',
         'sports.html': 'sports.xml', 'culture.html': 'culture.xml', 'world.html': 'world.xml',
         'society.html': 'society.xml', 'health.html': 'health.xml', 'tech.html': 'tech.xml'}
TITLES = {'tangier.html': 'طنجة', 'politics.html': 'سياسة', 'economy.html': 'اقتصاد',
          'sports.html': 'رياضة', 'culture.html': 'ثقافة', 'world.html': 'العالم',
          'society.html': 'مجتمع', 'health.html': 'صحة', 'tech.html': 'تقنية'}
SKIP = {'index.html', 'credits.html', 'about.html', 'privacy.html', 'contact.html',
        'video.html', 'videos.html', 'clips.html'} | set(FEEDS)


def page_info(p):
    s = open(p, encoding='utf8').read()
    m = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})"', s)
    if not m:
        return None
    t = re.search(r'<title>(.*?)</title>', s, re.S)
    d = re.search(r'<meta name="description" content="(.*?)"', s, re.S)
    c = re.search(r'rel="canonical" href="(.*?)"', s)
    if not (t and c):
        return None
    title = html.unescape(t.group(1)).strip()
    title = re.sub(r'\s*\|\s*موجة\s*7\s*$', '', title)   # the site suffix belongs on the channel, not the item
    return {'file': os.path.basename(p), 'title': title,
            'desc': html.unescape(d.group(1)).strip() if d else '',
            'url': c.group(1).strip(), 'date': m.group(1)}


def rfc822(d):
    return format_datetime(datetime.strptime(d, '%Y-%m-%d').replace(hour=6, tzinfo=timezone.utc))


def esc(x):
    return html.escape(x, quote=True)


def feed_xml(title, link, items):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
           f'<title>{esc(title)}</title>', f'<link>{esc(link)}</link>',
           f'<atom:link href="{esc(link)}" rel="self" type="application/rss+xml"/>',
           '<description>موجة 7 — أخبار المغرب والعالم</description>',
           '<language>ar</language>']
    if items:
        out.append(f'<lastBuildDate>{rfc822(items[0]["date"])}</lastBuildDate>')
    for it in items:
        out += ['<item>', f'<title>{esc(it["title"])}</title>', f'<link>{esc(it["url"])}</link>',
                f'<guid isPermaLink="true">{esc(it["url"])}</guid>',
                f'<pubDate>{rfc822(it["date"])}</pubDate>',
                f'<description>{esc(it["desc"])}</description>', '</item>']
    out.append('</channel></rss>')
    return '\n'.join(out) + '\n'


def main():
    check = '--check' in sys.argv
    pages = [p for p in sorted(glob.glob(SITE + '*.html'))
             if os.path.basename(p) not in SKIP]
    info = {}
    for p in pages:
        i = page_info(p)
        if i:
            info[i['file']] = i
    rows = json.load(open(SITE + '.build/rows.json', encoding='utf8'))['rows']
    member = {}
    for key in rows:
        sec, _, page = key.partition('|')
        member.setdefault(sec, set()).add(page)
    site_items = sorted(info.values(), key=lambda i: (i['date'], i['file']), reverse=True)[:LIMIT]
    stale = 0
    plan = {'feed.xml': ('موجة 7', BASE + 'feed.xml', site_items)}
    for sec, fn in FEEDS.items():
        items = [info[f] for f in member.get(sec, ()) if f in info]
        items.sort(key=lambda i: (i['date'], i['file']), reverse=True)
        plan[fn] = (TITLES[sec] + ' — موجة 7', BASE + fn, items[:LIMIT])
    for fn, (title, link, items) in plan.items():
        xml = feed_xml(title, link, items)
        path = SITE + fn
        old = open(path, encoding='utf8').read() if os.path.exists(path) else None
        if old != xml:
            stale += 1
            if not check:
                open(path, 'w', encoding='utf8').write(xml)
        print(f'{fn}: {len(items)} item(s), ' + ('stale' if old != xml else 'current'))
    print(f'gen_feeds: {len(plan)} feed(s), {stale} needing a write' +
          ('' if check else ' — written'))
    if check and stale:
        sys.exit(1)


if __name__ == '__main__':
    main()
