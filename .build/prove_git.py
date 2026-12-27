#!/usr/bin/env python3
"""Prove a push batch is at origin by git blob, for the batches whose commit file list cannot be read.

    python3 .build/prove_git.py --batch /tmp/batch_files.txt [--allow-older]
    python3 .build/prove_git.py <path> [path...]

The push runner proves a small batch against the commit's own file list. That list is fetched
from the commits API, and the fetch tool returns at most 50,000 characters, so on any batch over
~15 files the JSON is cut off and cannot parse. 27 Dec 2026, commit 1dec411, 80 files: the body
came back at exactly 50,000 characters, rc=0, empty stderr, inner json.loads dead at column
46870. The trees API is no help either — the repo root alone holds 444 files and it truncates at
the same 50,000. So for a large batch this is the proof: fetch origin, then compare every file
with the blob that commit holds.

It is a gate, not a report. It prints every file it compared, the count it got, and the commit it
compared against, and it says FAILED in the same place the runner's old verdict used to shout:
an empty list, a clone that will not fetch, a fetch that is behind the batch, a file missing
locally, a blob that differs, or a count short of the list all end in FAILED with the number.
A run that proves nothing can never print a clean line.
"""
import os
import subprocess
import sys
import time

LOG = '/workspace/med7-proofs.log'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(args, **kw):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, **kw)


def fail(lines, code=1):
    for line in lines:
        print(line)
    print('FAILED — %s' % lines[-1])
    return code


def rel(path):
    """Repo-relative path, whether the caller passed a bare name or an absolute path in the clone."""
    p = path.strip()
    if not p:
        return ''
    if os.path.isabs(p):
        p = os.path.relpath(p, ROOT)
    while p.startswith('./'):
        p = p[2:]
    return p


def main(argv):
    allow_older = '--allow-older' in argv
    argv = [a for a in argv if a != '--allow-older']
    batch = None
    if '--batch' in argv:
        i = argv.index('--batch')
        try:
            batch = argv[i + 1]
        except IndexError:
            return fail(['--batch needs a file'])
        argv = argv[:i] + argv[i + 2:]

    if batch:
        try:
            with open(batch, encoding='utf8') as fh:
                paths = [rel(l) for l in fh if l.strip()]
        except OSError as e:
            return fail(['cannot read the batch list %s (%s); nothing was compared' % (batch, e)])
        list_mtime = os.path.getmtime(batch)
    else:
        paths = [rel(a) for a in argv if a.strip()]
        list_mtime = None

    if not paths:
        return fail(['the batch list is empty; nothing was compared'])

    if not os.path.isdir(os.path.join(ROOT, '.git')):
        return fail(['%s is not a git clone; nothing was compared' % ROOT])

    fetch = run(['git', 'fetch', '-q', 'origin', 'main'])
    if fetch.returncode != 0:
        return fail(['git fetch failed (%s); nothing was compared' % (fetch.stderr.strip().splitlines() or ['no stderr'])[-1]])

    head = run(['git', 'rev-parse', '--short=7', 'FETCH_HEAD']).stdout.strip()
    ct = run(['git', 'log', '-1', '--format=%ct', 'FETCH_HEAD']).stdout.strip()
    if not head or not ct:
        return fail(['cannot read FETCH_HEAD; nothing was compared'])
    commit_time = int(ct)
    commit_iso = time.strftime('%Y-%m-%d %H:%M:%SZ', time.gmtime(commit_time))

    if list_mtime is not None and not allow_older and commit_time + 120 < list_mtime:
        return fail(['the fetch is behind the batch: newest commit %s (%s), batch list written %s'
                     % (head, commit_iso, time.strftime('%Y-%m-%d %H:%M:%SZ', time.gmtime(list_mtime))),
                     'origin has no commit newer than the batch — wait for the push or re-fetch'])

    ok, bad = [], []
    for p in paths:
        local = os.path.join(ROOT, p)
        if not os.path.isfile(local):
            print('MISSING   %s (not in this clone)' % p)
            bad.append(p)
            continue
        blob = run(['git', 'rev-parse', 'FETCH_HEAD:%s' % p]).stdout.strip()
        if not blob:
            print('MISSING   %s (not in commit %s)' % (p, head))
            bad.append(p)
            continue
        mine = run(['git', 'hash-object', local]).stdout.strip()
        size = os.path.getsize(local)
        if mine == blob:
            print('ok        %s (%d bytes, blob %s)' % (p, size, blob[:7]))
            ok.append(p)
        else:
            print('DIFFERS   %s (local %d bytes blob %s, origin blob %s)' % (p, size, mine[:7], blob[:7]))
            bad.append(p)

    pages = all(p.endswith('.html') for p in paths)
    tail = ' page(s) identical at origin (blob match against %s, committed %s)%s' % (
        head, commit_iso, ', drawer included' if pages else '')
    line = 'prove: %d of %d%s' % (len(ok), len(paths), tail)
    print(line)
    try:
        with open(LOG, 'a', encoding='utf8') as fh:
            fh.write('%s %s batch=%s\n' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), line, batch or '-'))
    except OSError:
        pass

    if bad:
        print('FAILED — %d of %d file(s) not proved at origin (%s); re-push those from a fresh lease'
              % (len(bad), len(paths), ', '.join(bad[:5])))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
