#!/usr/bin/env python3
"""Build sec.js: the newest five stories of every section, from the pages themselves.

The «اختيارات التحرير» box on article pages was a hand-kept registry seeded once in
early December; it went twenty days stale and one entry pointed at the wrong page.
It is gone. In its place each article page carries an empty
    <div class="relsec" data-sec="economy.html" hidden></div>
and this file fills it in the browser from the newest stories of the page's own
section, taken from the published pages at build time. One small file, rebuilt with
every publish: no article page has to be rewritten to stay fresh.

Usage:
    python3 .build/gen_sections.py            # write sec.js
    python3 .build/gen_sections.py --check    # report drift, write nothing
"""
import json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
CHECK = '--check' in sys.argv
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز',
          'غشت', 'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']
LIST_PAGES = {'index.html', 'brief.html', 'radio.html', 'audio.html', 'video.html',
              'search.html', 'published.html', 'credits.html', 'about.html',
              'tangier.html', 'politics.html', 'economy.html', 'sports.html',
              'culture.html', 'world.html', 'society.html', 'health.html', 'tech.html'}
SECTIONS = ['tangier.html', 'politics.html', 'economy.html', 'sports.html',
            'culture.html', 'world.html', 'society.html', 'health.html', 'tech.html']


def iso_date(page):
    m = re.search(r'<div class="dates"><b>نُشر:</b>\s*(\d{1,2})\s+(\S+)\s+(\d{4})', page)
    if not m:
        return ''
    day, mon, year = int(m.group(1)), m.group(2), int(m.group(3))
    if mon not in MONTHS:
        return ''
    return '%04d-%02d-%02d' % (year, MONTHS.index(mon) + 1, day)


def main():
    by_sec = {s: [] for s in SECTIONS}
    for f in sorted(os.listdir(SITE)):
        if not f.endswith('.html') or f in LIST_PAGES:
            continue
        t = open(SITE + f, encoding='utf8').read()
        if 'class="isart"' not in t:
            continue
        m = re.search(r'<nav class="bc"><a href="index.html">الرئيسية</a> &#8250; <a href="([a-z]+\.html)"', t)
        if not m or m.group(1) not in by_sec:
            continue
        h1 = re.search(r'<h1>(.*?)</h1>', t)
        chip = re.search(r'<span class="chip">(.*?)</span>', t)
        if not h1:
            continue
        by_sec[m.group(1)].append({
            'u': f, 't': h1.group(1).strip(),
            'k': (chip.group(1).strip() if chip else ''),
            'd': iso_date(t)})
    out = {}
    for s, items in by_sec.items():
        items.sort(key=lambda x: (x['d'], x['u']), reverse=True)
        out[s] = items[:6]   # six, so five still show after the page being read is dropped
    js = ['/* built by .build/gen_sections.py - the newest five of each section, from the pages */',
          'window.MED7_SEC=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';',
          "(function(){var here=(location.pathname.split('/').pop()||'index.html');"
          "var b=document.querySelectorAll('[data-sec]');"
          "for(var i=0;i<b.length;i++){var x=b[i],a=(window.MED7_SEC||{})[x.getAttribute('data-sec')]||[],l=[];"
          "for(var q=0;q<a.length;q++){if(a[q].u!==here)l.push(a[q]);}"
          "if(l.length<3)continue;if(l.length>5)l=l.slice(0,5);"
          "var h='<div class=\"stt sm\"><h2>آخر ما نشرناه</h2></div>';"
          "for(var j=0;j<l.length;j++){var it=l[j];"
          "h+='<a class=\"pk\" href=\"'+it.u+'\"><b>'+(j+1)+'</b><div><span class=\"k\">'+it.k+'</span>'+it.t+'</div></a>';}"
          "x.innerHTML=h;x.hidden=false;}})();"]
    body = '\n'.join(js) + '\n'
    old = open(SITE + 'sec.js', encoding='utf8').read() if os.path.isfile(SITE + 'sec.js') else ''
    counts = {s: len(by_sec[s]) for s in SECTIONS}
    if CHECK:
        print('sec.js %s' % ('up to date' if old == body else 'STALE'))
    else:
        open(SITE + 'sec.js', 'w', encoding='utf8').write(body)
        print('sec.js written: %d bytes' % len(body))
    print('per section (total stories / listed): %s' %
          ', '.join('%s %d' % (s.replace('.html', ''), counts[s]) for s in SECTIONS))
    short = [s for s in SECTIONS if counts[s] < 3]
    if short:
        print('sections with fewer than three stories, the box stays hidden: %s' % ', '.join(short))


main()
