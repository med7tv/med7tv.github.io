#!/usr/bin/env python3
"""29 Dec 2026 sweep: the caption to 15px, and «المزيد» renamed to «أقسام أخرى».

Main, 29 Dec 2026 (09:05), from him via the comparison: the caption under a picture reads at
13px and is the one line a reader needs, so it goes to 15px; and the header control «المزيد ▾»
is the section menu sitting where a reader expects older news, so it is renamed to what it is.
The meta lines were also in the brief, but they are not at 13px — `.dates` is 14px and `.meta`
inherits the body size — so nothing there changes and this script does not touch style.css.

Both edits are inline in the page markup, so no stylesheet changes and no cache-version bump.

Usage:
    python3 .build/sweep_caption_relabel.py --check
    python3 .build/sweep_caption_relabel.py --write
"""
import glob, os, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
OLD_FIG = 'style="font-size:13px;color:#666;padding:6px 0 0"'
NEW_FIG = 'style="font-size:15px;color:#666;padding:6px 0 0"'
OLD_MORE = '<button id="moreBtn">المزيد &#9662;</button>'
NEW_MORE = '<button id="moreBtn">أقسام أخرى &#9662;</button>'
OLD_MORE2 = '<button id="moreBtn">المزيد ▾</button>'
NEW_MORE2 = '<button id="moreBtn">أقسام أخرى ▾</button>'


def main(argv):
    write = '--write' in argv
    pages = sorted(glob.glob(SITE + '*.html'))
    fig = more = 0
    for p in pages:
        s = open(p, encoding='utf8').read()
        o = s
        if OLD_FIG in s:
            s = s.replace(OLD_FIG, NEW_FIG)
            fig += 1
        if OLD_MORE in s:
            s = s.replace(OLD_MORE, NEW_MORE)
            more += 1
        elif OLD_MORE2 in s:
            s = s.replace(OLD_MORE2, NEW_MORE2)
            more += 1
        if s != o and write:
            open(p, 'w', encoding='utf8').write(s)
    print('%s: %d page(s), caption %d, relabel %d'
          % ('written' if write else 'would change', len(pages), fig, more))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
