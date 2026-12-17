#!/usr/bin/env python3
"""One source for the clips list.

The audio files on disk decide what exists. clips.json holds one row per clip
with what we know about it. If a clip file has no row the build stops and names
it; a row whose file is gone stops it too. Nothing is allowed to be skipped
silently.

Usage:
    python3 gen_clips.py check   # report what would change, change nothing
    python3 gen_clips.py write   # rewrite the manifests, the audio rows, radio.js
"""
import html, json, os, glob, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alts  # noqa: E402

SITE = os.environ.get('MED7_SITE', '.') + '/'
REG = os.environ.get('MED7_CLIPS', '.build/clips.json')
MODE = sys.argv[1] if len(sys.argv) > 1 else 'check'

rd = lambda f: open(SITE + f, encoding='utf8').read()
wr = lambda f, s: open(SITE + f, 'w', encoding='utf8').write(s)

# what exists = the audio parts on disk
clips = sorted({int(re.match(r'audio(\d+)[a-f]?\.js$', os.path.basename(p)).group(1))
                for p in glob.glob(SITE + 'audio*.js')})

# old teaser clips that carry no date on the radio list
NODATE = {18}

if os.path.exists(REG):
    reg = {r['n']: r for r in json.load(open(REG, encoding='utf8'))}
else:
    # first run: read the rows and the radio list that already exist
    reg = {}
    for m in re.finditer(r'<div class="ar-row" data-i="(\d+)">(.*?)<div class="ar-t"><a href="([^"]+)">([^<]*)</a></div>',
                         rd('audio.html'), re.S):
        n = int(m.group(1)) + 1
        head = m.group(2)
        src = re.search(r'src="([^"]*)"', head)
        style = re.search(r'<img([^>]*?)src=', head)
        reg[n] = {'n': n, 'u': m.group(3), 't': m.group(4), 'd': '',
                  'img': src.group(1) if src else '',
                  'imgstyle': (style.group(1).rstrip() if style else ''), 'hidden': False}
    for x in json.loads(re.search(r'window\.MED7_RADIO=(\[.*?\]);', rd('radio.js'), re.S).group(1)):
        if x['n'] in reg:
            reg[x['n']]['d'] = x['d']
    json.dump([reg[n] for n in sorted(reg)], open(REG, 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)

missing = [n for n in clips if n not in reg]
assert not missing, f'clips with no row in the registry: {missing}'
orphan = [n for n in reg if n not in clips]
assert not orphan, f'registry rows with no clip file: {orphan}'

# part counts come from the files, never typed in
parts = {}
for n in clips:
    c = 1
    for ch in 'bcdef':
        if os.path.exists(SITE + 'audio%d%s.js' % (n, ch)):
            c += 1
    parts[n] = c

man_txt = '{' + ','.join(f'"{n}":{parts[n]}' for n in sorted(parts)) + '}'


def row_html(r, use=None):
    # A clip may back more than one story (main, 17 Dec 2026): the clip keeps its own row,
    # and every story that uses it gets a row pointing at its own page. The alt is the
    # sentence the story wrote about its own picture, never an empty string.
    u = use['u'] if use else r['u']
    t = use['t'] if use else r['t']
    img = (use.get('img') if use else r['img']) or ''
    style = '' if use else r['imgstyle']
    alt = alts.alt_for(u) or t
    im = (f'<img{style} src="{img}" alt="{html.escape(alt, quote=True)}" loading="lazy">'
          if img else '')
    return (f'<div class="ar-row" data-i="{r["n"] - 1}">{im}'
            f'<div class="ar-t"><a href="{u}">{t}</a></div>'
            '<button type="button" class="ar-p" aria-label="استمع">&#9654;</button></div>')


def all_rows():
    for r in sorted(reg.values(), key=lambda x: -x['n']):
        if r['hidden']:
            continue
        yield row_html(r)
        for use in (r.get('uses') or []):
            yield row_html(r, use)


rows = ''.join(all_rows())
radio = [{"n": r['n'], "t": r['t'], "u": r['u'], "d": '' if r['n'] in NODATE else r['d']}
         for r in sorted(reg.values(), key=lambda x: -x['n']) if not r['hidden']]


def set_manifest(s):
    m = re.search(r'MED7_PARTS=\{(.*?)\}', s, re.S)
    return s[:m.start()] + 'MED7_PARTS=' + man_txt + s[m.end():]


def set_rows(s):
    a = s.index('<div class="ar-list">') + len('<div class="ar-list">')
    m = re.compile(r'(?:<div class="ar-row".*?</button></div>)+', re.S).match(s, a)
    assert m, s[a:a + 200]
    return s[:a] + rows + s[m.end():]


cur = {f: rd(f) for f in ('index.html', 'audio.html', 'radio.html', 'radio.js')}
new = {f: set_manifest(cur[f]) for f in ('index.html', 'audio.html', 'radio.html')}
new['audio.html'] = set_rows(new['audio.html'])
m = re.search(r'window\.MED7_RADIO=(\[.*?\]);', cur['radio.js'], re.S)
new['radio.js'] = cur['radio.js'][:m.start(1)] + json.dumps(radio, ensure_ascii=False) + cur['radio.js'][m.end(1):]

# the three copies of the manifest must agree, or the build stops here
ms = {f: re.search(r'MED7_PARTS=(\{.*?\})', new[f], re.S).group(1) for f in ('index.html', 'audio.html', 'radio.html')}
assert len(set(ms.values())) == 1, 'the three manifest copies disagree'

print('clips', len(clips), '| registry', len(reg), '| radio entries', len(radio), '| rows', rows.count('ar-row'))
for f in cur:
    print(('same  ' if cur[f] == new[f] else 'change'), f, len(cur[f]), '->', len(new[f]))
print('three manifest copies identical: yes')
if MODE == 'write':
    for f in new:
        wr(f, new[f])
    print('written')
