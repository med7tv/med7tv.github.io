#!/usr/bin/env python3
"""Rewrite every article page's source lines from its own data file.

The builder used to swap only the first source line of the newest page, so a new story
inherited the sources of the story before it: one page carried seventeen source lines,
including outlets that never covered it. This repairs the pages already published and
prints what it changed. Run it, then check_content.py proves the result.

Usage:
    python3 .build/fix_srcs.py            # rewrite the pages that differ
    python3 .build/fix_srcs.py --dry-run  # list them only
"""
import glob, json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
RUN = re.compile(r'((?:<p class="srcs"[^>]*>.*?</p>\s*)+)(?=<)', re.S)


def lines(d):
    return '\n    '.join(
        '<p class="srcs" dir="auto">المصدر: <a href="%s" rel="nofollow noopener" '
        'target="_blank">%s</a></p>' % (s['url'], s['name'].strip())
        for s in d['sources'])


def main():
    dry = '--dry-run' in sys.argv
    changed = 0
    for f in sorted(glob.glob(SITE + '.build/articles/*.json')):
        d = json.load(open(f, encoding='utf8'))
        page = SITE + d['slug'] + '.html'
        if not os.path.exists(page):
            continue
        s = open(page, encoding='utf8').read()
        if not RUN.search(s):
            print('no source line:', d['slug'])
            continue
        new = RUN.sub(lambda m: lines(d) + '\n    ', s, count=1)
        if new == s:
            continue
        changed += 1
        print(('would fix ' if dry else 'fixed ') + d['slug'] + ' (%d source line(s))' % len(d['sources']))
        if not dry:
            open(page, 'w', encoding='utf8').write(new)
    print(changed, 'page(s)' + (' would change' if dry else ' rewritten'))


if __name__ == '__main__':
    main()
