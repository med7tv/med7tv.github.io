"""Article lead layout: picture directly under the headline, no standfirst.

Main, 17 Dec 2026: the lead picture belongs directly under the headline, above the
standfirst, at both widths; and the standfirst must not restate the summary box.
The summary box stays as the structured summary, so the visible standfirst goes.

Idempotent: a page that already has the figure after </h1> and no <p class="sub"> is
left alone.
"""
import re, sys

SUB = re.compile(r'<p class="sub">.*?</p>\s*', re.S)
FIG = re.compile(r'<figure class="fig">.*?</figure>\s*', re.S)
H1 = re.compile(r'</h1>\s*')


def apply(html):
    changed = []
    html, n = SUB.subn('', html)
    if n:
        changed.append('sub removed')
    m = FIG.search(html)
    if m:
        fig = m.group(0).strip()
        html = html[:m.start()] + html[m.end():]
        h = H1.search(html)
        if h:
            html = html[:h.end()] + fig + '\n' + html[h.end():]
            changed.append('figure after h1')
    return html, changed


if __name__ == '__main__':
    for p in sys.argv[1:]:
        s = open(p, encoding='utf8').read()
        out, ch = apply(s)
        if out != s:
            open(p, 'w', encoding='utf8').write(out)
        print('%-60s %s' % (p, ', '.join(ch) or 'unchanged'))
