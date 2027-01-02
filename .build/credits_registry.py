"""The credits registry, read in order from the files the repo carries.

Main, 2 Jan 2027: credits.json is 455 KB, past the 262,145-byte cap on the
editor route, so the registry travels as two parts split on a key boundary.
The parts are the same registry, not a subset: a frame resolves from either
part without the caller knowing which. A key in both parts is a broken
registry rather than a tie to break, so the load fails.
"""
import json
import os

PARTS = ('credits-part1.json', 'credits-part2.json')


def load(site='.'):
    base = os.path.join(site, '.build')
    have = [os.path.join(base, p) for p in PARTS]
    if all(os.path.exists(p) for p in have):
        reg = {}
        for path in have:
            with open(path, encoding='utf8') as f:
                part = json.load(f)
            dup = sorted(set(reg) & set(part))
            if dup:
                raise SystemExit('credits registry: %d key(s) in both parts, first: %s'
                                 % (len(dup), dup[0]))
            reg.update(part)
        return reg
    whole = os.path.join(base, 'credits.json')
    if os.path.exists(whole):
        with open(whole, encoding='utf8') as f:
            return json.load(f)
    raise SystemExit('credits registry missing: no credits-part1/2.json and no credits.json')
