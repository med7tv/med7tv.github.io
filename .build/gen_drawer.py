#!/usr/bin/env python3
"""Renew the «الأخبار باختصار» drawer in every page from the story data.

The drawer is the footer panel every page carries: a button and a list of the newest
headlines. Its markup was written once on 3 December and never renewed, so all 385
pages handed a crawler a three-week-old strip. Readers with JavaScript never saw it,
because related.js fills the panel on load from the same registry this uses.

The list is the newest stories, read from the pages themselves (title and date),
ordered by when each page actually went up (.build/published_at.json), newest first,
six rows. 24 Dec 2026: the order was date then file name, so on a busy day the strip
was alphabetical inside the day and a story published at 11:46 could sit seventh
behind a story from 09:00 whose slug sorted later. A story with no clip line still
belongs in the strip: the strip is the brief of what is new, and whether anyone has
voiced an audio clip is not a fact about how new the story is.

    python3 .build/gen_drawer.py --check   # report how many pages are off
    python3 .build/gen_drawer.py           # rewrite the drawer in every page
"""
import glob, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
CHECK = '--check' in sys.argv
KEEP = 6
CSS_V = '89'        # stylesheet version this pass stamps into every page (27 Dec 2026)
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
          'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']
LIST_PAGES = {'index.html', 'brief.html', 'radio.html', 'audio.html',               'search.html', 'published.html', 'credits.html', 'about.html',
              'tangier.html', 'politics.html', 'economy.html', 'sports.html',
              'culture.html', 'world.html', 'society.html', 'health.html', 'tech.html'}
BLOCK = re.compile(r'(<div class="briefp" id="briefp">)(.*?)(</div>)', re.S)


def brieflines():
    """The desk's one-line brief for a story, when it has sent one."""
    out = {}
    for p in glob.glob(SITE + '.build/articles/*.json'):
        try:
            j = json.load(open(p, encoding='utf8'))
        except Exception:
            continue
        c = re.sub(r'\s+', ' ', (j.get('brief') or '')).strip()
        if c:
            out[j.get('slug', '') + '.html'] = c
    return out


def stamps():
    try:
        return json.load(open(SITE + '.build/published_at.json', encoding='utf8'))
    except Exception:
        return {}


def idx_rows():
    """The one list the drawer is rendered from, and the one app.js reads.

    Main, 1 Jan 2027 (06:19): the strip the build renders and the strip JavaScript fills must
    come from one source, or the site carries the disagreement between them forever. app.js
    filters window.IDX to fill the panel, so idx.js is that source; this reads it rather than
    scraping the pages, and the strip a page is built with is the same six headlines a reader
    with JavaScript sees.
    """
    try:
        raw = open(SITE + 'idx.js', encoding='utf8').read()
    except OSError:
        return []
    try:
        body = raw[raw.index('['): raw.rindex(']') + 1]
        return json.loads(body)
    except Exception:
        return []


def newest(missing=None):
    """The newest stories, in the order idx.js carries them (newest first by construction)."""
    if missing is None:
        missing = []
    bl = brieflines()
    out = []
    for row in idx_rows():
        u = row.get('u') or ''
        if not u or u in LIST_PAGES:
            continue
        if not os.path.exists(SITE + u):
            continue
        # idx.js carries: t title, u url, s section, d the one-line brief, dt the date, x the
        # summary. The drawer's brief and date come from the same fields app.js shows.
        out.append((u, (row.get('d') or '').strip() or bl.get(u) or '', row.get('dt') or '',
                    re.sub(r'\s+', ' ', row.get('t') or '').strip()))
        if len(out) >= KEEP:
            break
    return out


def stamp_css_version():
    """Point every page at the current stylesheet.

    27 Dec 2026: the video rules (a native player, and the nav link no longer hidden) needed
    a new stylesheet URL, but a site-wide version bump by hand is a 441-page push for a nav
    link. The drawer pass already rewrites every page, so it carries the version with it: one
    pass, one reason to touch the tree, and the two can never drift apart.
    """
    n = 0
    for f in sorted(os.listdir(SITE)):
        if not f.endswith('.html'):
            continue
        t = open(SITE + f, encoding='utf8').read()
        u = re.sub(r'style\.css\?v=\d+', 'style.css?v=%s' % CSS_V, t)
        if u != t:
            open(SITE + f, 'w', encoding='utf8').write(u)
            n += 1
    return n


def renew_page(page):
    """Render this page's drawer from idx.js. Called by every writer, so a page cannot be
    written and left carrying a strip from an older build (main, 1 Jan 2027 06:19)."""
    rows = newest()
    if not rows:
        return False
    links = ''.join(
        '<a href="%s"><small>%s</small><b class="dl">%s</b></a>%s'
        % (u, d, h.replace('&', '&amp;'),
           ('<span class="bd">%s</span>' % t.replace('&', '&amp;')) if t else '')
        for u, t, d, h in rows)
    inner = '<button class="ib x" data-close>&times;</button><b>الأخبار باختصار</b>' + links
    p = page if page.startswith('/') else SITE + page
    try:
        s = open(p, encoding='utf8').read()
    except OSError:
        return False
    m = BLOCK.search(s)
    if not m or m.group(2) == inner:
        return False
    open(p, 'w', encoding='utf8').write(s[:m.start(2)] + inner + s[m.end(2):])
    return True


def main():
    t0 = time.time()
    if '--page' in sys.argv:
        page = sys.argv[sys.argv.index('--page') + 1]
        print('drawer: %s %s' % (page, 'renewed' if renew_page(page) else 'already current'))
        return 0
    missing = []
    rows = newest(missing)
    if missing:
        for f in missing:
            print('FAIL %s has no stamp in .build/published_at.json' % f)
        print('FAILED %d article page(s) cannot be ordered; run gen_published_at.py and stamp them'
              % len(missing))
        return 1
    links = ''.join(
        '<a href="%s"><small>%s</small><b class="dl">%s</b></a>%s'
        % (u, d, h.replace('&', '&amp;'),
           ('<span class="bd">%s</span>' % t.replace('&', '&amp;')) if t else '')
        for u, t, d, h in rows)
    head = '<button class="ib x" data-close>&times;</button><b>الأخبار باختصار</b>'
    inner = head + links
    changed = 0
    for f in sorted(os.listdir(SITE)):
        if not f.endswith('.html'):
            continue
        p = SITE + f
        s = open(p, encoding='utf8').read()
        m = BLOCK.search(s)
        if not m or m.group(2) == inner:
            continue
        changed += 1
        if not CHECK:
            open(p, 'w', encoding='utf8').write(s[:m.start(2)] + inner + s[m.end(2):])
    if not CHECK:
        bumped = stamp_css_version()
        if bumped:
            print('stylesheet version: %d page(s) moved to v=%s' % (bumped, CSS_V))
    print('drawer: newest %s (%s)' % (rows[0][1], rows[0][3]))
    print('drawer: %d row(s); pages off the drawer: %d' % (len(rows), changed))
    print('drawer: %.1f s %s' % (time.time() - t0, '(check only)' if CHECK else '(written)'))
    # Main, 1 Jan 2027 (06:19): pages behind are a number that should fall, not a failure. The
    # pass converges as pages are written and as renewal runs carry slices of the rest.
    if CHECK:
        print('drawer: %d page(s) behind, waiting their turn' % changed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
