#!/usr/bin/env python3
"""Prove a push landed: every pushed file must be served byte-identical to the built one.

main, 30 Dec 2026 (07:43): "A commit that reports success while the site still serves the
previous bytes is worse than a failed push, because a failed push tells you to look... make
it a step that cannot be skipped: after every push, fetch each pushed file from the served
URL with a cache-buster and compare it to the built file, and fail the run loudly if any
differ."

Why this exists: on 30 Dec a commit of sixteen files reported success and the repo still
held the previous bytes. The upload page keeps a file staged from an earlier session, so
uploading the same name again arrives as "index (2).html"; push.sh refuses the rename, but
the commit that did land carried the OLD staged copy. A commit message, a commit count and
a "committed" line are all claims about the runner, never about the file.

Usage
    python3 .build/verify_push.py                 # every file push.sh recorded this run
    python3 .build/verify_push.py <path> [path]   # explicit paths, under the site root
Options
    --wait SECONDS   how long to keep polling the served URL (default 240; Pages takes
                     1-5 minutes to deploy, so an immediate mismatch is not yet a failure)
    --interval SEC   seconds between polls (default 10)
    --raw            also compare against raw.githubusercontent.com, which is the repo
                     itself rather than the deployed site (a stale raw with a matching
                     site means the CDN, not the commit)

Exit 0 when every file is served byte-identical. Exit 1 otherwise, and the last thing it
prints names the cause so the next person does not go looking at the build.
"""
import hashlib
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
LIST = '/tmp/med7-pushed.txt'
HOST = 'https://mawja7.com/'
RAW = 'https://raw.githubusercontent.com/med7tv/med7tv.github.io/main/'

CAUSE = """CAUSE TO CHECK FIRST: a file left staged on the GitHub upload page from an earlier
session. Uploading the same name again arrives as "<name> (2).html" (or ".jpg"), push.sh
refuses the rename, and the commit that does land carries the OLD staged bytes while
reporting success. Fix: release the lease, take a fresh one, confirm the upload page lists
no staged file names, push the file again alone, and run this check again. It is not the
build: compare the built file with the served one above before touching anything."""


def args(argv):
    wait, interval, raw, paths = 240, 10, False, []
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == '--wait':
            i += 1
            wait = int(argv[i])
        elif a == '--interval':
            i += 1
            interval = int(argv[i])
        elif a == '--raw':
            raw = True
        else:
            paths.append(a)
        i += 1
    return wait, interval, raw, paths


def rel_of(path):
    """The site-relative path of a file, whatever root the caller used."""
    p = os.path.abspath(path)
    if '/site/' in p:
        return p.split('/site/', 1)[1]
    if p.startswith(SITE):
        return p[len(SITE):]
    return os.path.basename(p)


def source_for(rel):
    """Where to prove this file: the served site, or the repo itself for a dot-directory.

    GitHub Pages never serves a path under a dot-directory, so .build/*.json (the records and
    the registries) can only be proved against the repo. Everything else is proved against
    what a reader actually gets.
    """
    if rel.startswith('.') or '/.' in rel:
        return RAW, 'raw'
    return HOST, 'site'


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'med7-verify-push'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(), r.status


def main(argv):
    wait, interval, raw, paths = args(argv)
    if not paths:
        if not os.path.exists(LIST):
            print('verify-push: nothing recorded to verify — push.sh writes %s after a commit,'
                  ' or name the files explicitly' % LIST)
            return 2
        paths = [l.strip() for l in open(LIST, encoding='utf8') if l.strip()]
    if not paths:
        print('verify-push: the recorded list is empty')
        return 2

    todo = []
    for p in paths:
        local = p if os.path.isabs(p) else SITE + rel_of(p)
        if not os.path.isfile(local):
            print('verify-push: cannot read the built file %s' % local)
            return 2
        rel = rel_of(p)
        base, where = source_for(rel)
        todo.append((rel, local, open(local, 'rb').read(), base, where))
    print('verify-push: %d file(s), polling for up to %ds (dot-directories are proved against'
          ' the repo, everything else against the served site)' % (len(todo), wait))

    start = time.time()
    pending = list(todo)
    while True:
        still = []
        for rel, local, want, base, where, *_ in pending:
            url = base + rel + '?v=%d' % int(time.time() * 1000)
            try:
                got, code = fetch(url)
            except urllib.error.HTTPError as e:
                if e.code == 404 and where == 'site':
                    # Pages does not serve this path; fall back to the repo and say so.
                    try:
                        got, _ = fetch(RAW + rel + '?v=%d' % int(time.time() * 1000))
                        if got == want:
                            print('  SAME %s (%d B, proved at the repo: the site does not serve'
                                  ' this path)' % (rel, len(want)))
                            continue
                        still.append((rel, local, want, base, where,
                                      'repo %d B, built %d B' % (len(got), len(want))))
                        continue
                    except Exception as e2:                            # noqa: BLE001
                        still.append((rel, local, want, base, where, 'repo unreachable: %s' % e2))
                        continue
                still.append((rel, local, want, base, where, 'HTTP %s' % e.code))
                continue
            except Exception as e:                                     # noqa: BLE001
                still.append((rel, local, want, base, where, 'unreachable: %s' % e))
                continue
            if got == want:
                print('  SAME %s (%d B)' % (rel, len(want)))
            else:
                still.append((rel, local, want, base, where,
                              'served %d B, built %d B' % (len(got), len(want))))
        if not still:
            if os.path.exists(LIST):
                os.remove(LIST)
            print('push proof: %d file(s) byte-identical to the built file' % len(todo))
            return 0
        pending = still
        if time.time() - start > wait:
            for rel, local, want, base, where, why in still:
                print('  DIFF %s :: %s' % (rel, why))
                if raw and where == 'site':
                    try:
                        got, _ = fetch(RAW + rel + '?v=%d' % int(time.time() * 1000))
                        print('       raw.githubusercontent: %s'
                              % ('same as the built file' if got == want
                                 else 'also differs (%d B)' % len(got)))
                    except Exception as e:                             # noqa: BLE001
                        print('       raw.githubusercontent: unreachable: %s' % e)
            print('push proof: FAILED, %d of %d file(s) are not what the site serves after %ds'
                  % (len(still), len(todo), wait))
            print(CAUSE)
            return 1
        time.sleep(interval)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
