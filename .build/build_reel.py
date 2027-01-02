#!/usr/bin/env python3
"""Build a reel page from a spec, following the reel recipe in med7-holds.md.

There is no other reel builder: the first reel page was hand-built, and this writes the same
shape from slots so the next ones cannot drift.

    python3 .build/build_reel.py <spec.json> [--check]

Spec fields: slug, title, dek, desc, section (name), section_href, date_ar, seconds, article_href,
article_label, body[paragraphs], note (illustration note), hero, poster, mp4, video_alt, clip.
The figure holds the hero photograph; the video sits below it with the designed poster and no
figure caption of its own (the reader must not see the same frame twice).
"""
import json, os, re, sys, html

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
TEMPLATE = 'soc-marrakech-cameras-reel-2026.html'
BASE = 'https://mawja7.com/'


def rd(p):
    return open(p, encoding='utf8').read()


def wr(p, s):
    open(p, 'w', encoding='utf8').write(s)


def build(spec):
    slug = spec['slug']
    tpl = rd(SITE + TEMPLATE)
    head_end = tpl.index('</head>') + len('</head>')
    head = tpl[:head_end]
    tail = tpl[tpl.index('</main>'):]
    title, desc = spec['title'], spec['desc']

    # head: the shell's own title, description, canonical and share picture all point at the
    # Marrakech reel; every one of them has to be the new page's own or the preview and the
    # canonical are wrong (check_head_own fails on exactly this).
    head = re.sub(r'<title>.*?</title>', '<title>%s | موجة 7</title>' % html.escape(title), head, count=1, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*(")', r'\g<1>%s\g<2>' % html.escape(desc, quote=True), head, count=1)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*(")', r'\g<1>%s%s.html\g<2>' % (BASE, slug), head, count=1)
    head = re.sub(r'(<meta property="og:url" content=")[^"]*(")', r'\g<1>%s%s.html\g<2>' % (BASE, slug), head, count=1)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*(")', r'\g<1>%s\g<2>' % html.escape(title, quote=True), head, count=1)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*(")', r'\g<1>%s\g<2>' % html.escape(desc, quote=True), head, count=1)
    head = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")', r'\g<1>%s\g<2>' % html.escape(desc, quote=True), head, count=1)
    head = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', r'\g<1>%s\g<2>' % html.escape(title, quote=True), head, count=1)
    share = spec.get('og') or (slug + '-poster.jpg')
    head = re.sub(r'(<meta property="og:image" content=")[^"]*(")', r'\g<1>%s%s\g<2>' % (BASE, share), head, count=1)
    head = re.sub(r'(<meta name="twitter:image" content=")[^"]*(")', r'\g<1>%s%s\g<2>' % (BASE, share), head, count=1)

    # every self-reference in the head is the shell's: canonical, og:url, the share picture and the
    # JSON-LD @id/url/image. One substitution of the shell slug covers all of them, and missing it
    # leaves structured data naming another page (check_head_own fails on exactly that).
    head = head.replace(TEMPLATE[:-5], slug)
    # the sticky bar carries the shell page's headline unless it is rewritten
    head = head.replace('مراكش توسع شبكة المراقبة إلى 1698 كاميرا بـ150 مليون درهم', html.escape(title))

    body = ''.join('<p>%s</p>' % p for p in spec['body'])
    main = (
        '<main class="wrap" style="display:block;max-width:820px;margin:auto;padding-top:14px">'
        '<nav class="bc"><a href="index.html">الرئيسية</a> &#8250; <a href="%(sec_href)s">%(sec)s</a></nav> '
        '<span class="chip">%(sec)s</span><h1>%(title)s</h1>'
        '<p class="dek" style="font-size:19px;line-height:1.8;color:#5B6573;margin:0 0 18px">%(dek)s</p>'
        '<div class="by">بقلم: <b>هيئة تحرير موجة 7</b></div>'
        '<div class="dates"><b>نُشر:</b> %(date)s</div>'
        '<p class="vlabel" style="display:flex;align-items:center;gap:8px;margin:6px 0 0">'
        '<span class="chip" style="background:#1543BB;color:#fff">فيديو</span>'
        '<span style="color:#5B6573;font-size:15px">%(seconds)s ثانية، بالصوت. الفيلم أولا، والقصة مكتوبة تحت الفيلم.</span></p>'
        '<figure class="fig"><div class="ph c-%(cls)s"><img src="%(base)s%(slug)s-hero.jpg" alt="%(alt)s" width="1080" height="1250"></div>'
        '<div class="vwrap" style="max-width:430px;margin:12px auto 0;background:#0D1727;border-radius:12px;overflow:hidden">'
        '<video controls playsinline preload="metadata" poster="%(base)s%(poster)s" width="1080" height="1920" '
        'style="width:100%%;height:auto;display:block;background:#0D1727">'
        '<source src="%(base)s%(mp4)s" type="video/mp4">%(video_alt)s</video></div></figure>'
        '<div class="illust" style="border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:14px 0 18px;background:#fff">'
        '<p class="fignote" style="font-size:15px;color:#666;margin:0">%(note)s</p></div>'
        '<div class="txt">%(body)s</div>'
        '<p class="seealso" style="padding:14px 0 0"><a href="%(article_href)s">%(article_label)s</a></p>'
        '</main>'
    ) % dict(sec_href=spec['section_href'], sec=spec['section'], title=html.escape(title),
             dek=html.escape(spec['dek']), date=spec['date_ar'], seconds=spec['seconds'],
             cls=spec['cls'], base=BASE, poster=spec.get('poster') or (slug+'-poster.jpg'), slug=slug, alt=html.escape(spec['alt'], quote=True),
             video_alt=html.escape(spec['video_alt']), mp4=spec['mp4'], note=html.escape(spec['note']),
             body=body, article_href=spec['article_href'], article_label=spec['article_label'])
    # 1 Jan 2027: the shell template had no <body> at all, so a reel page was head + main +
    # footer with nothing between. The body carries the article identity class every dated
    # page carries, which is also what lets check_home_registry see a reel as a dated page
    # (the hero pointed at one and the guard could not date it).
    page = head + '<body class="isart">' + main + tail
    # the shell keeps «حقوق الصور» in its menu; the footer column has to carry it too, or the page
    # has no route to the credits page from the bottom (check_content requires one)
    if 'credits.html' not in page[page.index('<footer'):]:
        page = page.replace('<a href="about.html">عن موجة 7</a>',
                            '<a href="about.html">عن موجة 7</a><a href="credits.html">حقوق الصور</a>', 1)
    return page


def main(argv):
    spec = json.load(open(argv[1], encoding='utf8'))
    # 2 Jan 2027: a reel's date comes from its package and from nowhere else. Both reels carried
    # «1 يناير 2027» from the day they were built while the bulletin had linked them since
    # 29 دجنبر, because nothing refused a package whose date was missing or stale. Same rule as
    # build_article: no date, no page.
    date_ar = (spec.get('date_ar') or '').strip()
    if not date_ar:
        raise SystemExit('build_reel: %s has no date_ar; the reel package must carry its date'
                         % os.path.basename(argv[1]))
    page = build(spec)
    out = SITE + spec['slug'] + '.html'
    if '--check' in argv:
        if not os.path.exists(out):
            print('missing: %s' % out); return 1
        print('same' if rd(out) == page else 'differs')
        return 0
    wr(out, page)
    print('wrote %s (%d bytes)' % (os.path.basename(out), len(page.encode())))
    # 1 Jan 2027: a reel is a page too, and it takes the same drawer as any story.
    try:
        import gen_drawer as _drawer
        _drawer.renew_page(out)
    except Exception as exc:
        print('warn: the drawer was not renewed on %s (%s)' % (out, exc))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
