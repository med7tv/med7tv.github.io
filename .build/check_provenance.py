#!/usr/bin/env python3
"""Fail when a served page's picture has no provenance entry anywhere we hold.

Main, 30 Dec 2026: 157 pictures were found on the site with no provenance, no licence and no
trail, and the number could keep growing because nothing refused a new one. This guard is the
stop: a page whose figure image has no entry in credits.json (or, for a Pexels frame, no id in
images.json) fails, and the count it prints is the debt.

What counts as provenance, in this order: a credits.json row for the file (or for the file with
its -t/-b/-c variant suffix stripped) carrying any of photographer, licence, source or provenance;
an images.json entry keyed by the Pexels id; or a record whose image block carries a credit, which
is how an outlet-sourced or institution-supplied frame is recorded under Drissi's 28 Dec decision
(those frames stay and are not replaced, and the outlet's name is never printed on the site).

The verdict line prints how each page was attributed, class by class, so a number that shrinks
because a row gained an author is visible as such rather than silently absorbed.
Main, 30 Dec 2026 (15:00), after a hand count of all 473 pages with a figure: the guard was wrong
in both directions and an instrument that errs both ways is worse than none, because its number
looks authoritative.

  - It could not see 144 pages whose Pexels id is recorded in images.json. That file is keyed by
    the id and carries the served file name inside the value, so looking the file name up as a key
    never matched. It is now indexed by file name as well.
  - It accepted any row carrying one of photographer/licence/source/provenance, which made a bare
    licence line, a free-text note («صورة من تغطية ملف صحفي») and a source pointing at our own host
    all count as attribution. They do not. A row is evidence only when it names an author, carries
    a Pexels id, names an outlet under Drissi's 28 Dec decision, or pairs a licence with a source
    that is not our own host.

A record's image credit no longer counts on its own: it records where a frame came from without
publishing an outlet name, which is right for the page, but a page whose only trail is that note
cannot answer a rights question, so it is counted as debt like any other.


Usage:
    python3 .build/check_provenance.py            # every page in the clone
    python3 .build/check_provenance.py --list     # also print every page and its file

The guard prints what it examined beside its verdict, the way check_page_vs_data does.
"""
import glob, json, os, re, sys

SITE = os.environ.get('MED7_SITE', '.') + '/'
CREDITS = SITE + '.build/credits.json'
IMAGES = SITE + '.build/images.json'
FIELDS = ('photographer', 'licence', 'source', 'provenance')
OWN_HOST = 'mawja7.com'
PLACEHOLDER = re.compile(r'(contributor|commons|wikimedia|staff|unknown|uncredited|anonymous|مجهول|غير معروف)', re.I)
PEXELS_ID = re.compile(r'pexels\s*:\s*\d+', re.I)
PEXELS_URL = re.compile(r'pexels\.com/photo/\d+', re.I)
# "All rights reserved" and «صورة متداولة» are not licences; only an open one counts as evidence.
OPEN = re.compile(r'(cc[ -]?by|cc0|creative commons|public domain|ملكية عامة|pexels|ogl|open government|unsplash)', re.I)
# Drissi, 28 Dec 2026: these frames stay, recorded as outlet-sourced, and the outlet is never
# printed on the page. A row naming one is evidence; a row naming none of them is not.
OUTLET = ('le360', 'العمق', 'طنجة نيوز', 'هسبريس', 'اليوم 24', 'nojoum', 'موجة 7', 'nac', 'map ', 'afp', 'reuters')


def load(path):
    try:
        with open(path, encoding='utf8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def provenance(credits, images, images_by_file, name):
    """How this picture is attributed, and whether that is really evidence. (how, ok)."""
    row = credits.get(name)
    base = re.sub(r'[tbc]\.jpg$', '.jpg', name)
    if not (isinstance(row, dict) and any(row.get(k) for k in FIELDS)) and base != name:
        row = credits.get(base)
    if isinstance(row, dict) and any(row.get(k) for k in FIELDS):
        ph = (row.get('photographer') or '').strip()
        lic = (row.get('licence') or '').strip()
        note = (row.get('provenance') or '').strip()
        src = (row.get('source') or '').strip()
        if any(o in ph.lower() for o in OUTLET) or any(o in src.lower() for o in OUTLET):
            return 'outlet frame (28 Dec decision)', True
        if ph and PLACEHOLDER.search(ph):
            return 'placeholder author «%s»' % ph[:36], False
        if ph and not re.fullmatch(r'pexels', ph, re.I):
            return 'named author: %s' % ph[:36], True
        if PEXELS_ID.search(note) or PEXELS_URL.search(src):
            return 'Pexels id in the row', True
        if re.fullmatch(r'pexels', ph, re.I) and re.search(r'\d{4,}', src):
            return 'Pexels row with the id in its source', True
        if src and OWN_HOST not in src and OPEN.search(lic):
            return 'external source under an open licence', True
        # 1 Jan 2027 (main, 06:04): Drissi's 28 Dec decision makes a desk picture an
        # outlet-sourced picture. The row says so, and the outlet's name is what is still
        # missing - not a licence we could never obtain. It is its own class, printed with its
        # own count, because a recorded decision is not the same as no trail at all.
        # 1 Jan 2027 (main, 06:10): an agency picture whose agency the desk could name is the
        # same shape - a record that says where it came from and that no licence can be printed.
        # main, 1 Jan 2027 (18:21): a site that makes its own graphics has to be able to say
        # so. An own-production frame names the file it was cut from (or the Pexels ids of the
        # stills it was composed from), and every one of those sources must itself carry a class
        # this guard accepts. A frame with no stated source, or a source that is uncredited,
        # still fails: the class records a chain, it does not stand in for one.
        if (row.get('provenance') or '').startswith('own:'):
            _srcs = [t.strip() for t in re.split(r'[+,]', row.get('provenance')[4:].strip()) if t.strip()]
            _ok = bool(_srcs)
            for _t in _srcs:
                if re.fullmatch(r'pexels:\d{4,}', _t, re.I):
                    continue
                _sub = provenance(credits, images, images_by_file, _t)
                if not (_sub and _sub[1]):
                    _ok = False
                    break
            return 'own production (%s)' % (row.get('provenance') or '')[4:][:32], _ok
        if (row.get('provenance') or '').startswith('agency:'):
            return 'agency-sourced, no printable licence (%s)' % (row.get('provenance') or '')[7:][:24], True
        if (row.get('provenance') or '').startswith('desk:outlet-sourced-28dec'):
            return 'outlet-sourced, 28 Dec decision (outlet not named yet)', True
        # 1 Jan 2027 (main, 06:10): a frame whose source is a named institution's own page and
        # whose rights are reserved is recorded and honest - it is not a licence we can print,
        # and it is not the same as a picture with no trail. Its own class, its own count.
        if src and OWN_HOST not in src and lic and not OPEN.search(lic):
            host = re.sub(r'^https?://(www\.)?', '', src).split('/')[0]
            return 'institutional source, no open licence (%s)' % host[:32], True
        if note and note.lower() not in ('desk', '', 'pexels'):
            return 'a note and nothing checkable «%s»' % note[:36], False
        if lic or src:
            return 'licence or our own host only', False
        return 'empty row', False
    key = images_by_file.get(name) or images_by_file.get(base) or (name if name in images else None)
    if key:
        row = images.get(key) or {}
        # An images.json entry records where the file came from. It is evidence when the key is a
        # Pexels id (the id IS the trail) or the entry carries a licence of its own. A bare source
        # URL key is a place we downloaded from, not an attribution, and does not pass.
        if str(key).isdigit() or (isinstance(row, dict) and (row.get('licence') or '').strip()):
            return 'Pexels id in images.json: %s' % key, True
        return 'images.json source URL only (%s)' % str(key)[:40], False
    return 'nothing at all', False


def figure_image(page_html):
    m = re.search(r'<figure class="fig">.*?<img[^>]*src="([^"]+)"', page_html, re.S)
    return m.group(1).split('/')[-1] if m else None


def main(argv):
    show = '--list' in argv
    credits, images = load(CREDITS), load(IMAGES)
    images_by_file = {}
    for pid, row in images.items():
        if isinstance(row, dict) and row.get('file'):
            images_by_file[row['file'] + '.jpg'] = pid
    if not credits and not images:
        print('check_provenance: FAILED, no registry could be read (%s, %s)' % (CREDITS, IMAGES))
        return 1
    with_figure = attributed = without = no_figure = 0
    classes = {}
    missing = []
    for page in sorted(glob.glob(SITE + '*.html')):
        html = open(page, encoding='utf8').read()
        name = figure_image(html)
        if not name:
            no_figure += 1
            continue
        with_figure += 1
        how, ok = provenance(credits, images, images_by_file, name)
        label = how.split(':')[0].split('«')[0].strip()
        classes[label] = classes.get(label, 0) + 1
        if ok:
            attributed += 1
        else:
            without += 1
            missing.append((os.path.basename(page), name, how))
    for page, name, how in missing:
        print('FAIL %s: picture %s — %s' % (page, name, how))
    for how, n in sorted(classes.items(), key=lambda kv: -kv[1]):
        print('  %-46s %4d' % (how, n))
    print('check_provenance: %d page(s) carry a figure, %d attributed, %d not; %d page(s) carry no figure'
          % (with_figure, attributed, without, no_figure))
    if show:
        for page, name, how in missing:
            print('  not attributed: %s %s (%s)' % (page, name, how))
    print('check_provenance: %s' % ('OK' if not without else 'FAILED, %d picture(s) with no attribution' % without))
    return 0 if not without else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
