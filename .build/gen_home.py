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


def item_html(it):
    need = [k for k in ('type', 'u', 'cls', 'label', 'k', 'title', 'date') if not it.get(k)]
    if it.get('wrap') and not it.get('dek'):
        need.append('dek')
    if need:
        return None, need
    ph = '<div class="ph %s">%s<span>%s</span></div>' % (it['cls'], it.get('img') or '', it['label'])
    if it.get('wrap'):
        return ('<a class="%s" href="%s">%s<div><span class="k">%s</span><h3>%s</h3><p>%s</p><small>%s</small></div></a>'
                % (CLS[it['type']], it['u'], ph, it['k'], it['title'], it['dek'], it['date'])), []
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
    return head + '<div class="bg">' + big + '<div class="bs">' + ''.join(rest) + '</div></div></section>', []


def main():
    reg = json.load(open(REG, encoding='utf8'))
    s = open('index.html', encoding='utf8').read()
    problems, out = [], s
    for b in reg['blocks']:
        html, miss = block_html(b)
        if html is None:
            problems.append('%s: %s' % (b['name'], '; '.join(miss)))
            continue
        if b.get('sec'):
            start = s.find('<h2><a href="%s">%s</a></h2>' % (b['sec'], b['name']))
        else:
            start = s.find('<h2>%s</h2>' % b['name'])
        if start < 0:
            problems.append('%s: heading not found on the page' % b['name'])
            continue
        sec_start = s.rfind('<section class="wrap blk">', 0, start)
        sec_end = s.find('</section>', start) + len('</section>')
        if sec_start < 0:
            problems.append('%s: section start not found' % b['name'])
            continue
        out = out[:sec_start] + html + out[sec_end:]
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
