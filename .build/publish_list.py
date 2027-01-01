#!/usr/bin/env python3
"""One human-readable list of everything published, and a check that it agrees with the sitemap.

Usage:
    python3 .build/publish_list.py          # rebuild published.html from the article pages
    python3 .build/publish_list.py --check  # report disagreements with sitemap.xml, change nothing

The truth is the article pages themselves: every page matching the article pattern is a
published story, and its date, section, title and clip number are read from that page (the
clip number from .build/clips.json). Both published.html and sitemap.xml are meant to
describe that same set, so a page in one and not the other is a defect.
"""
import re, os, sys, json, glob

ART = re.compile(r'^(tan|pol|eco|sport|cul|world|health|soc|tech|live)-')
UTIL = {'index.html', 'about.html', 'audio.html', 'brief.html', 'credits.html', 'published.html',
        'radio.html', 'search.html', '404.html'}
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6, 'يوليوز': 7,
          'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}


def adate(s):
    m = re.search(r'(\d{1,2})\s+(\S+)\s+(\d{4})', s)
    return (int(m.group(3)), MONTHS.get(m.group(2), 0), int(m.group(1))) if m else (0, 0, 0)


def is_article(f):
    """A story is a page that carries the publication line, whatever its file name looks like.

    The old test was the section prefix (cul-, soc-, ...), which silently dropped every story
    slugged with the long section name (culture-..., society-..., tangier-...). The page itself
    is the truth: if it says when it was published, it is a published story.
    """
    if f in UTIL:
        return False
    return '\u0646\u064f\u0634\u0631:' in open(f, encoding='utf8').read()


def articles():
    out = []
    for f in sorted(glob.glob('*.html')):
        if not is_article(f):
            continue
        s = open(f, encoding='utf8').read()
        d = re.search(r'<b>نُشر:</b>\s*([^<·]*)', s)
        t = re.search(r'<h1>(.*?)</h1>', s, re.S)
        c = re.search(r'<span class="chip">([^<]*)</span>', s)
        out.append({'u': f, 'date': d.group(1).strip() if d else '', 'dt': adate(d.group(1)) if d else (0, 0, 0),
                    't': re.sub(r'<[^>]+>', '', t.group(1)).strip() if t else f,
                    's': c.group(1).strip() if c else ''})
    # within one day, order by when the story actually went up, not by file name:
    # the same-day lead has to be the newest story (Drissi, 20 Dec 2026)
    pub = json.load(open('.build/published_at.json', encoding='utf8')) \
        if os.path.exists('.build/published_at.json') else {}
    # A page with no stamp stops the build. The old fallback to the file's mtime always
    # answered, so an unstamped story was ordered by when its file was written and nothing
    # complained (25 Dec 2026). gen_published_at runs before this and stamps every page, so
    # reaching this line without a stamp means the record itself is broken.
    missing = [a['u'] for a in out if a['u'] not in pub]
    if missing:
        for u in missing:
            print('FAIL %s has no stamp in .build/published_at.json' % u)
        raise SystemExit('FAILED %d article page(s) have no publication stamp' % len(missing))
    ts = lambda u: pub[u]
    out.sort(key=lambda a: (tuple(-x for x in a['dt']), -ts(a['u']), a['u']))
    return out


def clips():
    if not os.path.exists('.build/clips.json'):
        return {}
    return {r['u']: r['n'] for r in json.load(open('.build/clips.json', encoding='utf8'))}


def sitemap_urls():
    s = open('sitemap.xml', encoding='utf8').read()
    # the home page is listed as the bare domain, so the capture allows an empty path
    return set(re.findall(r'<loc>https://mawja7\.com/([^<]*)</loc>', s))


def videos():
    """The reels we make ourselves. They are not articles, so they never appear in the
    article scan; without this block a video page would be published and unlisted.
    27 Dec 2026: the first one went up, so the list had to learn the word."""
    try:
        listed = json.load(open('.build/videos.json', encoding='utf8')).get('videos', [])
    except Exception:
        return []
    # 1 Jan 2027: the list carried eight entries whose page is not on the site — six reels from
    # the video section that was withdrawn on 31 Dec, and two planned reels that are stamped and
    # not built. A list of published things may only name published things, so an entry without
    # its page is skipped here and said out loud rather than linked to a 404.
    keep = []
    for v in listed:
        page = v.get('page')
        if page and os.path.exists(page):
            keep.append(v)
        else:
            print('skip video entry with no page: %s' % page)
    return keep


def build():
    arts, cl = articles(), clips()
    rows = []
    for v in sorted(videos(), key=lambda v: v.get('published', ''), reverse=True):
        rows.append(
            '<div class="pubrow"><small>%s</small><span class="k">فيديو</span>'
            '<a href="%s">%s</a><span class="pcl">ريل %d ثانية</span></div>' % (
                v.get('published', ''), v.get('page', ''), v.get('title', ''), int(v.get('seconds') or 0)))
    for a in arts:
        n = cl.get(a['u'])
        rows.append(
            '<div class="pubrow"><small>%s</small><span class="k">%s</span>'
            '<a href="%s">%s</a>%s</div>' % (
                a['date'], a['s'], a['u'], a['t'],
                '<span class="pcl">مقطع %d</span>' % n if n else ''))
    tpl = open('about.html', encoding='utf8').read()
    head = ('<style>.pubrow{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;'
            'padding:9px 0;border-bottom:1px solid #0001}.pubrow small{color:#666;min-width:104px}'
            '.pubrow a{flex:1;min-width:200px;font-weight:600}.pcl{color:#666;font-size:12px}</style>')
    body = ('<main class="wrap"><h1 class="sh">ما نُشر</h1><div class="txt abt">'
            '<p>كل مادة نشرت على الموقع، من الأحدث إلى الأقدم: التاريخ، القسم، العنوان، ورقم المقطع الصوتي إن وُجد. '
            'عدد المواد: %d.</p>%s%s</div></main>') % (len(arts), ''.join(rows), head)
    s = re.sub(r'<main class="wrap">.*?</main>', body, tpl, flags=re.S)
    s = s.replace('<title>عن موجة 7</title>', '<title>ما نُشر | موجة 7</title>')
    # a working list for us, not a page for search engines
    s = s.replace('<meta name="viewport"', '<meta name="robots" content="noindex, nofollow"><meta name="viewport"', 1)
    s = s.replace('<meta name="description" content="عن موجة 7">',
                  '<meta name="description" content="كل ما نشر على موجة 7، بالتاريخ والقسم ورقم المقطع الصوتي">')
    s = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="https://mawja7.com/published.html">', s)
    # the page is built from about.html, which names itself in og:url and in the card text
    s = re.sub(r'(<meta property="og:url" content=")[^"]*(">)',
               lambda m: m.group(1) + 'https://mawja7.com/published.html' + m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*(">)',
               lambda m: m.group(1) + 'كل ما نشر على موجة 7، بالتاريخ والقسم ورقم المقطع الصوتي' + m.group(2), s, count=1)
    open('published.html', 'w', encoding='utf8').write(s)
    print('published.html written:', len(arts), 'articles')


def check():
    arts = {a['u'] for a in articles()}
    sm = sitemap_urls()
    missing_in_sitemap = sorted(arts - sm)
    missing_on_site = sorted(u for u in sm - arts if u.endswith('.html') and not os.path.exists(u))
    other = sorted(u for u in sm - arts if not ART.match(u))
    if missing_in_sitemap:
        print('FAIL published but not in sitemap:', missing_in_sitemap[:8])
    if missing_on_site:
        print('FAIL in sitemap but no page:', missing_on_site[:8])
    if missing_in_sitemap or missing_on_site:
        print('the article pages are the truth; sitemap.xml has drifted')
        return 1
    unlisted = []
    for f in sorted(glob.glob('*.html')):
        if f in arts or 'noindex' in open(f, encoding='utf8').read(4000):
            continue
        key = '' if f == 'index.html' else f
        if key not in sm:
            unlisted.append(f)
    if unlisted:
        print('FAIL page a reader can reach and a search engine cannot:', unlisted[:8])
        print('add these to sitemap.xml')
        return 1
    print('sitemap agrees with the %d article pages (%d other URLs listed), and lists every page a reader can reach' % (len(arts), len(other)))
    return 0


if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else (build() or 0))
