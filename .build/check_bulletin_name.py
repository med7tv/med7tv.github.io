#!/usr/bin/env python3
"""The bulletin's name must not appear anywhere on the site.

Drissi, 1 January 2027 (22:30): «دقيقة مع موجة 7» comes off the site entirely. The editions were
deleted that night, but the name kept printing in the homepage header from one hardcoded line no
generator wrote, so the deletion removed the pages and left the name behind (main, 2 Jan 2027).
A name that is off the site has to be off every surface, and nothing should be able to bring it
back: not a hardcoded line, not a registry, not a script that writes a page.

So this guard reads every served text file, the pages and the scripts and registries the pages
load, and refuses the site if the name appears in any of them.

    python3 .build/check_bulletin_name.py            # every served file
    python3 .build/check_bulletin_name.py --list     # print every hit with its file
"""
import glob
import os
import re
import sys

SITE = os.environ.get('MED7_SITE', '.') + '/'
# The name, allowing for the spacing and the digit a page may write as ٧.
NAME = re.compile(r'دقيقة\s*مع\s*موجة\s*[0-9\u0660-\u0669]?')
# Served text. .build/ holds the records and the guards, which are not on the site; a record may
# still quote the name in a source note without a reader seeing it, so it is out of scope.
PATTERNS = ('*.html', '*.js', '*.xml', '*.json', '*.css', '*.txt')


def main(argv):
    files = []
    for pat in PATTERNS:
        files.extend(sorted(glob.glob(SITE + pat)))
    hits = []
    for path in files:
        name = os.path.basename(path)
        try:
            text = open(path, encoding='utf8', errors='ignore').read()
        except OSError:
            continue
        for m in NAME.finditer(text):
            ctx = text[max(0, m.start() - 40):m.end() + 40].replace('\n', ' ')
            hits.append((name, ctx))
    for name, ctx in hits:
        print('FAIL %s: the bulletin name appears: ...%s...' % (name, ctx))
    print('bulletin name: %d served file(s) read, %d appearance(s) of «دقيقة مع موجة»'
          % (len(files), len(hits)))
    if hits:
        print('check_bulletin_name: FAILED, the name is off the site by Drissi\'s ruling of '
              '1 Jan 2027 and must appear in no served file')
        return 1
    print('check_bulletin_name: ok, the name appears in no served file')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
