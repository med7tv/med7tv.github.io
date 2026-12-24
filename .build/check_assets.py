#!/usr/bin/env python3
"""Check that every photograph and every audio part the pages name is really on the host.

Usage:
    python3 .build/check_assets.py

It collects every https://mawja7.com/images/... reference from the pages, every audio part
the clip manifest says exists, and asks the live host for each one: a 200 with real bytes or
a finding. It also checks that clips.json and the MED7_PARTS manifest on the homepage agree,
because a clip the manifest does not know about is a player that stays silent.

Exit 1 means something a reader would see as a blank picture or a dead player.
"""
import glob
import hashlib
import json
import os
import re
import sys
import urllib.request

from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
BASE = 'https://mawja7.com/'
UA = {'User-Agent': 'Mozilla/5.0 (med7 asset check)'}


def status(path):
    url = BASE + path + '?a=' + hashlib.md5(path.encode()).hexdigest()[:6]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            # the whole size, from the header: a truncated part still answers 200, so the
            # status is not the check, the length is (audit, 16 Dec)
            n = r.headers.get('Content-Length')
            if n is None:
                n = len(r.read())
            else:
                r.read(2048)
            return path, r.status, int(n)
    except Exception as e:
        return path, getattr(e, 'code', 0), 0


TRUNC = 180000  # the uploader's silent truncation lands at exactly this many bytes


def truncated_part(size):
    """True when an audio part is the truncation size, whatever its HTTP status says."""
    return int(size or 0) == TRUNC


def main():
    problems = []

    refs = set()
    for f in glob.glob(SITE + '*.html'):
        s = open(f, encoding='utf8').read()
        # every picture a page asks the host for, wherever it lives: the legacy images/
        # folder and the root-level pool frames alike. The root frames were invisible to
        # this check until 24 Dec 2026, and a story went live whose hero was a 404.
        refs |= set(re.findall(r'https://mawja7\.com/((?:images/)?[A-Za-z0-9._-]+\.jpg)', s))
    refs = sorted(refs)
    with ThreadPoolExecutor(12) as ex:
        res = list(ex.map(status, refs))
    bad = [r for r in res if r[1] != 200 or r[2] == 0]
    for path, code, size in bad:
        problems.append('image %s: %s, %d bytes' % (path, code or 'no answer', size))
    print('images: %d referenced, %d serving bytes, %d bad' % (len(refs), len(refs) - len(bad), len(bad)))

    clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
    page = open(SITE + 'index.html', encoding='utf8').read()
    m = re.search(r'MED7_PARTS=(\{.*?\})', page, re.S)
    parts = json.loads(m.group(1)) if m else {}
    if not parts:
        problems.append('no MED7_PARTS manifest on the homepage')
    missing_rows = [c['n'] for c in clips if str(c['n']) not in parts]
    if missing_rows:
        problems.append('clips missing from the manifest: %s' % missing_rows[:8])

    need = []
    for c in clips:
        k = int(parts.get(str(c['n']), 1))
        for j in range(k):
            need.append('audio%d%s.js' % (c['n'], '' if j == 0 else 'bcdef'[j - 1]))
    need = sorted(set(need))
    with ThreadPoolExecutor(12) as ex:
        ares = list(ex.map(status, need))
    abad = [r for r in ares if r[1] != 200 or r[2] < 100 or truncated_part(r[2])]
    for path, code, size in abad:
        why = 'TRUNCATED at the uploader limit' if truncated_part(size) else (code or 'no answer')
        problems.append('audio %s: %s, %d bytes' % (path, why, size))
    print('audio: %d parts, %d serving data, %d bad | clips %d, manifest %d'
          % (len(need), len(need) - len(abad), len(abad), len(clips), len(parts)))

    if problems:
        for p in problems[:40]:
            print('FAIL', p)
        if len(problems) > 40:
            print('... %d more' % (len(problems) - 40))
        return 1
    print('assets ok: every photograph and every audio part answers with data')
    return 0


if __name__ == '__main__':
    sys.exit(main())
