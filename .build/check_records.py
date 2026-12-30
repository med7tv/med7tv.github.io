#!/usr/bin/env python3
"""Fail when a published page's data file could not rebuild that page.

Main, 30 Dec 2026: a page that cannot be rebuilt should fail at publication, when it is cheap,
not during a repair pass, when it is not. The De Wever record carried no date at all, so the
builder refused it — and nothing said so until someone tried a rebuild hours later.

What this runs is the article schema against every record in .build/articles, with the one
rule that only applies to a NEW item removed: "already exists; a new item needs its own name"
is not a fault in a record that is describing a page already on the site.

Usage:
    python3 .build/check_records.py            # every record
    python3 .build/check_records.py --list     # print each record's errors

Exits 1 when any record cannot rebuild its page.
"""
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import article_schema as schema

NEW_ITEM_ONLY = 'already exists; a new item needs its own name'


def main(argv):
    show = '--list' in argv
    bad = ok = 0
    kinds = {}
    for path in sorted(glob.glob('.build/articles/*.json')):
        name = os.path.basename(path)
        try:
            d = json.load(open(path, encoding='utf8'))
        except ValueError as e:
            print('FAIL %s: not valid JSON (%s)' % (name, e)); bad += 1; continue
        errors, _ = schema.validate(d)
        errors = [e for e in errors if NEW_ITEM_ONLY not in e]
        if not errors:
            ok += 1
            continue
        bad += 1
        for e in errors:
            kinds[e.split(':')[0]] = kinds.get(e.split(':')[0], 0) + 1
        if show:
            print('FAIL %s: %s' % (name, '; '.join(errors)))
    print('records: %d record(s) examined, %d can rebuild their page, %d cannot' % (ok + bad, ok, bad))
    if kinds:
        print('  by field: ' + ', '.join('%s %d' % (k, v) for k, v in sorted(kinds.items(), key=lambda x: -x[1])))
    print('check_records: %s' % ('OK' if not bad else 'FAILED, %d record(s) could not rebuild their page' % bad))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
