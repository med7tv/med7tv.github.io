#!/usr/bin/env python3
"""Every picture, clip and page a published page points at must exist where it is served.

30 Dec 2026, from the evening audit: six files the pages referenced had never been uploaded.
road-crossing-illustrative-2026.jpg was the figure on a published story, so that page carried
a broken picture; the other five were the card and thumbnail variants the builders cut after
the base frame went up. The publish waves pushed the pages and the base frames, and nothing
looked at what the pages actually point at.

This reads the references in the pages and the files in the repository as origin has them:

    python3 .build/check_referenced_present.py            # compare against origin/main
    python3 .build/check_referenced_present.py --local    # compare against this checkout

A reference that is neither in origin nor in this checkout is a FAIL, printed with the page
that carries it. Run it before a push wave, and after one against origin.
"""
import glob, os, re, subprocess, sys

SITE = 'https://mawja7.com/'
ASSET = re.compile(r'https://mawja7\.com/([A-Za-z0-9._\-/]+\.(?:jpg|jpeg|png|webp|js|mp3|xml))')


def origin_files():
    out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'FETCH_HEAD'],
                         capture_output=True, text=True).stdout
    if not out.strip():
        out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'origin/main'],
                             capture_output=True, text=True).stdout
    return set(out.split())


def main(argv):
    local_only = '--local' in argv
    have = set() if local_only else origin_files()
    where = 'this checkout' if local_only else 'origin'
    if not local_only and not have:
        print('referenced: FAILED, could not read the origin tree; run git fetch first')
        return 1
    refs = {}
    for f in sorted(glob.glob('*.html') + glob.glob('*.js') + glob.glob('*.xml')):
        try:
            s = open(f, encoding='utf8').read()
        except Exception:
            continue
        for r in ASSET.findall(s):
            refs.setdefault(r, set()).add(f)
    missing = []
    for r, who in sorted(refs.items()):
        if local_only:
            if not os.path.exists(r):
                missing.append((r, sorted(who)))
        elif r not in have:
            missing.append((r, sorted(who)))
    if missing:
        for r, who in missing[:40]:
            print('FAIL %s is referenced by %s but is not in %s' % (r, ', '.join(who[:3]), where))
        print('referenced: FAILED, %d of %d referenced file(s) missing from %s'
              % (len(missing), len(refs), where))
        return 1
    print('referenced: OK, all %d referenced file(s) present in %s' % (len(refs), where))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
