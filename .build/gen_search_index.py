#!/usr/bin/env python3
"""Split the served search data into a slim index and body-text chunks.

main, 1 Jan 2027 (14:42): idx.js is 1.4 MB, past the size an in-place edit can carry, so
every publish needed the quiet window. Split it into files small enough to edit in place:
  search-index.js    one entry per story, the fields search needs to rank and print
                     (t title, u url, s section, d dek, dt date) — no body text
  search-text-N.js   the body text, keyed by url, a few chunks of about 150 KB each
Nothing is replaced: these arrive under names that were free. idx.js is retired by having no
readers rather than by being overwritten.

usage: gen_search_index.py [--check]
"""
import glob
import json, os, sys
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
CHECK = '--check' in sys.argv
raw = open(SITE + 'idx.js', encoding='utf8').read()
head = 'window.IDX=['
assert raw.startswith(head), 'idx.js does not start with the expected head'
arr, _ = json.JSONDecoder().raw_decode(raw[len(head) - 1:])
LIMIT = 180_000   # bytes per file: well under the 217 KB the edit page carries


def size(x):
    return len(x.encode())


# main, 1 Jan 2027: the index must be current when the build runs, so a story the tree has
# and idx.js does not is added here from its own record rather than waiting for a window.
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
          'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر']
have = {e.get('u') for e in arr}
added = 0
for rec_path in sorted(os.listdir(SITE + '.build/articles')):
    if not rec_path.endswith('.json'):
        continue
    try:
        d = json.load(open(SITE + '.build/articles/' + rec_path, encoding='utf8'))
    except Exception:
        continue
    u = (d.get('slug') or rec_path[:-5]) + '.html'
    if u in have or not os.path.exists(SITE + u):
        continue
    dt = ''
    if d.get('date'):
        y, m, day = d['date'].split('-')
        dt = '%d %s %s' % (int(day), MONTHS[int(m) - 1], y)
    import re as _re
    arr.insert(0, {'t': d.get('title', '').strip(), 'u': u, 's': d.get('section', ''),
                   'd': d.get('dek', '').strip(), 'dt': dt,
                   'x': ' '.join(_re.sub('<[^>]+>', '', p) for p in d.get('body') or [])})
    have.add(u)
    added += 1
if added:
    print('added from records:', added)

slim_groups, cur, cur_n = [], [], 0
text_groups, tcur, tcur_n = [], {}, 0
for e in arr:
    one = json.dumps({k: e[k] for k in ('t', 'u', 's', 'd', 'dt') if k in e}, ensure_ascii=False)
    if cur and cur_n + size(one) > LIMIT:
        slim_groups.append(cur); cur, cur_n = [], 0
    cur.append(one); cur_n += size(one) + 1
    body = e.get('x') or ''
    if body:
        piece = json.dumps(e['u'], ensure_ascii=False) + ':' + json.dumps(body, ensure_ascii=False)
        if tcur and tcur_n + size(piece) > LIMIT:
            text_groups.append(tcur); tcur, tcur_n = {}, 0
        tcur[e['u']] = body; tcur_n += size(piece) + 1
if cur:
    slim_groups.append(cur)
if tcur:
    text_groups.append(tcur)
out = {}
for i, g in enumerate(slim_groups, 1):
    out['search-index-%d.js' % i] = 'window.IDX=(window.IDX||[]).concat([' + ','.join(g) + ']);'
for i, g in enumerate(text_groups, 1):
    out['search-text-%d.js' % i] = ('window.IDXT=window.IDXT||{};Object.assign(window.IDXT,'
                                    + json.dumps(g, ensure_ascii=False) + ');')
entries = len(arr)
chunks = len(text_groups)
for name, text in out.items():
    p = SITE + name
    old = open(p, encoding='utf8').read() if os.path.exists(p) else None
    state = 'same' if old == text else ('would write' if CHECK else 'written')
    if old != text and not CHECK:
        open(p, 'w', encoding='utf8').write(text)
    print('%-22s %8d bytes  %s' % (name, len(text.encode()), state))
print('entries', entries, '| index files', len(slim_groups), '| text files', chunks)

