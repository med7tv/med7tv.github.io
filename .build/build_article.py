#!/usr/bin/env python3
"""Build one article, and every place it appears, from a data file.

Usage:
    python3 .build/build_article.py .build/articles/<slug>.json [--clip /downloads/clipN-xxxx.mp3]

The data file is validated first (see article_schema.py); if it fails, nothing is
written. Then, from that one file: the article page, its audio parts, the clip
registry row, the homepage card and the two strips, the section row, the audio page
row, the radio list, the search index entry and the sitemap entry. The generators
run at the end, and the preflight has the last word.

The body, summary, key points and title are the news side's words. This script
formats them and never rewrites them.
"""
import base64
import datetime
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
sys.path.insert(0, HERE)
import article_schema as schema  # noqa: E402

rd = lambda f: open(SITE + f, encoding='utf8').read()
wr = lambda f, s: open(SITE + f, 'w', encoding='utf8').write(s)

MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز',
          'غشت', 'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']
SRC_TAG = '<span style="word-break:break-all;overflow-wrap:anywhere">%s</span>'
FIGNOTE = '<p class="fignote" style="font-size:13px;color:#666;padding:6px 0 0">%s</p>'


def ar_date(d):
    return '%d %s %d' % (d.day, MONTHS[d.month - 1], d.year)


def ar_from_iso(s):
    y, m, d = (int(x) for x in s.split('-'))
    return ar_date(datetime.date(y, m, d))


# The credit rule lives in article_schema.py, beside the validator that reads it.
major_outlet = schema.major_outlet
needs_attribution = schema.needs_attribution


def credit_line(img):
    """The attribution that rides ON the picture, or '' when nothing is owed.

    No credit line under the image any more, and no credit at all for a local paper
    or a local site. Two cases keep a word: a photograph from a large outlet, and a
    licence that requires attribution. Platform and licence names stay in Latin
    exactly as the data file writes them: a reader may want to look one up, and a
    transliterated name cannot be searched.
    """
    raw = (img.get('credit') or '').strip()
    lic = (img.get('licence') or '').strip()
    if not raw:
        return ''
    name, src = (raw.rsplit('/', 1) if '/' in raw else [raw, ''])
    name, src = name.strip(), src.strip()
    parts = []
    major = major_outlet(raw)
    if major:
        # A wire or major outlet's copy is not CC-licensed: the outlet's name stands
        # alone, never beside a licence it does not carry.
        return 'تصوير: ' + major
    if lic and name:
        # A licensed picture with a known source carries its photographer's name
        # (Drissi, 15 Dec 2026), never the local outlet it was filed through.
        parts.append(name)
    if needs_attribution(lic):
        parts.append(lic if 'licen' in lic.lower() else 'رخصة ' + lic)
    if not parts:
        return ''
    return 'تصوير: ' + '، '.join(parts)


CRED_STYLE = ('position:absolute;bottom:8px;left:8px;z-index:2;max-width:58%;padding:1px 7px;'
              'background:rgba(13,23,39,.62);color:#fff;font-size:11px;font-weight:400;'
              'line-height:1.45;border-radius:2px')


def cred_html(text):
    """The attribution as it rides on the picture, or '' when nothing is owed.

    The style is inline as well as in style.css on purpose: a returning reader whose
    browser still holds the previous stylesheet must see the credit on the image, not
    a bare line of bold text across it.
    """
    return '<b class="cred" style="%s">%s</b>' % (CRED_STYLE, text) if text else ''


def thumb(url, w=400, h=207, crop='top'):
    if 'images.pexels.com' in url:
        u = re.sub(r'[?&][wh]=\d+', '', url)
        u = re.sub(r'[?&]crop=\w+', '', u)
        u = re.sub(r'&&+', '&', u)
        if 'auto=' not in u:
            u += ('&' if '?' in u else '?') + 'auto=compress&cs=tinysrgb'
        return u + '&w=%d&h=%d&fit=crop&crop=%s' % (w, h, crop)
    if 'thumb.wikimedia.org' in url:
        return re.sub(r'/\d+px-', '/%dpx-' % w, url)
    return url


def sized(url, w=1200, h=620, crop='top'):
    """The variant the page asks for: cropped for Pexels, a set width for Commons.

    The crop is the data file's, defaulting to the top. A photograph whose subject
    sits low in the frame (a flag on its pole, desks under a high ceiling) needs
    'center' or the card shows the sky or the ceiling instead of the subject.
    """
    if 'images.pexels.com' in url:
        return thumb(url, w, h, crop)
    if 'thumb.wikimedia.org' in url:
        return thumb(url, w)
    return url


def newest_article():
    rows = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
    return max(rows, key=lambda r: r['n'])['u']


def section_rows(page, cls):
    s = rd(page)
    pat = (r'<a class="row" href="([^"]+)"><div class="ph ' + cls + r' th">'
           r'<img src="([^"]*)" alt="([^"]*)"[^>]*><span>[^<]*</span></div>'
           r'<div><span class="k">[^<]*</span><h3>(.*?)</h3><p>.*?</p><small>([^<]*)</small>')
    return [{'u': m.group(1), 'img': m.group(2), 'alt': m.group(3),
             'title': m.group(4), 'date': m.group(5)}
            for m in re.finditer(pat, s, re.S)]


def build_page(d, date_ar, next_row, rel_rows):
    page = d['slug'] + '.html'
    sec_page, sec_cls = schema.SECTIONS[d['section']]
    sec_name = d['section']
    title = d['title'].strip()
    dek = d['dek'].strip()
    summary = d['summary'].strip()
    crop = (d['image'].get('crop') or 'top')
    img = sized(d['image']['url'], 1200, 620, crop)
    alt = d['alt'].strip()
    credit = credit_line(d['image'])
    minutes = max(1, round(len(' '.join(d['body']).split()) / 100))
    # One readable line per source; the URL is the link behind the name, never printed.
    srcs = '\n    '.join('<p class="srcs" dir="auto">المصدر: '
                         '<a href="%s" rel="nofollow noopener" target="_blank">%s</a></p>'
                         % (s['url'], s['name'].strip()) for s in d['sources'])

    s = rd(newest_article())
    assert page not in s

    def rep(pat, repl, what):
        nonlocal s
        s2, n = re.subn(pat, repl, s, count=1, flags=re.S)
        assert n == 1, 'template: %s not found' % what
        s = s2

    rep(r'<title>.*?</title>', lambda m: '<title>%s | موجة 7</title>' % title, 'title')
    for pat, val, what in (
            (r'<meta name="description" content="[^"]*">',
             '<meta name="description" content="%s">' % dek, 'description'),
            (r'<link rel="canonical" href="[^"]*">',
             '<link rel="canonical" href="https://mawja7.com/%s">' % page, 'canonical'),
            (r'<meta property="og:url" content="[^"]*">',
             '<meta property="og:url" content="https://mawja7.com/%s">' % page, 'og:url'),
            (r'<meta property="og:image" content="[^"]*">',
             '<meta property="og:image" content="%s">' % img, 'og:image'),
            (r'<meta name="twitter:image" content="[^"]*">',
             '<meta name="twitter:image" content="%s">' % img, 'twitter:image'),
            (r'<meta name="twitter:title" content="[^"]*">',
             '<meta name="twitter:title" content="%s | موجة 7">' % title, 'twitter:title'),
            (r'<meta property="og:title" content="[^"]*">',
             '<meta property="og:title" content="%s | موجة 7">' % title, 'og:title'),
            (r'<meta name="twitter:description" content="[^"]*">',
             '<meta name="twitter:description" content="%s">' % dek, 'twitter:description'),
            (r'<meta property="og:description" content="[^"]*">',
             '<meta property="og:description" content="%s">' % dek, 'og:description')):
        rep(pat, lambda m, v=val: v, what)

    rep(r'<nav class="bc">.*?</nav>',
        lambda m: '<nav class="bc"><a href="index.html">الرئيسية</a> &#8250; '
                  '<a href="%s">%s</a></nav>' % (sec_page, sec_name), 'breadcrumb')
    rep(r'<span class="chip">.*?</span>',
        lambda m: '<span class="chip">%s</span>' % sec_name, 'chip')
    rep(r'<h1>.*?</h1>', lambda m: '<h1>%s</h1>' % title, 'h1')
    rep(r'<p class="sub">.*?</p>', lambda m: '<p class="sub">%s</p>' % dek, 'sub')
    rep(r'<span>دقائق القراءة: \d+</span>',
        lambda m: '<span>دقائق القراءة: %d</span>' % minutes, 'reading minutes')
    rep(r'<b>نُشر:</b>\s*[^<]*', lambda m: '<b>نُشر:</b> ' + date_ar, 'date')
    # the place after the byline follows the story: the section page's own city
    # (Tangier) for Tangier items, an explicit city when the data file names one,
    # and no place at all for national, health or world items with no city anchor.
    place = (d.get('byline') or '').strip()
    if not place and d['section'] == 'طنجة':
        place = 'طنجة'
    byline = 'بقلم: <b>هيئة تحرير موجة 7</b>' + (' - ' + place if place else '')
    rep(r'<div class="by">.*?</div>', lambda m: '<div class="by">%s</div>' % byline, 'byline')
    rep(r'<a class="nextb" href="[^"]*"><b>التالي:</b>[^<]*</a>',
        lambda m: '<a class="nextb" href="%s"><b>التالي:</b> %s</a>' % (next_row['u'], next_row['title']),
        'next link')
    rep(r'(data-sum>.*?</button><p>).*?(</p>)',
        lambda m: m.group(1) + summary + m.group(2), 'summary box')
    rep(r"<ul class='keys'>.*?</ul>",
        lambda m: "<ul class='keys'>" + ''.join('<li>%s</li>' % k for k in d['keys']) + '</ul>', 'key points')
    fig = figure_html(d, sec_cls, img, credit, alt, sec_name)
    rep(r'<figure class="fig">.*?</figure>', lambda m: fig, 'figure')
    rep(r'<div class="txt">.*?</div>',
        lambda m: '<div class="txt">' + ''.join('<p>%s</p>' % p for p in d['body']) + '</div>', 'body')
    # The template is the newest page, and it may carry more than one source line.
    # Replace the whole run: matching only the first left the rest in place, so every
    # new story inherited the previous story's sources.
    rep(r'(?:<p class="srcs" dir="auto">.*?</p>\s*)+',
        lambda m: srcs, 'sources line')
    cards = ''.join(
        '<a class="card" href="%s"><div class="ph %s "><img src="%s" alt="%s" loading="lazy">'
        '<span>%s</span></div><span class="k">%s</span><h3>%s</h3><small>%s</small></a>'
        % (r['u'], sec_cls, r['img'], r['alt'], sec_name, sec_name, r['title'], r['date'])
        for r in rel_rows)
    rep(r'(<div class="g3">).*?(</div></div></div>)', lambda m: m.group(1) + cards + m.group(2),
        'related cards')
    wr(page, s)
    return page


def write_audio(n, clip_path):
    b = base64.b64encode(open(clip_path, 'rb').read()).decode()
    full = 'data:audio/mpeg;base64,' + b
    k = math.ceil(len(full) / 250000)
    size = math.ceil(len(full) / k)
    names = []
    for j in range(k):
        part = full[j * size:(j + 1) * size]
        name = 'audio%d%s.js' % (n, '' if j == 0 else 'bcdef'[j - 1])
        wr(name, '(window.MED7_AUDIO=window.MED7_AUDIO||[])[%d]%s"%s";'
           % (n - 1, '=' if j == 0 else '+=', part))
        names.append(name)
    return names, k


def add_clip_row(d, n, date_ar):
    path = SITE + '.build/clips.json'
    rows = json.load(open(path, encoding='utf8'))
    assert not [r for r in rows if r['n'] == n], 'clip %d already has a row' % n
    assert not [r for r in rows if r['u'] == d['slug'] + '.html'], 'that article already has a clip'
    rows.append({'n': n, 'u': d['slug'] + '.html', 't': d['short'].strip(), 'd': date_ar,
                 'img': thumb(d['image']['url'], 400, 207, d['image'].get('crop') or 'top'),
                 'imgstyle': '', 'hidden': False})
    json.dump(rows, open(path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)


def add_home(d, n, date_ar):
    path = SITE + '.build/home.json'
    reg = json.load(open(path, encoding='utf8'))
    page = d['slug'] + '.html'
    sec_page, sec_cls = schema.SECTIONS[d['section']]
    story = {'cls': sec_cls, 'u': page, 'au': str(n), 'img': sized(d['image']['url'], 1200, 620, d['image'].get('crop') or 'top'),
             'title': d['short'].strip()}
    reg['stories'] = [story] + [x for x in reg['stories'] if x['u'] != page][:24]
    for key, keep in (('tline', 4), ('ticker', 3)):
        if key in reg:
            item = {'u': page, 'date': date_ar, 'title': d['title'].strip()}
            reg[key] = [item] + [x for x in reg[key] if x['u'] != page][:keep - 1]
    json.dump(reg, open(path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)


def add_section_row(d):
    path = SITE + '.build/rows.json'
    reg = json.load(open(path, encoding='utf8'))
    page = d['slug'] + '.html'
    sec_page, sec_cls = schema.SECTIONS[d['section']]
    sec = reg['sections'][sec_page]
    assert page not in sec['order'], 'that article is already in the section order'
    sec['order'].insert(0, page)
    sec['groups'][0] += 1
    reg['rows']['%s|%s' % (sec_page, page)] = {
        'u': page, 'dek': d['dek'].strip(),
        'img': '<img src="%s" alt="%s" loading="lazy">' % (sized(d['image']['url'], 1200, 620, d['image'].get('crop') or 'top'), d['alt'].strip()),
        'chip': d['section'], 'k': d['section'], 'cls': sec_cls + ' th'}
    json.dump(reg, open(path, 'w', encoding='utf8'), ensure_ascii=False, indent=1)


def add_index_entry(d, date_ar):
    page = d['slug'] + '.html'
    idx = rd('idx.js')
    head = 'window.IDX=['
    assert idx.startswith(head), 'idx.js does not start with the expected head'
    assert '"u":"%s"' % page not in idx
    entry = {'t': d['title'].strip(), 'u': page, 's': d['section'], 'd': d['dek'].strip(),
             'dt': date_ar, 'x': ' '.join(re.sub('<[^>]+>', '', p) for p in d['body'])}
    wr('idx.js', head + json.dumps(entry, ensure_ascii=False) + ',' + idx[len(head):])


def add_sitemap(d, day):
    page = d['slug'] + '.html'
    sm = rd('sitemap.xml')
    assert page not in sm, 'that article is already in the sitemap'
    entry = ('<url><loc>https://mawja7.com/%s</loc><lastmod>%s</lastmod><priority>0.7</priority></url>'
             % (page, day.isoformat()))
    lines = sm.split('\n')
    for i, line in enumerate(lines):
        m = re.search(r'<loc>https://mawja7\.com/([^<]*)</loc>', line)
        if m and m.group(1) > page:
            lines.insert(i, entry)
            break
    else:
        lines.insert(len(lines) - 1, entry)
    wr('sitemap.xml', '\n'.join(lines))


def figure_html(d, sec_cls, img, credit, alt=None, sec_name=None):
    """The article figure, built in one place so reimage.py cannot drift from it.

    A badge that would land on a watermark moves to the opposite corner of the
    picture: an article sets "badge": "left" in its data file.
    """
    bstyle = ' style="margin-right:auto"' if d.get('badge') == 'left' else ''
    # fit: "full" renders the whole photograph. The panel is as wide as the column
    # and taller than most photographs, so the default cover crop eats their sides;
    # on a photo whose watermark sits at the edge that is cropping the mark.
    ph_style = img_style = ''
    if d.get('fit') == 'full':
        img_style = ' style="object-fit:contain"'
        if d.get('aspect'):
            ph_style = ' style="aspect-ratio:%s;min-height:0"' % d['aspect']
    # maxw: a photograph smaller than the column is shown at its own width, centred,
    # never blown up to fill the panel: "maxw": 570 in the data file.
    if d.get('maxw'):
        cap = 'max-width:%dpx;margin:0 auto' % int(d['maxw'])
        ph_style = ph_style[:-1] + ';' + cap + '"' if ph_style else ' style="%s"' % cap
    # The credit is an overlay on the picture, never a caption under it: <b> and not
    # <span>, because every span inside .ph wears the section badge.
    cred = cred_html(credit)
    return ('<figure class="fig">'
            '<div class="ph %s big"%s><img src="%s" alt="%s" loading="lazy"%s>%s<span%s>%s</span></div>%s</figure>'
            % (sec_cls, ph_style, img,
               alt if alt is not None else d.get('alt', ''), img_style, cred, bstyle,
               sec_name if sec_name is not None else d['section'],
               FIGNOTE % d['fignote'] if d.get('fignote') else ''))


def main(argv):
    if len(argv) < 2:
        print('usage: build_article.py <data.json> [--clip /downloads/clipN.mp3]')
        return 2
    data_path = argv[1]
    clip_path = argv[argv.index('--clip') + 1] if '--clip' in argv else None

    d = json.load(open(data_path, encoding='utf8'))
    errors, warnings = schema.validate(d)
    for w in warnings:
        print('warn:', w)
    if errors:
        for e in errors:
            print('FAIL:', e)
        print('nothing built: %d problem(s) in %s' % (len(errors), data_path))
        return 1

    day = datetime.date.today()
    # a data file may carry the date as ISO (2026-12-13) or as the Arabic line the page
    # shows. An ISO date used to print raw, and every list that reads the page then
    # parsed it as no date at all: the story sorted last and never got a homepage card.
    raw_date = (d.get('date') or '').strip()
    if re.match(r'^\d{4}-\d{1,2}-\d{1,2}$', raw_date):
        date_ar = ar_from_iso(raw_date)
    else:
        date_ar = raw_date or ar_date(day)
    sec_page, sec_cls = schema.SECTIONS[d['section']]
    rows_before = section_rows(sec_page, sec_cls)
    assert rows_before, 'the section page has no rows to draw on'
    next_row, rel_rows = rows_before[0], rows_before[:3]

    clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
    top = max(r['n'] for r in clips)
    if clip_path:
        m = re.search(r'clip(\d+)', os.path.basename(clip_path))
        assert m, 'the clip file name carries no number'
        n = int(m.group(1))
        assert n > top, 'clip %d is not newer than the newest clip (%d)' % (n, top)
        if n != top + 1:
            print('warn: clip %d leaves a gap after %d; the player reads parts by number, '
                  'so the gap is harmless, but the numbers no longer run in a row' % (n, top))
    else:
        n = top + 1

    page = build_page(d, date_ar, next_row, rel_rows)
    print('article  ', page, '| date', date_ar, '| next', next_row['u'])
    # The attribution rides on the picture or is absent: never a caption under it.
    built = rd(page)
    assert '<figcaption>' not in built, 'the figure still carries a caption under the picture'
    _cred = credit_line(d['image'])
    if _cred:
        assert '<b class="cred"' in built and ('>%s</b>' % _cred) in built, \
            'the overlay on the picture does not match credit_line(): %r' % _cred
    else:
        assert '<b class="cred"' not in built, 'a credit overlay on a picture that earns none'

    if clip_path:
        names, k = write_audio(n, clip_path)
        print('audio    ', ', '.join(names), '| %d part(s)' % k)
    add_clip_row(d, n, date_ar)
    add_home(d, n, date_ar)
    add_section_row(d)
    add_index_entry(d, date_ar)
    add_sitemap(d, day)

    for cmd in (['.build/gen_clips.py', 'write'], ['.build/gen_fresh.py'],
                ['.build/gen_brief.py'], ['.build/publish_list.py']):
        rc = subprocess.run([sys.executable, SITE + cmd[0]] + cmd[1:]).returncode
        print('%-24s exit %d' % (cmd[0], rc))
        if rc != 0:
            print('STOPPED: %s failed' % cmd[0])
            return 1

    rc = subprocess.run([sys.executable, SITE + '.build/check_content.py', '--page', page]).returncode
    if rc != 0:
        print('PREFLIGHT FAILED: fix what is listed above before uploading anything')
        return 1

    # what the page and the lists actually carry, read back from the files
    p = rd(page)
    print('--- read back')
    print('title               ', d['title'].strip() in p)
    print('image kind          ', (d['image'].get('kind') or '?'))
    print('credit under image  ', '<figcaption>' in p)
    print('credit on image     ', ('>%s</b>' % credit_line(d['image'])) in p
          if credit_line(d['image']) else 'none owed')
    print('credit              ', credit_line(d['image']) or 'none')
    print('last body para kept ', d['body'][-1][:40] in p)
    print('sources             ', sum(p.count(s['url']) for s in d['sources']), 'of', len(d['sources']))
    print('reading minutes     ', re.search(r'دقائق القراءة: (\d+)', p).group(1))
    print('stories             ', rd('index.html').count('<a class="story '), '| card au=%d' % n,
          ('data-au="%d"' % n) in rd('index.html'))
    print('audio rows          ', rd('audio.html').count('class="ar-row"'), '| first i',
          re.search(r'data-i="(\d+)"', rd('audio.html')).group(1))
    mp = json.loads(re.search(r'MED7_PARTS=(\{.*?\})', rd('index.html'), re.S).group(1))
    print('manifest            ', len(mp), '| %d: %s' % (n, mp.get(str(n))))
    radio = json.loads(re.search(r'window\.MED7_RADIO=(\[.*?\]);', rd('radio.js'), re.S).group(1))
    print('radio               ', len(radio), '| first', radio[0]['n'], radio[0]['u'])
    print('idx entries         ', rd('idx.js').count('"u":'), '| sitemap urls', rd('sitemap.xml').count('<loc>'))
    print('preflight passed for', page)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
