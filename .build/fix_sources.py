"""One readable source line per source: «المصدر: name», URL behind the name."""
import glob, html, re

SRC_P = re.compile(r'<p class="srcs" dir="auto">(.*?)</p>', re.S)
URL = re.compile(r'<span[^>]*>(https?://[^<]+)</span>')
DATE = re.compile(r'،\s*\d{1,2}\s+\S+\s+20\d\d(?:،\s*\d{1,2}:\d\d)?\s*$')
LEAD = re.compile(r'^\s*المصادر?\s*:\s*')
SPLIT = re.compile(r'\s*(?:—|؛|·)\s*')

def line(name, url=''):
    name = name.strip().strip('«»').strip()
    if url:
        return ('<p class="srcs" dir="auto">المصدر: '
                '<a href="%s" rel="nofollow noopener" target="_blank">%s</a></p>'
                % (html.escape(url, quote=True), name))
    return '<p class="srcs" dir="auto">المصدر: %s</p>' % name

def convert(inner):
    urls = [html.unescape(u.strip()) for u in URL.findall(inner)]
    text = LEAD.sub('', URL.sub('', inner).strip())
    names = []
    for seg in SPLIT.split(text):
        seg = DATE.sub('', seg.strip()).strip(' ،«»').strip()
        if seg:
            names.append(seg)
    if not names:
        return None
    if len(urls) != len(names):
        urls = [''] * len(names)
    return '\n    '.join(line(n, u) for n, u in zip(names, urls))

changed = 0
for f in sorted(glob.glob('*.html')):
    s = open(f, encoding='utf8').read()
    m = SRC_P.search(s)
    if not m:
        continue
    new = convert(m.group(1))
    if new is None:
        print('unhandled:', f); continue
    s2 = s[:m.start()] + new + s[m.end():]
    if s2 != s:
        open(f, 'w', encoding='utf8').write(s2); changed += 1
print('pages changed:', changed)
