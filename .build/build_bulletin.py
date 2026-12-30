#!/usr/bin/env python3
"""«دقيقة مع موجة 7»: one page per edition, plus the index that lists them.

Main, 28 Dec 2026: one page per edition at bulletin-YYYY-MM-DD-HH.html carrying the audio
player, the five headlines as links to their stories and the script as text underneath;
bulletin.html lists editions newest first; the edition also sits in audio.html and the radio
list, which means it is an ordinary clip row and gen_clips carries it there.

Usage:
    python3 .build/build_bulletin.py .build/bulletins/2026-12-29-19.json
    python3 .build/build_bulletin.py --index      # rebuild bulletin.html only

The edition JSON:
    {"date": "2026-12-29", "slot": "19", "clip": 368,
     "title": "...", "summary": "...", "audio": "/downloads/bulletin-....mp3",
     "items": [{"u": "slug.html", "t": "headline"}, ...],   # five, in the order spoken
     "script": ["...", "..."]}
Nothing is invented: a field the file does not carry is a stop, not a default.
"""
import glob, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_article as BA  # write_audio, thumb, wr, rd, SITE

SITE = BA.SITE
REG = SITE + '.build/bulletins'
rd, wr = BA.rd, BA.wr

STYLE = (
 '<style>'
 '.bplayer{display:flex;align-items:center;gap:12px;margin:18px 0;padding:14px 16px;'
 'background:var(--card);border:1px solid var(--line);border-radius:12px}'
 '.bplay{font:inherit;font-size:16px;padding:10px 18px;border-radius:999px;border:1px solid var(--line);'
 'background:var(--acc);color:#fff;cursor:pointer}'
 '.bdur{color:var(--mut);font-size:14px}'
 '.bh{font-size:22px;margin:26px 0 10px}'
 '.blinks{margin:0 0 8px;padding-inline-start:22px;line-height:2}'
 '.blinks a{color:var(--link);text-decoration:none;font-size:18px}'
 '.bscript p{font-size:18px;line-height:1.9;margin:0 0 14px}'
 '.bnote{margin:26px 0 0;padding:12px 14px;border-inline-start:3px solid var(--acc);'
 'background:var(--card);color:var(--mut);font-size:15px;line-height:1.8}'
 '.blist{display:grid;gap:12px;margin:18px 0}'
 '.bcard{display:block;padding:14px 16px;background:var(--card);border:1px solid var(--line);'
 'border-radius:12px;text-decoration:none;color:inherit}'
 '.bcard .bd{display:block;color:var(--mut);font-size:13px;margin-bottom:6px}'
 '.bcard .bt{display:block;font-size:19px;font-weight:700;line-height:1.5}'
 '.bcard .bs{display:block;color:var(--mut);font-size:15px;margin-top:6px}'
 '.bempty{color:var(--mut);padding:18px 0}'
 '</style>')

AR_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت', 'شتنبر',
             'أكتوبر', 'نونبر', 'دجنبر']


def ar_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return '%d %s %d' % (d, AR_MONTHS[m - 1], y)


def page_name(e):
    return 'bulletin-%s-%s.html' % (e['date'], e['slot'])


def slot_word(e):
    return {'07': 'الصباحية', '19': 'المسائية'}.get(e['slot'], '')


def newest_page():
    """The page used as the shell: the newest article that carries the header, drawer and footer."""
    rows = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
    for r in sorted(rows, key=lambda x: -x['n']):
        if r.get('hidden') or not os.path.exists(SITE + r['u']):
            continue
        return r['u']
    raise SystemExit('no article page to cut the shell from')


def head_for(skel, title, desc, canon, kind='bulletin'):
    s = skel
    def rep(pat, repl, what):
        nonlocal s
        m = re.search(pat, s, re.S)
        assert m, 'head: %s not found' % what
        s = s[:m.start()] + repl + s[m.end():]
    rep(r'<title>.*?</title>', '<title>%s | موجة 7</title>' % html.escape(title), 'title')
    rep(r'<link rel="canonical" href="[^"]*">',
        '<link rel="canonical" href="https://mawja7.com/%s">' % canon, 'canonical')
    for prop in ('og:url',):
        rep(r'<meta property="%s" content="[^"]*">' % prop,
            '<meta property="%s" content="https://mawja7.com/%s">' % (prop, canon), prop)
    for name in ('description',):
        rep(r'<meta name="%s" content="[^"]*">' % name,
            '<meta name="%s" content="%s">' % (name, html.escape(desc, quote=True)), name)
    rep(r'<meta property="og:title" content="[^"]*">',
        '<meta property="og:title" content="%s">' % html.escape(title + ' | موجة 7', quote=True), 'og:title')
    rep(r'<meta property="og:description" content="[^"]*">',
        '<meta property="og:description" content="%s">' % html.escape(desc, quote=True), 'og:description')
    rep(r'<meta name="twitter:title" content="[^"]*">',
        '<meta name="twitter:title" content="%s">' % html.escape(title + ' | موجة 7', quote=True), 'tw:title')
    rep(r'<meta name="twitter:description" content="[^"]*">',
        '<meta name="twitter:description" content="%s">' % html.escape(desc, quote=True), 'tw:description')
    # the structured data: a bulletin is an audio page, not a news article of its own
    LD = ('<script type="application/ld+json">\n'
        + json.dumps({'@context': 'https://schema.org', '@type': 'WebPage',
                      'name': title, 'description': desc,
                      'url': 'https://mawja7.com/' + canon,
                      'isPartOf': {'@type': 'WebSite', 'name': 'موجة 7',
                                   'url': 'https://mawja7.com/'},
                      'inLanguage': 'ar'}, ensure_ascii=False)
        + '\n</script>')
    if re.search(r'<script type="application/ld\+json">.*?</script>', s, re.S):
        rep(r'<script type="application/ld\+json">.*?</script>', LD, 'ld+json')
    else:
        s = s.replace('</head>', LD + '</head>', 1)
    return s



LOGO = 'https://mawja7.com/logo-600.png'
SITE_URL = 'https://mawja7.com/'


def _ld(obj):
    return ('<script type="application/ld+json">\n'
            + json.dumps(obj, ensure_ascii=False) + '\n</script>')


def _set_ld(head, blocks):
    """Put this page's own structured data in the head, replacing whatever the shell carried.

    The shell is another page; its JSON-LD names that page's date, url and picture, and reusing
    it is how a bulletin once claimed another story's photograph (30 Dec 2026). check_structured
    wants an Article on an edition and a CollectionPage on the index, so the builder writes both.
    """
    joined = '\n'.join(_ld(b) for b in blocks)
    if '<!--ld-->' not in head:   # the marker the structured-data guard looks for
        joined = '<!--ld-->' + joined
    first = re.search(r'<script type="application/ld\+json">.*?</script>', head, re.S)
    if not first:
        return head.replace('</head>', joined + '</head>', 1)
    rest = head[first.end():]
    rest = re.sub(r'\s*<script type="application/ld\+json">.*?</script>', '', rest, flags=re.S)
    return head[:first.start()] + joined + rest


def edition_ld(e, name):
    url = SITE_URL + name
    trail = [{'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية', 'item': SITE_URL + 'index.html'},
             {'@type': 'ListItem', 'position': 2, 'name': 'دقيقة مع موجة 7', 'item': SITE_URL + 'bulletin.html'},
             {'@type': 'ListItem', 'position': 3, 'name': e['title'], 'item': url}]
    art = {'@context': 'https://schema.org', '@type': 'Article',
           'headline': page_title(e), 'description': e['summary'],
           'datePublished': e['date'], 'dateModified': e['date'],
           'author': {'@type': 'Organization', 'name': 'هيئة تحرير موجة 7'},
           'publisher': {'@type': 'Organization', 'name': 'موجة 7',
                         'logo': {'@type': 'ImageObject', 'url': LOGO, 'width': 600, 'height': 179}},
           'image': [LOGO], 'mainEntityOfPage': {'@type': 'WebPage', '@id': url},
           'url': url, 'articleSection': 'دقيقة مع موجة 7',
           'inLanguage': 'ar', 'isAccessibleForFree': True}
    return [art, {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': trail}]


def index_ld(eds):
    url = SITE_URL + 'bulletin.html'
    items = [{'@type': 'ListItem', 'position': i + 1, 'url': SITE_URL + e['page'], 'name': e['title']}
             for i, e in enumerate(eds)]
    coll = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'دقيقة مع موجة 7',
            'url': url, 'inLanguage': 'ar',
            'isPartOf': {'@type': 'WebSite', 'name': 'موجة 7', 'url': SITE_URL},
            'mainEntity': {'@type': 'ItemList', 'itemListElement': items}}
    trail = [{'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية', 'item': SITE_URL + 'index.html'},
             {'@type': 'ListItem', 'position': 2, 'name': 'دقيقة مع موجة 7', 'item': url}]
    return [coll, {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': trail}]

def player_html(n, parts, dur=''):
    dur = ('<span class="bdur">%s</span>' % html.escape(dur)) if dur else ''
    return ('<div class="bplayer" data-n="%d" data-parts="%d">'
            '<button type="button" class="bplay" aria-label="استمع إلى النشرة">&#9654; استمع إلى النشرة</button>'
            '%s</div>'
            '<script>window.MED7_PARTS=window.MED7_PARTS||{};window.MED7_PARTS[%d]=%d;</script>'
            '<script>(function(){var w=document.querySelector(".bplayer[data-n=\\"%d\\"]");if(!w)return;'
            'var b=w.querySelector(".bplay"),au=null;b.addEventListener("click",function(){'
            'if(au){if(au.paused){au.play();b.innerHTML="&#10074;&#10074; إيقاف"}else{au.pause();b.innerHTML="&#9654; استمع إلى النشرة"}return}'
            'b.textContent="…";window.MED7_LOAD(%d,function(d){if(!d){b.innerHTML="&#9654; استمع إلى النشرة";return}'
            'au=new Audio(d);au.onended=function(){b.innerHTML="&#9654; استمع إلى النشرة"};'
            'au.play().then(function(){b.innerHTML="&#10074;&#10074; إيقاف"}).catch(function(){b.innerHTML="&#9654; استمع إلى النشرة"})})})})();</script>'
            % (n, parts, dur, n, parts, n, n))


def page_title(e):
    """The edition's own name with its date, in the site's numeric form.

    main (29 Dec 2026, 22:12): every edition carried the same title and a dateless h1, so a
    reader could not tell two of them apart in a tab or in search."""
    return '%s — %s' % (e['title'], ar_date(e['date']))


def page_desc(e):
    """The description names the first two headlines of the edition.

    main (29 Dec 2026, 22:12): the five headlines are on the page, so the description should say
    what the minute actually contains, and differ from edition to edition."""
    heads = [i['t'].strip() for i in e['items'] if (i.get('t') or '').strip()]
    return '%s: خمسة عناوين في نحو دقيقة، منها %s.' % (ar_date(e['date']), '؛ '.join(heads[:2]))


def bulletin_main(e):
    n, parts = e['clip'], e['parts']
    links = ''.join('<li><a href="%s">%s</a></li>' % (html.escape(i['u'], quote=True), html.escape(i['t']))
                    for i in e['items'])
    paras = ''.join('<p>%s</p>' % html.escape(p) for p in e['script'])
    return (
        '<main class="wrap artw"><div class="artm">'
        '<nav class="bc"><a href="index.html">الرئيسية</a> &#8250; <a href="bulletin.html">دقيقة مع موجة 7</a></nav>'
        '<div class="dates"><b>نُشر:</b> %s</div><h1>%s</h1><p class="dek">%s</p>%s'
        '<h2 class="bh">العناوين في هذه النشرة</h2><ol class="blinks">%s</ol>'
        '<h2 class="bh">النص</h2><div class="bscript">%s</div>'
        '<p class="bnote">هذه النشرة ملخّص مسموع لعناوين نشرناها على الموقع، وكل عنوان منها يحيل إلى خبره كاملا؛ '
        'وهي ليست مصدرا مستقلا للخبر ولا تضيف معلومات على ما في تلك الأخبار.</p>'
        '</div></main>'
        % (html.escape(ar_date(e['date'])), html.escape(page_title(e)), html.escape(e['summary']), player_html(n, parts, e.get('duration') or ''), links, paras))


def write_edition(path):
    e = json.load(open(path, encoding='utf8'))
    for k in ('date', 'slot', 'clip', 'title', 'summary', 'items', 'script', 'audio'):
        assert e.get(k) not in (None, '', []), 'edition %s: no %s' % (path, k)
    assert len(e['items']) == 5, 'edition %s: %d headlines, the shape is five' % (path, len(e['items']))
    for i in e['items']:
        assert os.path.exists(SITE + i['u']), 'headline points at a page that is not here: %s' % i['u']
        assert i['t'].strip(), 'a headline with no text'
    name = page_name(e)
    names, parts = BA.write_audio(e['clip'], e['audio'])
    e['parts'] = parts
    skel_page = newest_page()
    skel = rd(skel_page)
    head = head_for(skel[:skel.index('</head>') + 7], page_title(e), page_desc(e), name)
    head = _set_ld(head, edition_ld(e, name))
    while STYLE in head:   # a rebuild takes its shell from a bulletin page that already has it
        head = head.replace(STYLE, '')
    head = head.replace('</head>', STYLE + '</head>', 1)
    tail = skel[skel.index('</head>') + 7:]
    tail = re.sub(r'<main class="wrap[^"]*">.*?</main>', bulletin_main(e), tail, count=1, flags=re.S)
    assert bulletin_main(e)[:40] in tail, 'the shell did not take the bulletin body'
    wr(name, head + tail)
    # a builder that makes a page the sitemap cannot see is a builder its own guard catches
    # tomorrow (main, 30 Dec 2026 18:48); the edition writes its own line.
    import datetime
    BA.add_sitemap({'slug': name[:-5]}, datetime.date.fromisoformat(e['date']))
    # the clip row: this is what puts the edition on audio.html and in radio.js
    rows = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
    row = {'n': e['clip'], 'u': name, 't': e['title'].split('—')[0].strip() or e['title'],
           'd': ar_date(e['date']), 'img': '', 'imgstyle': '', 'hidden': False}
    rows = [r for r in rows if r['n'] != e['clip']]
    assert not [r for r in rows if r['u'] == name], 'that edition already has a clip row'
    rows.append(row)
    json.dump(sorted(rows, key=lambda r: r['n']), open(SITE + '.build/clips.json', 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)
    e['page'] = name
    json.dump(e, open(path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('edition  %s  clip %d  %d part(s)  %s' % (name, e['clip'], parts, ', '.join(names)))
    write_index()
    return name


def editions():
    out = []
    for p in sorted(glob.glob(REG + '/*.json')):
        e = json.load(open(p, encoding='utf8'))
        if e.get('page'):
            out.append(e)
    return sorted(out, key=lambda e: (e['date'], e['slot']), reverse=True)


def write_index():
    eds = editions()
    skel = rd('audio.html')
    head = head_for(skel[:skel.index('</head>') + 7], 'دقيقة مع موجة 7',
                    'نشرة يومية قصيرة: خمسة عناوين من أخبار اليوم في نحو دقيقة، مع النص مكتوبا.',
                    'bulletin.html')
    head = _set_ld(head, index_ld(eds))
    while STYLE in head:
        head = head.replace(STYLE, '')
    head = head.replace('</head>', STYLE + '</head>', 1)
    tail = skel[skel.index('</head>') + 7:]
    cards = ''.join(
        '<a class="bcard" href="%s"><span class="bd">%s</span><span class="bt">%s</span>'
        '<span class="bs">%s</span></a>'
        % (e['page'], html.escape(ar_date(e['date']) + ' — ' + slot_word(e)),
           html.escape(e['title']), html.escape(e['summary']))
        for e in eds) or '<p class="bempty">لا توجد نشرات بعد.</p>'
    body = ('<main class="wrap artw"><div class="artm">'
            '<nav class="bc"><a href="index.html">الرئيسية</a> &#8250; دقيقة مع موجة 7</nav>'
            '<h1>دقيقة مع موجة 7</h1>'
            '<p class="dek">نشرة يومية قصيرة تجمع خمسة عناوين نشرناها، مسموعة ومكتوبة، وكل عنوان فيها يحيل إلى خبره.</p>'
            '<div class="blist">%s</div>'
            '<p class="bnote">النشرة ملخّص لعناوين أخبار الموقع، وليست مصدرا مستقلا للخبر.</p>'
            '</div></main>' % cards)
    before = tail
    tail = re.sub(r'<main class="wrap[^"]*">.*?</main>', body, tail, count=1, flags=re.S)
    assert tail != before, 'the index shell did not take the bulletin index'
    wr('bulletin.html', head + tail)
    print('index    bulletin.html  %d edition(s)' % len(eds))


def main(argv):
    if not argv[1:]:
        print(__doc__.strip().splitlines()[-8])
        return 2
    if argv[1] == '--index':
        write_index()
        return 0
    for p in argv[1:]:
        write_edition(p)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
