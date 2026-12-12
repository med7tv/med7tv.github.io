#!/usr/bin/env python3
"""Add a link to the header «المزيد» menu on every page, and prove the header
ends up identical everywhere.

    python3 menu_add.py tech.html "علوم وتكنولوجيا"      # add (idempotent)
    python3 menu_add.py --check                          # report only

The header is one block copied into every page. Any change to it is a sweep:
either every page gets it or the site has two headers.
"""
import glob, re, sys, hashlib

SITE = '.'

def pages():
    return sorted(glob.glob(SITE + '/*.html') if SITE != '.' else glob.glob('*.html'))

def header_hash(s):
    m = re.search(r'<header.*?</header>', s, re.S)
    return hashlib.md5(m.group(0).encode()).hexdigest()[:10] if m else None

if '--check' in sys.argv:
    hs = {}
    for p in pages():
        hs.setdefault(header_hash(open(p, encoding='utf8').read()), []).append(p)
    print('distinct headers:', len(hs))
    for h, fs in hs.items():
        print('  ', h, len(fs), fs[:3])
    sys.exit(0 if len(hs) == 1 else 1)

href, label = sys.argv[1], sys.argv[2]
link = f'<a href="{href}">{label}</a>'
changed = already = 0
for p in pages():
    s = open(p, encoding='utf8').read()
    m = re.search(r'(<div class="mm" id="mm">)(.*?)(</div>)', s, re.S)
    assert m, p
    if link in m.group(2):
        already += 1
        continue
    s = s[:m.end(2)] + link + s[m.end(2):]
    open(p, 'w', encoding='utf8').write(s)
    changed += 1
print('pages', len(pages()), '| added', changed, '| already had it', already)

hs = {header_hash(open(p, encoding='utf8').read()) for p in pages()}
print('distinct headers now:', len(hs))
assert len(hs) == 1, 'headers differ, stop'
