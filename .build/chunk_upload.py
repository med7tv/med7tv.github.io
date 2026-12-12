#!/usr/bin/env python3
"""Cut a set of site files into page-sized JS chunks for the GitHub web upload.

The browser cannot read files from this machine, so each file is base64-encoded
into small chunks that are evaluated into window.__B in the page, then handed to
the upload page's file input as real File objects.

Usage:
    python3 chunk_upload.py OUTDIR file1 file2 ...
Each chunk is c00.js, c01.js ... Run them in order; the last one to touch a name
wins, so never interleave two uploads without reloading the page.
"""
import base64, json, os, sys, shutil

SITE = os.environ.get('MED7_SITE', '.') + '/'
CHUNK = 240000          # base64 characters per chunk, under the 262145-byte limit

out, files = sys.argv[1], sys.argv[2:]
shutil.rmtree(out, ignore_errors=True)
os.makedirs(out)
n = 0
for f in files:
    b = base64.b64encode(open(SITE + f, 'rb').read()).decode()
    for i in range(0, len(b), CHUNK):
        js = ('(window.__B=window.__B||{})[' + json.dumps(f) + ']=(window.__B['
              + json.dumps(f) + ']||"")+' + json.dumps(b[i:i + CHUNK]) + ';0;')
        open(os.path.join(out, 'c%02d.js' % n), 'w').write(js)
        n += 1
    print(f, os.path.getsize(SITE + f), 'bytes')
print('chunks', n, 'in', out)
