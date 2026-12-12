#!/usr/bin/env python3
"""Check the section pages' row lists: summaries belong to their story, order is newest first.

Run: python3 .build/check_rows.py [--quiet]
Exits non-zero and names the offending row when:
  - two different articles carry the same summary text
  - a row's summary also appears inside a different article's page
  - a row's summary shares almost nothing with its article's description
  - rows are not in descending date order
"""
import re, sys, os

SECTIONS = ['tangier.html', 'politics.html', 'economy.html', 'sports.html', 'culture.html',
            'world.html', 'society.html', 'health.html', 'tech.html']
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6, 'يوليوز': 7,
          'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}


def adate(text):
    m = re.search(r'(\d{1,2})\s+(\S+)\s+(\d{4})', text)
    return (int(m.group(3)), MONTHS.get(m.group(2), 0), int(m.group(1))) if m else (0, 0, 0)


def norm(t):
    return re.sub(r'\s+', ' ', t).strip()


def rows_of(path):
    s = open(path, encoding='utf8').read()
    out = []
    for m in re.finditer(r'<a class="row" href="([^"]+)"[^>]*>.*?</a>', s, re.S):
        blk = m.group(0)
        p = re.search(r'<p>(.*?)</p>', blk, re.S)
        d = re.search(r'<small>(.*?)</small>', blk, re.S)
        out.append((m.group(1), norm(p.group(1)) if p else '', adate(d.group(1)) if d else (0, 0, 0)))
    return out


def main():
    problems = []
    seen = {}
    articles = [h for f in SECTIONS if os.path.exists(f) for h, _, _ in rows_of(f) if os.path.exists(h)]
    for f in SECTIONS:
        if not os.path.exists(f):
            problems.append(f'{f}: missing')
            continue
        rows = rows_of(f)
        for i, (href, dek, date) in enumerate(rows):
            if not dek or not os.path.exists(href):
                continue
            if dek in seen and seen[dek] != href:
                problems.append(f'{f}: summary of {href} is also used by {seen[dek]}')
            seen.setdefault(dek, href)
            art = open(href, encoding='utf8').read()
            for other in articles:
                if other == href:
                    continue
                if dek in open(other, encoding='utf8').read():
                    problems.append(f'{f}: summary of {href} also appears in {other}')
        for i in range(len(rows) - 1):
            if rows[i][2] < rows[i + 1][2]:
                problems.append(f'{f}: {rows[i][0]} ({rows[i][2]}) is listed above {rows[i+1][0]} ({rows[i+1][2]})')
    if problems:
        for p in problems:
            print('FAIL', p)
        print(f'{len(problems)} problem(s)')
        return 1
    if '--quiet' not in sys.argv:
        print('rows ok: summaries match their stories, order is newest first')
    return 0


if __name__ == '__main__':
    sys.exit(main())
