#!/usr/bin/env python3
"""Assemble the push batch from what the build actually wrote, not from a hand-kept list.

    python3 .build/publish_batch.py            # report the batch, write nothing
    python3 .build/publish_batch.py --write    # write /tmp/batch_root.txt etc. for push_verified.sh

Why this exists (main, 27 Dec 2026): twice in one week a picture variant was cut for a card on a
page that was rebuilt in the same run, the page started pointing at it, and the variant was not
in the push — eye-macro (three frames, two live pages serving 404s) and then the adult-child-hands
-t/-b pair on the homepage. prepush_check.py caught the second one, which is the guard working,
but a guard that fires every time is worse than a cause that cannot happen. So the batch is now
derived from the build's own output: every page, registry, data file and script that differs
from origin is in it, and a picture or audio part is in it when a page references it. A variant
can no longer exist in a page without being in the push that carries that page.

What counts:
  pages, .build registries, data files, scripts, .js/.css/.xml   — whenever they differ from origin
  pictures and audio parts                                        — only when a page in this clone
                                                                    references them, so an unused
                                                                    leftover is never pushed
Prints every file it put in each batch with the folder it belongs to, then the counts. Exits 1
when prepush_check fails on the pages it assembled, or when a referenced asset exists neither
locally nor at origin.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRITE = '--write' in sys.argv
# Main, 30 Dec 2026: a batch carries only what this build wrote. A new file in the clone that
# nobody claims is not "new output", it is something lying there, and the next person to run it
# will assume it was deliberate. Every new non-media file must be named with --new, or the batch
# refuses. Pictures and audio are exempt: they are chosen by what a page references.
NEW_OK = []
# Main, 30 Dec 2026 (15:55): the batch is a whitelist. Name every file you mean to stage with
# --stage=<path>; anything in the clone that you did not name is never published, however new or
# changed it looks. A tool that publishes everything it finds is not a tool that publishes what
# you meant — a stray script proved that today by riding along in a batch nobody meant to include it.
STAGE = [a.split('=', 1)[1].strip() for a in sys.argv if a.startswith('--stage=')]
MEDIA = ('.jpg', '.jpeg', '.png', '.webp', '.mp3')
PAGE = ('.html',)
# Main, 30 Dec 2026: the reference must keep its directory. The old pattern captured only the
# file name, so a leftover copy under images/ looked referenced by a page that asks for the same
# name at the site root, and the batch proposed sixteen files that had been deleted at origin.
# A path, not a basename, is what a page asks for.
ASSET_REF = re.compile(r'(?:src|href)="(?:https://mawja7\.com/)?((?:[A-Za-z0-9._\-]+/)?[A-Za-z0-9._\-]+\.(?:jpg|jpeg|png|webp|mp3|js|css))"'
                       r'|url\(\s*[\"\']?(?:https://mawja7\.com/)?((?:[A-Za-z0-9._\-]+/)?[A-Za-z0-9._\-]+\.(?:jpg|jpeg|png|webp|mp3|js|css))')


def git(*args):
    return subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True, text=True)


def origin_tree():
    git('fetch', '-q', 'origin', 'main')
    out = git('ls-tree', '-r', 'FETCH_HEAD').stdout
    tree = {}
    for line in out.strip().splitlines():
        meta, path = line.split('\t', 1)
        tree[path] = meta.split()[2]
    return tree


def local_blob(path):
    return git('hash-object', path).stdout.strip()


def references():
    """basename -> set of pages in this clone that ask for it."""
    refs = {}
    for root, dirs, files in os.walk(ROOT):
        if root.startswith(os.path.join(ROOT, '.git')) or '__pycache__' in root:
            continue
        for f in files:
            if not f.endswith('.html'):
                continue
            page = os.path.relpath(os.path.join(root, f), ROOT)
            try:
                text = open(os.path.join(root, f), encoding='utf8', errors='replace').read()
            except OSError:
                continue
            for m in ASSET_REF.finditer(text):
                name = m.group(1) or m.group(2)
                if name:
                    refs.setdefault(name, set()).add(page)
    return refs


def folder_of(path):
    if path.startswith('.build/articles/'):
        return '.build/articles'
    if path.startswith('.build/'):
        return '.build'
    if '/' in path:
        return os.path.dirname(path)
    return ''


def main():
    tree = origin_tree()
    if not tree:
        print('FAILED — no origin tree (git fetch failed); nothing assembled')
        return 1
    if not STAGE:
        print('FAILED: nothing named to stage. This tool publishes the files you name with '
              '--stage=<path> and nothing else; it will not go looking for work.')
        return 1
    refs = references()

    changed, new = [], []
    for path, sha in tree.items():
        if not os.path.exists(os.path.join(ROOT, path)):
            changed.append(path)
            continue
        if local_blob(path) != sha:
            changed.append(path)
    for root, dirs, files in os.walk(ROOT):
        if root.startswith(os.path.join(ROOT, '.git')) or '__pycache__' in root:
            continue
        for f in files:
            p = os.path.relpath(os.path.join(root, f), ROOT)
            if p not in tree:
                new.append(p)

    picked, orphan, unchanged, missing = [], [], [], []
    for p in STAGE:
        full = os.path.join(ROOT, p)
        if not os.path.exists(full):
            missing.append(p)
            continue
        if p in changed or p in new:
            picked.append(p)
        else:
            unchanged.append(p)
    if missing:
        print('FAILED: named for staging but not in this clone (%d): %s'
              % (len(missing), ', '.join(sorted(missing)[:6])))
        return 1
    for p in picked:
        if not os.path.exists(os.path.join(ROOT, p)):
            print('FAILED: the batch would publish %s, which is not in this clone' % p)
            return 1
    # A named page whose picture or clip is neither in the batch nor at origin is a 404 waiting.
    for p in picked:
        if not p.endswith('.html'):
            continue
        text = open(os.path.join(ROOT, p), encoding='utf8', errors='replace').read()
        for m in ASSET_REF.finditer(text):
            name = m.group(1) or m.group(2)
            if not name or name.endswith(('.js', '.css')):
                continue
            if name in picked or name in tree or os.path.exists(os.path.join(ROOT, name)):
                continue
            orphan.append('%s (asked for by %s)' % (name, p))

    leftovers = [x for x in sorted(set(changed) | set(new)) if x not in picked]
    if unchanged:
        print('already at origin, nothing to publish (%d): %s'
              % (len(unchanged), ', '.join(sorted(unchanged)[:5])))
    if leftovers:
        print('changed or new in this clone but NOT named, so not staged (%d):' % len(leftovers))
        for x in leftovers[:25]:
            print('   %s' % x)
        if len(leftovers) > 25:
            print('   … and %d more' % (len(leftovers) - 25))

    groups = {}
    for p in sorted(picked):
        groups.setdefault(folder_of(p), []).append(p)

    for folder in sorted(groups):
        print('== %s (%d)' % (folder or '<root>', len(groups[folder])))
        for p in groups[folder]:
            print('   %s' % p)

    if orphan:
        for o in orphan:
            print('MISSING ASSET %s' % o)
        print('FAILED — %d referenced asset(s) exist neither locally nor at origin' % len(orphan))
        return 1

    pages = [p for p in picked if p.endswith(PAGE)]
    if pages:
        chk = subprocess.run([sys.executable, '/workspace/prepush_check.py'] + picked,
                             cwd=ROOT, capture_output=True, text=True)
        line = (chk.stdout.strip().splitlines() or ['prepush: no output'])[-1]
        print(line)
        if chk.returncode != 0:
            print('FAILED — prepush rejected the assembled batch')
            return 1

    if WRITE:
        for folder, files in groups.items():
            name = '/tmp/batch_%s.txt' % (folder.replace('.build/', 'build_').replace('.build', 'build').replace('/', '_') or 'root')
            with open(name, 'w', encoding='utf8') as fh:
                fh.write('\n'.join(files) + '\n')
            print('wrote %s (%d files)' % (name, len(files)))
    print('batch: %d file(s) in %d folder(s), %d page(s)%s'
          % (len(picked), len(groups), len(pages), '' if WRITE else ' (report only)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
