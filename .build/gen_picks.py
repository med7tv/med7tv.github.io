#!/usr/bin/env python3
"""Build the «اختيارات التحرير» box on each section page from .build/picks.json.

Usage:
    python3 .build/gen_picks.py            # write the boxes
    python3 .build/gen_picks.py --check    # compare with the pages, change nothing

Which five stories are picked is an editorial choice and lives in the registry as a list
of ids. Only the markup is generated, so a pick can no longer be five blocks of copied
HTML. A pick that cannot be filled stops the build.
"""
# main, 31 Dec 2026: a page enters picks.json, home.json, rows.json or any other list only
# when its URL answers 200 on the served site - never when the item is built, approved or
# scheduled. Every dead link on the site came from that one habit. The guard for it is a
# check that every URL in these registries answers 200 before a push; this comment is the why.

import rows_registry
import re, json, sys

REG = '.build/picks.json'
CHECK = '--check' in sys.argv


def main():
    reg = json.load(open(REG, encoding='utf8'))
    problems, changed = [], 0
    for page, items in reg['picks'].items():
        s = open(page, encoding='utf8').read()
        m = re.search(r'<aside class="mr-box">.*?</aside>', s, re.S)
        if not m:
            problems.append('%s: no picks box' % page)
            continue
        html = []
        for it in items:
            miss = [k for k in ('u', 'n', 'k', 'title') if not it.get(k)]
            if miss:
                problems.append('%s: pick %s cannot be filled (%s)' % (page, it.get('u'), ','.join(miss)))
                break
            html.append('<a class="pk" href="%s"><b>%s</b><div><span class="k">%s</span>%s</div></a>'
                        % (it['u'], it['n'], it['k'], it['title']))
        else:
            new = ('<aside class="mr-box"><div class="stt sm"><h2>اختيارات التحرير</h2></div>'
                   + ''.join(html) + '</aside>')
            if new != m.group(0):
                if CHECK:
                    problems.append('%s: picks differ from the registry' % page)
                else:
                    open(page, 'w', encoding='utf8').write(s[:m.start()] + new + s[m.end():])
                    changed += 1
    if problems:
        for p in problems:
            print('FAIL', p)
        return 1
    print('picks match the registry on every section page' if CHECK else 'picks rewritten: %d' % changed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
