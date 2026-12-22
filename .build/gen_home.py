#!/usr/bin/env python3
"""Build the homepage's section blocks from .build/home.json.

Usage:
    python3 .build/gen_home.py            # write the blocks
    python3 .build/gen_home.py --check    # compare with index.html, change nothing

Each block is one big card plus its smaller cards and rows, in the order and of the
type recorded in the registry. A block or item that cannot be filled completely stops
the build rather than leaving a blank on the front page.
"""
import re, json, sys

REG = '.build/home.json'
CHECK = '--check' in sys.argv


CLS = {'big': 'card big', 'card': 'card', 'row': 'row'}
# The weather and prayer panel. Both numbers come from a live source in the reader's own
# browser, never from this build: a temperature or a prayer time baked into the page would
# be wrong by the next morning. If either source is unreachable the panel stays hidden and
# the block falls back to its own height, so a reader never sees a stale number.
WEATHER_PANEL = (
    '<div class="wx" id="wx" hidden>'
    '<div class="wx-h"><b>طنجة</b><span>الطقس ومواقيت الصلاة</span></div>'
    '<div class="wx-b" id="wx-weather" hidden><span class="wx-k">الطقس الآن</span>'
    '<b id="wx-temp"></b><small id="wx-desc"></small></div>'
    '<div class="wx-p" id="wx-prayer" hidden></div>'
    '<small class="wx-s">الطقس: Open-Meteo · المواقيت: AlAdhan، طريقة وزارة الأوقاف المغربية</small>'
    '</div>')



def item_html(it):
    need = [k for k in ('type', 'u', 'cls', 'label', 'k', 'title', 'date') if not it.get(k)]
    if need:
        return None, need
    ph = '<div class="ph %s">%s<span>%s</span></div>' % (it['cls'], it.get('img') or '', it['label'])
    if it.get('wrap'):
        return ('<a class="%s" href="%s">%s<div><span class="k">%s</span><h3>%s</h3><small>%s</small></div></a>'
                % (CLS[it['type']], it['u'], ph, it['k'], it['title'], it['date'])), []
    return ('<a class="%s" href="%s">%s<span class="k">%s</span><h3>%s</h3><small>%s</small></a>'
            % (CLS[it['type']], it['u'], ph, it['k'], it['title'], it['date'])), []


def block_html(b):
    head = '<section class="wrap blk"><div class="stt"><h2>'
    if b.get('sec'):
        head += '<a href="%s">%s</a></h2><a class="mr" href="%s">المزيد &#8249;</a></div>' % (b['sec'], b['name'], b['sec'])
    else:
        head += '%s</h2></div>' % b['name']
    items = b['items']
    if not items or items[0]['type'] != 'big':
        return None, ['first item is not the big card']
    big, miss = item_html(items[0])
    if big is None:
        return None, ['big card: ' + ','.join(miss)]
    rest = []
    for it in items[1:]:
        h, miss = item_html(it)
        if h is None:
            return None, ['%s: %s' % (it.get('u'), ','.join(miss))]
        rest.append(h)
    # Drissi, 22 Dec 2026 (23:58, by voice): fill the space left in the column beside the big
    # card with the weather and the prayer times for Tangier. The block that holds a single
    # small card is where that space is, so the panel goes there, as a second cell of the
    # same column: the two share the column's height and nothing is left empty.
    body = ''.join(rest)
    if len(items) == 2:
        body += WEATHER_PANEL
    return head + '<div class="bg">' + big + '<div class="bs">' + body + '</div></div></section>', []


PLAY = ('<span class="pl"><svg viewBox="0 0 24 24" width="18" height="18" fill="#fff">'
        '<path d="M3 9v6h4l5 4V5L7 9H3z"/><path d="M15 8.5a5 5 0 010 7M17.5 6a8.5 8.5 0 010 12" fill="none" '
        'stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg></span>')


def link_html(it, with_span):
    need = [k for k in ('u', 'date', 'title') if not it.get(k)]
    if need:
        return None, need
    t = '<span class="thl">%s</span>' % it['title'] if with_span else it['title']
    return '<a href="%s"><small>%s</small>%s</a>' % (it['u'], it['date'], t), []


def stories_html(items):
    out = []
    for it in items:
        need = [k for k in ('cls', 'u', 'au', 'title') if not str(it.get(k) or '')]
        if need:
            return None, ['%s: %s' % (it.get('u'), ','.join(need))]
        play = PLAY if str(it['au']) != '0' else ''
        if it.get('img'):
            out.append('<a class="story %s" href="%s" data-au="%s" style="background-image:linear-gradient(#0003,#000b),url(%s)">%s<b>%s</b></a>'
                       % (it['cls'], it['u'], it['au'], it['img'], play, it['title']))
        else:
            # a story with no picture is a text card: the section label, then the headline,
            # on the site's navy (Drissi, 17 Dec 2026)
            out.append('<a class="story %s nopic" href="%s" data-au="%s"><span class="k">%s</span><b>%s</b></a>'
                       % (it['cls'], it['u'], it['au'], it.get('k') or '', it['title']))
    return ''.join(out), []


def replace_region(page, start_marker, end_marker, new_inner):
    i = page.find(start_marker)
    if i < 0:
        return None, '%s not found' % start_marker
    j = page.find(end_marker, i)
    if j < 0:
        return None, '%s end not found' % end_marker
    return page[:i + len(start_marker)] + new_inner + page[j:], None


def hero_html(hero, tline):
    layers = []
    captions = []
    # One lead, as the first build had it (Drissi, 19 Dec 2026): the slider that rotated
    # four or five stories is gone. The whole-frame branch below still applies to it.
    # Drissi, 22 Dec 2026 (via main, 23:31): the slider moves again, so the builder writes
    # every slide the registry holds and the page's own script rotates them. A whole-frame
    # lead (the King's official photo) is never part of a slider: it stays one clean slide.
    lays = hero['layers']
    if lays and lays[0].get('whole'):
        lays = lays[:1]
    for idx, it in enumerate(lays):
        need = [k for k in ('u', 'title', 'img') if not it.get(k)]
        if need:
            return None, ['hero %s: %s' % (it.get('u'), ','.join(need))]
        # a whole-frame picture (the King's official photo) is never cropped, even here
        if it.get('whole'):
            # Main, 16 Dec: a whole-frame picture is the hero on its own, clean, with no text
            # over it. The section label, headline and date sit below it on the site's navy,
            # in the normal reading order, for every whole-frame hero from now on.
            ar = it.get('ar') or '3/4'
            if idx != 0:
                layers.append('<div class="hlayer" style="position:absolute;inset:0;'
                              'background-image:url(%s);background-size:contain;'
                              'background-repeat:no-repeat;background-position:center"></div>' % it['img'])
                continue
            layers.append('<div class="hlayer%s" style="position:relative;inset:auto;width:100%%;'
                          'aspect-ratio:%s;height:auto;background-color:#0D1727;'
                          'background-image:url(%s);background-size:contain;'
                          'background-repeat:no-repeat;background-position:center"></div>'
                          % (' on' if idx == 0 else '', ar, it['img']))
            captions.append('<div class="wrap" style="background:#0D1727;color:#fff;'
                            'padding:16px 16px 10px"><span class="k">%s</span>'
                            '<a href="%s"><h1 style="margin:6px 0 8px">%s</h1></a>'
                            '<small style="color:#ffffffb0">%s</small></div>'
                            % (it.get('k', ''), it['u'], it['title'], it.get('d', '')))
            continue
        layers.append('<div class="hlayer%s" style="background-image:linear-gradient(#0009,#000c),url(%s)">'
                      '<div class="wrap hc"><a href="%s"><h1>%s</h1></a></div></div>'
                      % (' on' if idx == 0 else '', it['img'], it['u'], it['title']))
    if not layers:
        return None, ['hero has no layers']
    # .hero is display:flex (a row). For a whole-frame hero the picture, the caption and the
    # headline strip must stack, or they sit side by side and print over each other.
    hero_style = (' style="min-height:0;flex-direction:column;align-items:stretch"'
                  if hero['layers'] and hero['layers'][0].get('whole') else '')
    out = ('<section class="%s%s" id="hero"%s>'
           % (hero['cls'], ' slide' if len(lays) > 1 else '', hero_style)) + ''.join(layers) + \
          ''.join(captions) + '</section>'
    # Main, 16 Dec 23:37 (Drissi, by voice): the slider's stories belong in a list under the
    # picture, the story on screen in blue. The 15:53 removal was right that the strip
    # inside the hero printed as a navy block at 390; it is a section of its own now, on the
    # page's own background, so it cannot cover the picture. Built from the same registry
    # entries as the layers, so the list and the slider can never disagree.
    # Drissi, 22 Dec 2026 (23:42, by voice): the strip of headlines under the slider goes,
    # all of it. The hero stands alone; the ticker below it is the site's news band.
    return out, []


def main():
    reg = json.load(open(REG, encoding='utf8'))
    s = open('index.html', encoding='utf8').read()
    problems, out = [], s
    for b in reg['blocks']:
        html, miss = block_html(b)
        if html is None:
            problems.append('%s: %s' % (b['name'], '; '.join(miss)))
            continue
        # look for the block in the page as it stands now: an earlier block that
        # changed length moves everything below it, and offsets taken from the
        # original string would cut the wrong region
        if b.get('sec'):
            start = out.find('<h2><a href="%s">%s</a></h2>' % (b['sec'], b['name']))
        else:
            start = out.find('<h2>%s</h2>' % b['name'])
        if start < 0:
            problems.append('%s: heading not found on the page' % b['name'])
            continue
        sec_start = out.rfind('<section class="wrap blk">', 0, start)
        sec_end = out.find('</section>', start) + len('</section>')
        if sec_start < 0:
            problems.append('%s: section start not found' % b['name'])
            continue
        out = out[:sec_start] + html + out[sec_end:]
    # ---- strips: the four-line ticker, the three-line ticker, and the story cards
    for key, span in (('ticker', True),):
        if key in reg:
            parts = []
            for it in reg[key]:
                h, miss = link_html(it, span)
                if h is None:
                    problems.append('%s %s: %s' % (key, it.get('u'), ','.join(miss)))
                    parts = None
                    break
                parts.append(h)
            if parts is not None:
                marker = 'tline' if key == 'tline' else 'tt'
                res, err = replace_region(out, '<div class="%s">' % marker,
                                          '</div></div></section>' if key == 'tline' else '</div>', ''.join(parts))
                if err:
                    problems.append(err)
                else:
                    out = res
    if 'stories' in reg:
        html, miss = stories_html(reg['stories'])
        if html is None:
            problems.append('stories: %s' % '; '.join(miss))
        else:
            res, err = replace_region(out, '<div class="stories">', '</div>', html)
            if err:
                problems.append(err)
            else:
                out = res

    if 'hero' in reg:
        tl = ''.join(h for h in (link_html(it, False)[0] or '' for it in reg.get('tline', [])))
        html, miss = hero_html(reg['hero'], tl)
        if html is None:
            problems.append('; '.join(miss))
        else:
            i = out.find('<section class="hero')
            j = out.find('</section>', i) + len('</section>')
            # the headline list that follows the hero is rebuilt with it, or a second one
            # would appear on the next run
            k = out.find('<section class="wrap hcline">', j)
            if k >= 0 and not out[j:k].strip():
                j = out.find('</section>', k) + len('</section>')
            if i < 0:
                problems.append('hero section not found')
            else:
                out = out[:i] + html + out[j:]

    if problems:
        for p in problems:
            print('FAIL', p)
        return 1
    if CHECK:
        if out != s:
            i = next(k for k in range(min(len(out), len(s))) if out[k] != s[k])
            print('FAIL index.html differs from the registry at', i)
            print(' page:', s[max(0, i - 60):i + 90])
            print(' gen :', out[max(0, i - 60):i + 90])
            return 1
        print('homepage blocks match the registry')
        return 0
    if out != s:
        open('index.html', 'w', encoding='utf8').write(out)
        print('index.html rewritten from the registry')
    else:
        print('index.html already matches the registry')
    return 0


if __name__ == '__main__':
    sys.exit(main())
