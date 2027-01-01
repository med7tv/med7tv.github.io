#!/usr/bin/env python3
"""Read the SITE, not the clone: compare what mawja7.com serves against what the repo records.

WHAT A GREEN HERE DOES NOT MEAN (main, 31 Dec 2026, 07:29). This check answers a narrower
question than its name suggests. It compares the SERVED pages against the registries in the
CHECKOUT, so it cannot tell you:
  * whether a registry in the checkout is itself current — if rows.json, picks.json or home.json
    are stale or were never pushed, the served page is compared against a stale record and the
    check can pass while the site is wrong in exactly the way this guard exists to catch;
  * whether the served read came from origin or from a CDN header — a cached copy of an older
    page can match a cached copy of an older registry.
Read "origin: OK" as "the served pages agree with the records in this checkout", nothing more.
Do not report it as "everything on the site is right".

Usage:
    python3 .build/check_origin.py                  # every section, the homepage, all picks boxes
    python3 .build/check_origin.py --page society.html
    python3 .build/check_origin.py --json

Why this exists: every other guard in .build compares the working tree with itself, so a
green means "the clone is consistent" and says nothing about the site. On 25 Dec 2026 a
push carried rows.json but not the three section pages that registry describes, and every
local check stayed green while the served site disagreed with its own registry.

What it compares, both sides read from origin:
  rows    each section page served by the host against .build/rows.json as committed
  picks   each page's «اختيارات التحرير» box against .build/picks.json as committed
  home    index.html's blocks, hero and ticker against .build/home.json as committed

Article title and date are the one local input: a row that the registry does not override
takes them from the article page, and this reads the clone's copy. A row whose article is
missing locally is reported as unverifiable rather than as a mismatch.

Exit 0 when the served site matches the registries, 1 on any disagreement.
"""
import base64
import json
import re
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '.build')
import gen_rows  # row_html — the same function that builds the rows

SITE = 'https://mawja7.com/'
RAW = 'https://raw.githubusercontent.com/med7tv/med7tv.github.io/main/'
API = 'https://api.github.com/repos/med7tv/med7tv.github.io/contents/'
UA = {'User-Agent': 'mawja7-origin-check/1'}

REGISTRIES = ('.build/rows.json', '.build/picks.json', '.build/home.json')


def fetch(url, tries=3):
    last = ''
    for _ in range(tries):
        try:
            r = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(r, timeout=25) as f:
                return f.read().decode('utf8', 'ignore'), None
        except urllib.error.HTTPError as e:
            last = 'HTTP %s' % e.code
            if e.code == 404:
                return None, last
        except Exception as e:  # network, timeout, decode
            last = str(e)
    return None, last


META = {}


def origin_json(path):
    """The committed registry, read through the contents API.

    Not raw.githubusercontent: it serves through a CDN that answers with a copy up to five
    minutes old and ignores a cache-busting query string, so a registry pushed a moment ago
    reads back as the version before it — which is indistinguishable from the fault this
    file exists to find. The API response also carries the commit sha, kept for the header.
    """
    txt, err = fetch(API + path + '?ref=main')
    if txt is None:
        # The anonymous API budget (60 calls an hour, shared with every other agent on this
        # box) runs out; the CDN copy is the fallback. It can be up to five minutes old, so
        # the header says so rather than letting a stale read pass as current.
        txt, raw_err = fetch(RAW + path)
        if txt is None:
            return None, err or raw_err
        META[path] = 'raw (CDN, may be up to 5 min old)'
        return json.loads(txt), None
    try:
        d = json.loads(txt)
        body = base64.b64decode(d['content'])
        META[path] = '%s (%s)' % (d.get('sha', '')[:8], d.get('size', ''))
        return json.loads(body), None
    except Exception as e:
        return None, 'unreadable: %s' % e


_ART = {}


def origin_article(u):
    """Title and date as the served article page carries them, read from origin.

    The clone is deliberately not consulted: a check that reads the clone can pass a clone
    that is behind while the site agrees with it, which is the green light this file exists
    to kill. Cached per run; fetched in parallel by the caller.
    """
    if u in _ART:
        return _ART[u]
    html, err = fetch(SITE + u)
    if html is None:
        _ART[u] = None
        return None
    h1 = re.search(r'<h1>(.*?)</h1>', html, re.S)
    dt = re.search(r'<b>نُشر:</b>\s*([^<·]*)', html)
    _ART[u] = {'title': re.sub(r'<[^>]+>', '', h1.group(1)).strip() if h1 else '',
               'date': dt.group(1).strip() if dt else ''}
    return _ART[u]


def origin_meta(path):
    return META.get(path, '')


# ---- rows -----------------------------------------------------------------------------
ROW_RE = re.compile(r'<a class="row(?: nopic)?" href="[^"]+">.*?</a>', re.S)


def served_rows(html):
    return ROW_RE.findall(html)


def text_of(html, tag):
    m = re.search(r'<%s>(.*?)</%s>' % (tag, tag), html, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def check_rows(reg, served, page, problems, notes):
    spec = reg['sections'].get(page)
    if spec is None:
        return
    order = spec['order'][spec.get('lead', 0):]
    rows = served_rows(served)
    hrefs = [re.search(r'href="([^"]+)"', r).group(1) for r in rows]
    if hrefs != order:
        missing = [u for u in order if u not in hrefs]
        extra = [u for u in hrefs if u not in order]
        if len(hrefs) != len(order):
            problems.append('%s rows: served %d, registry %d%s%s' % (
                page, len(hrefs), len(order),
                ' — missing from the page: ' + ', '.join(missing[:4]) if missing else '',
                ' — on the page, not in the registry: ' + ', '.join(extra[:4]) if extra else ''))
        else:
            i = next(i for i, (a, b) in enumerate(zip(hrefs, order)) if a != b)
            problems.append('%s rows: same count, order differs at row %d — served %s, registry %s'
                            % (page, i + 1, hrefs[i], order[i]))
        if not missing and not extra and len(hrefs) == len(order):
            pass
    # per-row content, in the registry's order
    by_href = {}
    for r in rows:
        by_href[re.search(r'href="([^"]+)"', r).group(1)] = r
    for u in order:
        r = reg['rows'].get('%s|%s' % (page, u))
        if r is None:
            problems.append('%s: registry has %s in the order but no row data for it' % (page, u))
            continue
        got = by_href.get(u)
        if got is None:
            continue  # already reported as a missing row
        a = origin_article(u)
        if a is None and not (r.get('title') and r.get('date')):
            notes.append('%s: %s unverifiable, its article page did not load from origin' % (page, u))
            continue
        want, missing_fields = gen_rows.row_html(u, r)
        if want is None:
            problems.append('%s: %s cannot be filled from the registry (%s)' % (page, u, ','.join(missing_fields)))
            continue
        if got.strip() != want.strip():
            pairs = [('title', text_of(want, 'h3'), text_of(got, 'h3')),
                     ('date', text_of(want, 'small'), text_of(got, 'small')),
                     ('label', text_of(want, 'span'), text_of(got, 'span'))]
            wi = re.search(r'<div class="ph [^"]*">(.*?)<span>', want, re.S)
            gi = re.search(r'<div class="ph [^"]*">(.*?)<span>', got, re.S)
            pairs.append(('image', (wi.group(1) if wi else ''), (gi.group(1) if gi else '')))
            why = ['%s served %r, registry %r' % (k, gv[:60], wv[:60]) for k, wv, gv in pairs if wv != gv]
            problems.append('%s row %s: %s' % (page, u, '; '.join(why) or 'markup differs'))
    # rows per block
    groups = []
    spans = [m for m in re.finditer(r'<a class="row(?: nopic)?" href="[^"]+">.*?</a>', served, re.S)]
    if spans:
        cur = 1
        for a, b in zip(spans, spans[1:]):
            if served[a.end():b.start()].strip() == '':
                cur += 1
            else:
                groups.append(cur)
                cur = 1
        groups.append(cur)
    if groups and groups != spec['groups']:
        problems.append('%s rows per block: served %s, registry %s' % (page, groups, spec['groups']))


# ---- picks ----------------------------------------------------------------------------
PK_RE = re.compile(r'<a class="pk" href="([^"]+)"><b>([^<]*)</b><div><span class="k">([^<]*)</span>(.*?)</div></a>', re.S)


def check_picks(reg, served, page, problems):
    items = reg['picks'].get(page)
    if items is None:
        return
    m = re.search(r'<aside class="mr-box">.*?</aside>', served, re.S)
    if not m:
        problems.append('%s picks: no picks box served' % page)
        return
    got = [(u, n, k, t.strip()) for u, n, k, t in PK_RE.findall(m.group(0))]
    want = [(it['u'], it['n'], it['k'], it['title']) for it in items]
    if got == want:
        return
    if len(got) != len(want):
        problems.append('%s picks: served %d, registry %d — served %s, registry %s'
                        % (page, len(got), len(want),
                           ', '.join(u for u, *_ in got[:3]), ', '.join(u for u, *_ in want[:3])))
        return
    for i, (g, w) in enumerate(zip(got, want)):
        if g != w:
            problems.append('%s picks %d: served %s %r, registry %s %r' % (page, i + 1, g[0], g[3][:50], w[0], w[3][:50]))
            break


# ---- home -----------------------------------------------------------------------------
ITEM_RE = re.compile(r'<a class="(card big|card|row)" href="([^"]+)">(.*?)</a>', re.S)


def home_items(html):
    out = []
    for cls, u, inner in ITEM_RE.findall(html):
        img = re.search(r'<div class="ph [^"]*">\s*(?:<img[^>]*src="([^"]+)")?', inner)
        out.append((cls, u, text_of(inner, 'h3'), text_of(inner, 'small'),
                    img.group(1) if img and img.group(1) else ''))
    return out


def check_home(reg, served, problems):
    # one block per <section class="wrap blk">, cut at its own </section>: the sections that
    # follow («المزيد من الأخبار» and the rest) carry rows of their own and are not this
    # registry's business
    blocks = [b.split('</section>')[0] for b in re.split(r'<section class="wrap blk">', served)[1:]]
    if len(blocks) != len(reg['blocks']):
        problems.append('index.html blocks: served %d, registry %d' % (len(blocks), len(reg['blocks'])))
    for i, (blk, spec) in enumerate(zip(blocks, reg['blocks'])):
        got = home_items(blk)
        want = []
        for it in spec['items']:
            img = ''
            m = re.search(r'src="([^"]+)"', it.get('img') or '')
            if m:
                img = m.group(1)
            want.append((gen_home_cls(it['type']), it['u'], it['title'], it['date'], img))
        if got != want:
            for j, (g, w) in enumerate(zip(got, want)):
                if g != w:
                    problems.append('index.html block %d (%s) item %d: served %s %r, registry %s %r'
                                    % (i, spec.get('name', '')[:20], j + 1, g[1], g[2][:45], w[1], w[2][:45]))
                    break
            else:
                problems.append('index.html block %d (%s): served %d items, registry %d'
                                % (i, spec.get('name', '')[:20], len(got), len(want)))
    # hero slides
    hero = re.search(r'<section class="hero[^"]*" id="hero".*?</section>', served, re.S)
    if hero:
        got = re.findall(r'<a href="([^"]+)"><h1>', hero.group(0))
        want = [l['u'] for l in reg['hero']['layers']]
        if got != want:
            problems.append('index.html hero: served %s, registry %s'
                            % (', '.join(got[:3]) or 'none', ', '.join(want[:3])))
    # ticker
    tick = re.search(r'<div class="tick">.*?</section>', served, re.S)
    if tick and reg.get('ticker'):
        got = re.findall(r'<a href="([^"]+)"', tick.group(0))
        want = [it['u'] for it in reg['ticker']]
        if got != want:
            if len(got) != len(want):
                problems.append('index.html ticker: served %d, registry %d' % (len(got), len(want)))
            else:
                i = next(i for i, (g, w) in enumerate(zip(got, want)) if g != w)
                problems.append('index.html ticker item %d: served %s, registry %s' % (i + 1, got[i], want[i]))


def gen_home_cls(t):
    return {'big': 'card big', 'card': 'card', 'row': 'row'}.get(t, t)


def main():
    # --registry DIR reads the registries from DIR/.build instead of from origin. It exists to
    # prove the check: doctor a copy of a registry, point this at it, and watch the check fail.
    reg_dir = None
    if '--registry' in sys.argv:
        reg_dir = sys.argv[sys.argv.index('--registry') + 1]
    only = None
    if '--page' in sys.argv:
        only = sys.argv[sys.argv.index('--page') + 1]
    as_json = '--json' in sys.argv

    if reg_dir:
        import os
        import rows_registry as _rr
        rows = _rr.load()
        picks = json.load(open(os.path.join(reg_dir, '.build/picks.json'), encoding='utf8'))
        home = json.load(open(os.path.join(reg_dir, '.build/home.json'), encoding='utf8'))
        for k in ('rows.json', 'picks.json', 'home.json'):
            META['.build/' + k] = 'local ' + reg_dir
        err1 = err2 = err3 = None
    else:
        # main, 1 Jan 2027 (19:04): rows are one file per section page now, so this guard reads
        # the nine the way the readers do instead of one registry that had to be replaced.
        rows, err1 = None, None
        _parts, _errs = [], []
        for _pg in ('tangier', 'politics', 'economy', 'sports', 'culture', 'world',
                    'society', 'health', 'tech'):
            _d, _e = origin_json('rows-%s.json' % _pg)
            if _d is None:
                _errs.append(_e)
            else:
                _parts.append(_d)
        if _parts:
            rows = {'sections': {}, 'rows': {}}
            for _d in _parts:
                rows['sections'].update(_d.get('sections') or {})
                rows['rows'].update(_d.get('rows') or {})
        err1 = _errs[0] if _errs else None
        picks, err2 = origin_json('.build/picks.json')
        home, err3 = origin_json('.build/home.json')
    missing = [n for n, v in (('rows.json', rows), ('picks.json', picks), ('home.json', home)) if v is None]
    if missing:
        print('origin: FAILED, could not read %s from the repository (%s)'
              % (', '.join(missing), err1 or err2 or err3))
        return 1

    pages = sorted(rows['sections'])
    if only:
        pages = [only]
    need = sorted(set(pages) | set(picks['picks']) | {'index.html'})
    fetched = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for page, (html, err) in zip(need, pool.map(lambda p: fetch(SITE + p), need)):
            fetched[page] = (html, err)

    # every row's article page, from origin, in parallel: title and date are the one fact
    # the registry may leave to the page, and it must come from origin like everything else
    want_articles = set()
    for page in pages:
        spec = rows['sections'].get(page) or {}
        for u in spec.get('order', [])[spec.get('lead', 0):]:
            r = rows['rows'].get('%s|%s' % (page, u)) or {}
            if not (r.get('title') and r.get('date')):
                want_articles.add(u)
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(origin_article, sorted(want_articles)))

    problems, notes = [], []
    for page in pages:
        html, err = fetched[page]
        if html is None:
            problems.append('%s: served %s' % (page, err))
            continue
        check_rows(rows, html, page, problems, notes)
    for page in sorted(picks['picks']):
        html, err = fetched[page]
        if html is None:
            if not any(p.startswith(page + ':') for p in problems):
                problems.append('%s: served %s' % (page, err))
            continue
        check_picks(picks, html, page, problems)
    if not only:
        html, err = fetched['index.html']
        if html is None:
            problems.append('index.html: served %s' % err)
        else:
            check_home(home, html, problems)

    if as_json:
        print(json.dumps({'ok': not problems, 'problems': problems, 'notes': notes,
                          'checked': {'section_pages': len(pages), 'picks_boxes': len(picks['picks']),
                                      'home_blocks': len(home['blocks'])}}, ensure_ascii=False))
        return 1 if problems else 0

    print('origin registries: rows.json %s, picks.json %s, home.json %s'
          % (origin_meta('.build/rows.json'), origin_meta('.build/picks.json'), origin_meta('.build/home.json')))
    for p in problems:
        print('FAIL', p)
    if notes:
        print('note %d row(s) unverifiable against the clone (no local article page); first: %s'
              % (len(notes), notes[0]))
    if problems:
        print('origin: FAILED, %d disagreement(s) between the served site and the registries' % len(problems))
        return 1
    print('origin: OK, the served site matches the registries — %d section page(s), %d picks box(es), %d home block(s)'
          % (len(pages), len(picks['picks']), len(home['blocks'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
