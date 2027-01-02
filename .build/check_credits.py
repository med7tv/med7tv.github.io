#!/usr/bin/env python3
"""Two rules about picture credit, both set by main on 1 Jan 2027.

1. No credit text under a picture, anywhere. The licence lives in credits.html,
   not on the page. The chip (span.cred), a deed link, "CC BY", "رخصة",
   "المشاع" or "ويكيميديا" inside a figure block is a fault - and the note shape
   matters, because five pages printed the licence inside the fignote where a
   chip-only sweep would never look.

2. Every CC BY / CC BY-SA frame on the site has a complete row in credits.html:
   author, title, source and licence, all four printed. A row keyed on the base
   frame covers its -t, -b, -c and -p variants, because they are the same work.

    python3 .build/check_credits.py [SITE_DIR]
"""
import json
import os
import re
import sys

IMG = re.compile(r'<img[^>]+src="([^"]+)"')
# 1 Jan 2027: «رخصة» matched inside «بالرخصة» (a building permit) in the note on
# soc-rural-partial-permits-2027, which is the story's subject and not a rights line. The
# marker now has to be a word of its own: a credit line writes «رخصة CC BY-SA 4.0», never a
# licence as the tail of another word. The rest of the markers are unchanged.
MARKERS = ('class="cred"', r'creativecommons\.org/licenses', r'CC[ -]?BY(?:-SA)?',
           'المشاع', 'ويكيميديا', r'(?<![\u0621-\u064A])رخصة')
ROW = re.compile(r'<li data-file="([^"]+)"[^>]*>(.*?)</li>', re.S)
VARIANTS = ('-t', '-b', '-c', '-p', 't', 'b', 'c', 'p')


def visible(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def base_names(frame):
    """The frame itself, then the base it was cut from, variant suffix stripped."""
    stem = frame[:-4] if frame.lower().endswith('.jpg') else frame
    out = [stem]
    # 1 Jan 2027 (main): one photograph, one line. A frame can carry more than one variant
    # suffix — moroccan-coin-illustrative-2026pt is the -p figure and the -t thumbnail of the
    # same photo — so the suffixes come off until none is left, and any level may hold the row.
    cur = stem
    while True:
        for suf in VARIANTS:
            if cur.endswith(suf) and len(cur) > len(suf):
                cur = cur[:-len(suf)]
                out.append(cur)
                break
        else:
            break
    return [s + '.jpg' for s in out]


CREDITS_PAGE = re.compile(r'^credits(-\d+)?\.html$')


def rows_of(site):
    """Every row of the attribution table, across the pages it is split into.

    2 Jan 2027: the table moved out of credits.html into credits-1 to credits-4, and this
    reader went on opening credits.html alone, which now holds the index and no rows. It
    reported 95 CC frames with 0 complete rows against a site whose table was complete. The
    rows are wherever a page named credits-N.html carries them.
    """
    pages = [f for f in sorted(os.listdir(site)) if CREDITS_PAGE.match(f)]
    if not pages:
        return {}
    rows = {}
    for page in pages:
      html = open(os.path.join(site, page), encoding='utf8', errors='ignore').read()
      for m in ROW.finditer(html):
        frame, body = m.group(1), m.group(2)
        author = re.sub(r'<[^>]+>', '', (re.search(r'<b>(.*?)</b>', body) or [None, ''])[1]).strip()
        title = ''
        for pat in (r'data-title="([^"]*)"', r'class="ttl"[^>]*>(.*?)</', r'<i>(.*?)</i>'):
            t = re.search(pat, body, re.S)
            if t:
                title = visible(t.group(1) if t.lastindex else '')
                break
        link = re.search(r'href="([^"]+)"', body)
        lic = re.search(r'CC BY(?:-SA)? [0-9.]+|رخصة [^<]{0,40}|Pexels[^<]{0,12}|All rights reserved|CC0', visible(body))
        rows[frame] = {'author': author, 'title': title,
                       'source': link.group(1) if link else '',
                       'licence': lic.group(0).strip() if lic else ''}
    return rows


def main(site='.'):
    site = site.rstrip('/') + '/'
    pages = sorted(f for f in os.listdir(site) if f.endswith('.html'))
    sys.path.insert(0, os.path.join(site, '.build'))
    import credits_registry
    credits = credits_registry.load(site)
    cc = {f: v for f, v in credits.items() if re.search(r'CC BY', v.get('licence') or '', re.I)}
    rows = rows_of(site)

    printed, placements, used = [], 0, {}
    for page in pages:
        if CREDITS_PAGE.match(page):
            continue
        html = open(os.path.join(site, page), encoding='utf8', errors='ignore').read()
        hits = []
        for m in IMG.finditer(html):
            frame = os.path.basename(m.group(1).split('?')[0])
            if frame in cc:
                placements += 1
                used[frame] = used.get(frame, 0) + 1
            window = html[m.end():m.end() + 800]
            for marker in MARKERS:
                if re.search(marker, window):
                    hits.append(frame or '?')
                    break
        if 'class="cred"' in html and not hits:
            hits.append('chip outside an image window')
        if hits:
            printed.append((page, len(hits), hits[:3]))

    complete, incomplete, no_row = [], [], []
    for frame in sorted(used):
        row = None
        for cand in base_names(frame):
            if cand in rows:
                row = rows[cand]
                break
        if not row:
            no_row.append(frame)
        elif row['author'] and row['title'] and row['source'] and row['licence'] \
                and 'غير معروف' not in row['author']:
            complete.append(frame)
        else:
            missing = [k for k in ('author', 'title', 'source', 'licence') if not row[k]]
            incomplete.append((frame, missing))

    print('credit text under a figure: %d page(s) of %d' % (len(printed), len(pages)))
    for page, n, sample in printed[:20]:
        print('  %-58s %d placement(s)  %s' % (page, n, ', '.join(sample)))
    print('CC frames on the site: %d, across %d placement(s)' % (len(used), placements))
    print('  complete rows (author, title, source, licence): %d' % len(complete))
    print('  rows missing a field: %d' % len(incomplete))
    for frame, missing in incomplete[:20]:
        print('    %-52s missing %s' % (frame, ', '.join(missing)))
    print('  frames with no row at all: %d' % len(no_row))
    for frame in no_row[:40]:
        print('    %s' % frame)

    bad = bool(printed or incomplete or no_row)
    if bad:
        print('check_credits: FAILED')
        return 1
    print('check_credits: ok')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
