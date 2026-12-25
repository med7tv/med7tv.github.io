#!/usr/bin/env python3
"""Every image file behind an image slot must be at least as wide as the slot draws it.

Main, 24 Dec 2026 (19:53): "for every page, the width of the image file behind each
image slot must be at least the slot's rendered width", and "anything that is a hero
or a section lead on a live page must be at least 1200 on the long edge".

Rendered widths below were measured on the served pages with the cloud browser at a
1280px viewport. The content wrap is a fixed 1180px, so every value except the hero
holds at any wider screen; the hero is full bleed, so it is checked at 1440.

  page kind      slot                        rendered width   long-edge floor
  index          hero layer (full bleed)          1440              1200
  index          feat card (.ph.big)              557                 0
  index          block card (.ph)                 466                 0
  index          circle icon (.circ i)            160                 0
  index          row thumb (.ph.th)               312                 0
  section        lead (a.sfeat .ph.big)           557              1200
  section        row thumb (.ph.th)               150                 0
  article        figure (figure img)              700                 0
  article        related card (.ph)               243                 0

Widths and heights come from the host, not from a local file: /workspace/med7_widths.json
is written by the measuring pass (Range request + JPEG SOF header against
https://mawja7.com/). A file the manifest has not measured is a FAIL, never a pass, so a
stale manifest shows up as red instead of hiding behind silence.

Prints one line per failing slot, then a count, then OK or FAILED.
"""
import json
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'https://mawja7.com/'
MANIFEST = os.environ.get('MED7_WIDTHS', '/workspace/med7_widths.json')

SECTIONS = {'culture.html', 'economy.html', 'health.html', 'politics.html',
            'society.html', 'sports.html', 'tangier.html', 'tech.html', 'world.html'}

# page kind -> slot -> (rendered width, long-edge floor)
SLOTS = {
    'index': {'hero': (1440, 1200), 'feat': (557, 0), 'card': (466, 0),
              'row': (312, 0), 'circle': (160, 0)},
    'section': {'lead': (557, 1200), 'row': (150, 0), 'circle': (160, 0)},
    'article': {'figure': (700, 0), 'card': (243, 0), 'circle': (160, 0)},
}

IMG = re.compile(r'<img[^>]*src="([^"]+)"', re.S)


def page_kind(name):
    if name == 'index.html':
        return 'index'
    if name in SECTIONS:
        return 'section'
    return 'article'


def load_widths():
    with open(MANIFEST, encoding='utf8') as f:
        return {row['f']: row for row in json.load(f)}


def rel(url):
    return url[len(HOST):].split('?')[0] if url.startswith(HOST) else None


def slots_in(html, kind):
    """Yield (slot, url) for every picture slot on a page."""
    for m in re.finditer(r'class="hlayer[^"]*"[^>]*style="[^"]*url\(([^)]+)\)', html):
        if kind == 'index':
            yield 'hero', m.group(1).strip('\'"')
    for m in re.finditer(r'<i style="background-image:url\(([^)]+)\)', html):
        yield 'circle', m.group(1).strip('\'"')
    for m in re.finditer(r'<figure[^>]*>(.*?)</figure>', html, re.S):
        for u in IMG.findall(m.group(1)):
            yield 'figure', u
    for m in re.finditer(r'<a class="sfeat[^"]*"[^>]*>(.*?)</a>', html, re.S):
        for u in IMG.findall(m.group(1)):
            yield 'lead', u
    for m in re.finditer(r'class="ph([^"]*)"[^>]*>\s*(?:<img[^>]*src="([^"]+)")', html):
        cls, u = m.group(1).split(), m.group(2)
        if kind == 'index':
            if 'big' in cls:
                yield 'feat', u
            elif 'th' in cls:
                yield 'row', u
            else:
                yield 'card', u
        elif kind == 'section' and 'th' in cls:
            yield 'row', u
        else:
            yield 'card', u


def main():
    widths = load_widths()
    pages = sorted(p for p in os.listdir(SITE) if p.endswith('.html'))
    fails = []
    checked = 0
    for page in pages:
        kind = page_kind(page)
        with open(os.path.join(SITE, page), encoding='utf8') as f:
            html = f.read()
        seen = set()
        for slot, url in slots_in(html, kind):
            name = rel(url)
            if not name or (slot, name) in seen:
                continue
            seen.add((slot, name))
            spec = SLOTS[kind].get(slot)
            if spec is None:
                continue
            need_w, long_floor = spec
            checked += 1
            row = widths.get(name)
            if not row or not row.get('w'):
                fails.append('%s: %s slot %s has no measured width' % (page, slot, name))
                continue
            w, h = row['w'], row.get('h') or 0
            if w < need_w:
                fails.append('%s: %s slot %s is %dx%d, the slot draws %d wide'
                             % (page, slot, name, w, h, need_w))
            elif long_floor and max(w, h) < long_floor:
                fails.append('%s: %s slot %s is %dx%d, long edge under the %d floor'
                             % (page, slot, name, w, h, long_floor))
    for line in fails:
        print('FAIL', line)
    # 25 Dec 2026: with index.html moved aside this guard covered 402 pages instead of 403 and
    # would still have printed OK once the four known figures were fixed. A page the sitemap
    # lists and the tree does not have is a failure, not a smaller set.
    _sm = os.path.join(SITE, 'sitemap.xml')
    if not os.path.exists(_sm):
        print('FAIL %s: sitemap.xml is missing; the page set cannot be verified' % 'slot width')
        raise SystemExit(1)
    _gap = []
    for _u in re.findall(r'<loc>([^<]+)</loc>', open(_sm, encoding='utf8').read()):
        _n = _u.rsplit('/', 1)[-1]
        _n = 'index.html' if not _n or not _n.endswith('.html') else _n
        if not os.path.exists(os.path.join(SITE, _n)):
            _gap.append(_n)
    if _gap:
        print('FAIL slot width: %d page(s) the sitemap lists are missing from the tree: %s'
              % (len(_gap), ', '.join(_gap[:10])))
        raise SystemExit(1)
    print('%d slot(s) checked on %d page(s), %d failing' % (checked, len(pages), len(fails)))
    if fails:
        print('FAILED: %d image slot(s) draw a file smaller than the slot' % len(fails))
        return 1
    print('OK: every image slot draws a file at least as wide as the slot')
    return 0


if __name__ == '__main__':
    sys.exit(main())
