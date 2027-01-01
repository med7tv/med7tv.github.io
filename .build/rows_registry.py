#!/usr/bin/env python3
"""The section rows, split by section page, so no single registry has to be replaced.

main, 1 Jan 2027 (19:04): rows.json is 386 KB and only grows, so every update needed the
quiet window. Split it the way the search index was split: gen_rows writes one file per
section page under a name that was free (rows-<page>.json), every reader calls load() here
instead of opening rows.json, and rows.json is retired by having no readers rather than by
being overwritten.

load() returns exactly the shape rows.json had: {'sections': {...}, 'rows': {...}}.
"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
PREFIX = 'rows-'


def files():
    return sorted(glob.glob(SITE + PREFIX + '*.json'))


def load():
    out = {'sections': {}, 'rows': {}}
    for f in files():
        d = json.load(open(f, encoding='utf8'))
        out['sections'].update(d.get('sections') or {})
        out['rows'].update(d.get('rows') or {})
    return out


def split(rows):
    """Write one file per section page from the merged dict. Returns the names written."""
    names = []
    by_page = {}
    for key, row in (rows.get('rows') or {}).items():
        page = key.split('|', 1)[0]
        by_page.setdefault(page, {})[key] = row
    for page in sorted(rows.get('sections') or {}):
        out = {'sections': {page: rows['sections'][page]}, 'rows': by_page.get(page, {})}
        name = PREFIX + page.replace('.html', '') + '.json'
        with open(SITE + name, 'w', encoding='utf8') as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        names.append(name)
    return names


if __name__ == '__main__':
    src = json.load(open(SITE + '.build/rows.json', encoding='utf8'))
    written = split(src)
    merged = load()
    same = json.dumps(merged, ensure_ascii=False, sort_keys=True) == json.dumps(src, ensure_ascii=False, sort_keys=True)
    print('wrote', len(written), 'file(s):', ', '.join(written))
    print('merged == rows.json:', same)
