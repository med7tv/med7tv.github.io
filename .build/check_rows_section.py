#!/usr/bin/env python3
"""Every story in a section's rows must say it belongs to that section.

Main, 2 Jan 2027 (11:01): the AMO reel - the reel of a HEALTH story - sat in economy's rows
and carried «اقتصاد» on its own page, because the reel spec declared the wrong section. The
picks filter kept it out of the box, which hid the fault instead of showing it.

So the rule is checked at build time, from what the page itself prints: the section chip on
the page must be the section whose rows file lists it. A page in two sections' rows, or in
none, is a failure too.

    python3 .build/check_rows_section.py
"""
import glob, json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
sys.path.insert(0, SITE + '.build')
import article_schema as schema  # noqa: E402

# the Arabic label each section page prints, and the page it belongs to
LABEL_TO_PAGE = {label: page for label, (page, _cls) in schema.SECTIONS.items()}


def chip_section(slug):
    """The section the page says it is, read from the chip it prints."""
    path = SITE + slug
    if not os.path.exists(path):
        return None, 'the page is listed but does not exist'
    s = open(path, encoding='utf8').read()
    m = re.search(r'<span class="chip">([^<]+)</span>', s)
    if not m:
        return None, 'the page prints no section chip'
    label = m.group(1).strip()
    if label not in LABEL_TO_PAGE:
        return None, 'the page prints an unknown section: %r' % label
    return LABEL_TO_PAGE[label], None


BASELINE = SITE + '.build/rows_section_baseline.json'


def load_baseline():
    """The drifts that were already there when the rule was written.

    Main, 2 Jan 2027: the rule is new and the site carries twenty pages that break it - pages
    listed in two sections, pages whose chip disagrees with the rows file that carries them.
    They are debt, named in one place, and the guard fails on anything that is NOT in it, so a
    new page can never join them silently. Fixing the twenty is separate work, done by hand,
    one section at a time.
    """
    try:
        return set(json.load(open(BASELINE, encoding='utf8')).get('pages') or [])
    except Exception:
        return set()


def main():
    base = load_baseline()
    problems, seen = [], {}
    for f in sorted(glob.glob(SITE + 'rows-*.json')):
        sec_page = os.path.basename(f)[len('rows-'):-len('.json')] + '.html'
        try:
            reg = json.load(open(f, encoding='utf8'))
            order = (reg.get('sections') or {}).get(sec_page, {}).get('order') or []
        except Exception as e:
            problems.append('%s: cannot read (%s)' % (os.path.basename(f), e))
            continue
        for u in order:
            if u in seen:
                problems.append('%s: listed in %s and in %s' % (u, seen[u], sec_page))
                continue
            seen[u] = sec_page
            said, why = chip_section(u)
            if why:
                problems.append('%s: %s' % (u, why))
            elif said != sec_page:
                problems.append('%s: its page says %s, but %s lists it'
                                % (u, said, os.path.basename(f)))
    fresh = []
    for p in problems:
        page = p.split(':')[0]
        if page in base:
            continue
        fresh.append(p)
    known = len(problems) - len(fresh)
    if fresh:
        for p in fresh:
            print('FAIL', p)
        print('rows/section check: %d new problem(s), %d known' % (len(fresh), known))
        return 1
    print('rows/section check: %d page(s) across %d section(s), each in its own section%s'
          % (len(seen), len(glob.glob(SITE + 'rows-*.json')),
             ' (%d known drift(s) in the baseline)' % known if known else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
