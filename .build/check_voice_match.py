#!/usr/bin/env python3
"""Refuse the build when a clip's voice is not its section's voice.

voices.json holds section -> voice and slug prefix -> section (data, not prose).
.build/clip_voices.json holds the voice each clip was delivered in.
Every clip at or above voices.json:cutover_clip must be recorded and must match.
A slug whose prefix has no section, a clip with no recorded voice, or an empty
examined set is a FAILURE, never a pass.
"""
import json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
V = json.load(open(SITE + '.build/voices.json', encoding='utf8'))
REC = json.load(open(SITE + '.build/clip_voices.json', encoding='utf8'))['clips']
clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
cut = int(V['cutover_clip'])
sec_of, voice_of = V['slug_prefix_section'], V['sections']
fails, examined = [], 0
for c in clips:
    n = int(c['n'])
    if n < cut:
        continue
    examined += 1
    slug = c['u'].rsplit('.html', 1)[0]
    pre = slug.split('-')[0]
    sec = sec_of.get(pre)
    if not sec:
        fails.append('clip %d: slug prefix %r has no section in voices.json' % (n, pre))
        continue
    want = voice_of.get(sec)
    if not want:
        fails.append('clip %d: section %r has no voice in voices.json' % (n, sec))
        continue
    got = REC.get(str(n))
    if not got:
        fails.append('clip %d (%s): no recorded voice, cannot tell what it was rendered in' % (n, slug))
    elif got != want:
        fails.append('clip %d (%s): rendered in %s, section %s requires %s' % (n, slug, got, sec, want))
if examined == 0:
    fails.append('examined 0 clips: the check would pass on nothing, refusing')
if fails:
    print('voice match FAILED: examined %d clip(s), %d problem(s)' % (examined, len(fails)))
    for f in fails:
        print('  - ' + f)
    sys.exit(1)
print('voice match ok: examined %d clip(s), every one in its section\'s voice' % examined)
