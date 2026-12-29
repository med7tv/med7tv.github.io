#!/usr/bin/env python3
"""A document under .build/ is edited from origin, never rewritten from a local copy.

main, 29 Dec 2026 (21:17): six times a file under .build/ has been rewritten from a stale local
copy and dropped work another agent had landed. The last one was README.md: a full-file write from
a copy that predated the freshness agent's edit, which lost the 13-line section «A story is listed
on the front or on the archive» it had landed the same morning.

The rule this check enforces:
  - before writing any file under .build/, read that file from origin and edit what is there;
  - never write a whole file from a copy already held;
  - .build/README.md belongs to the freshness agent: say what you want changed and let it land.

Usage:
    python3 .build/check_build_docs.py          # exit 1 and name every .build doc that differs
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
REF = os.environ.get('MAWJA_REF', 'FETCH_HEAD')

docs = sorted(glob.glob(SITE + '.build/*.md'))
if not docs:
    print('build docs: no document under .build/ to compare')
    sys.exit(0)

drift = []
for path in docs:
    rel = os.path.relpath(path, SITE)
    try:
        r = subprocess.run(['git', '-C', SITE, 'show', '%s:%s' % (REF, rel)],
                           capture_output=True)
    except Exception as e:                                    # noqa: BLE001
        print('build docs: cannot read %s from %s: %s' % (rel, REF, e))
        sys.exit(1)
    if r.returncode != 0:
        print('build docs: %s is not at %s (a new document, or the ref is wrong)' % (rel, REF))
        drift.append(rel + ' (not at origin)')
        continue
    if r.stdout != open(path, 'rb').read():
        drift.append(rel)

if drift:
    print('build docs: %d document(s) differ from %s: %s' % (len(drift), REF, ', '.join(drift)))
    print('  a .build document is edited from origin, never rewritten from a local copy;')
    print('  README.md belongs to the freshness agent. Restore it, then make the edit on top.')
    sys.exit(1)
print('build docs: %d document(s) match %s — none rewritten from a local copy' % (len(docs), REF))
