#!/usr/bin/env python3
"""Point every page at the current sec.js by content hash.

sec.js is rebuilt with every publish, so a page that names an old stamp keeps
serving a cached copy until the cache expires. This rewrites every page's
`sec.js?v=...` to sha1(sec.js)[:8].

    python3 .build/restamp.py --check   # report the stamps, write nothing
    python3 .build/restamp.py           # rewrite every page that is off the hash
"""
import hashlib, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
CHECK = '--check' in sys.argv
STAMP = hashlib.sha1(open(SITE + 'sec.js', 'rb').read()).hexdigest()[:8]
PAT = re.compile(r'sec\.js\?v=[0-9a-f]+')

def main():
    off, on, other = [], 0, {}
    for f in sorted(os.listdir(SITE)):
        if not f.endswith('.html'):
            continue
        p = SITE + f
        t = open(p, encoding='utf8').read()
        m = PAT.findall(t)
        if not m:
            continue
        cur = {x.split('=')[1] for x in m}
        if cur == {STAMP}:
            on += 1
            continue
        for c in cur:
            other[c] = other.get(c, 0) + 1
        off.append(f)
        if not CHECK:
            open(p, 'w', encoding='utf8').write(PAT.sub('sec.js?v=' + STAMP, t))
    print('sec.js stamp %s' % STAMP)
    print('pages on the current stamp: %d' % on)
    print('pages on another stamp: %d' % len(off))
    for c, n in sorted(other.items(), key=lambda kv: -kv[1]):
        print('  v=%s: %d' % (c, n))
    if CHECK:
        print('restamp: OK (check only, nothing written)')
    else:
        print('restamp: WROTE %d pages' % len(off))

main()
