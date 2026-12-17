#!/usr/bin/env python3
"""Build brief.html, the «بالمختصر» page, from the clip registry.

Usage:
    python3 .build/gen_brief.py            # write the page
    python3 .build/gen_brief.py --check    # report whether it is on the newest briefs

The homepage's brief cards and this page are the same list: the newest items in
.build/clips.json. The page is rebuilt on every publish so «بالمختصر» never shows a
week-old strip.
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


def build():
    clips = [c for c in json.load(open(SITE + '.build/clips.json', encoding='utf8'))
             if not c.get('hidden')]
    clips.sort(key=lambda c: -c['n'])
    cards = []
    for c in clips[:LIMIT]:
        name, cls = meta(c['u'])
        if c.get('img'):
            cards.append('<a class="card" href="%s"><div class="ph %s "><img src="%s" alt="%s" loading="lazy">'
                         '<span>%s</span></div><span class="k">%s</span><h3>%s</h3><small>%s</small></a>'
                         % (c['u'], cls, c['img'], html.escape(alts.alt_for(c['u']) or c['t'], quote=True),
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
    open(SITE + 'brief.html', 'w', encoding='utf8').write(s)
    print('brief.html written:', len(cards), 'brief(s)')
    return 0


if __name__ == '__main__':
    sys.exit(build())
