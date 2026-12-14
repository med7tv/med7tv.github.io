#!/usr/bin/env python3
"""Refuse an upload whose change set contains anything the site does not publish.

Run before packing files for GitHub:  python3 .build/check_upload.py [path ...]
With no arguments it reads the change set from `git diff --name-only origin/main`.
Top-level pages, images, scripts, styles and feed files are allowed, plus anything
under .build/. Everything else - a .json registry, a .py helper, a nested folder
outside .build - is a mistake and stops the upload.
"""
import os, re, subprocess, sys

TOP = re.compile(r'^[A-Za-z0-9._-]+\.(html|jpg|jpeg|png|svg|webp|css|js|xml|txt|md)$')
# the site's own photographs live in images/ and are published like any page
IMAGE = re.compile(r'^images/[A-Za-z0-9._-]+\.(jpg|jpeg|png|svg|webp)$')
ROOT_OK = {'CNAME', 'robots.txt', 'README.md', '.gitignore'}
BUILD = '.build/'

def change_set():
    """Every path this upload would carry: changed against origin/main, plus new
    untracked files - a stray new file at the root is exactly what this catches."""
    out = subprocess.run(['git', 'diff', '--name-only', 'origin/main'],
                         capture_output=True, text=True, check=True).stdout
    files = [l.strip() for l in out.splitlines() if l.strip()]
    st = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=all'],
                        capture_output=True, text=True, check=True).stdout
    for line in st.splitlines():
        if line.startswith('??') or line.startswith('A '):
            files.append(line[3:].strip())
    return sorted(set(files))

def bad(path):
    if '__pycache__' in path or path.endswith(('.pyc', '.pyo')):
        return True
    if path.startswith(BUILD):
        return False
    if path in ROOT_OK:
        return False
    if IMAGE.match(path):
        return False
    if '/' in path or '\\' in path:
        return True
    return not TOP.match(path)

def main():
    files = sys.argv[1:] or change_set()
    if not files:
        print('check_upload: nothing to upload')
        return 0
    bads = sorted(f for f in files if bad(f))
    if bads:
        print('UPLOAD REFUSED - %d path(s) the site does not publish:' % len(bads))
        for b in bads:
            print('  ' + b)
        print('Move them under .build/ or drop them from the change set.')
        return 1
    print('upload ok: %d file(s), all inside the published set' % len(files))
    return 0

if __name__ == '__main__':
    sys.exit(main())
