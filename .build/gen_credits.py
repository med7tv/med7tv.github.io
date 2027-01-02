#!/usr/bin/env python3
"""Build credits.html: the one page that carries every picture's attribution.

Drissi's rule (15 Dec 2026, voice 142158674) keeps every credit off the picture, and the
licences that require attribution are still honoured: the photographer, the licence and a
link to the source live here instead. The page is built from .build/credits.json, which
build_article.py adds to for every new item, and from .build/images.json, which knows where
each picture came from.

Usage:
    python3 .build/gen_credits.py            # write credits.html
    python3 .build/gen_credits.py --check    # report only, exit 1 when the page is stale
"""
import glob
import html
import json
import os
import re
import sys
from urllib.parse import unquote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outlet_names as ON  # noqa: E402
import credits_inline as CI  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
TEMPLATE = SITE + 'about.html'
OUT = SITE + 'credits.html'

# Main, 28 Dec 2026 (23:37): the page becomes a short statement. No per-picture list, no
# source names, no links to other outlets' pages — the 23 December rule is that no outlet name
# appears anywhere on the site, and a list would make this the one page where it does. The
# detail lives in .build/credits.json, which is our own record and is not published.
INTRO = ('الصور التي تنشرها موجة 7 تُستعمل استعمالا تحريريا في سياق الأخبار التي ترافقها، ولا '
         'تُستعمل لأي غرض تجاري ولا تُباع ولا تُرخَّص من طرفنا. لا نضع أي توقيع أو عبارة على '
         'الصورة نفسها. كل صورة ننشرها مسجلة في سجلنا الداخلي مع مصدرها وشروط استعمالها، ونرجع '
         'إليه في أي سؤال. ومن كان له سؤال عن صورة منشورة على الموقع، يمكنه مراسلتنا.')


# 1 Jan 2027: frames whose source was recovered after they were published. The macaw frame was
# published with an author and a licence but no source anywhere in the record. It is the Commons
# file below: our served 1200x879 frame and that file's 7860x5760 original are the same photograph
# (average-hash hamming distance 0 of 256, normalised correlation 1.000 on 32x32 grey), found by
# searching Commons for the author's macaw catalogue. Recorded here because .build/credits.json is
# 388 KB and .build/images.json does not fill through the editor page, so neither can be pushed
# tonight; when a bulk route exists this moves into credits.json and comes out of here.
RECOVERED = {
    '6e4570f315t.jpg': (
        'https://commons.wikimedia.org/wiki/File:017_Hyacinth_macaw_flying_in_Encontro_das_%C3%81guas_State_Park_Photo_by_Giles_Laurent.jpg',
        '017 Hyacinth macaw flying in Encontro das \u00c1guas State Park Photo by Giles Laurent'),
}

ALTS = {}


def alt_index():
    """frame -> the alt text the pages give it, used only when no source carries a title."""
    if ALTS:
        return ALTS
    for path in sorted(glob.glob(SITE + '*.html')):
        if os.path.basename(path) == 'credits.html':
            continue
        s = open(path, encoding='utf8', errors='ignore').read()
        for m in re.finditer(r'<img[^>]+src="([^"]+)"[^>]*alt="([^"]*)"', s):
            frame = os.path.basename(m.group(1).split('?')[0])
            if m.group(2).strip():
                ALTS.setdefault(frame, m.group(2).strip())
                # a page shows the -t or -c cut of a frame as often as the frame itself; the
                # description belongs to the photograph, so it answers for every cut of it
                ALTS.setdefault(re.sub(r'(-?[tbpc])(-c)?\.jpg$', '.jpg', frame), m.group(2).strip())
    return ALTS


def title_of(row, frame):
    """The work's own title, taken from the source we recorded for it.

    Main, 1 Jan 2027 (01:06): a row prints four facts - author, title, source, licence - and
    no row printed a title, because the source link's URL carried it, "which is not the same
    thing". The title is read out of the recorded source rather than typed: a Commons file
    name is the work's title there, so it is decoded and printed as it stands. A frame whose
    source we never recorded gets the description its own page gives it, because a title
    nobody recorded cannot be invented.
    """
    t = (row.get('title') or '').strip()
    if t:
        return t
    src = row.get('source') or ''
    m = re.search(r'/wiki/(File:[^?#]+)', src) or re.search(r'/wiki/([^?#]+)', src)
    if m and 'commons.wikimedia.org' in src:
        name = unquote(m.group(1))
        name = re.sub(r'^File:', '', name)
        name = re.sub(r'\.(jpe?g|png|gif|tiff?|webp)$', '', name, flags=re.I)
        name = re.sub(r'\s+', ' ', name.replace('_', ' ')).strip()
        if name:
            return name
    alts = alt_index()
    return alts.get(frame) or alts.get(base_frame(frame, set(alts))) or ''


def load():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import credits_registry
    credits = credits_registry.load(SITE)
    images = json.load(open(SITE + '.build/images.json', encoding='utf8'))
    by_file = {}
    for key, row in images.items():
        if isinstance(row, dict) and row.get('file'):
            by_file[row['file']] = row.get('source') or (key if key.startswith('http') else '')
        elif isinstance(row, dict) and not row.get('file') and key.startswith('http'):
            pass
    by_stem = {k.split('.')[0]: v for k, v in by_file.items()}
    rows = []
    for name, row in credits.items():
        source = row.get('source') or by_file.get(name, '') or by_stem.get(name.split('.')[0], '')
        if name in RECOVERED and not source:
            source = RECOVERED[name][0]
        title = title_of(dict(row, source=source), name)
        if name in RECOVERED and not title:
            title = RECOVERED[name][1]
        rows.append({'file': name,
                     'photographer': (row.get('photographer') or '').strip(),
                     'licence': (row.get('licence') or '').strip(),
                     'source': source,
                     'title': title})
    rows = group_by_photograph(rows)
    rows.sort(key=lambda r: (r['photographer'].lower(), r['file']))
    return rows


VARIANT_SUFFIXES = ('-p-c.jpg', 'p-c.jpg', 't-c.jpg', 'b-c.jpg', '-c.jpg', '-t.jpg',
                    '-b.jpg', '-p.jpg', 't.jpg', 'b.jpg', 'p.jpg')


def base_frame(name, known):
    """The photograph a file belongs to, or the file itself.

    card_thumbs writes a row for every derivative (t, b, p) and gen_topics cuts a -c circle
    without writing one. The registry keeps a row per FILE because that is the record; the
    page prints one line per PHOTOGRAPH. A file is only folded into a base when that base is
    itself a registered file, so a real name that happens to end in p, t or b is never
    swallowed by a neighbour that does not exist.

    27 Dec 2026: built this way on main's rule — adding a file to the registry must not change
    what a reader sees on the page, and that has to stay true for the next variant anyone
    invents.
    """
    cur = name
    moved = True
    while moved:
        moved = False
        for suf in VARIANT_SUFFIXES:
            if cur.endswith(suf):
                cand = cur[:-len(suf)] + '.jpg'
                if cand in known and cand != cur:
                    cur = cand
                    moved = True
                    break
    return cur


def group_by_photograph(rows):
    known = {r['file'] for r in rows}
    groups = {}
    for r in rows:
        groups.setdefault(base_frame(r['file'], known), []).append(r)
    out = []
    for base, members in groups.items():
        # the line a reader sees comes from the photograph's own record, never from a
        # derivative: that is what keeps a new variant invisible on this page
        head = next((m for m in members if m['file'] == base), None)
        if head is None or not (head['photographer'] or head['licence']):
            head = max(members, key=lambda m: (bool(m['photographer']) + bool(m['licence']) + bool(m['source']),
                                               m['file'] == base))
        out.append(dict(head, file=base))
    return out


def rows_html(rows):
    out = []
    for r in rows:
        who = html.escape(r['photographer'] or 'غير معروف')
        lic_raw = r['licence'] or ''
        if re.search(r'public domain|ملكية عامة|PD-', lic_raw, re.I):
            lic = 'ملكية عامة'
        else:
            lic = html.escape(lic_raw or 'رخصة لا تتطلب توقيعا')
        if r['source'].startswith('http'):
            src = '<a href="%s" rel="nofollow noopener" target="_blank">المصدر</a>' % html.escape(r['source'])
        else:
            src = ''
        title = html.escape(r['title'] or '')
        deed = CI.deed(lic_raw) if re.search(r'CC BY', lic_raw, re.I) else None
        if deed:
            lic = '<a href="%s" rel="nofollow noopener" target="_blank">%s</a>' % (
                html.escape(deed), lic)
        out.append('<li data-file="%s" data-title="%s" style="padding:8px 0;border-bottom:1px solid var(--line)">'
                   '<b>%s</b> — <span class="ttl">%s</span> — %s %s</li>'
                   % (html.escape(r['file']), title, who, title, lic, src))
    return '\n'.join(out)


ATTRIB = re.compile(r'CC BY|Getty|All rights', re.I)


def outlet_row(r):
    """True when this row would put an outlet's name on the page.

    Main, 30 Dec 2026 (09:18): the page carries one row per frame whose licence requires
    attribution, and any row that would name an outlet means the frame comes off the site
    instead — a frame that can only be attributed by naming an outlet is a frame we cannot
    use. The names come from .build/outlet_names.py, the same list check_content uses, so
    there is one list and not two.
    """
    text = ((r['photographer'] or '') + ' ' + (r['licence'] or '') + ' ' + (r.get('title') or '')).lower()
    return any(n.lower() in text for n in list(ON.NAMES) + list(ON.WORDS))


def attribution_rows(rows):
    """Every picture we can name, not only the ones whose licence demands a credit.

    Main, 30 Dec 2026: this page is the only place a reader, an advertiser or a complainant
    can see where our pictures come from, so a frame that is absent from it looks like a
    frame with no source. A public-domain frame is listed as «ملكية عامة» with its source
    instead of being left out. The outlet rule still outranks this one: a row that would put
    an outlet's name on the page is dropped, because that is Drissi's decision of 28 Dec.
    """
    keep, drop = [], []
    for r in rows:
        if not (r['photographer'] or r['licence'] or r['source']):
            continue
        (drop if outlet_row(r) else keep).append(r)
    keep.sort(key=lambda r: (r['file'].lower()))
    return keep, drop


def page(rows):
    s = open(TEMPLATE, encoding='utf8').read()
    title = 'حقوق الصور ومصادرها | موجة 7'
    s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, s, count=1, flags=re.S)
    s = re.sub(r'(<meta name="description" content=")[^"]*(">)',
               lambda m: m.group(1) + 'حقوق الصور المنشورة على موجة 7: المصور والرخصة والمصدر' + m.group(2), s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*(">)',
               lambda m: m.group(1) + 'https://mawja7.com/credits.html' + m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*(">)',
               lambda m: m.group(1) + 'https://mawja7.com/credits.html' + m.group(2), s, count=1)
    # the template is about.html, so every social field has to be given this page's own
    # words: a card that says «عن موجة 7» on the credits page is the wrong page's title
    desc = 'حقوق الصور المنشورة على موجة 7: المصور والرخصة والمصدر'
    for attr in ('property="og:title"', 'name="twitter:title"'):
        s = re.sub(r'(<meta %s content=")[^"]*(">)' % re.escape(attr),
                   lambda m: m.group(1) + title + m.group(2), s, count=1)
    for attr in ('property="og:description"', 'name="twitter:description"'):
        s = re.sub(r'(<meta %s content=")[^"]*(">)' % re.escape(attr),
                   lambda m: m.group(1) + desc + m.group(2), s, count=1)
    keep, drop = attribution_rows(rows)
    for r in drop:
        print('NOT LISTED (would name an outlet, the frame comes off the site): %s | %s'
              % (r['file'], r['photographer']))
    body = ('<div class="wrap"><nav class="bc"><a href="index.html">الرئيسية</a> &#8250; '
            'حقوق الصور</nav><h1>حقوق الصور</h1>'
            '<p class="sub">%s</p>'
            '<div class="txt"><p>%d صورة منشورة على الموقع، وكل واحدة منها مسجلة عندنا. '
            'وفي ما يلي الصور التي تلزم رخصتها ذكر صاحبها أو المصدر.</p></div>'
            '<ul class="credits" style="list-style:none;padding:0;margin:18px 0 0">%s</ul></div>'
            % (INTRO, len(rows), rows_html(keep)))
    # the template's content sits between the header and the footer
    start = s.index('<main') if '<main' in s else s.index('<footer')
    if '<main' in s:
        end = s.index('</main>') + len('</main>')
    else:
        end = start
    s = s[:start] + body + s[end:]
    return s


def main():
    rows = load()
    out = page(rows)
    check = '--check' in sys.argv
    old = open(OUT, encoding='utf8').read() if os.path.exists(OUT) else ''
    if old == out:
        print('credits.html is current:', len(rows), 'pictures')
        return 0
    if check:
        print('credits.html is stale:', len(rows), 'pictures would be listed')
        return 1
    open(OUT, 'w', encoding='utf8').write(out)
    print('credits.html written:', len(rows), 'pictures')
    return 0


if __name__ == '__main__':
    sys.exit(main())
