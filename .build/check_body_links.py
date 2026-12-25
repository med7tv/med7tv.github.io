#!/usr/bin/env python3
"""Every [text](page.html) in a data-file body must be an anchor inside a body paragraph.

Main, 25 Dec 2026 (06:42): the king's speech page said «الذي عرضنا خلاصاته في الرابع والعشرين
من دجنبر» and the link to that piece was not in the paragraph — it was only in the brief drawer,
5,492 characters further down. A search of the whole page for the slug found the drawer and
passed. This check is positional: it isolates the body paragraphs and requires the anchor there.
"""
import glob
import json
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
LINK = re.compile(r'\[([^\]]+)\]\(([^)\s]+\.html)\)')


def body_paragraphs(page_html):
    m = re.search(r'<div class="txt">(.*?)</div>', page_html, re.S)
    if not m:
        return []
    return re.findall(r'<p>(.*?)</p>', m.group(1), re.S)


def main():
    problems = []
    checked = 0
    for f in sorted(glob.glob(SITE + '.build/articles/*.json')):
        try:
            d = json.load(open(f, encoding='utf8'))
        except Exception:
            continue
        want = [(t, u) for p in (d.get('body') or []) for t, u in LINK.findall(p)]
        if not want:
            continue
        page = d.get('slug', '') + '.html'
        path = SITE + page
        if not os.path.exists(path):
            problems.append('%s: data file names %d body link(s) and the page is missing'
                            % (page, len(want)))
            continue
        paras = body_paragraphs(open(path, encoding='utf8').read())
        checked += 1
        for text, url in want:
            inside = any(('<a href="%s"' % url) in p for p in paras)
            if not inside:
                where = 'the page' if ('href="%s"' % url) in open(path, encoding='utf8').read() \
                    else 'nowhere on the page'
                problems.append('%s: «%s» must link to %s inside a body paragraph; the link is in '
                                '%s' % (page, text, url, where))
    if problems:
        for p in problems:
            print('FAIL body link:', p)
        print('FAILED: %d body link(s) not inside the paragraph that names them' % len(problems))
        return 1
    print('body links ok: %d page(s) carry their body links inside the paragraph that names them'
          % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
