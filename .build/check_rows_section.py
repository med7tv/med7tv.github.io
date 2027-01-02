#!/usr/bin/env python3
"""Which section a page may sit in, stated as a rule rather than a debt list.

Main, 2 Jan 2027 (11:11). A city front is geography, not topic: a Tangier story belongs on
the Tangier front whatever its chip says, and the chip tells the reader what kind of story it
is. An economy story from Tangier is exactly that. Emptying the local front into the topic
sections would leave the one front his own city reads with nothing on it.

The rule, in full:
  * every page in a section's rows belongs to at least one section
  * it may sit in its chip's section, and on the Tangier front, and nowhere else
  * a page that is NOT on the Tangier front must sit in the section its chip names
  * never in a second topic section, never in two topic sections, never in none

So a page in tangier.html with a «اقتصاد» chip is legitimate; the same page in world.html as
well is not; and a page whose chip is economy but which sits only in world.html is the fault
the rule exists for.

Read from what the page itself prints: the section chip. A page with no chip is a page whose
section nobody can check, and that fails.

    python3 .build/check_rows_section.py
"""
import glob, json, os, re, sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
sys.path.insert(0, SITE + '.build')
import article_schema as schema  # noqa: E402

LABEL_TO_PAGE = {label: page for label, (page, _cls) in schema.SECTIONS.items()}
CITY = 'tangier.html'
CHIP = re.compile(r'<span class="chip"[^>]*>([^<]+)</span>')


def chip_section(slug):
    path = SITE + slug
    if not os.path.exists(path):
        return None, 'the page is listed but does not exist'
    m = CHIP.search(open(path, encoding='utf8').read())
    if not m:
        return None, 'the page prints no section chip, so its section cannot be checked'
    label = m.group(1).strip()
    if label not in LABEL_TO_PAGE:
        return None, 'the page prints an unknown section: %r' % label
    return LABEL_TO_PAGE[label], None


def main():
    problems, where = [], {}
    # second pass: what sections each page is actually in
    where = {}
    for f in sorted(glob.glob(SITE + 'rows-*.json')):
        sec_page = os.path.basename(f)[len('rows-'):-len('.json')] + '.html'
        try:
            reg = json.load(open(f, encoding='utf8'))
            order = (reg.get('sections') or {}).get(sec_page, {}).get('order') or []
        except Exception:
            continue
        for u in order:
            where.setdefault(u, set()).add(sec_page)
    for u, secs in sorted(where.items()):
        said, why = chip_section(u)
        if why:
            problems.append('%s: %s' % (u, why))
            continue
        allowed = {said} | ({CITY} if CITY in secs else set())
        if not secs <= allowed:
            extra = sorted(secs - allowed)
            problems.append('%s: its page says %s, but it is listed in %s'
                            % (u, said, ', '.join(extra)))
        elif CITY not in secs and said not in secs:
            problems.append('%s: its page says %s but it is listed only in %s'
                            % (u, said, ', '.join(sorted(secs))))
    # 2 Jan 2027 (main): repair_registry wrote a row with no image and the home page showed a
    # card with an empty picture slot. A row whose page carries a figure must carry that figure,
    # or the list that draws it renders a blank box - so it fails here, at build time.
    for f in sorted(glob.glob(SITE + 'rows-*.json')):
        try:
            reg = json.load(open(f, encoding='utf8'))
        except Exception:
            continue
        for key, row in (reg.get('rows') or {}).items():
            u = row.get('u') or key.split('|')[-1]
            page = SITE + u
            if not os.path.exists(page):
                continue
            html = open(page, encoding='utf8').read()
            # a reel carries its picture as a video poster, an article as a <figure>: either
            # way the card must show it
            has_fig = '<figure' in html or 'poster=' in html
            if has_fig and not (row.get('img') or '').strip():
                problems.append('%s: its page carries a figure but its row has no picture' % u)
    if problems:
        for p in problems:
            print('FAIL', p)
        print('rows/section check: %d problem(s)' % len(problems))
        return 1
    print('rows/section check: %d page(s); each in its own section, or on the Tangier front too'
          % len(where))
    return 0


if __name__ == '__main__':
    sys.exit(main())
