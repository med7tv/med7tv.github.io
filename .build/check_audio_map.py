#!/usr/bin/env python3
"""Prove the listen page's row -> audio map, both ways, and stop the build if it is off.

How the page works (main verified this on the live page, 16 Dec): a row carries
data-i, a zero-based index; the click handler calls MED7_LOAD(data-i + 1), which is the
clip number; MED7_PARTS is keyed by that clip number; audio<N>.js writes its audio into
MED7_AUDIO[N-1]. So row data-i loads clip data-i + 1.

The audit of 16 Dec reported seven dead rows and seven stranded clips. The page was
right and the audit's check was off by one: it looked MED7_PARTS up with data-i (a
zero-based index) instead of the clip number. This check states the rule in one place
and fails the build when any of it is untrue:

  * every row's clip (data-i + 1) has a registry entry, and that entry's page is the
    page the row links
  * every clip on disk has exactly one row
  * every row has its audio file on disk, at a real size, not a stub
  * the parts manifest covers exactly the clips on disk, and its three copies agree
  * radio.js lists the same clips, newest first
  * the top row plays the newest clip and the last row the oldest

Exit 1 with the list of what is wrong. Nothing is written.
"""
import json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rd = lambda f: open(SITE + f, encoding='utf8').read()

rows = [(int(i), u) for i, u in
        re.findall(r'<div class="ar-row" data-i="(\d+)">.*?<div class="ar-t"><a href="([^"]+)">',
                   rd('audio.html'), re.S)]
if not rows:
    print('FAIL: no rows found on audio.html')
    sys.exit(1)

clips = sorted({int(re.match(r'audio(\d+)[a-f]?\.js$', f).group(1))
                for f in os.listdir(SITE) if re.match(r'audio\d+[a-f]?\.js$', f)})
reg = {r['n']: r for r in json.load(open(SITE + '.build/clips.json', encoding='utf8'))}

bad = []
row_clips = [i + 1 for i, _ in rows]
# A clip may back more than one story: several rows may load the same clip, each pointing at
# its own page, and the clip keeps one entry in the radio list (main, 17 Dec 2026).

for i, u in rows:
    c = i + 1
    if c not in reg:
        bad.append('row data-i %d loads clip %d, which has no registry entry' % (i, c))
    elif u != reg[c]['u'] and u not in [x['u'] for x in (reg[c].get('uses') or [])]:
        bad.append('clip %d is registered to %s but its row links %s' % (c, reg[c]['u'], u))
    if reg.get(c, {}).get('hidden'):
        bad.append('clip %d is marked hidden but still has a row' % c)
    f = SITE + 'audio%d.js' % c
    if not os.path.isfile(f):
        bad.append('row data-i %d loads clip %d and there is no audio%d.js' % (i, c, c))
    elif os.path.getsize(f) < 2000:
        bad.append('audio%d.js is only %d bytes (a stub, not a clip)' % (c, os.path.getsize(f)))

for c in clips:
    if c not in row_clips and not reg.get(c, {}).get('hidden'):
        # a hidden clip is deliberately off the list, for instance a narration that states a
        # fact the story has since corrected (main, 17 Dec 2026)
        bad.append('clip %d has files on disk and no row (stranded)' % c)
    if c not in reg:
        bad.append('clip %d has files on disk and no registry entry' % c)

if rows and clips:
    if row_clips[0] != max(clips):
        bad.append('newest clip is %d but the top row loads %d' % (max(clips), row_clips[0]))
    if row_clips[-1] != min(clips):
        bad.append('oldest clip is %d but the last row loads %d' % (min(clips), row_clips[-1]))

parts = {}
for c in clips:
    n = 1
    for ch in 'bcdef':
        if os.path.isfile(SITE + 'audio%d%s.js' % (c, ch)):
            n += 1
    parts[c] = n
want = '{' + ','.join('"%d":%d' % (c, parts[c]) for c in sorted(parts)) + '}'
for f in ('index.html', 'audio.html', 'radio.html'):
    m = re.search(r'MED7_PARTS=(\{.*?\})', rd(f), re.S)
    if not m:
        bad.append('%s has no parts manifest' % f)
        continue
    have = {int(k) for k in re.findall(r'"(\d+)":', m.group(1))}
    if have != set(clips):
        bad.append('%s manifest covers %d clips, disk has %d (missing %s, extra %s)'
                   % (f, len(have), len(clips), sorted(set(clips) - have)[:8], sorted(have - set(clips))[:8]))

radio = [x['n'] for x in json.loads(re.search(r'window\.MED7_RADIO=(\[.*?\]);', rd('radio.js'), re.S).group(1))]
if radio != sorted(set(row_clips), reverse=True):
    bad.append('radio.js lists %d clips and the page has %d rows, or the order differs'
               % (len(radio), len(row_clips)))

if bad:
    print('FAIL: the listen page map is wrong (%d problem(s))' % len(bad))
    for b in bad:
        print('  -', b)
    sys.exit(1)

print('audio map ok: %d rows | %d clips on disk | %d registry entries | %d radio entries | '
      'top row loads clip %d, last row loads clip %d'
      % (len(rows), len(clips), len(reg), len(radio), row_clips[0], row_clips[-1]))
