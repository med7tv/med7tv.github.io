#!/usr/bin/env python3
"""Serve every photograph from our own host: download each off-site image once, keep it in
images/ with a 400px thumbnail, and point every reference at the local copy.

Usage:
    python3 .build/localise_images.py --scan      # what is still off-site, change nothing
    python3 .build/localise_images.py             # download, resize, rewrite, report
    python3 .build/localise_images.py --rewrite   # rewrite references only (images already on disk)

Why: a hotlinked photograph goes blank the day the source moves, blocks us or goes down, and
Pexels ignores the width we ask for often enough to ship multi-megabyte files to phones. After
this pass nothing on the site points at another host, and .build/check_content.py refuses any
page that does.

The name of each file is the first ten hex characters of the SHA-1 of the bytes we downloaded,
so the same photograph always lands on the same name. .build/images.json keeps the record:
photo id, source URL, local file, size.
"""
import glob
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request

from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
MANIFEST = SITE + '.build/images.json'
UA = {'User-Agent': 'Mozilla/5.0 (med7 image localiser)'}
FULL_W = 1200
THUMB = (400, 207)
OFFSITE = re.compile(r'https?://(?!mawja7\.com)[^\s"\'<>)\\]*?\.(?:jpg|jpeg|png|webp)(?:\?[^\s"\'<>)\\]*)?', re.I)
WIDTH = re.compile(r'[?&]w=(\d+)')

TEXT_FILES = None


def text_files():
    out = glob.glob(SITE + '*.html') + glob.glob(SITE + '.build/*.json')
    # images.json is the record of where each photograph came from: its source URLs are
    # history, not references, so it is never scanned or rewritten
    out = [f for f in out if not f.endswith('.build/images.json')]
    out += glob.glob(SITE + '.build/articles/*.json')
    out += [SITE + f for f in ('idx.js', 'radio.js')]
    return [f for f in out if os.path.exists(f)]


def collect():
    """Every off-site image URL, in both the raw and the HTML-escaped spelling."""
    found = {}
    for f in text_files():
        s = open(f, encoding='utf8').read()
        for u in OFFSITE.findall(s):
            raw = u.replace('&amp;', '&')
            found.setdefault(raw, set()).add(f)
    return found


def photo_id(url):
    m = re.search(r'/photos/(\d+)/', url)
    return m.group(1) if m else url


def source_url(url):
    """Ask for the biggest, uncropped version of the same photograph."""
    u = re.sub(r'[?&](h|fit|crop)=\w+', '', url)
    if WIDTH.search(u):
        u = WIDTH.sub('&w=%d' % FULL_W, u, count=1)
    else:
        u += ('&' if '?' in u else '?') + 'w=%d' % FULL_W
    return u.replace('?&', '?').replace('&&', '&')


def width_of(url):
    m = WIDTH.search(url)
    return int(m.group(1)) if m else 1200


def download(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                print('  FAIL', url, e)
                return None
            time.sleep(2 + i * 3)
    return None


def store(raw):
    """Save the full image and its thumbnail under the hash of the downloaded bytes."""
    name = hashlib.sha1(raw).hexdigest()[:10]
    im = Image.open(io.BytesIO(raw)).convert('RGB')
    if im.width > FULL_W:
        im = im.resize((FULL_W, round(im.height * FULL_W / im.width)), Image.LANCZOS)
    full = SITE + 'images/%s.jpg' % name
    thumb = SITE + 'images/%st.jpg' % name
    # write to a part file and rename, so a killed run never leaves half a photograph
    if not os.path.exists(full):
        im.save(full + '.part', 'JPEG', quality=80, optimize=True, progressive=True)
        os.replace(full + '.part', full)
    if not os.path.exists(thumb):
        ImageOps.fit(im, THUMB, method=Image.LANCZOS, centering=(0.5, 0.35)).save(
            thumb + '.part', 'JPEG', quality=78, optimize=True, progressive=True)
        os.replace(thumb + '.part', thumb)
    return name, os.path.getsize(full), os.path.getsize(thumb)


def main():
    scan = '--scan' in sys.argv
    rewrite_only = '--rewrite' in sys.argv
    found = collect()
    ids = {}
    for url in found:
        ids.setdefault(photo_id(url), []).append(url)
    print('off-site photographs: %d unique, %d references in %d files'
          % (len(ids), len(found), len({f for fs in found.values() for f in fs})))
    if scan:
        for pid in sorted(ids)[:10]:
            print('  ', pid, ids[pid][0][:100])
        return 0

    manifest = json.load(open(MANIFEST, encoding='utf8')) if os.path.exists(MANIFEST) else {}
    todo = [pid for pid in ids if pid not in manifest]
    print('to download: %d (already recorded: %d)' % (len(todo), len(manifest) - 0))

    if not rewrite_only and todo:
        def work(pid):
            src = source_url(sorted(ids[pid], key=width_of)[-1])
            raw = download(src)
            if raw is None:
                return pid, None
            try:
                name, fs, ts = store(raw)
            except Exception as e:
                print('  FAIL decode', pid, e)
                return pid, None
            return pid, {'source': src, 'file': name, 'bytes': fs, 'thumb_bytes': ts}

        with ThreadPoolExecutor(6) as ex:
            for i, (pid, rec) in enumerate(ex.map(work, todo), 1):
                if rec:
                    manifest[pid] = rec
                if i % 25 == 0:
                    print('  downloaded %d/%d' % (i, len(todo)))
                    json.dump(manifest, open(MANIFEST, 'w', encoding='utf8'),
                              ensure_ascii=False, indent=1, sort_keys=True)
        json.dump(manifest, open(MANIFEST, 'w', encoding='utf8'),
                  ensure_ascii=False, indent=1, sort_keys=True)

    # ---- rewrite every reference
    changed, refs = 0, 0
    for f in text_files():
        s = open(f, encoding='utf8').read()
        out = s
        for url, where in found.items():
            rec = manifest.get(photo_id(url))
            if not rec:
                continue
            local = ('https://mawja7.com/images/%st.jpg' % rec['file']
                     if width_of(url) <= 400 else
                     'https://mawja7.com/images/%s.jpg' % rec['file'])
            for form in (url, url.replace('&', '&amp;')):
                if form in out:
                    refs += out.count(form)
                    out = out.replace(form, local)
        if out != s:
            open(f, 'w', encoding='utf8').write(out)
            changed += 1
    print('references rewritten: %d in %d file(s)' % (refs, changed))

    left = collect()
    print('still off-site: %d reference(s) to %d photograph(s)' % (len(left), len({photo_id(u) for u in left})))
    for u in list(left)[:8]:
        print('  LEFT', u[:110])
    return 0 if not left else 1


if __name__ == '__main__':
    sys.exit(main())
