#!/usr/bin/env python3
"""No credit line under a picture, no outbound link to another outlet (main, 17 Dec 2026).

Drissi's rule: the page shows no photographer, no licence, no source name and no link, and
the reader is not sent off the page from our text. Attribution for CC images stays on
credits.html, which the licence requires; it is not linked from article pages.

What this removes:
  - <p class="fignote"> elements that are credits (licence, Wikimedia, agency, a named
    photographer). The archive line and plain descriptive captions are left alone.
  - every <a href="http..."> in an article page, unwrapped to its own text.
credits.html is never touched.

Usage:
    python3 .build/strip_credits.py --dry
    python3 .build/strip_credits.py
"""
import glob, os, re, sys

DRY = '--dry' in sys.argv
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
CREDIT = re.compile(r'(?i)(CC[ -]?BY|CC0|Wikimedia|Creative Commons|ملكية عامة|Getty|Reuters|AFP|©|الصورة:|Photo:|تصوير)')
ARCHIVE = 'الصورة من أرشيف'

fig_pages = 0; fig_removed = 0
link_pages = 0; links_removed = 0
changed = []

for path in sorted(glob.glob(SITE + '*.html')):
    name = os.path.basename(path)
    if name == 'credits.html':
        continue
    html = open(path, encoding='utf8').read()
    orig = html
    cnt = {'n': 0}

    def drop(m):
        raw = m.group(1)
        text = re.sub('<[^>]+>', '', raw).strip()
        if ARCHIVE in text or not CREDIT.search(text):
            # A caption whose source was cut away ends in a bare bracket: trim it, keep the caption.
            trimmed = re.sub(r'\s*\(\s*$', '', text)
            if trimmed != text and trimmed:
                fixed = raw[:raw.rindex('(')] if '(' in raw else raw
                return m.group(0).replace(raw, fixed)
            if not trimmed:
                cnt['n'] += 1
                return ''
            return m.group(0)
        cnt['n'] += 1
        return ''

    html = re.sub(r'<p class="fignote"[^>]*>(.*?)</p>', drop, html, flags=re.S)
    if cnt['n']:
        fig_pages += 1
        fig_removed += cnt['n']

    links = {'n': 0}

    def unwrap(m):
        links['n'] += 1
        return m.group(2)

    html = re.sub(r'<a\b[^>]*?href="(https?://[^"]+)"[^>]*>(.*?)</a>', unwrap, html, flags=re.S)
    if links['n']:
        link_pages += 1
        links_removed += links['n']

    if html != orig:
        changed.append(name)
        if not DRY:
            open(path, 'w', encoding='utf8').write(html)

print('%s: %d pages with a credit line removed (%d lines), %d pages with outbound links unwrapped (%d links), %d pages changed'
      % ('dry run' if DRY else 'written', fig_pages, fig_removed, link_pages, links_removed, len(changed)))
