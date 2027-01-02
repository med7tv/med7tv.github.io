#!/usr/bin/env python3
"""No page shows a mark on a picture. «صورة توضيحية» must not be visible to a reader anywhere.

Drissi, 1 January 2027 (22:30), final: no mark on any picture at all, no source mark and no
«صورة توضيحية», and he said it was the last time he would say it. So this guard refuses the
phrase as a reader would meet it, and requires the chip nowhere.

How the site hides it now: one stylesheet rule, `.fig .ph span{display:none}`. Inside an article
figure the chip is display:none; everywhere else `.ph span` is a visible badge, dark on light
text, 12px. So the guard does two things:

  - it reads style.css and refuses the site if that rule is gone, because without it the chip
    becomes visible on every article page at once;
  - it reads every page and refuses it if «صورة توضيحية» survives as text anywhere outside a
    `<figure class="fig">` block. That covers a card, the hero, the drawer, a search result and
    any new surface nobody thought of, without needing to enumerate them.

Two things are deliberately not failures:

  - the credits family, credits.html and credits-N.html. There the phrase sits inside a frame's
    own title in the attribution table, which is the disclosure doing its job in the one place it
    is supposed to live now that nothing goes on the picture (main, 2 Jan 2027). Failing it would
    push the next person to delete the words that make the page honest. The exemption is that
    family and nowhere else;
  - an occurrence inside an img alt attribute. Alt is not a mark on the picture, it is what a
    screen reader says and what a browser shows when the image fails, and after 1 January it is
    where the honesty lives. It is counted and printed, never failed.

Usage:
    python3 .build/check_fignote.py            # every page in the clone
    python3 .build/check_fignote.py --list     # print every page that fails, by name
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
CHIP = 'صورة توضيحية'
FIG = re.compile(r'<figure\b[^>]*class="[^"]*\bfig\b[^"]*"[^>]*>.*?</figure>', re.S)
TAG = re.compile(r'<[^>]+>')
ALT = re.compile(r'alt="[^"]*' + CHIP)
# The one exemption: the attribution table, where the phrase is part of a frame's title.
CREDITS = re.compile(r'^credits(-\d+)?$')
HIDER = re.compile(r'\.fig\s+\.ph\s+span\s*\{[^}]*display\s*:\s*none', re.S)


def main(argv):
    css = ''
    try:
        css = open(SITE + 'style.css', encoding='utf8').read()
    except OSError as e:
        print('FAILED: cannot read style.css (%s); visibility cannot be judged' % e)
        return 1
    hider = bool(HIDER.search(css))
    visible, alts, exempt = [], 0, []
    pages = sorted(glob.glob(SITE + '*.html'))
    for page in pages:
        slug = os.path.basename(page)[:-5]
        s = open(page, encoding='utf8', errors='ignore').read()
        alts += len(ALT.findall(s))
        if CREDITS.match(slug):
            exempt.append(slug)
            continue
        rest = FIG.sub(' ', s)
        text = TAG.sub(' ', rest)
        if CHIP in text:
            visible.append(slug)
    bad = len(visible) + (0 if hider else 1)
    if not hider:
        print('FAIL css: style.css no longer hides the chip inside an article figure '
              '(.fig .ph span{display:none}); without that rule the chip is visible on every '
              'article page at once')
    for slug in visible:
        print('FAIL visible: %s prints «%s» as text outside an article figure, where no rule '
              'hides it' % (slug, CHIP))
    if '--list' in argv:
        for slug in visible:
            print('  %s' % slug)
    print('chip: %d page(s) scanned, %d showing «%s» as visible text, %d alt attribute(s) carrying '
          'the words, stylesheet hides it inside a figure: %s; exempt as the attribution table: %s'
          % (len(pages), len(visible), CHIP, alts, 'yes' if hider else 'NO',
             ', '.join(exempt) or 'none'))
    if bad:
        print('fignote: FAILED, %d problem(s)' % bad)
        return 1
    print('fignote: ok, no page shows a mark on a picture')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
