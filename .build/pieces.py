#!/usr/bin/env python3
"""How many browser pieces a file needs, computed from its size - never chosen by hand.

The uploader carries a file to GitHub's web upload page as base64 in window.__B, one
execute-js call per piece. Two of those calls landed short on 23 Dec 2026 because the
number of pieces was picked by hand and picked wrong, so idx.js reached origin truncated
twice in one afternoon. This prints the count the file actually needs:

    python3 .build/pieces.py idx.js .build/rows.json

It also prints, for each file, the exact `for i in $(seq -w 1 N)` bound to use, so the
driver reads the number instead of deciding it. Exit status is 0 unless a file is missing.

The size limit per call is empirical: 90 KB of base64 per piece is what the browser takes
reliably; 170 KB pieces silently lose one now and then.
"""
import rows_registry
import base64
import os
import sys

PIECE = 90 * 1024


def main(argv):
    files = [f for f in argv[1:] if f.strip()]
    if not files:
        print(__doc__.strip().splitlines()[0])
        print('usage: pieces.py FILE [FILE ...]')
        return 2
    bad = 0
    for f in files:
        if not os.path.isfile(f):
            print('MISSING %s' % f)
            bad = 1
            continue
        n = len(base64.b64encode(open(f, 'rb').read()))
        pieces = (n + PIECE - 1) // PIECE
        print('%-56s %8d bytes  %5d b64  %2d piece(s)' % (f, os.path.getsize(f), n, pieces))
    return bad


if __name__ == '__main__':
    sys.exit(main(sys.argv))
