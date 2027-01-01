#!/usr/bin/env python3
"""A story page that goes up without its record is debt the moment it is served.

Main, 1 January 2027: "make a record part of every publish, not a nightly pass — a story that
goes up without one is debt the moment it is served, and the fix is ordering, not effort."

The ordering was the fault. build_article.py reads a data file from whatever path it is handed
and builds the page; nothing required that file to also live in .build/articles/, so a publish
could leave the site with a page and no record of it. On 1 January 2027 that was 205 story pages
of 516 stamped, 201 of them published between 4 and 12 December, and not one of those slugs ever
had a data file anywhere in this repository's history. Their sources are not on the page and
cannot be recovered from it.

So this guard does two things, and separates them:

  - It counts the debt and prints it, split into the old tail and anything new. A count is a
    number to report, not a reason to stop work, so the old tail does not fail the guard.
  - It FAILS when a story page stamped on or after ENFORCE_FROM has no record. That is the rule
    Main asked for: no new debt. Every day this stays green is a day the queue did not grow.

    python3 .build/check_record_present.py            # count and verdict
    python3 .build/check_record_present.py --list     # print every debt page, oldest first

Exit 1 only for a record-less story page stamped on or after ENFORCE_FROM.
"""
import glob
import json
import os
import sys

SITE = os.environ.get('MED7_SITE', '.') + '/'
STAMPS = SITE + '.build/published_at.json'
RECORDS = SITE + '.build/articles/'
# The day the rule starts. Pages stamped before it are the tail that predates it.
ENFORCE_FROM = '2027-01-02'
# Pages a record is not for: the editions, the reel pages, the fronts, the archives, the utility
# pages. A record describes a story; these are not stories.
NOT_A_STORY = ('index', 'audio', 'live', 'offline', 'credits', 'search', 'about', '404', 'brief',
               'bulletin', 'politics', 'economy', 'society', 'culture', 'sport', 'health',
               'science', 'tech', 'world', 'regions', 'opinion', 'tangier')


def is_story(slug):
    if slug in NOT_A_STORY:
        return False
    if slug.startswith('bulletin-') or slug.endswith('-archive') or slug.endswith('-reel'):
        return False
    return True


def main(argv):
    try:
        with open(STAMPS, encoding='utf8') as fh:
            stamps = json.load(fh)
    except (OSError, ValueError) as e:
        print('FAILED: cannot read %s (%s); nothing measured' % (STAMPS, e))
        return 1
    have = {os.path.basename(p)[:-5] for p in glob.glob(RECORDS + '*.json')}
    pages = [k[:-5] if k.endswith('.html') else k for k in stamps]
    stories = [p for p in pages if is_story(p)]
    with_rec = [p for p in stories if p in have]
    without = [p for p in stories if p not in have]
    not_story = [p for p in pages if not is_story(p)]

    def day(p):
        v = stamps.get(p + '.html') or stamps.get(p)
        try:
            import datetime
            return datetime.datetime.utcfromtimestamp(int(v)).strftime('%Y-%m-%d')
        except (TypeError, ValueError):
            return ''

    debt = sorted(((day(p), p) for p in without), key=lambda r: (r[0] or '9999', r[1]))
    tail = [r for r in debt if not r[0] or r[0] < ENFORCE_FROM]
    new = [r for r in debt if r[0] and r[0] >= ENFORCE_FROM]

    print('record present: %d page(s) stamped, %d story page(s), %d with a record, %d without'
          % (len(pages), len(stories), len(with_rec), len(without)))
    print('  not stories (editions, reels, fronts, archives, utility): %d' % len(not_story))
    print('  debt: %d old tail (stamped before %s), %d new (stamped on or after it)'
          % (len(tail), ENFORCE_FROM, len(new)))
    if tail:
        print('  oldest debt: %s' % ', '.join('%s (%s)' % (p, d or 'no date') for d, p in tail[:6]))
    if '--list' in argv:
        for d, p in debt:
            print('  %-10s %s' % (d or 'no date', p))
    if new:
        print('FAILED: %d story page(s) published with no record. The record is written at publish '
              'time, in the same run as the page, not by a later pass:' % len(new))
        for d, p in new:
            print('  %s %s' % (d, p))
        return 1
    print('check_record_present: OK, no story published since %s without a record' % ENFORCE_FROM)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
