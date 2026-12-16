#!/usr/bin/env python3
"""Fail the build when a homepage circle is not the newest story in its section.

The strip under the header carried 8-10 December stories on 16 December while fourteen
stories had gone up that day, and nothing noticed because nothing compared the two. This
compares them: for each of the seven circles it reads the page the circle links to, takes
that page's section and date, and checks two things.

  * the circle's section is the section the page belongs to
  * no other story in that section is newer than the circle's story

It also checks the circle is telling the truth about the story: data-h is the page's own
headline and data-img is the page's own picture.

Exit 1 with the list. Nothing is written.
"""
import glob, html, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
MONTHS = {m: i + 1 for i, m in enumerate(
    ['يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت', 'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر'])}
LIST_PAGES = {'index.html', 'economy.html', 'society.html', 'tangier.html', 'politics.html', 'sports.html',
              'culture.html', 'world.html', 'video.html', 'tech.html', 'audio.html', 'radio.html',
              'search.html', 'about.html', 'credits.html', 'brief.html', 'published.html'}

rd = lambda f: open(SITE + f, encoding='utf8').read()


def facts(page):
    s = rd(page)
    if '<main class="wrap artw">' not in s:
        return None
    chip = re.search(r'<span class="chip">([^<]+)</span>', s)
    date = re.search(r'<div class="dates"><b>[^<]*</b>\s*(\d{1,2})\s+([^\s<]+)\s+(\d{4})</div>', s)
    h1 = re.search(r'<h1>(.*?)</h1>', s, re.S)
    fig = re.search(r'<figure class="fig">.*?<img src="([^"]+)"', s, re.S)
    if not (chip and date and h1) or date.group(2) not in MONTHS:
        return None
    return {'section': chip.group(1).strip(),
            'date': '%s-%02d-%02d' % (date.group(3), MONTHS[date.group(2)], int(date.group(1))),
            'h': html.unescape(re.sub(r'<[^>]+>', '', h1.group(1))).strip(),
            'img': fig.group(1) if fig else ''}


bad = []
strip = re.search(r'<div class="tcs" id="tcs">(.*?)</div>', rd('index.html'), re.S)
if not strip:
    print('FAIL: index.html has no circles block')
    sys.exit(1)
circles = re.findall(r'<button type="button" class="tc" data-img="([^"]*)" data-h="([^"]*)" '
                     r'data-href="([^"]+)"><i style="background-image:url\(([^)]*)\)"></i><span>([^<]+)</span>',
                     strip.group(1))
if len(circles) != 7:
    bad.append('strip: %d circles, expected 7' % len(circles))

newest = {}
for f in sorted(os.listdir(SITE)):
    if not f.endswith('.html') or f in LIST_PAGES:
        continue
    x = facts(f)
    if x and (x['section'] not in newest or x['date'] > newest[x['section']]['date']):
        newest[x['section']] = dict(x, page=f)

for img, h, href, thumb, label in circles:
    if not os.path.isfile(SITE + href):
        bad.append('circle %s: links to a page that does not exist' % href)
        continue
    x = facts(href)
    if not x:
        bad.append('circle %s: the page carries no section or date' % href)
        continue
    if x['section'] != label:
        bad.append('circle %s: label is %r, the page is in %r' % (href, label, x['section']))
    n = newest.get(label)
    if n and n['date'] > x['date']:
        bad.append('circle %s (%s): %s is newer in %s (%s)'
                   % (href, x['date'], n['page'], label, n['date']))
    if html.unescape(h).strip() != x['h']:
        bad.append('circle %s: data-h is not the page headline' % href)
    if x['img'] and img and html.unescape(img) != x['img'] and not img.startswith(x['img']):
        bad.append('circle %s: data-img is not the page picture' % href)

if bad:
    print('FAIL: the homepage circles are not the newest stories (%d problem(s))' % len(bad))
    for b in bad:
        print('  -', b)
    sys.exit(1)

print('topics ok: 7 circles, each the newest story in its section (%s)'
      % ', '.join('%s %s' % (label, facts(href)['date']) for _, _, href, _, label in circles))
