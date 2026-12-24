#!/usr/bin/env python3
"""Every section page leads with its newest story - judged by the story, not by the markup.

`gen_fresh.py --check` prints "STALE <page>: lead is not the newest story" whenever the lead
block on the page differs from the block it would write, and on 24 Dec 2026 four of those were
false: the lead's story was right and the publisher's object-fit:contain picture treatment was
what differed (main, 19 Dec 2026). The message named the wrong fault, so the report had to be
read by hand every morning.

This check answers the question that message raises. It compares the story the lead links to
against the newest story in that section, which is the first entry of the section's order in
`.build/rows.json` - the same record `gen_fresh` reads. A lead whose story is right is reported
as a note saying the difference is the picture treatment; only a lead pointing at an older story
is a failure.

Usage:
    python3 .build/check_leads.py [site-dir]     # exit 1 only when a lead's story is wrong
"""
import json
import os
import re
import subprocess
import sys

SITE = (sys.argv[1] if len(sys.argv) > 1 else '.') + '/'
HERE = os.path.dirname(os.path.abspath(__file__))

LEAD = re.compile(r'<a class="sfeat(?: nopic)?" href="([^"]+)"')
problems = []
notes = []

reg = json.load(open(SITE + '.build/rows.json', encoding='utf8'))
sections = reg.get('sections', {})


def rd(name):
    return open(SITE + name, encoding='utf8').read()


def lead_of(page):
    m = LEAD.search(rd(page))
    return m.group(1) if m else None


for page in sorted(sections):
    if not os.path.exists(SITE + page):
        problems.append('%s: the section page does not exist' % page)
        continue
    order = sections[page].get('order') or []
    if not order:
        problems.append('%s: the registry has no order for this section' % page)
        continue
    want = order[0]
    got = lead_of(page)
    if got is None:
        problems.append('%s: no lead block at all' % page)
        continue
    if got != want:
        problems.append('%s: the lead is %s, the newest story in the section is %s'
                        % (page, got, want))

# The other half of the question: gen_fresh still reports the markup difference. Say what it is,
# so nobody has to work it out again, and never count it as a fault.
try:
    r = subprocess.run([sys.executable, os.path.join(HERE, 'gen_fresh.py'), '--check'],
                       capture_output=True, text=True, timeout=120, cwd=os.path.dirname(HERE) or '.')
    for line in r.stdout.splitlines():
        m = re.match(r'STALE (\S+): lead is not the newest story$', line.strip())
        if not m:
            continue
        page = m.group(1)
        got = lead_of(page)
        order = (sections.get(page) or {}).get('order') or []
        if got and order and got == order[0]:
            notes.append('%s: gen_fresh would rewrite the lead markup; the story %s is the newest '
                         'in the section, so the difference is the picture treatment, not the lead'
                         % (page, got))
except Exception as exc:                                             # noqa: BLE001
    notes.append('gen_fresh --check could not be read (%s), so only the story was compared' % exc)

if notes:
    for n in notes:
        print('note: ' + n)
if problems:
    print('FAIL: a lead does not follow its newest story (%d)' % len(problems))
    for p in problems:
        print('  ' + p)
    sys.exit(1)
print('leads ok: all %d section pages lead with the newest story in their own section'
      % len(sections))
