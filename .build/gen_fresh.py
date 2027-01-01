#!/usr/bin/env python3
"""Keep the site's leads and lists on the newest story, in every section, automatically.

Usage:
    python3 .build/gen_fresh.py            # rewrite what is stale
    python3 .build/gen_fresh.py --check    # report what is stale, change nothing

The single source is the section order in .build/rows.json (the publisher inserts each new
article at the top of its section) plus the article pages themselves for title and date.
From that this script derives, so nobody has to remember to move them by hand:

  * the order of every section page's rows, newest first;
  * the lead (``a.sfeat``) at the top of every section page;
  * the homepage section blocks, hero, ticker, headline strip and brief cards;
  * the «اختيارات التحرير» box, five stories from the other sections, newest first.

It writes the registries and then runs gen_rows.py, gen_home.py and gen_picks.py, so one
command leaves every page consistent. A story that cannot be filled stops the build instead
of leaving a blank on the page.
"""
import rows_registry
import glob
import json
import os
import html
import re

import alts
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
CHECK = '--check' in sys.argv
# main, 24 Dec: the ticker is renewed by every run, like every other surface. It used to be
# kept unless the run asked for --ticker, which meant an ordinary publish left it behind and
# the column drifted back to 18 and 19 December while the articles were current. --no-ticker
# keeps the old behaviour for a run that has to leave the band exactly as it is.
KEEP_TICKER = '--no-ticker' in sys.argv
# how many rows the scrolling «آخر الأخبار» band may carry
TICKER_MAX = 24

ART = re.compile(r'^(tan|pol|eco|sport|cul|world|health|soc|tech|live)-')
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6, 'يوليوز': 7,
          'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}
SECTION_NAME = {'tangier.html': 'طنجة', 'politics.html': 'سياسة', 'economy.html': 'اقتصاد',
                'sports.html': 'رياضة', 'culture.html': 'ثقافة وفن', 'world.html': 'حول العالم',
                'society.html': 'مجتمع', 'health.html': 'صحة', 'tech.html': 'علوم وتكنولوجيا'}


def adate(s):
    m = re.search(r'(\d{1,2})\s+(\S+)\s+(\d{4})', s or '')
    return (int(m.group(3)), MONTHS.get(m.group(2), 0), int(m.group(1))) if m else (0, 0, 0)


def rd(f):
    return open(SITE + f, encoding='utf8').read()


def wr(f, s):
    open(SITE + f, 'w', encoding='utf8').write(s)



def whole_aspect(u):
    """The aspect ratio a whole-frame picture wants, from its own data file."""
    p = SITE + '.build/articles/' + u.replace('.html', '.json')
    if not os.path.exists(p):
        return ''
    try:
        d = json.load(open(p, encoding='utf8'))
    except ValueError:
        return ''
    return d.get('aspect', '') if d.get('fit') == 'full' else ''


def whole_trending(u):
    """True when the story's own data file carries "trending": true."""
    f = SITE + '.build/articles/' + u[:-5] + '.json'
    if not os.path.exists(f):
        return False
    try:
        return json.load(open(f, encoding='utf8')).get('trending') is True
    except Exception:                                   # noqa: BLE001
        return False


def articles():
    """Every published article, read from its own page."""
    out = {}
    for f in sorted(glob.glob(SITE + '*.html')):
        u = os.path.basename(f)
        s = open(f, encoding='utf8').read()
        # an article page is the one that carries a publication date, whatever its file name
        if '<b>نُشر:</b>' not in s:
            continue
        d = re.search(r'<b>نُشر:</b>\s*([^<·]*)', s)
        t = re.search(r'<h1>(.*?)</h1>', s, re.S)
        c = re.search(r'<span class="chip">([^<]*)</span>', s)
        dk = re.search(r'<meta name="description" content="([^"]*)"', s)
        og = re.search(r'<meta property="og:image" content="([^"]*)"', s)
        out[u] = {'u': u,
                  'date': d.group(1).strip() if d else '',
                  'dt': adate(d.group(1)) if d else (0, 0, 0),
                  'title': re.sub(r'<[^>]+>', '', t.group(1)).strip() if t else u,
                  'chip': c.group(1).strip() if c else '',
                  'dek': dk.group(1).strip() if dk else '',
                  # a story with no picture previews with the site's own icon; that icon
                  # is not a picture of the story and never fills a picture surface
                  'img': og.group(1).strip() if og and 'icon-512' not in og.group(1) else '',
                  # a story whose figure is shown whole (fit: full) must not be cover-cropped
                  # anywhere else either: the hero and the cards carry the same rule.
                  # the data file is the authority (main, 19 Dec): a page whose markup no
                  # longer spells the whole-frame style out still declares fit: full there.
                  'whole': ('object-fit:contain' in s
                            or 'position:static;width:100%;height:auto' in s
                            or bool(whole_aspect(u))),
                  'ar': whole_aspect(u),
                  # Drissi, 20 Dec 2026: the desk marks the day's most-shared item and
                  # that story takes the lead regardless of section recency.
                  'trending': bool(whole_trending(u))}
    return out


def clips():
    """Page -> clip. A clip may back several stories, so every use is its own entry: each
    story keeps its own play button (main, 17 Dec 2026)."""
    out = {}
    for r in json.load(open(SITE + '.build/clips.json', encoding='utf8')):
        out[r['u']] = r
        for use in (r.get('uses') or []):
            out[use['u']] = {'n': r['n'], 'img': use.get('img') or r['img'],
                             'u': use['u'], 't': use.get('t') or r['t']}
    return out


def newest_first(order, arts, cl):
    """Sort one section's order newest first. Ties keep the order the publisher chose.

    Whether a story has a clip must never move it on the page (main, 17 Dec 2026): a clip is
    decoration, and a story that sits at zero audio would otherwise slide off the front page
    the moment its neighbours got one. The clip number used to be a tiebreak here; it is not.
    """
    pos = {u: i for i, u in enumerate(order)}
    return sorted(order, key=lambda u: (tuple(-x for x in arts[u]['dt']), pos[u]))


def fix_img(img, u, arts):
    """Cards never letterbox: Drissi, 21 Dec 2026 (22:23).

    Until tonight a whole-frame picture kept object-fit:contain on every card, which left a
    flat panel either side whenever the card's shape was not the picture's. A card now always
    covers its frame; the article's own figure is where a picture may be shown whole.
    """
    if not img:
        return img
    return img.replace(' style="object-fit:contain"', '')


def card_thumb(url, kind='t'):
    """A card asks for the 400px variant that sits beside the full file (image pass 2)."""
    host = 'https://mawja7.com/'
    if not url.startswith(host):
        return url
    rel = url[len(host):].split('?')[0]
    if not rel.lower().endswith('.jpg'):
        return url
    cand = host + re.sub(r'\.jpg$', kind + '.jpg', rel)
    return cand if os.path.exists(SITE + cand[len(host):]) else url


def card_img(u, a):
    """A story's card image, carrying the story's own alt text."""
    return '<img src="%s" alt="%s" loading="lazy">' % (
        card_thumb(a['img']), html.escape(alts.alt_for(u) or a['title'], quote=True))


def item(cls, u, arts, row, kind):
    """One homepage card or row, filled from the row registry and the article page."""
    a = arts[u]
    base = (row.get('cls') or '').replace(' th', '').strip()
    return {'type': kind, 'u': u,
            'wrap': kind == 'row',
            'cls': base + (' th' if kind == 'row' else ' '),
            'img': fix_img(row.get('img') or card_img(u, a), u, arts),
            'label': row.get('k') or row.get('chip') or a['chip'],
            'k': row.get('k') or row.get('chip') or a['chip'],
            'title': a['title'],
            'date': a['date'],
            'dek': row.get('dek') or a['dek'] if kind == 'row' else ''}



def row_of(u, reg, arts):
    """The row registry entry for an article, from whichever section lists it."""
    for key, r in reg['rows'].items():
        if key.split('|', 1)[1] == u:
            return r
    a = arts[u]
    return {'img': fix_img(card_img(u, a), u, arts),
            'dek': a['dek'], 'k': a['chip'], 'cls': 'c-society th'}


def row_markup(u, reg, arts):
    """One `.row` card: the shape the homepage's «المزيد من الأخبار» list uses."""
    r = row_of(u, reg, arts)
    a = arts[u]
    base = (r.get('cls') or '').replace(' th', '').strip() or 'c-society'
    label = r.get('k') or r.get('chip') or a['chip']
    return ('<a class="row" href="%s"><div class="ph %s th">%s<span>%s</span></div>'
            '<div><span class="k">%s</span><h3>%s</h3><small>%s</small></div></a>'
            % (u, base, fix_img(r.get('img') or '', u, arts), label, label, a['title'],
               a['date']))


def featured_markup(u, rel, reg, arts):
    """The `.wrap feat` module: one big story and two related headlines."""
    r = row_of(u, reg, arts)
    a = arts[u]
    base = (r.get('cls') or '').replace(' th', '').strip() or 'c-society'
    label = r.get('k') or r.get('chip') or a['chip']
    rel_html = ''.join('<a href="%s">%s</a>' % (x, arts[x]['title']) for x in rel)
    # 24 Dec 2026 (main, 19:53): the feat card is the widest card on the homepage and it
    # was drawing the 400px thumbnail in a 557px slot. It asks for the 800px variant now.
    feat_img = r.get('img') or ''
    m_src = re.search(r'src="([^"]+)"', feat_img)
    if m_src:
        feat_img = feat_img.replace(
            m_src.group(1), card_thumb(re.sub(r'[tb]\.jpg$', '.jpg', m_src.group(1)), 'b'))
    return ('<section class="wrap feat"><a class="fi" href="%s"><div class="ph %s big">%s'
            '<span>%s</span></div></a><div><span class="k">%s</span><a href="%s"><h2>%s</h2></a>'
            '<div class="frel">%s</div></div></section>'
            % (u, base, fix_img(feat_img, u, arts), label, label, u, a['title'],
               rel_html))


def more_markup(us, reg, arts):
    """The `.wrap late` module: the next stories after the ones already on the page."""
    rows = ''.join(row_markup(u, reg, arts) for u in us)
    half = (len(us) + 1) // 2
    first = ''.join(row_markup(u, reg, arts) for u in us[:half])
    second = ''.join(row_markup(u, reg, arts) for u in us[half:])
    return ('<section class="wrap late"><div class="stt sm"><h2>المزيد من الأخبار</h2></div>'
            '<div class="two"><div>%s</div><div>%s</div></div></section>' % (first, second))

def main():
    reg = rows_registry.load()
    home = json.load(open(SITE + '.build/home.json', encoding='utf8'))
    picks = json.load(open(SITE + '.build/picks.json', encoding='utf8'))
    arts, cl = articles(), clips()
    problems, changes = [], []

    # ---- 0. a row that shows a different date from its article is out of date:
    # the article page is the truth for the publication date, and a row carrying an
    # older one sorts as if the story were older than it is
    for key, r in reg['rows'].items():
        u = key.split('|', 1)[1]
        if u not in arts:
            continue
        if not r.get('date'):
            continue          # no override: the row shows the article's own date
        day = re.match(r'\d{1,2}\s+\S+\s+\d{4}', arts[u]['date'])
        day = day.group(0) if day else arts[u]['date']
        if r['date'] != day:
            changes.append('row date %s: %s -> %s' % (u, r['date'], day))
            r['date'] = day

    # ---- 1. every section page lists its rows newest first
    for page, spec in reg['sections'].items():
        fresh = newest_first(spec['order'], arts, cl)
        if fresh != spec['order']:
            changes.append('%s: rows reordered newest first (%s now on top)' % (page, fresh[0]))
            spec['order'] = fresh
        # the lead repeats the first story, so the row list starts after it
        if spec.get('lead') != 1:
            spec['lead'] = 1
            changes.append('%s: the lead no longer repeats as the first row' % page)
        want = len(spec['order']) - 1
        while sum(spec['groups']) > want and spec['groups'][0] > 1:
            spec['groups'][0] -= 1
        while sum(spec['groups']) < want:
            spec['groups'][-1] += 1

    # ---- 2. the homepage section blocks follow each section's newest row
    for b in home['blocks']:
        page = b.get('sec')
        if not page or page not in reg['sections']:
            continue
        order = reg['sections'][page]['order']
        if len(order) < len(b['items']):
            problems.append('%s: block wants %d items, section has %d'
                            % (page, len(b['items']), len(order)))
            continue
        # the block cards are picture cards, so a story with no picture is passed over and
        # the block keeps its size (a picture-less story lives in the ticker, the strip,
        # the section rows and the brief) - 17 Dec 2026
        pictured = [u for u in order if arts[u]['img']]
        if len(pictured) < len(b['items']):
            problems.append('%s: block wants %d pictured items, section has %d'
                            % (page, len(b['items']), len(pictured)))
            continue
        want = []
        for i, old in enumerate(b['items']):
            u = pictured[i]
            r = reg['rows'].get('%s|%s' % (page, u))
            if r is None:
                problems.append('%s: %s has no row data' % (page, u))
                want = None
                break
            want.append(item(None, u, arts, r, old['type']))
        if want is None:
            continue
        if want != b['items']:
            changes.append('homepage block %s: lead now %s (%s)'
                           % (b['name'], want[0]['u'], want[0]['date']))
            b['items'] = want

    # ---- 3. the whole site, newest first, for the hero, the strips and the picks
    # newest first; ties follow the order the publisher put the stories up in (published.html),
    # never the clip number. A story at zero audio must not slide off the front page because
    # its neighbours have clips (main, 17 Dec 2026).
    _pub = {}
    if os.path.exists(SITE + 'published.html'):
        for _i, _u in enumerate(re.findall(r'class="pubrow".*?href="([^"]+\.html)"',
                                           rd('published.html'), re.S)):
            _pub.setdefault(_u, _i)
    all_order = sorted(arts, key=lambda u: (tuple(-x for x in arts[u]['dt']),
                                            _pub.get(u, 10 ** 6), u))
    with_clip = [u for u in all_order if u in cl]

    # the hero, the headline list under it, the circles and the related cards are picture
    # surfaces: a story with no picture cannot fill one, so they take the newest stories
    # that have a picture. The ticker, the cards and the rows carry the picture-less story.
    pictured = [u for u in all_order if arts[u]['img']]
    # the desk's trending pick takes the lead even when a newer story exists
    trend = [u for u in pictured if arts[u].get('trending')]
    if trend:
        pictured = trend + [u for u in pictured if u not in trend]

    if 'hero' in home:
        layers = []
        # Drissi, 22 Dec 2026 (23:31, by voice, via main): the hero slider must move on its
        # own again. Five slides, in the order the newest pictured stories already sit in,
        # and the list under the hero carries the same five so the story on screen is marked.
        # A whole-frame lead (the King's official photo) stays a single clean slide.
        n = 1 if (pictured and arts[pictured[0]].get('whole')) else 5
        for i, u in enumerate(pictured[:n]):
            a = arts[u]
            layers.append({'on': i == 0, 'img': a['img'], 'u': u, 'title': a['title'],
                           'whole': a.get('whole', False), 'ar': a.get('ar', ''),
                           'k': a.get('chip', ''), 'd': a.get('date', '')})
        if layers != home['hero']['layers']:
            changes.append('hero: %d slides, lead now %s (%s)'
                           % (len(layers), layers[0]['u'], arts[layers[0]['u']]['date']))
            home['hero']['layers'] = layers
        # the hero's colour band follows the story now in it
        sec_cls = None
        for p, spec in reg['sections'].items():
            r = reg['rows'].get('%s|%s' % (p, layers[0]['u']))
            if r and r.get('cls'):
                sec_cls = r['cls'].replace(' th', '').strip()
                break
        if sec_cls and home['hero'].get('cls') != 'hero ' + sec_cls:
            changes.append('hero: colour band now %s' % sec_cls)
            home['hero']['cls'] = 'hero ' + sec_cls

    for key in ('tline', 'ticker'):
        if key not in home:
            continue
        # the ticker is the publisher's curated strip, left alone unless --ticker; the list
        # under the hero is the slider's own progress list and always follows the slides
        if key == 'ticker' and KEEP_TICKER:
            continue
        order = pictured if key == 'tline' else all_order
        if key == 'tline':
            # the strip under the hero is the slider's own list, in the slider's order, so the
            # story on screen is the one marked blue (22 Dec 2026). It is also the slider's
            # progress indicator: the page's script marks the item by slide number.
            order = [l['u'] for l in (home.get('hero') or {}).get('layers', [])]
            home['tline'] = [{'u': u, 'date': arts[u]['date'], 'title': arts[u]['title']}
                             for u in order if u in arts]
            continue
        # main, 24 Dec: the band scrolls horizontally through every row it is given, so a
        # 92-row list cycled 17-19 December past a reader while the articles were current.
        keep = len(home[key]) if key != 'ticker' else min(len(home[key]), TICKER_MAX)
        # main, 23 Dec 08:05: the strip is a news band and must read newest-first. It used to
        # take the first `keep` stories in insertion order, which left the newest day at the
        # tail (19 rows of 22 دجنبر, then today's stories at the end). Sort by date, then keep
        # the same number of rows so the band's height does not change.
        order = sorted(order, key=lambda u: (arts[u]['dt'], arts[u]['u']), reverse=True)
        chosen = list(order[:keep])
        if key == 'ticker':
            # The ticker is the only surface a story with no picture and no clip can reach.
            # Every story of the newest day has to be visible somewhere on the homepage, so
            # the band also carries any of them that no other surface shows (main, 17 Dec).
            newest_day = max((arts[u]['dt'] for u in all_order), default=None)
            shown = set()
            for lay in (home.get('hero') or {}).get('layers', []):
                shown.add(lay.get('u'))
            for it in (home.get('tline') or []) + (home.get('stories') or []):
                shown.add(it.get('u'))
            for b in home.get('blocks', []):
                for it in b.get('items', []):
                    shown.add(it.get('u'))
            for u in all_order:
                if arts[u]['dt'] == newest_day and u not in shown and u not in chosen:
                    chosen.append(u)
        want = [{'u': u, 'date': arts[u]['date'], 'title': arts[u]['title']} for u in chosen]
        if want != home[key]:
            changes.append('%s: now starts with %s' % (key, want[0]['u']))
            home[key] = want

    if 'stories' in home:
        want = []
        for u in with_clip[:len(home['stories'])]:
            c = cl[u]
            a = arts[u]
            want.append({'cls': c['img'] and c.get('cls', '') or c.get('cls', ''),
                         'u': u, 'au': str(c['n']), 'img': c['img'],
                         'k': arts[u]['chip'], 'title': c['t']})
        # the story card's section class comes from the article's own chip
        cls_by_name = {}
        for p, spec in reg['sections'].items():
            for u in spec['order']:
                r = reg['rows'].get('%s|%s' % (p, u))
                if r and r.get('cls'):
                    cls_by_name[u] = r['cls'].replace(' th', '').strip()
        for w in want:
            w['cls'] = cls_by_name.get(w['u']) or ('c-' + (arts[w['u']]['chip'] or 'society'))
        # 24 Dec 2026 (main, 19:53): the first brief card is the wide feat card, drawn at
        # 557px, and it was drawing the 400px thumbnail. It asks for the 800px variant now.
        if want:
            m_src = re.search(r'src="([^"]+)"', want[0]['img'] or '')
            if m_src:
                want[0]['img'] = want[0]['img'].replace(
                    m_src.group(1),
                    card_thumb(re.sub(r'[tb]\.jpg$', '.jpg', m_src.group(1)), 'b'))
        if want != home['stories']:
            changes.append('brief cards: now start with %s' % want[0]['u'])
            home['stories'] = want

    # ---- 4. the editor's picks box: five newest stories from the other sections
    for page, items in picks['picks'].items():
        own = set(reg['sections'].get(page, {}).get('order', []))
        pool = [u for u in all_order if u not in own][:len(items)]
        if len(pool) < len(items):
            problems.append('%s: not enough stories for %d picks' % (page, len(items)))
            continue
        want = [{'u': u, 'n': str(i + 1),
                 'k': arts[u]['chip'] or SECTION_NAME.get(page, ''),
                 'title': arts[u]['title']} for i, u in enumerate(pool)]
        if want != items:
            changes.append('%s: picks now %s' % (page, ', '.join(w['u'] for w in want)))
            picks['picks'][page] = want

    # ---- 5. the lead at the top of every section page
    leads = {}
    for page, spec in reg['sections'].items():
        u = spec['order'][0]
        r = reg['rows'].get('%s|%s' % (page, u))
        if r is None:
            problems.append('%s: lead %s has no row data' % (page, u))
            continue
        base = (r.get('cls') or '').replace(' th', '').strip()
        label = r.get('k') or r.get('chip') or arts[u]['chip']
        if r.get('img'):
            # 24 Dec 2026 (main, 19:53): a section lead is a hero-sized slot on a live page,
            # so its file must be at least 1200 on the long edge. The 800px b-variant this
            # used to ask for failed that rule on seven sections; the lead now takes the
            # full-size file the article already serves.
            lead_src = r.get('img')
            m_src = re.search(r'src="([^"]+)"', lead_src)
            if m_src:
                full = re.sub(r'[tb]\.jpg$', '.jpg', m_src.group(1))
                lead_src = lead_src.replace(m_src.group(1), full)
            leads[page] = ('<a class="sfeat" href="%s"><div class="ph %s big">%s<span>%s</span></div>'
                           '<div><h2>%s</h2><small>%s</small></div></a>'
                           % (u, base, fix_img(lead_src, u, arts), label,
                              arts[u]['title'], arts[u]['date']))
        else:
            # a lead with no picture: the words, the section label above them, a rule that
            # says it is a card, never an empty picture panel
            leads[page] = ('<a class="sfeat nopic" href="%s"><div><span class="k">%s</span>'
                           '<h2>%s</h2><small>%s</small></div></a>'
                           % (u, label, arts[u]['title'], arts[u]['date']))


    # ---- 6. the featured story and «المزيد من الأخبار» follow the newest stories too
    page_html = rd('index.html')
    on_page = {u for spec in reg['sections'].values() for u in spec['order']}
    shown = set()
    for b in home['blocks']:
        shown |= {it['u'] for it in b['items']}
    shown |= {l['u'] for l in home.get('hero', {}).get('layers', [])}
    # the featured card and the more-news cards are picture cards too: a story with no
    # picture never takes one of those slots (17 Dec 2026)
    # 24 Dec 2026 (main, 21:15): the old test excluded every hero slide AND every block item,
    # which excluded the whole day's pictured output and landed the feature on a 23 December
    # story. The rule is what he wants: the newest pictured story that is not the story the
    # hero is showing. That is the first slide, the one on screen, not the other four and not
    # the section blocks.
    first_slide = ((home.get('hero') or {}).get('layers') or [{}])[0].get('u')
    pool = [u for u in all_order if arts[u]['img'] and u != first_slide]
    rest = [u for u in pool if u not in shown]

    if '<section class="wrap feat">' in page_html and len(pool) >= 3:
        new_feat = featured_markup(pool[0], pool[1:3], reg, arts)
        m = re.search(r'<section class="wrap feat">.*?</section>', page_html, re.S)
        if m.group(0) != new_feat:
            changes.append('featured story: %s (%s)' % (pool[0], arts[pool[0]]['date']))
            page_html = page_html[:m.start()] + new_feat + page_html[m.end():]

    if '<section class="wrap late">' in page_html:
        m = re.search(r'<section class="wrap late">.*?</section>', page_html, re.S)
        want = [u for u in pool if u != pool[0]][3:13]
        if len(want) == 10:
            new_more = more_markup(want, reg, arts)
            if m.group(0) != new_more:
                changes.append('more news: %s .. %s' % (want[0], want[-1]))
                page_html = page_html[:m.start()] + new_more + page_html[m.end():]
        else:
            problems.append('not enough stories for the more-news list')

    if problems:
        for p in problems:
            print('FAIL', p)
        return 1

    if CHECK:
        stale = list(changes)
        for page, html in leads.items():
            s = rd(page)
            m = re.search(r'<a class="sfeat(?: nopic)?" href="[^"]+">.*?</a>', s, re.S)
            if not m:
                stale.append('%s: no lead block' % page)
            elif m.group(0) != html:
                stale.append('%s: lead is not the newest story' % page)
        for c in stale:
            print('STALE', c)
        if stale:
            print('%d thing(s) would change; run gen_fresh.py to renew them' % len(stale))
            return 1
        print('leads and lists follow the newest story everywhere')
        return 0

    # The «آخر تحديث» line is part of the page, so the comparison is against the stamped
    # page: comparing the raw build to a file that already carries the line would never
    # differ, and the line would never be written (26 Dec).
    import stamp
    stamped = stamp.apply(page_html)
    if stamped != rd('index.html'):
        wr('index.html', stamped)
        print('index.html rewritten: featured story and more-news list')

    json.dump(reg, open(SITE + '.build/rows.json', 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)
    rows_registry.split(reg)
    json.dump(home, open(SITE + '.build/home.json', 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)
    json.dump(picks, open(SITE + '.build/picks.json', 'w', encoding='utf8'),
              ensure_ascii=False, indent=1)

    for page, html in leads.items():
        s = rd(page)
        m = re.search(r'<a class="sfeat(?: nopic)?" href="[^"]+">.*?</a>', s, re.S)
        if not m:
            print('FAIL %s: no lead block' % page)
            return 1
        if m.group(0) != html:
            wr(page, s[:m.start()] + html + s[m.end():])
            print('lead      ', page, '->', leads[page].split('href="')[1].split('"')[0])

    for c in changes:
        print('changed   ', c)

    steps = ['gen_rows.py', 'gen_home.py', 'gen_picks.py', 'gen_brief.py']
    # --drawer: renew the «الأخبار باختصار» drawer in every page. It is a global block, so
    # a renewal rewrites all 385 pages and costs a full-site upload; the daily check passes
    # it, and related.js keeps the panel current for readers between passes.
    if '--drawer' in sys.argv:
        steps.append('gen_drawer.py')
    # --no-brief: a run that must leave «بالمختصر» exactly as it is skips its generator
    if '--no-brief' in sys.argv:
        steps = [x for x in steps if x != 'gen_brief.py']
    for cmd in steps:
        rc = subprocess.run([sys.executable, SITE + '.build/' + cmd]).returncode
        print('%-14s exit %d' % (cmd, rc))
        if rc != 0:
            print('STOPPED: %s failed' % cmd)
            return 1
    print('renewed: %d change(s)' % len(changes))
    return 0


if __name__ == '__main__':
    sys.exit(main())
