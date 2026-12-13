#!/usr/bin/env python3
"""Compare what mawja7.com serves with the checkout: is the deploy the build we made?

Usage:
    python3 .build/check_deploy.py            # every page in the checkout
    python3 .build/check_deploy.py --main     # the main pages only, quick

A clean repository proves nothing about the host: Fastly can keep handing out the previous
build for a while after a commit, so a page can be stale on the live site while its file is
already correct in the repository. This asks the host for every page and compares bytes, then
prints the two build stamps (`style.css?v=`, `app.js?v=`) so a page served from an older build
is named as such instead of just "different".

Exit 1 means the live site is not the checkout; run it again a minute later before treating
it as a lost deploy.
"""
import glob
import hashlib
import os
import re
import sys
import urllib.request

from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
BASE = 'https://mawja7.com/'
UA = {'User-Agent': 'Mozilla/5.0 (med7 deploy check)'}
MAIN = ['index.html', 'brief.html', 'video.html', 'about.html', 'audio.html', 'radio.html',
        'search.html', 'published.html', 'tangier.html', 'politics.html', 'economy.html',
        'sports.html', 'culture.html', 'world.html', 'society.html', 'health.html', 'tech.html']


def pages():
    out = [p for p in MAIN if os.path.exists(SITE + p)]
    if '--main' in sys.argv:
        return out
    for f in glob.glob(SITE + '*.html'):
        u = os.path.basename(f)
        if u in out:
            continue
        if '<b>نُشر:</b>' in open(f, encoding='utf8').read():
            out.append(u)
    return out


def fetch(page):
    url = BASE + page + '?dc=' + hashlib.md5(page.encode()).hexdigest()[:8]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            return r.read()
    except Exception as e:
        return ('ERROR', str(e))


def stamp(body):
    css = re.search(rb'style\.css\?v=(\d+)', body)
    js = re.search(rb'app\.js\?v=(\d+)', body)
    return (css.group(1).decode() if css else '?') + '/' + (js.group(1).decode() if js else '?')


def main():
    todo = pages()
    with ThreadPoolExecutor(8) as ex:
        live = dict(zip(todo, ex.map(fetch, todo)))
    problems = []
    for page in todo:
        got = live[page]
        if isinstance(got, tuple):
            problems.append('%s: the host did not answer (%s)' % (page, got[1]))
            continue
        disk = open(SITE + page, 'rb').read()
        if hashlib.sha256(got).hexdigest() == hashlib.sha256(disk).hexdigest():
            continue
        ls, ds = stamp(got), stamp(disk)
        if ls == ds:
            why = 'same build stamp %s, so the difference is inside the build' % ls
        else:
            older = [a for a, b in zip(ls.split('/'), ds.split('/')) if a != b]
            why = 'live build stamp %s, checkout %s (live is %s)' % (
                ls, ds, 'older' if ls < ds else 'newer')
            del older
        problems.append('%s: live page is not the checkout, %s' % (page, why))
    if problems:
        for p in problems[:60]:
            print('STALE', p)
        if len(problems) > 60:
            print('... %d more' % (len(problems) - 60))
        print('%d of %d page(s) on the host do not match the checkout' % (len(problems), len(todo)))
        return 1
    print('deploy ok: all %d page(s) on the host match the checkout byte for byte' % len(todo))
    return 0


if __name__ == '__main__':
    sys.exit(main())
