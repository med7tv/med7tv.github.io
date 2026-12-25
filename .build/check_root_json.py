#!/usr/bin/env python3
"""Nothing at the site root may be a .json except a named allowlist.

Main, 25 Dec 2026 (05:35): fourteen article data files were sitting at the site root, publicly
readable at guessable URLs. They got there on 23 Dec through two batches whose target folder was
the root instead of .build/articles ("data 11", "article json rest"). Deleting them is not the
fix. A data file belongs in .build/articles; nothing a build or a push does may put a .json at
the root, and if one appears this fails before anything commits.
"""
import glob
import json
import os
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
ALLOW_FILE = SITE + '.build/root_json_allow.json'


def allowlist():
    if not os.path.exists(ALLOW_FILE):
        return set()
    return set(json.load(open(ALLOW_FILE, encoding='utf8')).get('allow') or [])


def main(argv):
    allow = allowlist()
    if argv[1:]:
        # a push can ask about the files it is about to send: only the root matters here
        names = [os.path.basename(a) for a in argv[1:] if a.endswith('.json')]
    else:
        names = [os.path.basename(p) for p in sorted(glob.glob(SITE + '*.json'))]
    bad = [n for n in names if n not in allow]
    if bad:
        print('FAIL root json: %d .json file(s) at the site root, none of them allowed:' % len(bad))
        for b in bad:
            print('  ' + b)
        print('A story data file belongs in .build/articles/. Move it there or drop it from the '
              'push; the allowlist is .build/root_json_allow.json')
        return 1
    print('root json ok: no .json at the site root outside the allowlist (%d allowed)'
          % len(allow))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
