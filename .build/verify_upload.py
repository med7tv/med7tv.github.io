#!/usr/bin/env python3
"""Check that files really landed in the repository after an upload.

Usage:
    python3 .build/verify_upload.py FILE [FILE ...]

Compares each local file byte for byte with the same path on origin/main. Prints one line per
file and exits non-zero if anything is missing or different, so a partial upload stops the
build instead of leaving a page that looks finished.
"""
import subprocess, sys, os, hashlib

RAW = 'https://raw.githubusercontent.com/med7tv/med7tv.github.io/main/%s?x=%d'


def main():
    files = [f for f in sys.argv[1:] if f.strip()]
    if not files:
        print('usage: verify_upload.py FILE [FILE ...]')
        return 2
    bad = []
    for i, f in enumerate(files, 1):
        if not os.path.exists(f):
            print('MISSING LOCALLY', f); bad.append(f); continue
        r = subprocess.run(['curl', '-s', '--max-time', '25', RAW % (f, i)], capture_output=True)
        got = r.stdout
        if not got:
            print('NOT ON ORIGIN ', f); bad.append(f)
        elif hashlib.sha256(got).hexdigest() != hashlib.sha256(open(f, 'rb').read()).hexdigest():
            print('DIFFERENT     ', f); bad.append(f)
        else:
            print('landed        ', f)
    if bad:
        print(f'{len(bad)} file(s) did not land: the upload is not complete')
        return 1
    print(f'all {len(files)} file(s) landed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
