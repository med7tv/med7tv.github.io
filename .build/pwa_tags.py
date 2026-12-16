#!/usr/bin/env python3
"""Put the PWA tags in the head of the pages that carry them statically.

app.js injects the manifest link, the apple-touch-icon and the theme colour on every
page, so a reader who lands anywhere gets them. These pages also carry them in the
markup, because they are the ones a reader installs from and the ones a crawler or a
fresh browser reads before any script runs.

Idempotent: a page that already has the tags is left alone.

Usage: python3 .build/pwa_tags.py [--all]
       --all runs it over every .html in the site (a large upload; not the default)
"""
import glob, os, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
TAGS = ('<link rel="manifest" href="/manifest.webmanifest">'
        '<meta name="theme-color" content="#1543BB">'
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">'
        '<meta name="apple-mobile-web-app-title" content="موجة 7">')
LIST = ['index.html', 'economy.html', 'society.html', 'tangier.html', 'politics.html', 'sports.html',
        'culture.html', 'world.html', 'health.html', 'tech.html', 'video.html', 'audio.html',
        'radio.html', 'credits.html', 'about.html', 'search.html', 'brief.html', 'published.html']

pages = sorted(glob.glob(SITE + '*.html')) if '--all' in sys.argv else [SITE + f for f in LIST]
done = 0
for p in pages:
    if not os.path.isfile(p):
        continue
    s = open(p, encoding='utf8').read()
    if 'rel="manifest"' in s or '</head>' not in s:
        continue
    open(p, 'w', encoding='utf8').write(s.replace('</head>', TAGS + '</head>', 1))
    done += 1
print('pwa tags: %d page(s) updated of %d checked' % (done, len(pages)))
