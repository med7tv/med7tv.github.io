#!/usr/bin/env python3
"""One counter for sec.js, bumped only when sec.js itself changes.

sec.js is rebuilt with every publish. A page that names an old stamp keeps serving
a cached copy until the cache expires, so the stamp has to move with the file - but
rewriting 365 pages on every publish is not worth it. This keeps a counter in
.build/secstamp.json next to the sha1 of sec.js it was set for:

  - if sha1(sec.js) still matches the stored one, nothing is written;
  - if it changed, the counter goes up by one, every page is rewritten to the new
    number, and the stored sha1 is updated.

    python3 .build/restamp.py --check   # report, write nothing
    python3 .build/restamp.py           # bump if sec.js changed, then rewrite pages

`--check` exits 0 when every page is on the counter, 1 when some are not.
"""
import hashlib, json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
STATE = HERE + 'secstamp.json'
CHECK = '--check' in sys.argv
PAT = re.compile(r'sec\.js\?v=[0-9a-z]+')

def sha1_sec():
    return hashlib.sha1(open(SITE + 'sec.js', 'rb').read()).hexdigest()

def main():
    st = json.load(open(STATE, encoding='utf8'))
    cur, v = sha1_sec(), int(st['v'])
    drifted = cur != st['sha1']
    bumped = False
    if drifted and not CHECK:
        v += 1
        bumped = True
    on, off, other = 0, [], {}
    for f in sorted(os.listdir(SITE)):
        if not f.endswith('.html'):
            continue
        p = SITE + f
        t = open(p, encoding='utf8').read()
        m = PAT.findall(t)
        if not m:
            continue
        vals = {x.split('=')[1] for x in m}
        if vals == {str(v)}:
            on += 1
            continue
        for c in vals:
            other[c] = other.get(c, 0) + 1
        off.append(f)
        if not CHECK:
            open(p, 'w', encoding='utf8').write(PAT.sub('sec.js?v=%d' % v, t))
    if bumped:
        json.dump({'v': v, 'sha1': cur, 'set_at': __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')},
                  open(STATE, 'w', encoding='utf8'), indent=1)
        open(STATE, 'a', encoding='utf8').write('\n')
    print('sec.js sha1 %s' % cur[:12])
    print('stored sha1 %s %s' % (st['sha1'][:12], '(changed, counter bumped)' if bumped else '(unchanged)'))
    print('counter v=%d' % v)
    print('pages on v=%d: %d' % (v, on))
    print('pages on another stamp: %d' % len(off))
    for c, n in sorted(other.items(), key=lambda kv: -kv[1]):
        print('  v=%s: %d' % (c, n))
    if CHECK:
        print('restamp: %s' % ('OK, every page on the counter' if not off else 'FAILED, %d pages off the counter' % len(off)))
        return 0 if not off else 1
    print('restamp: WROTE %d pages at v=%d' % (len(off), v))
    return 0

sys.exit(main())
