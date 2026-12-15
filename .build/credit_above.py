#!/usr/bin/env python3
"""Retire the caption around a picture: the attribution moves onto the image, or goes.

Usage:
    python3 .build/credit_above.py           # report only, change nothing
    python3 .build/credit_above.py --write   # rewrite the pages

Drissi's rule (15 Dec 2026): no credit line under a picture, and none above it. The
attribution rides on the image itself, and only two things earn one: a photograph from
a large outlet, and a licence that requires it (CC BY, CC BY-SA). A local paper or a
local site is dropped without a trace. build_article.figure_html already emits the
overlay, so this script is for the pages built before the rule.

A caption that carries an illustrative note instead of a credit («صورة توضيحية…») is not
an attribution: it becomes the fignote paragraph under the picture, where it belongs.
"""
import glob
import re
import sys

sys.path.insert(0, '.build')
import build_article as b  # noqa: E402

FIG = re.compile(r'(<figure class="fig">)(.*?)(</figure>)', re.S)
CAP = re.compile(r'\s*<figcaption>(.*?)</figcaption>', re.S)
IMG = re.compile(r'(<img [^>]*>)')
FIGNOTE = ('<p class="fignote" style="font-size:13px;color:#666;padding:6px 0 0">%s</p>')


def split_caption(t):
    """«تصوير: <photographer>، <source>، رخصة <licence>» -> (credit, licence)."""
    t = t.strip()
    if t.startswith('تصوير:'):
        t = t[len('تصوير:'):].strip()
    lic, keep = '', []
    for p in [x.strip() for x in t.split('،') if x.strip()]:
        low = p.lower()
        if re.search(r'رخصة|licen|^cc[\s-]?by', low):
            lic = re.sub(r'^رخصة\s*', '', p)
        elif low.startswith(('عبر ', 'via ')):
            # «عبر Pexels» names the platform, which is the licence: the photographer's
            # name is what the reader is owed, and it is still in the caption.
            platform = p.split(None, 1)[1].strip(' .')
            lic = 'Pexels License' if 'pexels' in platform.lower() else platform
        elif low.strip(' .') in ('pexels', 'wikimedia commons', 'flickr', 'unsplash'):
            lic = 'Pexels License' if 'pexels' in low else p.strip(' .')
        else:
            keep.append(p)
    return ' / '.join(keep), lic


def convert(inner):
    """The figure's inside, with the caption retired. Returns (inside, what happened).

    A caption that mixes a description with a credit («الصورة: قاعة فارغة. تصوير: X»)
    gives up its description to the fignote and its credit to the overlay. A caption
    holding a CC attribution the split cannot separate is left untouched: dropping it
    would break the licence, so a person looks at that page instead.
    """
    m = CAP.search(inner)
    if not m:
        return inner, 'no caption'
    text = m.group(1).strip()
    note, rest = '', text
    if 'تصوير:' in text:
        head, rest = text.split('تصوير:', 1)
        note, rest = head.strip(' .،'), rest.strip()
    elif re.match(r'^\s*(صورة|الصورة)\s*:', text):
        # «صورة: <what the picture shows>. <photographer>، …»: the sentence is the note
        body = re.sub(r'^\s*(صورة|الصورة)\s*:\s*', '', text)
        if '. ' in body:
            note, rest = body.split('. ', 1)
            note, rest = note.strip(), rest.strip()
        else:
            note, rest = '', body
    elif text.startswith('صورة توضيحية'):
        note, rest = text, ''
    inside = CAP.sub('', inner, count=1)
    overlay = ''
    if rest:
        credit, lic = split_caption(rest)
        overlay = b.credit_line({'credit': credit, 'licence': lic})
        if not overlay and b.needs_attribution(lic) and '<b class="cred"' not in inside:
            return inner, 'SKIPPED: a CC attribution in a caption this cannot split'
    if note and 'class="fignote"' not in inside:
        inside = inside + FIGNOTE % note
    what = []
    if note:
        what.append('note moved under the picture')
    if overlay:
        if '<b class="cred"' in inside:
            what.append('credit dropped, an overlay is already there')
        else:
            inside = IMG.sub(lambda mm: mm.group(1) + b.cred_html(overlay), inside, count=1)
            what.append('credit moved onto the picture')
    elif rest:
        what.append('credit dropped (%r earns none)' % rest[:40])
    return inside, '; '.join(what) or 'caption removed'


def main():
    write = '--write' in sys.argv
    counts = {}
    pages = 0
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        if '<figcaption>' not in s or '<figure class="fig">' not in s:
            continue
        pages += 1
        out = FIG.sub(lambda m: m.group(1) + convert(m.group(2))[0] + m.group(3), s)
        for m in FIG.finditer(s):
            what = convert(m.group(2))[1]
            counts[what] = counts.get(what, 0) + 1
        if write and out != s:
            open(f, 'w', encoding='utf8').write(out)
    for what, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print('%5d  %s' % (n, what))
    print('%d page(s) with a caption around the picture%s'
          % (pages, '' if write else '; nothing written, add --write'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
