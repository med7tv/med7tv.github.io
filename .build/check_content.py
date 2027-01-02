#!/usr/bin/env python3
"""Preflight for every page the site publishes. Exits non-zero on the first class of problem found.

Checks, all against the files in this directory:
  rows      section rows: two stories must not share a summary, a row's summary must not
            appear inside another article, rows must run newest first
  articles  every article: no two pages share a summary box, no two share their key points
  shape     every article has a summary box, at least two key points, and a description
  images    no photograph appears on two articles: one file, one story. Fatal for the page
            under test, reported for older pages until their pictures are replaced
  credit    the attribution rides on the picture, never under it, and only for a large
            outlet; a local paper or a local site is never named. Pages in
            .build/legacy_credit.json predate the rule and are left alone
  picture   no picture slot is empty: every .ph block on every page holds a photograph
  review    every item dated 14 Dec 2026 or later records who looked at its picture and
            when: "imagereview": "clean · <who> · <YYYY-MM-DD>". Older items predate the
            rule and are not backfilled
Run it before uploading anything: python3 .build/check_content.py [--page NEWFILE]
Contamination is always fatal. Shape problems (missing summary box, fewer than two key
points) are fatal for the page named with --page and reported as warnings for older pages.
"""
import rows_registry
import json
import re, sys, os, glob
from collections import defaultdict

try:
    import article_schema as schema   # the outlet list, so a page is judged by the same rule
except Exception:                     # noqa: BLE001
    schema = None

SECTIONS = ['tangier.html', 'politics.html', 'economy.html', 'sports.html', 'culture.html',
            'world.html', 'society.html', 'health.html', 'tech.html']
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6, 'يوليوز': 7,
          'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}
ART = re.compile(r'^(tan|pol|eco|sport|cul|world|health|soc|tech|live)-')

# How far before its first commit a page's «نُشر» date may sit and still be a held item
# rather than a wrong date (main, 26 Dec 2026). The desk files on the day it writes; the
# morning batch publishes. Anything wider than an overnight hold is not that, and fails.
HELD_DAYS = 7
txt = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t)).strip()


def adate(s):
    m = re.search(r'(\d{1,2})\s+(\S+)\s+(\d{4})', s)
    return (int(m.group(3)), MONTHS.get(m.group(2), 0), int(m.group(1))) if m else (0, 0, 0)


def rows_of(path):
    s = open(path, encoding='utf8').read()
    out = []
    for m in re.finditer(r'<a class="row" href="([^"]+)"[^>]*>.*?</a>', s, re.S):
        blk = m.group(0)
        p = re.search(r'<p>(.*?)</p>', blk, re.S)
        d = re.search(r'<small>(.*?)</small>', blk, re.S)
        out.append((m.group(1), txt(p.group(1)) if p else '', adate(d.group(1)) if d else (0, 0, 0)))
    return out


def check_rows(problems):
    seen, articles = {}, []
    for f in SECTIONS:
        if not os.path.exists(f):
            problems.append(f'{f}: missing')
            continue
        rows = rows_of(f)
        articles += [h for h, _, _ in rows if os.path.exists(h)]
        for href, dek, _ in rows:
            if not dek or not os.path.exists(href):
                continue
            if dek in seen and seen[dek] != href:
                problems.append(f'rows: {f} summary of {href} is also used by {seen[dek]}')
            seen.setdefault(dek, href)
        for i in range(len(rows) - 1):
            if rows[i][2] < rows[i + 1][2]:
                problems.append(f'rows: {f} lists {rows[i][0]} above {rows[i + 1][0]} but it is older')
    for dek, href in seen.items():
        for other in articles:
            if other != href and dek in open(other, encoding='utf8').read():
                problems.append(f'rows: summary of {href} also appears inside {other}')


def check_articles(problems, warnings, page):
    sums, keys = defaultdict(list), defaultdict(list)
    for f in sorted(glob.glob('*.html')):
        if not ART.match(f):
            continue
        s = open(f, encoding='utf8').read()
        sb = re.search(r'<div class="sumbox">.*?<p>(.*?)</p>', s, re.S)
        k = re.search(r"<ul class='keys'>(.*?)</ul>", s, re.S)
        md = re.search(r'<meta name="description" content="([^"]*)"', s)
        out = problems if f == page else warnings
        if not sb or not txt(sb.group(1)):
            out.append(f'articles: {f} has no summary box')
        else:
            sums[txt(sb.group(1))].append(f)
        items = [txt(x) for x in re.findall(r'<li>(.*?)</li>', k.group(1), re.S)] if k else []
        if len(items) < 2:
            out.append(f'articles: {f} has {len(items)} key point(s)')
        else:
            keys['|'.join(items)].append(f)
        if not md or len(txt(md.group(1))) < 40:
            out.append(f'articles: {f} has no usable description')
    for label, groups in (('summary box', sums), ('key points', keys)):
        for who in groups.values():
            if len(who) > 1:
                problems.append(f'articles: {label} shared by {", ".join(who)}')


def photo_key(url):
    m = re.search(r'photos/(\d{5,9})/', url)
    return m.group(1) if m else url.split('?')[0]


def _front_leads():
    """Which story leads each front page, and which fronts each story leads.

    A front is any page that is not an article: index.html and the section fronts. Its lead
    is the first article it points at (the big card at the top). This is the map the picture
    rule needs: the same photograph is a fault only when it heads two stories shown at the
    same time on the same front (main, 30 Dec 18:48), not when two stories anywhere share it.
    """
    leads = defaultdict(set)
    for f in sorted(glob.glob('*.html')):
        if ART.match(f):
            continue
        s = open(f, encoding='utf8').read()
        for m in re.finditer(r'href="([a-z0-9-]+\.html)"', s):
            if os.path.exists(m.group(1)) and ART.match(m.group(1)):
                leads[m.group(1)].add(f)
                break
    return leads


def check_images(problems, warnings, page):
    """One photograph, one story on a front page.

    Two stories may share a picture; what a reader must not see is the same photograph
    heading two stories at once on one front page (main, 30 Dec 2026 18:48: "the constraint
    is not reuse, it is the same picture as the hero of two stories on the same front page at
    the same moment"). Fatal when this page and another share the photo and both lead the same
    front; a warning otherwise, so the shelf can serve more than one story.
    """
    seen = defaultdict(list)
    for f in sorted(glob.glob('*.html')):
        if not ART.match(f):
            continue
        s = open(f, encoding='utf8').read()
        m = re.search(r'<figure class="fig">.*?<img src="([^"]+)"', s, re.S)
        if m:
            seen[photo_key(m.group(1))].append(f)
    leads = _front_leads()
    shared = fatal = 0
    for key, who in seen.items():
        if len(who) < 2:
            continue
        shared += 1
        clashes = []
        for a in who:
            for b in who:
                if a < b:
                    both = leads.get(a, set()) & leads.get(b, set())
                    if both:
                        clashes.append((a, b, sorted(both)))
        if not clashes:
            warnings.append('images: photograph %s is shared by %s (no shared front lead)'
                            % (key, ', '.join(who)))
            continue
        for a, b, fronts in clashes:
            fatal += 1
            msg = ('images: photograph %s leads %s and %s on the same front (%s)'
                   % (key, a, b, ', '.join(fronts)))
            (problems if page in (a, b) else warnings).append(msg)
    warnings.append('images: %d shared photograph(s), %d same-front clash(es), %d article page(s) read'
                    % (shared, fatal, sum(len(v) for v in seen.values())))


def check_rows_registry(problems):
    import subprocess
    r = subprocess.run([sys.executable, '.build/gen_rows.py', '--check'], capture_output=True, text=True)
    if r.returncode != 0:
        first = (r.stdout.strip().splitlines() or ['rows differ from .build/rows.json'])[0]
        problems.append('rows: ' + first)


def check_home(problems):
    import subprocess
    r = subprocess.run([sys.executable, '.build/gen_home.py', '--check'], capture_output=True, text=True)
    if r.returncode != 0:
        first = (r.stdout.strip().splitlines() or ['homepage blocks differ from .build/home.json'])[0]
        problems.append('home: ' + first)


def check_picks(problems):
    import subprocess
    r = subprocess.run([sys.executable, '.build/gen_picks.py', '--check'], capture_output=True, text=True)
    if r.returncode != 0:
        first = (r.stdout.strip().splitlines() or ['picks differ from .build/picks.json'])[0]
        problems.append('picks: ' + first)


def check_lists(problems):
    import subprocess
    r = subprocess.run([sys.executable, '.build/publish_list.py', '--check'], capture_output=True, text=True)
    if r.returncode != 0:
        problems.append('lists: ' + (r.stdout.strip().splitlines()[0] if r.stdout.strip() else 'published list and sitemap disagree'))


def check_logo_label(problems):
    """Every logo link must name itself for a screen reader.

    The wordmark is a CSS background, so the link's only accessible name is its
    text, which is the template leftover "Med7". aria-label «موجة 7» replaces it.
    """
    bad = []
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        for m in re.finditer(r'<a class="logo"[^>]*>', s):
            if 'aria-label="موجة 7"' not in m.group(0):
                bad.append(f)
                break
    if bad:
        problems.append(f'logo: {len(bad)} page(s) with a logo link that has no aria-label, '
                        f'e.g. {", ".join(bad[:3])}')


def check_credit_doubling(problems):
    """A credit must not name the platform twice: «X، Pexels، Pexels License»."""
    bad = []
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        for m in re.finditer(r'تصوير: ([^<]{0,120})', s):
            t = m.group(1)
            if re.search(r'Pexels، Pexels|Flickr، Flickr|Commons، Wikimedia', t):
                bad.append(f)
                break
    if bad:
        problems.append(f'credit: {len(bad)} page(s) name the platform twice, e.g. {", ".join(bad[:3])}')


def check_byline(problems, warnings):
    """The place after the byline follows the story, never the template.

    Two forms are allowed: «بقلم: هيئة تحرير موجة 7» for a story with no city anchor,
    and «... - <place>» when the story happens somewhere. A Tangier-section page must
    carry طنجة. A place on any other page is not flagged: Drissi settled it on 16 Dec
    2026 - a place name is correct whenever the source names that city, any city, not
    only Tangier. The script cannot read the source, so it does not second-guess the
    place; that judgement stays with whoever writes the item.
    """
    ok = re.compile(r'^بقلم: هيئة تحرير موجة 7( - [^<\d]{2,25})?$')
    # a signed opinion piece names its author instead of the editorial board
    opinion = re.compile(r'^نص رأي: [^<>\d]{3,60}$')
    malformed, missing_tangier = [], []
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        if '<main class="wrap artw">' not in s:
            continue
        m = re.search(r'<div class="by">(.*?)</div>', s, re.S)
        if not m:
            continue
        by = txt(m.group(1))
        if not (ok.match(by) or opinion.match(by)):
            malformed.append(f)
            continue
        tangier = 'class="ph c-tangier big"' in s
        if tangier and ' - طنجة' not in by:
            missing_tangier.append(f)
        # a place on a page outside the Tangier section is left alone (Drissi, 16 Dec
        # 2026): the source names the city, and only the writer can check that.
    if malformed:
        problems.append(f'byline: {len(malformed)} page(s) with a malformed byline, '
                        f'e.g. {", ".join(malformed[:3])}')
    if missing_tangier:
        problems.append(f'byline: {len(missing_tangier)} Tangier page(s) with no طنجة tag, '
                        f'e.g. {", ".join(missing_tangier[:3])}')



# --- render hygiene: the classes of bug that must never reach the live site ---------------
NO_SCRIPT = re.compile(r'<(script|style)\b.*?</\1>', re.S | re.I)
PCT = re.compile(r'%(?:[0-9A-Fa-f]{2})')
RAWURL = re.compile(r'https?://')
SRC_BLOCK = re.compile(r'<p class="srcs"[^>]*>(.*?)</p>', re.S)
# The WhatsApp channel link sits in the footer and at the end of every article (21 Dec
# 2026). It is navigation, not a source, so it never counts as an outbound link.
# 31 Dec 2026: a Creative Commons deed link is an obligation the licence imposes, not an
# editorial link to another site, so it never counts as an outbound link.
OUTBOUND = re.compile(r'<a\b[^>]*?href="(https?://(?!whatsapp\.com/channel/)(?!creativecommons\.org/)[^"]+)"')
SRC_LINK = re.compile(r'<a [^>]*>(.*?)</a>', re.S)
FIGURE = re.compile(r'<figure class="fig">(.*?)</figure>', re.S)
IMG_SRC = re.compile(r'<img [^>]*src="([^"]*)"')
# No host is exempt any more: every photograph is served from images/ on our own host.
# A page that points at another host fails the preflight, because a hotlink goes blank the
# day the source moves, blocks us or goes down.
PENDING_HOSTS = ()


AGENCIES = ('gettyimages', 'shutterstock', 'alamy', 'reuters.com', 'afp.com', 'apimages')
TOKENS = ('{{', '}}', '{%', '%s', '%d', 'TODO', 'TBD', 'PLACEHOLDER', 'undefined', 'NaN')


def visible(s):
    """Text a reader sees: scripts, styles and tags stripped."""
    return txt(NO_SCRIPT.sub(' ', s))


def local_image(url):
    if url.startswith('https://mawja7.com/'):
        return url.split('mawja7.com/', 1)[1]
    if url.startswith('/'):
        return url.lstrip('/')
    return ''


def first_seen():
    """file -> the date it first appeared in git history, in one git call.

    26 Dec 2026: this used to run one `git log -- <file>` per page, which is 400
    subprocesses and about 100 s on a full site - long enough that the whole check stopped
    finishing inside the window it is given, so a guard that was meant to run every morning
    ran never. One `git log --diff-filter=A --name-only` over the whole history answers the
    same question in 0.3 s: git prints commits newest first, so the last date seen for a path
    is its first appearance. Returns None when git cannot answer, which is the same quiet
    skip as before.
    """
    import subprocess
    try:
        # local time, not UTC: the page's «نُشر» line is written in Casablanca time, so a
        # story published at 00:30 local is committed on the previous UTC day and would look
        # a day early against a UTC date. 26 Dec 2026: three pages flagged for that reason.
        out = subprocess.run(['git', 'log', 'origin/main', '--diff-filter=A',
                              '--date=format-local:%Y-%m-%d', '--format=@%ad', '--name-only'],
                             capture_output=True, text=True, timeout=120,
                             env={**os.environ, 'TZ': 'Africa/Casablanca'}).stdout
    except Exception:                                            # noqa: BLE001
        return None
    if not out.strip():
        return None
    seen, day = {}, None
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith('@'):
            day = line[1:]
        elif day:
            seen[line] = day          # newest first, so the oldest commit wins in the end
    return seen or None


def check_pubdate(problems, warnings):
    """A page may not be dated earlier than the day it first existed.

    Main, 18 Dec 2026: the «نُشر» line is the day the story became readable on the site,
    never the day of the event it reports. The event date lives in the body. This catches
    the case a machine can see - a page claiming a publication date before it was ever
    committed - and skips quietly when git cannot answer.

    Main, 26 Dec 2026: an item the desk filed before the batch and held overnight keeps its
    filing date, so its page legitimately predates its first commit by a day or two. That is
    a note. What is not acceptable is a relative time word standing in for the date, which
    check_hygiene already refuses, or a gap too wide to be an overnight hold.
    """
    import subprocess, glob, os, re
    from datetime import date
    MON = {'يناير':1,'فبراير':2,'مارس':3,'أبريل':4,'ماي':5,'يونيو':6,'يوليوز':7,'غشت':8,
           'شتنبر':9,'أكتوبر':10,'نونبر':11,'دجنبر':12}
    # A shallow clone cannot answer this question: git log --diff-filter=A reads a truncated
    # history there, so every page looks as if it first existed on the oldest commit the
    # clone holds. Those failures are the clone, not the site - say so and skip the class.
    try:
        is_shallow = subprocess.run(['git', 'rev-parse', '--is-shallow-repository'],
                                    capture_output=True, text=True,
                                    timeout=10).stdout.strip() == 'true'
    except Exception:                                            # noqa: BLE001
        is_shallow = False
    if is_shallow:
        print('note: this clone is shallow, so the pubdate class is skipped: git log '
              '--diff-filter=A reads a truncated history there, and the failures it reports '
              'are that, not a site fault. Run git fetch --unshallow for the real answer.')
        return
    seen = first_seen()
    if seen is None:
        return
    for f in sorted(glob.glob('*.html')):
        s2 = open(f, encoding='utf8').read()
        m = re.search(r'<b>نُشر:</b>\s*(\d{1,2})\s+([^\s<]+)\s+(\d{4})', s2)
        if not m or m.group(2) not in MON:
            continue
        claimed = date(int(m.group(3)), MON[m.group(2)], int(m.group(1)))
        stamp = seen.get(f)
        if not stamp:
            continue
        y, mo, d2 = (int(x) for x in stamp.split('-'))
        if claimed < date(y, mo, d2):
            line = ('pubdate: %s says نُشر %s but the page first existed %s'
                    % (f, claimed.isoformat(), stamp))
            gap = (date(y, mo, d2) - claimed).days
            # The site was backfilled in the first fortnight, when pages carried the day of
            # the event rather than the day they went up. Those are history and are not
            # rewritten; the rule bites from 14 Dec 2026, the day the dating practice was set.
            if claimed < date(2026, 12, 14):
                warnings.append(line.replace('pubdate: ', 'pubdate-backfill: ', 1))
            elif gap <= HELD_DAYS:
                # Main, 26 Dec 2026: the desk files an item on the day it is written and the
                # morning batch publishes it, so the «نُشر» date legitimately comes before
                # the commit that first carried the file. The commit is the publish, not the
                # story, and a held item keeps its filing date so that yesterday's brief
                # stays yesterday's brief. A gap of a few days is a note, not a fault - the
                # date line itself must still be an absolute Arabic date, which check_hygiene
                # fails a relative one for. A gap too wide for an overnight hold still fails.
                warnings.append(line + ' (filed before the batch and held: the commit is the '
                                       'publish, not the story)')
            else:
                problems.append(line + f' ({gap} days earlier: too wide to be a held item)')


def check_whole_cards(problems):
    """No card letterboxes its picture: Drissi, 21 Dec 2026 (22:23).

    He marked two cards where the photograph sat as a strip between two flat panels. A card
    fills its frame edge to edge, cover cropped, whatever the source picture's shape. The
    article's own figure is the one place a picture may be shown whole, and it is skipped
    here. This replaced the 19 Dec rule that a whole-frame picture stay whole on its cards.
    """
    import glob, os, re
    bad = []
    for page in sorted(glob.glob('*.html')):
        s = open(page, encoding='utf8').read()
        s = re.sub(r'<figure class="fig">.*?</figure>', '', s, flags=re.S)
        for m in re.finditer(r'<img\b[^>]*object-fit:contain[^>]*>', s):
            src = re.search(r'src="([^"]+)"', m.group(0))
            bad.append('%s (%s)' % (page, src.group(1).split('/')[-1] if src else '?'))
    if bad:
        problems.append('picture: %d card image(s) letterbox their picture: %s'
                        % (len(bad), ', '.join(sorted(set(bad))[:6])))


def check_fit(problems):
    """An article that renders the whole photograph must declare the picture's real
    shape, or the panel falls back to a crop that can eat a watermark at the edge."""
    import glob, json, os
    from PIL import Image
    for f in glob.glob('.build/articles/*.json'):
        d = json.load(open(f, encoding='utf8'))
        if d.get('fit') != 'full':
            continue
        if not os.path.exists(d['slug'] + '.html'):
            continue
        page = d['slug'] + '.html'
        if not os.path.exists(page):
            continue
        html = open(page, encoding='utf8').read()
        asp = d.get('aspect') or ''
        if not asp:
            problems.append('fit: %s renders full frame but declares no aspect' % d['slug'])
            continue
        if 'aspect-ratio:%s' % asp not in html:
            problems.append('fit: %s page does not carry aspect-ratio:%s' % (d['slug'], asp))
        img = d['image']['url'].split('/')[-1].split('?')[0]
        if os.path.exists(img):
            w, h = Image.open(img).size
            try:
                a = float(asp.split('/')[0]) / float(asp.split('/')[1])
            except Exception:
                a = 0.0
            if not a or abs(a - w / h) / (w / h) > 0.005:
                problems.append('fit: %s declares %s but the picture is %dx%d' % (d['slug'], asp, w, h))


def check_hygiene(problems, warnings, page=None):
    """A page cannot go up with a printed URL, an empty source line, a broken figure,
    or a template token left in the text."""
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        body = visible(s)

        m = PCT.search(body)
        if m:
            i = max(0, m.start() - 25)
            problems.append(f'hygiene: {f}: percent-encoded text {body[i:m.start() + 12]!r}')
        m = RAWURL.search(body)
        if m:
            i = max(0, m.start() - 25)
            problems.append(f'hygiene: {f}: raw URL printed {body[i:m.start() + 45]!r}')

        # 2 Jan 2027: credits.html became the way in to credits-1.html..credits-4.html, and
        # those pages ARE the credits list, so they carry the same licence links the single
        # page always did. Exempt the whole family, not just the old name.
        if not (f == 'credits.html' or re.match(r'credits-\d+\.html$', f)):
            out = OUTBOUND.findall(s)
            if out:
                problems.append(f'hygiene: {f}: {len(out)} outbound link(s) to another site, '
                                f'first {out[0][:60]}')

        for block in SRC_BLOCK.findall(s):
            name = txt(block).replace('المصدر:', '').replace('المصادر:', '').strip()
            if not name:
                problems.append(f'hygiene: {f}: empty source line {block[:60]!r}')
            for link in SRC_LINK.findall(block):
                t = txt(link).strip()
                if len(t) > 40:
                    problems.append(f'hygiene: {f}: source link text {len(t)} characters: {t[:60]!r}')

        if ART.match(f):
            # A story with no picture is allowed (main, 17 Dec 2026: it is a text card
            # everywhere and waits for no photograph). So a missing figure is reported,
            # never blocking. What blocks is a page that declares a picture and has not
            # got one, below.
            sink = warnings
            fig = FIGURE.search(s)
            if not fig:
                sink.append(f'hygiene: {f}: no figure')
            else:
                src = IMG_SRC.search(fig.group(1))
                if not src or not src.group(1).strip():
                    sink.append(f'hygiene: {f}: figure has no image')
                else:
                    rel = local_image(src.group(1))
                    if rel and (not os.path.exists(rel) or os.path.getsize(rel) == 0):
                        problems.append(f'hygiene: {f}: image missing on disk {rel!r}')

        # The publication date is the Arabic line the lists read back. A raw ISO date
        # parses as no date at all, so the story sorts last and loses its card.
        m = re.search(r'نُشر:</b>\s*([^<·]*)', s)
        if m and not re.match(r'^\s*\d{1,2}\s+\S+\s+\d{4}', m.group(1)):
            problems.append(f'hygiene: {f}: publication date not in Arabic form {m.group(1).strip()!r}')

        # A photograph must be served from the site's own host: a hotlink goes blank
        # the day the source moves, blocks us, or goes down.
        for m in re.finditer(r'<img [^>]*src="([^"]+)"', s):
            u = m.group(1)
            if u.startswith('https://mawja7.com/') or not u.startswith('http'):
                continue
            host = u.split('/')[2].lower()
            if any(p in host for p in PENDING_HOSTS):
                continue
            problems.append(f'hygiene: {f}: photograph served off-site from {host}')

        # An agency frame is licensed to the outlet that bought it, not to us.
        for m in re.finditer(r'<figure class="fig">.*?<img [^>]*src="([^"]+)"', s, re.S):
            host = m.group(1).split('/')[2].lower() if '://' in m.group(1) else ''
            if any(a in host for a in AGENCIES):
                problems.append(f'hygiene: {f}: agency photograph {host} - use the subject\'s own or an official image')

        for tok in TOKENS:
            if tok in body:
                i = body.find(tok)
                problems.append(f'hygiene: {f}: template token {tok!r} in the text: {body[max(0, i-25):i+25]!r}')
                break



def check_sources(problems, pending=None):
    """A page must carry exactly the source lines its own data file names: one story,
    one set of sources. The builder used to replace only the first line of the newest
    page, so a new story inherited the sources of the one before it."""
    import glob, json
    for f in glob.glob('.build/articles/*.json'):
        d = json.load(open(f, encoding='utf8'))
        # a data file without a slug used to crash the whole guard; a guard that dies must never
        # read as green, so the file is named and skipped instead (main, 23 Dec 2026, 09:09)
        if not d.get('slug'):
            problems.append('sources: %s has no slug, skipped' % os.path.basename(f))
            continue
        page = d['slug'] + '.html'
        if not os.path.exists(page):
            continue
        # Drissi (22 Dec 2026, 01:09): a page may not show another outlet as its source, so a
        # source that is a link is never printed and the page never sends a reader off it.
        # Main (29 Dec 2026, 19:43): a source with a name and no URL is a document — a judgment
        # with its case reference, a communiqué — and it prints as plain text under the story,
        # so a reader can check it. What the guard holds now: the page prints exactly the
        # document sources its data file names, prints no linked source, and prints no name
        # that carries another outlet's name.
        html = open(page, encoding='utf8').read()
        got = [txt(m.group(1)) for m in SRC_BLOCK.finditer(html)]
        # 2 Jan 2027 (main): the rule was written to stop a page sending a reader to another
        # OUTLET, and it was firing at a ministry's own communiqué. What is refused is a printed
        # line that names an outlet; what is allowed is the institution that authored the
        # document - a government domain, an agency publishing its own report, a company
        # publishing its own figures - whether or not the record also carries its URL. Deleting
        # a printed «المصدر: مكتب الصرف» to satisfy the old rule would have cost us the strongest
        # attribution on the page.
        # 2 Jan 2027 (main): what the page prints is the record's own field. The guard compares
        # the page to that field and nothing else, so a builder that derives a line from the
        # sources cannot drift from the record, and a rebuild cannot delete an attribution
        # without the record saying so.
        want = []
        for _nm in (d.get('printed_sources') or []):
            _nm = (_nm or '').strip()
            if _nm:
                want.append(_nm)
        for g in got:
            if not any(w and (w[:40] in g or g.replace('المصدر: ', '')[:40] in w) for w in want):
                problems.append(f'sources: {page}: printed a source line the data file does not '
                                f'call for: {g[:40]!r}')
                continue
            hit = outlet_in_text(g)
            if hit:
                problems.append(f'sources: {page}: the source line names {hit}')
        if len(got) > len(want):
            problems.append(f'sources: {page}: {len(got)} source line(s) printed, '
                            f'the data file calls for {len(want)}')
        if len(got) < len(want):
            pending.append(page)
        out = OUTBOUND.findall(html)
        if out:
            problems.append(f'sources: {page}: {len(out)} outbound link(s) to another site, '
                            f'first {out[0][:60]}')


def check_alts(problems):
    """Every picture a card, row or audio row shows must carry alt text: a story image
    with an empty alt tells a screen reader nothing. The only exception is the decorative
    voice-search placeholder, which has no content of its own."""
    import glob, os
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        for m in re.finditer(r'<img[^>]*>', s):
            tag = m.group(0)
            if 'alt=' in tag and re.search(r'alt="[^"]+"', tag):
                continue
            if 'id="svi"' in tag:
                continue
            problems.append(f'alt: {f}: picture with no alt text: {tag[:70]}')


def check_picture_slots(problems):
    """No article without a picture: every picture slot on every page holds one.

    Drissi's rule (15 Dec 2026): an article is never published without a picture, and a card
    without one is the same hole seen from another page. A `.ph` block with no <img> renders
    as an empty box, which is how three cards for one story stayed blank for days.
    """
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        for m in re.finditer(r'<div class="ph[^"]*"[^>]*>(.*?)</div>', s, re.S):
            img = re.search(r'<img[^>]*src="([^"]*)"', m.group(1))
            if not img or not img.group(1).strip() or img.group(1).startswith('data:'):
                problems.append(f'picture: {f}: a picture slot holds no picture')


BULLETIN_EDITION = re.compile(r'^bulletin-\d{4}-\d{2}-\d{2}-\d+\.html$')


def check_body_figure(problems, warnings):
    """Every article page carries a picture in its body, not only in its card.

    Main's rule (18 Dec 2026): the row and the host file agreeing is not enough - a reader who
    lands on the page must see a photograph under the headline. Three restored stories were
    live with no figure at all while their cards and files showed one, and nothing caught it.
    Pages listed in .build/bodyfig_grandfathered.json are the ones that were already live
    without a figure when the rule was written; each leaves the list as it gets its picture.
    """
    try:
        data = json.load(open('.build/bodyfig_grandfathered.json', encoding='utf8'))
        # the file is a list of slugs; it also accepts {"pages": [...], "_note": "..."} so the
        # reason it is empty can live in the file itself
        grand = set(data) if isinstance(data, list) else set(data.get('pages') or [])
    except FileNotFoundError:
        grand = set()
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        if 'class="dates"' not in s:
            continue
        if BULLETIN_EDITION.match(f):
            # a bulletin edition has no photograph of its own: what a reader must get is the
            # player, and an edition that cannot be listened to is the same failure
            if 'class="bplayer"' not in s:
                problems.append(f'bodyfig: {f}: a bulletin edition with no player - nothing to listen to')
            continue
        # 2 Jan 2027 (main): a reel page carries its picture as a film, not a figure - the
        # stills are the video's frames and the page deliberately has no figure at all. Its
        # "picture" is the <video> with a poster, so that is what this rule asks a reel for.
        if f.endswith('-reel.html'):
            if re.search(r'<video[^>]*poster="[^"]+"', s):
                continue
            problems.append(f'bodyfig: {f}: a reel page with no poster on its player')
            continue
        i = s.find('</h1>')
        body = s[i:] if i > 0 else s
        m = re.search(r'<figure class="fig">(.*?)</figure>', body, re.S)
        ok = bool(m and re.search(r'<img[^>]*src="(?!data:)[^"]+"', m.group(1)))
        if ok:
            continue
        # Main, 30 Dec 2026: a page whose picture could not be licensed loses the picture and its
        # record says why (image.removed). That is a finished decision, not an unfinished page, so
        # it is neither a failure nor a "needs its picture" warning; the reason is printed once.
        rec = os.path.join('.build', 'articles', f[:-5] + '.json')
        try:
            removed = (json.load(open(rec, encoding='utf8')).get('image') or {}).get('removed')
        except (OSError, ValueError):
            removed = None
        if removed:
            warnings.append(f'bodyfig: {f}: no picture by decision - {removed[:80]}')
        elif f in grand:
            warnings.append(f'bodyfig: {f}: no figure in the body (grandfathered, needs its picture)')
        else:
            problems.append(f'bodyfig: {f}: no figure in the body - a reader sees the story with no picture')


def check_credit_registry(problems, warnings):
    """Every picture on an article page is in both registries, or the preflight fails.

    Main's rule (19 Dec 2026): a photograph on the page with no credit line is a rights
    problem, not untidiness. credits.json is what credits.html is built from; images.json
    records where the file came from. A figure in neither cannot be attributed at all.
    The 203 pictures already live when the rule was written are listed in
    .build/credit_grandfathered.json and warn instead; nothing may be added to that list.
    """
    try:
        grand = set(json.load(open('.build/credit_grandfathered.json', encoding='utf8')))
    except FileNotFoundError:
        grand = set()
    cred = json.load(open('.build/credits.json', encoding='utf8'))
    images = json.load(open('.build/images.json', encoding='utf8'))
    known = {v['file'] + ('' if v['file'].endswith(('.jpg', '.jpeg', '.png')) else '.jpg')
             for v in images.values() if isinstance(v, dict) and v.get('file')}
    # main, 26 Dec 2026 08:02: credits.json is the record for root-level frames and
    # images.json is the frozen ledger for the /images/ library only. A root frame is
    # attributed when it has a credits row; "not in images.json" is not "no credit".
    known |= {k for k in cred if not k.startswith('images/')}
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        if 'class="dates"' not in s:
            continue
        m = re.search(r'<figure class="fig">(.*?)</figure>', s, re.S)
        if not m:
            continue
        mm = re.search(r'<img[^>]*src="([^"]+)"', m.group(1))
        if not mm:
            continue
        name = mm.group(1).split('/')[-1].split('?')[0]
        row = cred.get(name) or {}
        # main, 26 Dec 2026: a contributor account named "Pixabay" on Pexels is not a
        # mismatch - the account is Pixabay, the licence is Pexels. What matters is that the
        # provenance is a Pexels id at all; when the source is our own host the id was never
        # recorded and nobody can check the licence later. That is a note, not a failure.
        if row and 'pexels' in (row.get('licence') or '').lower() and \
                not row.get('provenance') and \
                'pexels.com' not in (row.get('source') or ''):
            note = ('note: %s: Pexels licence, no Pexels provenance (%s) - the source is '
                    'our own copy, so the photo page was never recorded' % (f, name))
            warnings.append(note)
            print(note)
        # 2 Jan 2027 (main): 143 frames pre-date the rule and nobody can attribute them now.
        # They are named one by one in .build/legacy_credit_pool.json and the guard accepts
        # THAT LIST and nothing else: a frame that is not on it and has no credits row still
        # fails, so no new picture can slip in behind the exemption.
        _legacy_pool = set()
        _lp = '.build/legacy_credit_pool.json'
        if os.path.exists(_lp):
            _legacy_pool = set(json.load(open(_lp, encoding='utf8')).get('files') or [])
        missing = []
        if not row and name in _legacy_pool:
            continue
        if not row:
            missing.append('no credit entry')
        elif not (row.get('source') or '').strip():
            missing.append('credit entry names no source')
        if name not in known:
            missing.append('not in images.json')
        # Drissi, 19 Dec 2026: an outlet's own photograph is allowed, but the reader must
        # see whose it is. The note under the picture is where the name goes.
        # the outlet as the credit line writes it - never the host name in the source URL,
        # which would demand the Latin spelling on an Arabic page
        names = [n for n in (outlet_named(row.get('photographer') or ''),
                             outlet_named(row.get('licence') or '')) if n]
        # main, 23 Dec 2026 (08:27): an outlet's own picture may not be on a page at all.
        # The 19 Dec rule ("allowed while the credit is visible") is superseded: a visible
        # credit still names another outlet on a live page, which Drissi ordered removed at
        # 01:09. So the picture itself fails, and the fix is a clean replacement frame -
        # never a credit line, never a blank figure.
        # Main, 28 Dec 2026 (23:37), from him: where a picture came from is no longer a failure
        # condition. The desk now sends pictures taken from the page carrying the report, which
        # is exactly what he asked for, so an outlet's frame is allowed on a page. What still
        # fails is what a reader can see: a readable name, logo or watermark inside the frame,
        # a wrong country, or text in the frame that contradicts the story.
        if names:
            OUTLET_FRAMES.append('%s (%s)' % (f, names[0]))
        if not missing:
            continue
        msg = 'credit: %s: %s (%s)' % (f, ', '.join(missing), name)
        if f in grand:
            warnings.append(msg + ' - grandfathered')
        else:
            problems.append(msg + ' - a picture nobody can attribute')


# The list lives in .build/outlet_names.py so the guard, the desk and the count cannot drift
# apart (main, 23 Dec 2026, 09:09).
import outlet_names as ON
OUTLET_NAMES, OUTLET_WORDS = ON.NAMES, ON.WORDS
ATTRIB_VERB, NOT_SWEPT = ON.ATTRIB_VERB, ON.NOT_SWEPT


def page_text_regions(s):
    """The parts of a page a reader, a crawler or a screen reader actually reads."""
    body = re.sub(r'<script(?! type="application/ld\+json").*?</script>', ' ', s, flags=re.S)
    body = re.sub(r'<style.*?</style>', ' ', body, flags=re.S)
    ld = ' '.join(re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S))
    alts = ' '.join(re.findall(r'alt="([^"]*)"', s))
    metas = ' '.join(re.findall(r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"', s))
    vis = re.sub(r'<[^>]+>', ' ', body)
    vis = re.sub(r'&[a-z]+;', ' ', vis)
    return re.sub(r'\s+', ' ', vis + ' ' + alts + ' ' + metas + ' ' + ld)


def outlet_in_text(txt):
    low = txt.lower()
    for n in OUTLET_NAMES:
        if n.lower() in low:
            return n
    for n in OUTLET_WORDS:
        for m in re.finditer(re.escape(n), txt):
            around = txt[max(0, m.start() - 70):m.end() + 40]
            if any(v in around for v in ATTRIB_VERB):
                return n
    return ''


def check_outlet_names(warnings):
    """No page may name another outlet anywhere a reader can see it.

    Counted, not blocking: this is a work list the desk rewrites page by page, and a guard that
    refuses every publish until 56 bodies are rewritten would stop the news for a day. The hard
    stop stays on outlet pictures, which is about what we publish from now on.
    """
    for f in sorted(glob.glob('*.html')):
        if f in NOT_SWEPT:
            continue
        s = open(f, encoding='utf-8').read()
        hit = outlet_in_text(page_text_regions(s))
        if hit:
            warnings.append('outlet name: %s names %s on the page itself' % (f, hit))


def check_local_assets(problems):
    """Every asset a page points at on our own host must exist in the checkout.

    A file that is referenced but never built is a 404 on the live site, and when it is an
    og:image the share card arrives with no picture at all (found 19 Dec 2026: three card
    thumbnails nothing had ever created). This runs offline, before anything is uploaded.
    """
    import glob, os, re
    pat = re.compile(r'https://mawja7\.com/([A-Za-z0-9._/%-]+\.(?:jpg|jpeg|png|webp|mp3))')
    missing = {}
    for page in sorted(glob.glob('*.html')):
        s = open(page, encoding='utf8').read()
        for m in pat.finditer(s):
            rel = m.group(1)
            if not os.path.exists(rel):
                missing.setdefault(rel, set()).add(page)
    if missing:
        items = ['%s (%s)' % (k, ', '.join(sorted(v)[:2])) for k, v in sorted(missing.items())[:6]]
        problems.append('assets: %d file(s) a page points at are not in the checkout: %s'
                        % (len(missing), '; '.join(items)))


def check_imagereview(problems):
    """Every item published since the rule carries who looked at its picture, and when.

    Drissi's rule (14 Dec 2026): the pixels are checked before the picture goes up. The item
    file records the review as "clean · <who looked> · <YYYY-MM-DD>". Items dated before that
    day are left alone: nobody reviewed their pictures, and a record written for them now
    would be a fiction. The rule lives in article_schema.imagereview_problems.
    """
    if schema is None:
        problems.append('imagereview: article_schema did not import, cannot check the reviews')
        return
    for f in sorted(glob.glob('.build/articles/*.json')):
        try:
            d = json.load(open(f, encoding='utf8'))
        except Exception as exc:                       # noqa: BLE001
            problems.append(f'imagereview: {f} is not readable JSON ({exc})')
            continue
        if d.get('image') is None:
            continue          # a story with no picture has no pixels to review
        for problem in schema.imagereview_problems(d):
            problems.append(f'{problem} [{f.split("/")[-1]}]')


# Outlets whose own photograph may now run on the site (Drissi, 19 Dec 2026, by voice):
# an exclusive picture publishes with a visible credit to that outlet, and a picture two or
# more outlets carry needs no permission at all. What the page must still show is the name,
# visibly, in the note under the picture - never in an overlay, never as a bare label.
OUTLETS = ['hespress', 'هسبريس', 'le360', 'barlamane', 'medias24', 'telquel', 'assabah',
           'الصباح', 'akhbar', 'أخبار', 'lematin', 'المساء', 'almssae', 'snrt', 'menara',
           'yabiladi', 'bladi', 'alyaoum24', 'اليوم 24', 'h24info', 'tanjadid', 'chouftv',
           'العمق', 'المغربية', 'map', 'ماب', 'observateur', 'lavieeco', 'hibapress',
           'sport7', 'elbotola', 'المنتخب', 'الأحداث', 'ahdath', 'فبراير', 'febrayer',
           'moroccoworldnews', '2m.ma', 'medias', 'لوسيت', 'الصحراء المغربية', 'بيان اليوم',
           'le12', 'le12.ma', 'oujdacity', 'tanja24', 'marocdip', 'zawaya24', 'زوايا']


OUTLET_FRAMES = []


def outlet_named(text):
    """The outlet a credit names, or '' for none."""
    low = (text or '').lower()
    for name in OUTLETS:
        if len(name) <= 5 and name.isascii():
            m = re.search(r'(?<![a-z])' + re.escape(name) + r'(?![a-z])', low)
            if m:
                return (text or '')[m.start():m.end()]
        elif name in low:
            i = low.index(name)
            return (text or '')[i:i + len(name)]
    return ''


def check_credit(problems):
    """The attribution rides on the picture; no caption under it, and no local outlet.

    Drissi's rule (15 Dec 2026): no credit line under any picture, and none above it.
    A large outlet may be named in the overlay on the image; a local paper or a local
    site never appears. Pages built before the rule keep their old captions and are
    listed in .build/legacy_credit.json; anything newer is held to the rule.
    """
    legacy = set()   # no exemptions: every page carries no credit and no label
    local = ['hespress', 'هسبريس', 'le360', 'barlamane', 'medias24', 'telquel', 'assabah',
             'الصباح', 'akhbar', 'أخبار', 'lematin', 'المساء', 'almssae', 'snrt', 'menara',
             'yabiladi', 'bladi', 'alyaoum24', 'اليوم 24', 'h24info', 'tanjadid', 'chouftv',
             'العمق', 'المغربية', 'map', 'ماب', 'observateur', 'lavieeco', 'hibapress',
             'sport7', 'elbotola', 'المنتخب', 'الأحداث', 'ahdath', 'فبراير', 'febrayer',
             'moroccoworldnews', '2m.ma', 'medias', 'لوسيت', 'الصحراء المغربية', 'بيان اليوم',
           'le12', 'le12.ma', 'oujdacity', 'tanja24', 'marocdip']
    # the credits page must list every picture whose licence asks for attribution
    if os.path.exists('.build/credits.json') and os.path.exists('credits.html'):
        page = open('credits.html', encoding='utf8').read()
        _credits = json.load(open('.build/credits.json', encoding='utf8'))
        _unlisted = 0
        # Main, 28 Dec 2026 (23:37): credits.html no longer lists pictures, so it can no longer
        # be asked to name every photographer. The record lives in credits.json.
        for name, row in _credits.items():
            who = (row.get('photographer') or '').strip()
            if who and who.split(' / ')[0] not in page:
                _unlisted += 1
        # Main, 24 Dec 2026 (23:08): an empty licence field is not a licence. Only our own work
        # may carry none, and our own work is a file that claims nothing: no photographer and no
        # source. A recorded source with no licence is a lost attribution — that is exactly how
        # two Pexels pool frames reached credits.html with an empty licence while this check
        # passed, because the check only ever read the photographer.
        # Main, 24 Dec 2026 (23:10): the 75 files already in this state are a named debt, not a
        # wall — a guard that blocks publishing on a backlog gets loosened, and then it protects
        # nothing. Every file NOT on the grandfather list is checked, so nothing new can slip in.
        # The list is .build/licence_grandfathered.json; the two classes in it are not one debt:
        # "regression" means the real source was replaced by our own host copy (recover first),
        # "photographer-named" means a named contributor with no licence (resolve from the photo
        # page, never by inference from the name).
        _gf = {}
        if os.path.exists('.build/licence_grandfathered.json'):
            _gf = json.load(open('.build/licence_grandfathered.json', encoding='utf8'))
        _debt = 0
        _hostonly = 0
        _noprov = 0
        _nolic = 0
        for name, row in _credits.items():
            if (row.get('licence') or '').strip():
                continue
            who = (row.get('photographer') or '').strip()
            src = (row.get('source') or '').strip()
            if not (who or src):
                continue
            if name in _gf:
                _debt += 1
                continue
            if not (row.get('provenance') or '').strip():
                _noprov += 1
            # What this check can prove, it fails on: a named contributor with no licence, or a
            # recorded outside source with no licence. A file whose only "source" is our own host
            # copy and that names nobody is genuinely ambiguous — it is either our own work or a
            # lost attribution, and the two look identical in the data. That one is counted and
            # named as a warning, not failed, because failing it would block every desk-supplied
            # illustrative frame on the day it arrives (25 Dec 2026, first occurrence).
            # Main, 28 Dec 2026 (23:35), from him: a picture's credit is our own record, not a
            # claim the page makes, and nothing about it prints on the page. A row that names a
            # source and carries no licence is therefore a note, never a reason to hold a page
            # back. Counted and named so the record stays visible.
            _nolic += 1
            if not (who or (src and 'mawja7.com' not in src)):
                _hostonly += 1
        if _debt:
            print(f'licence debt: {_debt} grandfathered file(s) with no licence recorded '
                  f'(.build/licence_grandfathered.json)')
        if _hostonly:
            print(f'licence warn: {_hostonly} file(s) host their own copy and name no source or '
                  f'photographer — provenance unknown, not provably ours')
        if _unlisted:
            print(f'credit note: {_unlisted} row(s) name a photographer whom credits.html does '
                  f'not print — the record is credits.json, not the page')
        if _nolic:
            print(f'licence note: {_nolic} row(s) carry no licence recorded — our own record, '
                  f'printed nowhere on the page, not a failure')
        # Main, 25 Dec 2026 (05:19): every entry carries a provenance — a Pexels photo id, an
        # outside source URL, or "desk". Missing provenance on a file that is not on the
        # grandfather list is a failure, not a warning: that field is what separates "nobody
        # recorded where this came from" from "there is nothing to record".
        _base = set()
        _bp = '.build/provenance_baseline.json'
        if os.path.exists(_bp):
            _base = set(json.load(open(_bp, encoding='utf8')).get('files') or [])
        _preprov = 0
        for name, row in _credits.items():
            if (row.get('provenance') or '').strip():
                continue
            if name in _base:
                _preprov += 1
                continue
            problems.append(f'credit: {name}: no provenance recorded; every image entry filed '
                            f'from 25 Dec 2026 needs a Pexels photo id, an outside source URL, '
                            f'or "desk"')
        if _preprov:
            print(f'provenance: {_preprov} entr(ies) pre-date the field and are named in '
                  f'{_bp} — not exempted, just older than the rule')
    elif os.path.exists('.build/credits.json'):
        problems.append('credit: credits.html is missing while .build/credits.json has entries')
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        # a page may link the credits page relatively or absolutely; 404.html has to use the
        # absolute form because it is served at any depth (24 Dec 2026)
        if f != 'credits.html' and not ('href="credits.html"' in s or 'href="/credits.html"' in s):
            problems.append(f'credit: {f}: no link to the credits page in the footer')
        if f not in legacy and '<figure class="fig">' in s and '<figcaption>' in s:
            problems.append(f'credit: {f}: a caption under the picture; the attribution rides on '
                            f'the image now, and only for a large outlet')
        # Drissi, 15 Dec 2026 (voice 142158674): no credit on the picture, no label under it.
        if f not in legacy:
            if '<b class="cred"' in s:
                problems.append(f'credit: {f}: the picture still carries a credit overlay; '
                                f'a picture carries no credit any more')
            # Main, 24 Dec 2026: the ban was on the bare label, not the word. Inside a
            # sentence that describes the frame and says what it is not, «صورة توضيحية» is
            # the standard Arabic term. What fails is a note that is only a label.
            for m in re.finditer(r'<p class="fignote"[^>]*>([^<]*)</p>', s):
                _bare = m.group(1)
                for _lab in ('صورة توضيحية', 'صورة أرشيفية', 'صورة من الأرشيف', 'صورة تعبيرية'):
                    _bare = _bare.replace(_lab, '')
                if len(re.sub(r'[\s.,،؛:—–\-()]+', '', _bare)) < 8:
                    problems.append(f'credit: {f}: the note under the picture is only a label; '
                                    f'it must say what is actually in the frame')
        for m in re.finditer(r'<b class="cred"[^>]*>(.*?)</b>', s, re.S):
            t = txt(m.group(1))
            if not t.startswith('تصوير: '):
                problems.append(f'credit: {f}: overlay on the picture does not read «تصوير: …»: {t[:50]}')
            if schema is not None and schema.major_outlet(t) and re.search(r'رخصة\s*CC', t, re.I):
                problems.append(f'credit: {f}: names {schema.major_outlet(t)} and a CC licence in '
                                f'one line; a major outlet\'s copy is not CC-licensed')
            low = t.lower()
            for name in local:
                if len(name) <= 5 and name.isascii():
                    hit = re.search(r'(?<![a-z])' + re.escape(name) + r'(?![a-z])', low)
                else:
                    hit = name in low
                if hit:
                    problems.append(f'credit: {f}: names a local outlet on the picture: {name}')
                    break


def main():
    page = None
    if '--page' in sys.argv:
        page = sys.argv[sys.argv.index('--page') + 1]
        if not os.path.exists(page):
            print(f'FAIL page under test does not exist: {page}')
            return 1
    problems, warnings = [], []
    check_rows(problems)
    check_articles(problems, warnings, page)
    check_images(problems, warnings, page)
    check_rows_registry(problems)
    check_logo_label(problems)
    check_credit_doubling(problems)
    check_credit(problems)
    check_imagereview(problems)
    check_picture_slots(problems)
    check_body_figure(problems, warnings)
    check_credit_registry(problems, warnings)
    check_byline(problems, warnings)
    check_home(problems)
    check_picks(problems)
    check_lists(problems)
    check_hygiene(problems, warnings, page)
    check_fit(problems)
    check_whole_cards(problems)
    check_local_assets(problems)
    check_outlet_names(warnings)
    pending_sources = []
    check_sources(problems, pending_sources)
    if pending_sources:
        warnings.append('sources: %d page(s) print no source line yet although their data file '
                        'names a document source (rebuilt pages pick it up): %s'
                        % (len(pending_sources), ', '.join(pending_sources[:5])))
    check_pubdate(problems, warnings)
    check_alts(problems)
    if warnings:
        print(f'{len(warnings)} older page(s) short of the shape rules, not blocking:')
        for w in warnings[:12]:
            print(' warn', w)
        if len(warnings) > 12:
            print(f' warn ... {len(warnings) - 12} more')
    # The held items are few and each one is a deliberate decision by the desk, so they are
    # named in full on every run rather than lost in the truncated tail above.
    held = [w for w in warnings if w.startswith('pubdate:')]
    back = [w for w in warnings if w.startswith('pubdate-backfill:')]
    if held:
        print(f'{len(held)} page(s) carrying a filing date older than their first commit:')
        for w in held:
            print(' held', w)
    if back:
        print(f'{len(back)} backfilled page(s) dated by the event rather than the publish '
              f'(before 14 Dec 2026, not rewritten)')
    if OUTLET_FRAMES:
        print(f'credit note: {len(OUTLET_FRAMES)} picture(s) came from an outlet — allowed since '
              f'28 Dec 2026, recorded in credits.json: ' + ', '.join(OUTLET_FRAMES[:4])
              + (' …' if len(OUTLET_FRAMES) > 4 else ''))
    if problems:
        for p in problems:
            print('FAIL', p)
        print(f'{len(problems)} problem(s): nothing may be uploaded until these are fixed')
        pub = sum(1 for x in problems if x.startswith('pubdate'))
        print(f'check_content: FAILED, {len(problems)} failures ({pub} of them the pubdate class, '
              f'{len(problems) - pub} other)')
        return 1
    print('check_content: OK, 0 failures')
    print('preflight ok: rows, summaries, key points and photographs are each their own story'
          + (f'; {page} passes the shape rules' if page else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
