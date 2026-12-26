#!/usr/bin/env python3
"""Look for things a reader should never see: raw markup and broken display on the live pages.

Usage:
    python3 .build/check_render.py            # check the checkout
    python3 .build/check_render.py --live     # check what mawja7.com actually serves

It reads each page's visible text (scripts, styles and the deliberate sources line removed)
and reports:
  - percent-encoded strings (%D8, %20) where words should be
  - raw http/https addresses printed as text outside the sources line
  - links with no readable text, or so long that a block swallowed the link
  - headlines long enough that two fields ran together
  (a picture slot with no photo, and an image with no alt text, are notes: real, but the fix is
  a photo or a caption from the news side, not markup)
  - images with an empty or malformed src, or a local file that does not exist
  (images without alt text are counted as a note, not a failure)
  - unrendered template leftovers: {{ }}, ${ }, %s, undefined, NaN, null, [[ ]], TODO

Exit code 1 means something was found; every finding names the page and the text.
"""
import glob
import html
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
LIVE = '--live' in sys.argv
BASE = 'https://mawja7.com/'

MAIN = ['index.html', 'brief.html', 'video.html', 'about.html', 'audio.html', 'radio.html',
        'search.html', 'published.html', 'tangier.html', 'politics.html', 'economy.html',
        'sports.html', 'culture.html', 'world.html', 'society.html', 'health.html', 'tech.html', '404.html']

PCT = re.compile(r'%[0-9A-Fa-f]{2}')
URL = re.compile(r'https?://|(?<![\w.])www\.')
TOKEN = re.compile(r'\{\{|\}\}|\$\{|%s\b|%d\b|\bundefined\b|\bNaN\b|\[\[|\]\]|\bTODO\b')
SRCS = re.compile(r'<p class="srcs"[^>]*>.*?</p>', re.S)
SCRIPT = re.compile(r'<script\b.*?</script>|<style\b.*?</style>', re.S)


def pages():
    # 25 Dec 2026: with index.html moved aside this guard still printed "display ok" over 398
    # pages instead of 399 — it reported on a tree that had lost a page and said nothing. A page
    # it cannot find is a failure, not a smaller set.
    missing = [p for p in MAIN if not os.path.exists(SITE + p)]
    if missing:
        print('FAIL display: %d main page(s) are missing from the tree: %s'
              % (len(missing), ', '.join(missing)))
        raise SystemExit(1)
    out = [p for p in MAIN if os.path.exists(SITE + p)]
    for f in glob.glob(SITE + '*.html'):
        u = os.path.basename(f)
        if u in out:
            continue
        if '<b>نُشر:</b>' in open(f, encoding='utf8').read():
            out.append(u)
    return out


def text_of(fragment):
    s = SCRIPT.sub(' ', fragment)
    s = SRCS.sub(' ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def read(page):
    if LIVE:
        try:
            with urllib.request.urlopen(BASE + page, timeout=30) as r:
                return r.read().decode('utf8', 'replace')
        except urllib.error.HTTPError as e:
            # 404.html answers with a 404 status by definition; the body is the page a reader
            # sees on a dead link, so read it instead of calling the page unreadable.
            if page == '404.html':
                return e.read().decode('utf8', 'replace')
            raise
    return open(SITE + page, encoding='utf8').read()


def main():
    problems = []
    noalt = []
    nophoto = []
    checked = pages()
    if LIVE:
        checked = [p for p in MAIN]
    for page in checked:
        try:
            s = read(page)
        except Exception as e:
            problems.append('%s: cannot read (%s)' % (page, e))
            continue
        body = SCRIPT.sub(' ', s)
        body = SRCS.sub(' ', body)
        text = text_of(s)

        for m in PCT.finditer(text):
            problems.append('%s: percent-encoded text %r' % (page, text[max(0, m.start() - 30):m.start() + 20]))
        for m in URL.finditer(text):
            problems.append('%s: raw address in text %r' % (page, text[max(0, m.start() - 20):m.start() + 40]))
        for m in TOKEN.finditer(text):
            problems.append('%s: template leftover %r' % (page, text[max(0, m.start() - 30):m.start() + 30]))

        for m in re.finditer(r'<a\b[^>]*>(.*?)</a>', body, re.S):
            if 'id="svh"' in m.group(0):
                continue          # the story viewer's frame, filled by app.js
            inner = m.group(1)
            if re.search(r'<img\b|<svg\b|<picture\b', inner):
                continue
            label = text_of(inner)
            if not label:
                problems.append('%s: link with no text %r' % (page, m.group(0)[:80]))
            elif len(label) > 400:
                problems.append('%s: link carries %d characters, a block swallowed the link: %r'
                                % (page, len(label), label[:90]))
        for m in re.finditer(r'<h[23]\b[^>]*>(.*?)</h[23]>', body, re.S):
            head = text_of(m.group(1))
            if len(head) > 170:
                problems.append('%s: headline %d characters: %r' % (page, len(head), head[:90]))
        for m in re.finditer(r'<div class="ph [^"]*"[^>]*>(.*?)</div>', body, re.S):
            if not re.search(r'<img\b|<picture\b', m.group(1)):
                nophoto.append(page)

        for m in re.finditer(r'<img\b[^>]*>', s):
            tag = m.group(0)
            if 'id="svi"' in tag:
                continue          # the story viewer's frame, filled by app.js
            src = re.search(r'src="([^"]*)"', tag)
            src = src.group(1).strip() if src else ''
            if not src:
                problems.append('%s: image with no src %r' % (page, tag[:90]))
            elif not src.startswith(('http://', 'https://', '/', 'data:')):
                if not os.path.exists(SITE + src):
                    problems.append('%s: image file missing %r' % (page, src))
            if not re.search(r'alt="[^"]+"', tag):
                noalt.append(page)

    if nophoto:
        print('note: %d picture slot(s) with no photo on %d page(s), needs a photo from the news side'
              % (len(nophoto), len(set(nophoto))))
    if noalt:
        print('note: %d image(s) without alt text on %d page(s), accessibility only'
              % (len(noalt), len(set(noalt))))
    if problems:
        # Grouped: one line per class of fault, with the count, the number of pages and one
        # example. A flat list of 96 lines told nobody which fault was the big one (main,
        # 25 Dec 2026 21:48); the classes are named here so the line is readable on its own.
        classes = (
            ('link carries', 'link swallowed a block'),
            ('link with no text', 'link with no text'),
            ('headline', 'headline over 170 characters'),
            ('template leftover', 'template leftover'),
            ('percent-encoded', 'percent-encoded text'),
            ('raw address', 'raw address printed as text'),
            ('image with no src', 'image with no src'),
            ('image file missing', 'image file missing'),
        )
        groups = {}
        for pr in problems:
            for key, name in classes:
                if key in pr:
                    groups.setdefault(name, []).append(pr)
                    break
            else:
                groups.setdefault('other', []).append(pr)
        for name in sorted(groups, key=lambda k: -len(groups[k])):
            items = groups[name]
            pages_hit = len(set(i.split(':', 1)[0] for i in items))
            print('FAIL %-34s %4d  on %3d page(s)  e.g. %s'
                  % (name, len(items), pages_hit, items[0][:150]))
        print('%d display problem(s) in %d class(es) on %d page(s)'
              % (len(problems), len(groups), len(checked)))
        return 1
    print('display ok: %d page(s) carry no raw markup, no empty links, no broken images' % len(checked))
    return 0


if __name__ == '__main__':
    sys.exit(main())
