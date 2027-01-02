#!/usr/bin/env python3
"""Refuse a headline batch that did not land exactly, and refuse a page that carries a mangled one.

Usage:
    python3 .build/check_headlines.py .build/headlines_batch1.json     # the batch under review
    python3 .build/check_headlines.py --site                            # the site-wide scan only

Main, 29 Dec 2026: a build step turned «26 ألف» into 'V' by gluing a regex backreference to a
digit-leading headline, which ate an <h1> and a JSON-LD headline on four pages and was invisible
until gen_rows refused downstream. So this guard compares BYTES, not a pattern: for every page in
the batch the h1 text and the JSON-LD headline must equal the intended headline exactly, and no
page anywhere on the site may carry a stray standalone 'V' where a digit belonged.

The batch file is a JSON object: {"<page>.html": "<intended headline>", ...}

Main, 30 Dec 2026, on the 86-against-53 dispute: the pair this guard compares is the page's own
<h1> against the field `title` in .build/articles/<slug>.json. It does NOT compare the page's
JSON-LD `headline`, which is the page's copy of its own h1 and will always agree with it. So when
a reader reports a different pair of numbers, ask which field they read: a desk reading 86/86 was
reading the served h1 against the JSON-LD headline, and both of those were right while the record
title was the stale one. Two fields, both true, one of them older than the page.
"""
import glob, html, json, os, re, sys

SITE = os.environ.get('MED7_SITE', '.') + '/'
TAG = re.compile(r'<[^>]+>')
SCRIPT = re.compile(r'<script\b.*?</script>|<style\b.*?</style>', re.S)


def text_of(s):
    return html.unescape(TAG.sub('', s)).strip()


def h1_of(s):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    return text_of(m.group(1)) if m else None


def ld_headline(s):
    m = re.search(r'"headline"\s*:\s*"((?:[^"\\]|\\.)*)"', s)
    return json.loads('"%s"' % m.group(1)) if m else None


def main(argv):
    bad = 0
    batch = None
    if len(argv) > 1 and argv[1] != '--site':
        batch = json.load(open(argv[1], encoding='utf8'))
        print('headline batch: %d page(s)' % len(batch))
        for page, want in sorted(batch.items()):
            p = SITE + page
            if not os.path.isfile(p):
                print('FAIL %s: page does not exist' % page); bad += 1; continue
            s = open(p, encoding='utf8').read()
            got_h1 = h1_of(s)
            got_ld = ld_headline(s)
            if got_h1 != want:
                print('FAIL %s: h1 is %r, wanted %r' % (page, got_h1, want)); bad += 1
            if got_ld != want:
                print('FAIL %s: JSON-LD headline is %r, wanted %r' % (page, got_ld, want)); bad += 1
            if ('<title>%s | موجة 7</title>' % want) not in s:
                print('FAIL %s: <title> does not carry the headline' % page); bad += 1
        print('batch: %d page(s) checked, %d failure(s)' % (len(batch), bad))
    # site-wide: a standalone Latin 'V' is the signature of the octal escape that ate a digit.
    # It ate an <h1> and a JSON-LD headline, so the scan reads the places a headline is printed
    # or declared, not the page's prose. Main, 1 Jan 2027: the body-wide scan failed four times
    # on real names in the credits pages, "Mohammed V International Airport", "Stade Mohamed V",
    # "Arunodhai V", "Tanhauser Vázquez". A guard that cries wolf on a Roman numeral is a guard
    # nobody reads, and the damage it exists for always lands in a headline.
    CARD = re.compile(r'<a class="story[^"]*"[^>]*>(.*?)</a>', re.S)
    scanned = 0
    for p in sorted(glob.glob(SITE + '*.html')):
        scanned += 1
        s = SCRIPT.sub('', open(p, encoding='utf8').read())
        spots = []
        h = h1_of(s)
        if h:
            spots.append(('h1', h))
        ld = ld_headline(s)
        if ld:
            spots.append(('JSON-LD headline', ld))
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        if m:
            spots.append(('title', text_of(m.group(1))))
        for n, c in enumerate(CARD.finditer(s), 1):
            spots.append(('card %d headline' % n, text_of(c.group(1))))
        for where, text in spots:
            for m in re.finditer(r'(?<![A-Za-z0-9])V(?![A-Za-z0-9])', text):
                ctx = text[max(0, m.start() - 20):m.end() + 20].replace('\n', ' ')
                print('FAIL %s: stray V in the %s, %r' % (os.path.basename(p), where, ctx))
                bad += 1
    print('site scan: %d page(s), %d stray V token(s)' % (scanned, bad))
    # Main, 30 Dec 2026: the guard measured the record and called the site clean while a page's h1
    # read 82 characters against a 61-character record title. Two records of one fact, and the guard
    # looked at the one it could reach. So compare the page's own h1 to the record title, and print
    # BOTH strings when they differ, so the next reader sees the two sentences, not a count.
    compared = matched = unrecorded = 0
    for p in sorted(glob.glob(SITE + '*.html')):
        rec = SITE + '.build/articles/' + os.path.basename(p)[:-5] + '.json'
        if not os.path.isfile(rec):
            unrecorded += 1
            continue
        try:
            want = json.load(open(rec, encoding='utf8')).get('title')
        except ValueError as e:
            print('FAIL %s: record is not valid JSON (%s)' % (os.path.basename(p), e)); bad += 1; continue
        if not want:
            continue
        compared += 1
        got = h1_of(open(p, encoding='utf8').read())
        if got != want:
            print('FAIL %s: h1 and record title disagree' % os.path.basename(p))
            print('     h1     (%d chars): %s' % (len(got or ''), got))
            print('     record (%d chars): %s' % (len(want), want))
            bad += 1
        else:
            matched += 1
    print('h1 vs record: %d page(s) compared, %d agree, %d disagree; %d page(s) carry no record and cannot be compared'
          % (compared, matched, compared - matched, unrecorded))
    print('check_headlines: %s' % ('OK' if not bad else 'FAILED, %d problem(s)' % bad))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
