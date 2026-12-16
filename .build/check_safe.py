#!/usr/bin/env python3
"""The mark's box and its clear margin are part of the layout, not a drawing habit.

Drissi, 16 Dec 2026 (by voice): the logo comes out cut on some news items. The audit that
followed found the artwork itself is complete and nothing on the site crops it; what the
mark does not have is any breathing room of its own, so at 59x34 the wave sits hard against
the edge of its box and reads as cut. This check makes that structural: the mark must carry
its clear margin inside its box, and the box must fit inside the header with room above and
below it. A page whose header cannot hold the mark with its margin fails the preflight.

Usage:  python3 .build/check_safe.py [--page file.html]
"""
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
MIN_CLEAR = 3        # px of clear margin inside the mark's box
MIN_HEAD_GAP = 16    # px the header row must have left over around the mark


def px(v):
    m = re.match(r'^(-?\d+(?:\.\d+)?)px$', (v or '').strip())
    return float(m.group(1)) if m else None


def rules(css, selector):
    """Every declaration block whose selector list contains this exact selector."""
    out = []
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        sels = [s.strip() for s in m.group(1).split(',')]
        if selector in sels:
            out.append(m.group(2))
    return out


def decls(block):
    d = {}
    for part in block.split(';'):
        if ':' in part:
            k, v = part.split(':', 1)
            d[k.strip()] = v.strip()
    return d


def merged(css, selector):
    d = {}
    for block in rules(css, selector):
        d.update(decls(block))
    return d


def main(argv):
    page = None
    if '--page' in argv:
        page = argv[argv.index('--page') + 1]
    css = open(SITE + 'style.css', encoding='utf8').read()
    problems = []

    for sel, where in (('.hd .logo', 'header'), ('.ft .logo', 'footer')):
        d = merged(css, sel)
        pad = px(d.get('padding'))
        if pad is None or pad < MIN_CLEAR:
            problems.append('%s mark: %s needs a clear margin of at least %dpx inside its box '
                            '(found padding %r)' % (where, sel, MIN_CLEAR, d.get('padding')))
        if d.get('background-clip') != 'content-box':
            problems.append('%s mark: %s must clip the artwork to its content box '
                            '(background-clip:content-box)' % (where, sel))
        if d.get('background-origin') != 'content-box':
            problems.append('%s mark: %s must fit the artwork to its content box '
                            '(background-origin:content-box)' % (where, sel))

    hd = merged(css, '.hd .logo')
    logo_h = px(hd.get('height'))
    row_h = px(merged(css, '.hrow').get('height'))
    if logo_h and row_h and row_h - logo_h < MIN_HEAD_GAP:
        problems.append('header: the row is %gpx and the mark %gpx, so the mark has less than '
                        '%dpx above and below it' % (row_h, logo_h, MIN_HEAD_GAP))

    wrap = merged(css, '.wrap')
    wp = wrap.get('padding')
    if wp is None:
        problems.append('.wrap has no padding, so text can sit on the edge of the page')
    else:
        vals = wp.split()
        horiz = vals[1] if len(vals) > 1 else vals[0]
        if (px(horiz) or 0) < 12:
            problems.append('.wrap padding %r leaves text closer than 12px to the edge' % wp)

    if page:
        html = open(SITE + page, encoding='utf8').read()
        if not re.search(r'<link[^>]+style\.css', html):
            problems.append('%s does not link style.css' % page)
        if len(re.findall(r'class="logo"', html)) < 2:
            problems.append('%s is missing the header or footer mark' % page)

    for p in problems:
        print('FAIL safe: ' + p)
    if not problems:
        print('safe area ok: the mark carries its clear margin and the header holds it')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
