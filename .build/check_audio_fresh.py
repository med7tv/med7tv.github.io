#!/usr/bin/env python3
"""Fail when the listened-news section has stopped renewing.

Drissi found it himself on 20 Dec 2026: «بالمختصر» was sitting still. The section is
fed only by clips, and a clip is an mp3 that comes from outside the build. When the
mp3 stops arriving, build_article takes its clip-less path, publishes the story with
data-au="0" and no listen row, and every check passes: the page is right, the audio
map is right, the audio section is simply not growing. Nothing compared the newest
clip with the newest story, so the freeze went unnoticed for three days (last clip
234, 17 Dec 07:15; 31 stories published after it).

This compares the two. The newest clip's page gives the date the audio section last
renewed; every article dated after it is a story that has no clip. Exit 1 with the
list when there are more of them than --max-gap allows (default 0), so the freeze
surfaces the same hour it starts.

  python3 .build/check_audio_fresh.py            # strict: any newer story fails
  python3 .build/check_audio_fresh.py --warn     # print the gap, exit 0 (build preflight)
  python3 .build/check_audio_fresh.py --max-gap 2

Nothing is written.
"""
import glob
import json
import os
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
WARN = '--warn' in sys.argv
MAX_GAP = 0
if '--max-gap' in sys.argv:
    MAX_GAP = int(sys.argv[sys.argv.index('--max-gap') + 1])


def article_for(page):
    """The data file behind a page name, or None."""
    f = SITE + '.build/articles/' + page[:-5] + '.json'
    if not os.path.exists(f):
        return None
    try:
        return json.load(open(f, encoding='utf8'))
    except Exception:                                  # noqa: BLE001
        return None


clips = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
if not clips:
    print('FAIL: clips.json is empty; the listen page has nothing to play')
    sys.exit(1)
newest = max(clips, key=lambda r: r['n'])
newest_page = newest.get('u') or ''
newest_date = ''
d = article_for(newest_page) if newest_page else None
if d:
    newest_date = d.get('date') or ''
if not newest_date:
    # fall back to the date the clip row itself carries, as ISO if it was written that way
    newest_date = (newest.get('date') or '')[:10]

newer = []
for f in sorted(glob.glob(SITE + '.build/articles/*.json')):
    try:
        a = json.load(open(f, encoding='utf8'))
    except Exception:                                  # noqa: BLE001
        continue
    when = (a.get('date') or '')[:10]
    if not when or not newest_date:
        continue
    if when > newest_date:
        newer.append((when, a.get('slug') or os.path.basename(f)[:-5], a.get('section') or ''))

newer.sort()
print('newest clip   %d on %s (%s)' % (newest['n'], newest_page, newest_date))
print('stories newer %d' % len(newer))

if not newer:
    print('audio fresh ok: the listen page is on the newest story')
    sys.exit(0)

for when, slug, sec in newer:
    print('  no clip  %s  %s  %s' % (when, slug, sec))

if len(newer) <= MAX_GAP:
    print('audio fresh ok within --max-gap %d' % MAX_GAP)
    sys.exit(0)

msg = ('STALE: the listen page has not renewed since clip %d (%s); %d stor%s published '
       'after it carry no audio. Each one needs its mp3 as clip%d.mp3 ... clip%d.mp3 and a '
       'rebuild with --clip, or the section stays frozen.'
       % (newest['n'], newest_date, len(newer), 'y' if len(newer) == 1 else 'ies',
          newest['n'] + 1, newest['n'] + len(newer)))
if WARN:
    print('WARN (not fatal here): ' + msg)
    sys.exit(0)
print(msg)
sys.exit(1)
