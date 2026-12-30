#!/usr/bin/env python3
"""Write the JSON-LD into every page: stories, the homepage, the nine section pages.

Usage:
    python3 .build/apply_structured.py          # write every page
    python3 .build/apply_structured.py --check  # report only, exit 1 when a page is stale
    python3 .build/apply_structured.py --changed  # write only the pages this build changed

Main, 30 Dec 2026 (15:48): a step that rewrites the structured data of all 487 pages on every
publish means any bug in it damages pages a story has nothing to do with, and inside one publish
it cost two restores on an item it did not touch. So the build now calls it with --changed: the
pages this build wrote, and nothing else. A pass over the whole site is its own batch, with
--check first to say which pages it would touch.
"""
import glob
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import structured as st

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
LIST_PAGES = ('index.html', 'audio.html', 'radio.html', 'search.html', 'published.html')
SECTION_PAGES = {p for p, _ in __import__('article_schema').SECTIONS.values()} \
    if False else {'tangier.html', 'politics.html', 'economy.html', 'sports.html', 'culture.html',
                   'world.html', 'society.html', 'health.html', 'tech.html', 'video.html'}


BULLETIN_EDITION = re.compile(r'^bulletin-\d{4}-\d{2}-\d{2}-\d+\.html$')


def wanted(name, page):
    f = st.page_facts(page)
    if name == 'bulletin.html':
        return st.bulletin_index_blocks(page, f)
    if BULLETIN_EDITION.match(name):
        return st.bulletin_edition_blocks(f)
    if name == 'index.html':
        return st.home_blocks(f)
    if name in SECTION_PAGES:
        return st.section_blocks(page, f)
    if f['article']:
        return st.article_blocks(f)
    return None


def changed_pages():
    """The pages this build wrote: what git says differs from origin, .html only."""
    out = subprocess.run(['git', '-C', SITE, 'status', '--porcelain'], capture_output=True, text=True).stdout
    names = [line[3:].strip() for line in out.splitlines() if len(line) > 3]
    return [SITE + n for n in names if n.endswith('.html') and os.path.exists(SITE + n)]


def main():
    check = '--check' in sys.argv
    targets = changed_pages() if '--changed' in sys.argv else sorted(glob.glob(SITE + '*.html'))
    written, stale, skipped = 0, [], 0
    for path in targets:
        name = os.path.basename(path)
        page = open(path, encoding='utf8').read()
        blocks = wanted(name, page)
        if blocks is None:
            skipped += 1
            continue
        new = st.inject(page, blocks)
        if new == page:
            continue
        if check:
            stale.append(name)
        else:
            open(path, 'w', encoding='utf8').write(new)
            written += 1
    if check:
        print('structured data stale on %d page(s)%s'
              % (len(stale), (': ' + ', '.join(stale[:4])) if stale else ''))
        return 1 if stale else 0
    print('structured data written on %d page(s), %d page(s) carry none' % (written, skipped))
    return 0


if __name__ == '__main__':
    sys.exit(main())
