#!/usr/bin/env python3
"""Find the stories that have narration but no clip, newest first.

The voice step is not ours: an MP3 arrives from the main agent, and this side does
everything after it. This lists what is waiting and, with --from DIR, rebuilds every
story whose MP3 is sitting in DIR named <slug>.mp3 (or clipNNN-<slug>.mp3).

    python3 .build/clip_gaps.py                 # list the gaps
    python3 .build/clip_gaps.py --from /downloads   # rebuild the ones that have audio

Nothing is uploaded here; it only rebuilds the pages locally so they can be reviewed
and pushed.
"""
import glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
SRC = sys.argv[sys.argv.index('--from') + 1] if '--from' in sys.argv else None
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
          'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']

clips = {c['u'] for c in json.load(open(HERE + '/clips.json', encoding='utf8'))}
gaps = []
for f in sorted(glob.glob(HERE + '/articles/*.json')):
    d = json.load(open(f, encoding='utf8'))
    u = d['slug'] + '.html'
    if u in clips:
        continue
    n = (d.get('narration') or '').strip()
    if not n:
        continue
    gaps.append({'slug': d['slug'], 'u': u, 'date': d.get('published', ''),
                 'title': d.get('title', ''), 'words': len(n.split())})

gaps.sort(key=lambda g: (g['date'], g['words']), reverse=True)
print('stories with narration and no clip: %d' % len(gaps))
for g in gaps:
    print('  %s  %4d words  %s' % (g['date'] or '----------', g['words'], g['slug']))

if SRC is None:
    sys.exit(0)

done = 0
for g in gaps:
    hits = glob.glob(os.path.join(SRC, 'clip*%s.mp3' % g['slug'])) or \
           glob.glob(os.path.join(SRC, '%s.mp3' % g['slug']))
    if not hits:
        continue
    mp3 = sorted(hits)[0]
    print('rebuilding %s with %s' % (g['slug'], os.path.basename(mp3)))
    r = subprocess.run([sys.executable, HERE + '/rebuild_with_clip.py', g['slug'], '--clip', mp3],
                       cwd=SITE)
    if r.returncode == 0:
        done += 1
    else:
        print('FAILED: %s' % g['slug'])
print('rebuilt %d story(ies)' % done)
