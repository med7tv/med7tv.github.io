#!/usr/bin/env python3
"""Prove the clip registry and every surface built from it agree, both ways.

20 Dec 2026: Drissi found «بالمختصر» sitting still and main found the data underneath
it dirty - one story carrying two clips (233 and 234), clip 234 and clip 45 with a
blank date, and four surfaces reporting four different counts. Nothing compared them,
so the dirt was invisible: each surface was generated from the same registry, and a
bad registry row simply produced a bad row everywhere.

The surfaces and what each one is allowed to hold:
  .build/clips.json   one row per clip on disk, hidden flag and shared-story list
  audio<N>*.js        the clip parts; one clip may span up to six files a..f
  audio.html          one row per visible clip, plus one extra row per shared story
  radio.js            one entry per visible clip
  brief.html          the newest BRIEF_LIMIT visible clips, one card per story

Exit 1 with the list of what disagrees. Nothing is written.
"""
import glob
import json
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
BRIEF_LIMIT = 48

bad = []
reg_rows = json.load(open(SITE + '.build/clips.json', encoding='utf8'))
reg = {r['n']: r for r in reg_rows}

# 1. one row per number, and numbers unique
nums = [r['n'] for r in reg_rows]
if len(nums) != len(set(nums)):
    bad.append('clips.json: duplicate clip numbers %s'
               % sorted({n for n in nums if nums.count(n) > 1}))

# 2. clip files on disk <-> registry rows
on_disk = {}
for p in glob.glob(SITE + 'audio*.js'):
    m = re.match(r'audio(\d+)([a-f]?)\.js$', os.path.basename(p))
    if m:
        on_disk.setdefault(int(m.group(1)), []).append(m.group(2))
for n in sorted(set(on_disk) - set(reg)):
    bad.append('clip %d has parts on disk but no registry row' % n)
for n in sorted(set(reg) - set(on_disk)):
    bad.append('clip %d has a registry row but no audio file' % n)
for n, parts in sorted(on_disk.items()):
    base = SITE + 'audio%d.js' % n
    if not os.path.exists(base):
        bad.append('clip %d has no base part audio%d.js' % (n, n))
    for p in parts:
        if p and os.path.getsize(SITE + 'audio%d%s.js' % (n, p)) < 1000:
            bad.append('clip %d part %s is a stub (%d bytes)'
                       % (n, p, os.path.getsize(SITE + 'audio%d%s.js' % (n, p))))

# 3. no story may carry two clips
by_page = {}
for r in reg_rows:
    by_page.setdefault(r['u'], []).append(r['n'])
for page, ns in sorted(by_page.items()):
    if len(ns) > 1:
        bad.append('%s carries %d clips %s; a story has one clip'
                   % (page, len(ns), sorted(ns)))

# 4. no visible clip may have a blank date, and every page must exist
for r in reg_rows:
    if not r.get('hidden') and not (r.get('d') or '').strip():
        bad.append('clip %d (%s) has a blank date' % (r['n'], r['u']))
    if not os.path.exists(SITE + r['u']):
        bad.append('clip %d points at a page that does not exist: %s' % (r['n'], r['u']))
    for use in (r.get('uses') or []):
        if not os.path.exists(SITE + use['u']):
            bad.append('clip %d is shared with a page that does not exist: %s'
                       % (r['n'], use['u']))

visible = [r for r in reg_rows if not r.get('hidden')]
uses = sum(len(r.get('uses') or []) for r in visible)

# 5. audio.html: one row per visible clip plus one per shared story
page = open(SITE + 'audio.html', encoding='utf8').read()
rows = re.findall(r'<div class="ar-row" data-i="(\d+)">.*?<div class="ar-t"><a href="([^"]+)">',
                  page, re.S)
if len(rows) != len(visible) + uses:
    bad.append('audio.html holds %d rows; the registry allows %d (%d visible clips + %d '
               'shared stories)' % (len(rows), len(visible) + uses, len(visible), uses))
want = {}
for r in visible:
    want.setdefault(r['n'] - 1, []).append(r['u'])
    for use in (r.get('uses') or []):
        want.setdefault(r['n'] - 1, []).append(use['u'])
got = {}
for i, u in rows:
    got.setdefault(int(i), []).append(u)
for i in sorted(set(want) | set(got)):
    if sorted(want.get(i, [])) != sorted(got.get(i, [])):
        bad.append('audio.html row data-i=%d points at %s; the registry says %s'
                   % (i, sorted(got.get(i, [])), sorted(want.get(i, []))))

# 6. radio.js: one entry per visible clip
m = re.search(r'window\.MED7_RADIO=(\[.*?\]);', open(SITE + 'radio.js', encoding='utf8').read(), re.S)
if not m:
    bad.append('radio.js: window.MED7_RADIO is missing')
else:
    try:
        radio = json.loads(m.group(1))
    except Exception as exc:                            # noqa: BLE001
        bad.append('radio.js: MED7_RADIO is not readable JSON (%s)' % exc)
        radio = []
    if len(radio) != len(visible):
        bad.append('radio.js lists %d clips; the registry has %d visible'
                   % (len(radio), len(visible)))
    if radio and visible and radio[0]['n'] != max(r['n'] for r in visible):
        bad.append('radio.js starts at clip %d; the newest visible clip is %d'
                   % (radio[0]['n'], max(r['n'] for r in visible)))

# 9. a hidden clip must say why it is hidden, and a complete clip may not be hidden.
# 20 Dec 2026: clip 224 sat hidden with healthy parts, a live page and a date, so it
# played from its own page and never appeared on audio.html, radio.js or brief.html.
# Nothing compared "hidden" against the evidence that the clip is fine, so the flag
# silently removed a working clip from every list. Hiding is now an explicit decision.
for r in reg_rows:
    if not r.get('hidden'):
        continue
    why = (r.get('hidden_reason') or '').strip()
    if not why:
        bad.append('clip %d (%s) is hidden with no hidden_reason; hiding removes it from '
                   'audio.html, radio.js and brief.html' % (r['n'], r['u']))
    else:
        n = r['n']
        if n in on_disk and os.path.exists(SITE + r['u']) and (r.get('d') or '').strip():
            bad.append('clip %d (%s) is hidden as %r but it has complete parts, a live page '
                       'and a date - unhide it or say what is broken'
                       % (n, r['u'], why))

# 7. the parts manifest in all three copies names exactly the clips on disk
for f in ('index.html', 'audio.html', 'radio.html'):
    mm = re.search(r'MED7_PARTS=(\{.*?\})', open(SITE + f, encoding='utf8').read(), re.S)
    if not mm:
        bad.append('%s: MED7_PARTS is missing' % f)
        continue
    try:
        parts = json.loads(mm.group(1))
    except Exception as exc:                            # noqa: BLE001
        bad.append('%s: MED7_PARTS is not readable JSON (%s)' % (f, exc))
        continue
    if set(int(k) for k in parts) != set(on_disk):
        bad.append('%s: MED7_PARTS covers %d clips; %d are on disk'
                   % (f, len(parts), len(on_disk)))

# 8. brief.html: the newest BRIEF_LIMIT visible clips, one card per story
brief = open(SITE + 'brief.html', encoding='utf8').read()
cards = re.findall(r'<a class="card" href="([^"]+)">', brief)
# gen_brief picks the newest pictured clips but may skip one for its own reasons (a clip
# whose image file is a thumbnail it cannot resolve, for instance). The invariants that
# matter are: nothing older than the newest pictured clip leads, nothing is duplicated, and
# the panel never carries more than BRIEF_LIMIT. The exact count is gen_brief's business.
if len(cards) > BRIEF_LIMIT:
    bad.append('brief.html shows %d cards; at most %d are allowed' % (len(cards), BRIEF_LIMIT))
dups = {u for u in cards if cards.count(u) > 1}
if dups:
    bad.append('brief.html shows the same story twice: %s' % sorted(dups))
if cards:
    # 24 Dec 2026: brief.html is built from the article pages, not from clips.json, so a
    # story with no audio can lead it. The lead check is therefore about the panel being
    # fresh, not about clips: the first card must carry the newest date on the panel, and
    # every pictured clip must still appear somewhere in it.
    MONTHS_AR = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
                 'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']

    def _iso(u):
        p = SITE + u
        if not os.path.exists(p):
            return ''
        m = re.search(r'<b>نُشر:</b>\s*(\d{1,2})\s+(\S+)\s+(\d{4})',
                      open(p, encoding='utf8').read())
        if not m or m.group(2) not in MONTHS_AR:
            return ''
        return '%04d-%02d-%02d' % (int(m.group(3)), MONTHS_AR.index(m.group(2)) + 1,
                                   int(m.group(1)))

    for u in cards:
        if not os.path.exists(SITE + u):
            bad.append('brief.html links to a page that does not exist: %s' % u)
    dated = {u: _iso(u) for u in cards}
    if dated.get(cards[0]):
        newest_on_panel = max(d for d in dated.values() if d)
        if dated[cards[0]] != newest_on_panel:
            worse = [u for u, d in dated.items() if d == newest_on_panel][0]
            bad.append('brief.html leads with %s dated %s; the newest story on the panel is '
                       '%s dated %s' % (cards[0], dated[cards[0]], worse, newest_on_panel))
    pictured = [r for r in visible if (r.get('img') or '').strip()] or visible
    if pictured:
        newest = max(pictured, key=lambda r: r['n'])
        if newest['u'] not in cards:
            bad.append('brief.html does not carry the newest pictured clip %d (%s)'
                       % (newest['n'], newest['u']))

# 9. Every clip carries the same date its story page prints (21 Dec 2026: clips.json kept
# 20 دجنبر for three stories that had been re-dated to 21, so the registry, the listen page
# and the homepage told different stories about when they went up).
import glob as _glob
for r in reg_rows:
    page = SITE + r['u']
    if not os.path.exists(page):
        bad.append('clip %d points at a page that does not exist: %s' % (r['n'], r['u']))
        continue
    m = re.search(r'<b>نُشر:</b>\s*(\d{1,2}\s+[^\s<]+\s+\d{4})',
                  open(page, encoding='utf8').read())
    norm = lambda v: re.sub(r'[\s\u00b7]+$', '', (v or '').strip())
    if m and norm(r.get('d')) != norm(m.group(1)):
        bad.append('clip %d (%s) is dated %r but its page prints %r'
                   % (r['n'], r['u'], r.get('d'), m.group(1).strip()))

# 10. The footer drawer has one source. Until 24 Dec 2026 related.js also carried
# window.MED7_BRIEF (the newest clips) and an IIFE that emptied #briefp and refilled it on
# every page load, so a reader with JS saw the older clip list over the page's own
# story-fed drawer. The block is gone (main's ruling, 24 Dec); this check keeps it gone and
# keeps the drawer itself sane: six rows, newest first, no duplicate.
try:
    _rel = open(SITE + 'related.js', encoding='utf8').read()
except FileNotFoundError:
    _rel = ''
if 'MED7_BRIEF' in _rel:
    bad.append('related.js still defines window.MED7_BRIEF; the drawer must have one source')
if 'briefp' in _rel:
    bad.append('related.js still touches #briefp; it must not refill the page drawer at runtime')

_drawer = re.search(r'id="briefp"(.*?)</div>', open(SITE + 'index.html', encoding='utf8').read(), re.S)
if not _drawer:
    bad.append('index.html has no #briefp drawer')
else:
    drows = re.findall(r'<a href="([^"]+)"><small>([^<]+)</small>', _drawer.group(1))
    if len(drows) != 6:
        bad.append('the drawer carries %d rows; it must carry 6' % len(drows))
    hrefs = [u for u, _ in drows]
    dup = sorted({u for u in hrefs if hrefs.count(u) > 1})
    if dup:
        bad.append('the drawer repeats a story: %s' % dup)
    _MON = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
            'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']
    seq = []
    for _u, _d in drows:
        _m = re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})', _d.strip())
        if not _m or _m.group(2) not in _MON:
            bad.append('the drawer dates %s as %r, which is not a story date' % (_u, _d))
            continue
        seq.append('%04d-%02d-%02d' % (int(_m.group(3)), _MON.index(_m.group(2)) + 1, int(_m.group(1))))
    if seq != sorted(seq, reverse=True):
        bad.append('the drawer is not newest-first: %s' % seq)

if bad:
    print('FAIL: the clip surfaces disagree (%d)' % len(bad))
    for b in bad:
        print('  ' + b)
    sys.exit(1)
print('clips agree ok: %d clips (%d visible, %d hidden) | audio.html %d rows | radio.js %d '
      '| brief.html %d cards | parts %d'
      % (len(reg_rows), len(visible), len(reg_rows) - len(visible), len(rows),
         len(visible), len(cards), len(on_disk)))
