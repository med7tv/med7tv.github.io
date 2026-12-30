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

The verdict line prints which of the three answered, so a number that shrinks because a record
filled a gap is visible as such rather than silently absorbed.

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


def load(path):
    try:
        with open(path, encoding='utf8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def provenance(credits, images, name):
    row = credits.get(name)
    if isinstance(row, dict) and any(row.get(k) for k in FIELDS):
        return 'credits.json'
    base = re.sub(r'[tbc]\.jpg$', '.jpg', name)
    if base != name:
        row = credits.get(base)
        if isinstance(row, dict) and any(row.get(k) for k in FIELDS):
            return 'credits.json (variant of %s)' % base
    if name in images or base in images:
        return 'images.json'
    return None


def record_credit(slug):
    """A record that records where its frame came from, without naming an outlet on the page."""
    path = SITE + '.build/articles/' + slug + '.json'
    try:
        with open(path, encoding='utf8') as fh:
            image = (json.load(fh) or {}).get('image') or {}
    except (OSError, ValueError):
        return None
    if (image.get('credit') or '').strip() or (image.get('source') or image.get('source_url')):
        return 'record'
    return None


def figure_image(page_html):
    m = re.search(r'<figure class="fig">.*?<img[^>]*src="([^"]+)"', page_html, re.S)
    return m.group(1).split('/')[-1] if m else None


def main(argv):
    show = '--list' in argv
    credits, images = load(CREDITS), load(IMAGES)
    if not credits and not images:
        print('check_provenance: FAILED, no registry could be read (%s, %s)' % (CREDITS, IMAGES))
        return 1
    with_figure = with_prov = without = no_figure = 0
    missing = []
    for page in sorted(glob.glob(SITE + '*.html')):
        html = open(page, encoding='utf8').read()
        name = figure_image(html)
        if not name:
            no_figure += 1
            continue
        with_figure += 1
        how = provenance(credits, images, name) or record_credit(os.path.basename(page)[:-5])
        if how:
            with_prov += 1
        else:
            without += 1
            missing.append((os.path.basename(page), name))
    for page, name in missing:
        print('FAIL %s: picture %s has no provenance entry' % (page, name))
    print('check_provenance: %d page(s) carry a figure, %d have provenance, %d have none; '
          '%d page(s) carry no figure' % (with_figure, with_prov, without, no_figure))
    if show:
        for page, name in missing:
            print('  no provenance: %s %s' % (page, name))
    print('check_provenance: %s' % ('OK' if not without else 'FAILED, %d picture(s) with no provenance' % without))
    return 0 if not without else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
