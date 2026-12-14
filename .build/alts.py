#!/usr/bin/env python3
"""One alt text per story, read from the story itself.

Every generated card, row and audio row shows a story's photograph. An empty alt
tells a screen reader nothing, so the generators ask this module for the sentence
the article already wrote about its picture: the figure's alt, or the headline when
the page carries no figure. One function, so the row generators cannot drift.
"""
import os
import re

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
FIG = re.compile(r'<figure class="fig">.*?<img [^>]*alt="([^"]*)"', re.S)
H1 = re.compile(r'<h1>(.*?)</h1>', re.S)
_cached = {}


def _clean(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s or '')).strip()


def alt_for(page):
    """The alt text for a story's picture, from its own page."""
    if page in _cached:
        return _cached[page]
    alt = ''
    if not page.endswith('.html'):
        page += '.html'
    path = SITE + page
    if os.path.exists(path):
        s = open(path, encoding='utf8').read()
        m = FIG.search(s)
        if m and m.group(1).strip():
            alt = _clean(m.group(1))
        else:
            h = H1.search(s)
            alt = _clean(h.group(1)) if h else ''
    _cached[page] = alt
    return alt
