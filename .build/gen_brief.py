#!/usr/bin/env python3
"""Build brief.html, the «بالمختصر» page, from the clip registry.

Usage:
    python3 .build/gen_brief.py            # write the page
    python3 .build/gen_brief.py --check    # report whether it is on the newest briefs

The list is the newest stories on the site, read from the article pages themselves,
not from the clip registry: a story with no audio is still a brief, and tying the page
to clips.json meant «بالمختصر» could not move until an MP3 arrived (main, 24 Dec). The
page is rebuilt on every publish. --from-clips restores the old behaviour, and a run
that must leave the page alone skips the step with --no-brief.
"""
import datetime
import json
import os
import html
import re

import alts
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
CHECK = '--check' in sys.argv
LIMIT = 48

CHIPS = (('طنجة', 'c-tangier'), ('سياسة', 'c-politics'), ('اقتصاد', 'c-economy'),
         ('رياضة', 'c-sports'), ('ثقافة', 'c-culture'), ('حول العالم', 'c-world'),
         ('مجتمع', 'c-society'), ('صحة', 'c-health'), ('علوم وتكنولوجيا', 'c-tech'))


def meta(u):
    """The section label and colour class, read from the article page itself."""
    if not os.path.exists(SITE + u):
        return '', ''
    s = open(SITE + u, encoding='utf8').read()
    m = re.search(r'<span class="chip">([^<]*)</span>', s)
    chip = m.group(1).strip() if m else ''
    for name, cls in CHIPS:
        if chip.startswith(name):
            return chip, cls
    return chip, 'c-society'


LIST_PAGES = {'index.html', 'brief.html', 'radio.html', 'audio.html', 'video.html',
              'search.html', 'published.html', 'credits.html', 'about.html',
              'tangier.html', 'politics.html', 'economy.html', 'sports.html',
              'culture.html', 'world.html', 'society.html', 'health.html', 'tech.html'}
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
          'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']


def stamps():
    try:
        return json.load(open(SITE + '.build/published_at.json', encoding='utf8'))
    except Exception:
        return {}


def story_rows():
    """The newest stories, read from the pages themselves."""
    rows = json.load(open(SITE + '.build/rows.json', encoding='utf8'))['rows']
    img = {}
    for r in rows.values():
        img.setdefault(r['u'], r.get('img') or '')
    out = []
    for f in os.listdir(SITE):
        if not f.endswith('.html') or f in LIST_PAGES:
            continue
        t = open(SITE + f, encoding='utf8').read()
        if 'class="isart"' not in t:
            continue
        h1 = re.search(r'<h1>(.*?)</h1>', t, re.S)
        m = re.search(r'<div class="dates"><b>نُشر:</b>\s*(\d{1,2})\s+(\S+)\s+(\d{4})', t)
        if not h1 or not m or m.group(2) not in MONTHS:
            continue
        iso = '%04d-%02d-%02d' % (int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1)))
        chip = re.search(r'<span class="chip">([^<]*)</span>', t)
        out.append({'u': f, 't': re.sub(r'\s+', ' ', h1.group(1)).strip(),
                    'd': '%s %s %s' % (m.group(1), m.group(2), m.group(3)),
                    'iso': iso, 'img': img.get(f, ''),
                    'chip': (chip.group(1).strip() if chip else '')})
    pub = stamps()
    missing = [c['u'] for c in out if c['u'] not in pub]
    if missing:
        for u in missing:
            print('FAIL %s has no stamp in .build/published_at.json' % u)
        raise SystemExit('FAILED %d brief(s) cannot be ordered without a stamp' % len(missing))
    # publication time, not the file name: inside one day the name order was alphabetical
    out.sort(key=lambda c: (pub[c['u']], c['iso'], c['u']), reverse=True)
    return out


def build():
    if '--from-clips' in sys.argv:
        clips = [c for c in json.load(open(SITE + '.build/clips.json', encoding='utf8'))
                 if not c.get('hidden')]
        clips.sort(key=lambda c: -c['n'])
        for c in clips:
            c['chip'] = ''
    else:
        clips = story_rows()
    cards = []
    for c in clips[:LIMIT]:
        name, cls = meta(c['u'])
        if c.get('img'):
            im = c['img']
            if im.lstrip().startswith('<img'):
                cards.append('<a class="card" href="%s"><div class="ph %s ">%s'
                             '<span>%s</span></div><span class="k">%s</span><h3>%s</h3><small>%s</small></a>'
                             % (c['u'], cls, im, name, name, c['t'], c['d']))
            else:
                cards.append('<a class="card" href="%s"><div class="ph %s "><img src="%s" alt="%s" loading="lazy">'
                             '<span>%s</span></div><span class="k">%s</span><h3>%s</h3><small>%s</small></a>'
                             % (c['u'], cls, im, html.escape(alts.alt_for(c['u']) or c['t'], quote=True),
                                name, name, c['t'], c['d']))
        else:
            cards.append('<a class="card nopic" href="%s"><span class="k">%s</span><h3>%s</h3><small>%s</small></a>'
                         % (c['u'], name, c['t'], c['d']))
    tpl = open(SITE + 'about.html', encoding='utf8').read()
    body = ('<main class="wrap"><h1 class="sh">بالمختصر</h1><div class="txt abt">'
            '<p>أهم الأخبار في سطور، من الأحدث إلى الأقدم: %d مادة.</p></div>'
            '<div class="g3">%s</div></main>') % (len(cards), ''.join(cards))
    s = re.sub(r'<main class="wrap">.*?</main>', body, tpl, flags=re.S)
    for old, new in (
            ('<title>عن موجة 7</title>', '<title>بالمختصر | موجة 7</title>'),
            ('<meta name="description" content="عن موجة 7">',
             '<meta name="description" content="أهم الأخبار في سطور، من الأحدث إلى الأقدم على موجة 7">'),
            ('<meta name="twitter:title" content="عن موجة 7">', '<meta name="twitter:title" content="بالمختصر | موجة 7">'),
            ('<meta name="twitter:description" content="عن موجة 7">',
             '<meta name="twitter:description" content="أهم الأخبار في سطور على موجة 7">'),
            ('<meta property="og:title" content="عن موجة 7">', '<meta property="og:title" content="بالمختصر | موجة 7">'),
            ('<meta property="og:description" content="عن موجة 7">',
             '<meta property="og:description" content="أهم الأخبار في سطور على موجة 7">'),
            ('<meta property="og:url" content="https://mawja7.com/about.html">',
             '<meta property="og:url" content="https://mawja7.com/brief.html">')):
        s = s.replace(old, new)
    s = re.sub(r'<link rel="canonical" href="[^"]*">',
               '<link rel="canonical" href="https://mawja7.com/brief.html">', s)
    # A build stamp makes a stale deploy visible at a glance; it goes in before the
    # --check comparison so the check and the written file agree.
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    s = s.replace('<h1 class="sh">بالمختصر</h1>',
                  '<h1 class="sh">بالمختصر</h1><!-- brief build %s -->' % stamp, 1)
    if CHECK:
        cur = open(SITE + 'brief.html', encoding='utf8').read() if os.path.exists(SITE + 'brief.html') else ''
        # the build stamp is the minute of the build, so it can never match a file written in
        # an earlier minute: the check compares everything else
        strip = lambda t: re.sub(r'<!-- brief build [^>]*-->', '', t)
        if strip(cur) != strip(s):
            print('STALE brief.html is not built from the newest briefs')
            return 1
        print('brief.html is current: %d brief(s)' % len(cards))
        return 0
    # the build stamp changes every minute, so it must not by itself make the file look
    # changed: a renewal that leaves the briefs alone leaves the page alone
    cur = open(SITE + 'brief.html', encoding='utf8').read() if os.path.exists(SITE + 'brief.html') else ''
    strip = lambda t: re.sub(r'<!-- brief build [^>]*-->', '', t)
    if cur and strip(cur) == strip(s):
        print('brief.html unchanged:', len(cards), 'brief(s)')
        return 0
    import stamp
    s = stamp.apply(s)
    open(SITE + 'brief.html', 'w', encoding='utf8').write(s)
    print('brief.html written:', len(cards), 'brief(s)')
    return 0


if __name__ == '__main__':
    sys.exit(build())
