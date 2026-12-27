#!/usr/bin/env python3
"""Prove files are at origin with exactly the bytes this clone holds.

    python3 .build/prove_origin.py <path> [path...]

The push runner verifies a batch against the newest commit, which cannot see a file that
landed in an earlier commit of the same run. This is the second step: fetch the file from
origin and compare it with the local file byte for byte. Root files are read from the served
site; .build files through the contents API, which is not CDN-cached.

Exit 0 when every file matches, 1 otherwise, naming what did not.
"""
import base64
import json
import sys
import urllib.request

SITE = 'https://mawja7.com/'
API = 'https://api.github.com/repos/med7tv/med7tv.github.io/contents/'
UA = {'User-Agent': 'mawja7-prove-origin/1'}


def origin_bytes(path):
    """The committed file at origin, read through the contents API.

    Not the served site: GitHub Pages lags a commit by a minute or two, and a fresh push would
    read as a diff (25 Dec 2026). The API answers with the committed bytes immediately.
    """
    try:
        body = urllib.request.urlopen(urllib.request.Request(API + path + '?ref=main', headers=UA), timeout=25).read()
    except Exception as e:
        return None, str(e)
    try:
        return base64.b64decode(json.loads(body)['content']), None
    except Exception as e:
        return None, 'unreadable: %s' % e


def main(paths):
    bad = []
    for p in paths:
        local = open(p, 'rb').read()
        remote, err = origin_bytes(p)
        if remote is None:
            print('MISSING %s (%s)' % (p, err))
            bad.append(p)
        elif remote != local:
            print('DIFF    %s (origin %d bytes, local %d)' % (p, len(remote), len(local)))
            bad.append(p)
        else:
            print('ok      %s (%d bytes, identical at origin)' % (p, len(local)))
    print('prove: %d of %d file(s) identical at origin' % (len(paths) - len(bad), len(paths)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
