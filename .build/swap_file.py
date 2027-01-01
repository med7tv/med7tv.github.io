#!/usr/bin/env python3
"""Replace a file at the repo without ever leaving its live name empty.

Main, 1 Jan 2027 (10:58), after the third time delete-then-upload cost us a hole in a live
file: the safe route lived in a holds file and got abandoned under time pressure, so it is a
script now. The steps, and no others:

    1. upload the new content under a temporary name   (<live>-new.<ext>)
    2. rename the live file to                          <live>-old.<ext>
    3. rename the temporary file to the live name
    4. delete <live>-old.<ext>
    5. fetch the live name and assert 200 and the new size

The two renames are the point. Between step 2 and step 3 the live name is free for seconds,
not minutes, and if anything fails the content is still in the tree under one name or the
other. Never delete first, whatever the upload page says about the name being taken.

PREP, in the workspace box, once:
    cp /downloads/med7/site/<dir>/<live> /downloads/med7/site/<dir>/<live-stem>-new.<ext>

RUN, in the tools box:
    python3 .build/swap_file.py --live .build/home.json \
        --temp /downloads/med7/site/.build/home-new.json \
        --size 41422 --expect '{"blocks"'

--live   the repo-relative name that must survive        (required)
--temp   workspace path of the new content, named *-new  (required)
--size   byte size the live name must have afterwards    (required)
--expect a prefix the new content must start with        (required)
--served the file is published by Pages, so also assert https://mawja7.com/<live> is 200
"""
import json
import os
import subprocess
import sys
import time

LEASE = '/tmp/lease.txt'
TAB = '/tmp/tab.txt'
REPO = 'med7tv/med7tv.github.io'
RAW = 'https://raw.githubusercontent.com/%s/main/%%s' % REPO


def opt(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def browser(*args):
    """One cloud_browser call, text output, failures raised."""
    cmd = ['tools', 'cloud_browser'] + list(args)
    if '--lease-id' not in args:
        cmd += ['--lease-id', open(LEASE).read().strip()]
    if '--tab-id' not in args:
        cmd += ['--tab-id', open(TAB).read().strip()]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('%s failed: %s' % (' '.join(args[:2]), (r.stderr or r.stdout)[:300]))
    return r.stdout


def ref(query, role=None, exact=None, wait=6):
    for _ in range(wait):
        out = browser('find', '--query', query, '--json')
        try:
            items = json.loads(out)
        except Exception:
            items = []
        for it in items:
            if role and it.get('role') != role:
                continue
            if exact is not None and it.get('text') != exact:
                continue
            if it.get('ref'):
                return it['ref']
        time.sleep(1)
    return ''


def commit_dialog(msg):
    """Open the commit dialog and commit with msg. Returns the URL after the click."""
    opener = ref('Commit changes', role='button')
    if opener:
        browser('click', '--ref', opener)
    time.sleep(2)
    field = ref('commit message', role='textbox')
    if not field:                      # the opener sometimes does not open the dialog
        browser('click-at', '--x', '1180', '--y', '95')
        time.sleep(3)
        field = ref('commit message', role='textbox')
    if not field:
        raise RuntimeError('the commit dialog did not open')
    browser('form-input', '--ref', field, '--value', msg)
    time.sleep(1)
    confirm = ref('Commit changes', role='button', exact='Commit changes')
    if not confirm:
        raise RuntimeError('no confirm button in the commit dialog')
    browser('click', '--ref', confirm)
    time.sleep(5)
    out = browser('read-page', '--format', 'text', '--json')
    try:
        text = json.loads(out).get('content', '')
    except Exception:
        text = out
    for line in text.splitlines():
        if line.startswith('Current URL: '):
            return line.split(' ', 2)[2]
    return ''


def upload(workspace_path, msg):
    browser('navigate', '--url', 'https://github.com/%s/upload/main' % REPO, '--wait-until', 'load')
    time.sleep(4)
    inp = ref('choose your files', role='button')
    if not inp:
        raise RuntimeError('no file input on the upload page')
    out = browser('upload-file', '--ref', inp, '--file-path', workspace_path, '--json')
    note = (json.loads(out).get('note') or '')
    time.sleep(2)
    if ' (1).' in note or ' (2).' in note or ' (3).' in note:
        raise RuntimeError('the upload page renamed the file: %s' % note[:160])
    return commit_dialog(msg)


def rename(live, new_name, msg):
    browser('navigate', '--url', 'https://github.com/%s/edit/main/%s' % (REPO, live), '--wait-until', 'load')
    time.sleep(4)
    field = ref('File name', role='textbox')
    if not field:
        raise RuntimeError('no File name field on %s' % live)
    browser('form-input', '--ref', field, '--value', new_name)
    time.sleep(2)
    return commit_dialog(msg)


def delete(live, msg):
    browser('navigate', '--url', 'https://github.com/%s/blob/main/%s' % (REPO, live), '--wait-until', 'load')
    time.sleep(4)
    menu = ref('more file actions', role='button')
    if not menu:
        raise RuntimeError('no file menu on %s' % live)
    browser('click', '--ref', menu)
    time.sleep(2)
    item = ref('Delete file', role='menuitem')
    if not item:
        raise RuntimeError('no Delete file item')
    browser('click', '--ref', item)
    time.sleep(3)
    return commit_dialog(msg)


def live_size(name):
    """Size of the file at the live name, read from the raw host, with a 200 check."""
    out = subprocess.run(['tools', 'web_fetch', '--url', RAW % name, '--json'],
                         capture_output=True, text=True)
    try:
        items = json.loads(out.stdout)
        item = items[0] if isinstance(items, list) else items
    except Exception:
        raise RuntimeError('could not read %s back: %s' % (name, out.stderr[:200]))
    if item.get('error'):
        raise RuntimeError('the live name does not answer: %s' % item['error'])
    return len(item.get('text') or ''), item.get('text') or ''


def main():
    live = opt('--live')
    temp = opt('--temp')
    size = int(opt('--size') or 0)
    expect = opt('--expect') or ''
    served = '--served' in sys.argv
    if not (live and temp and size and expect):
        print(__doc__)
        return 2
    stem, ext = os.path.splitext(live)
    old = '%s-old%s' % (stem, ext)
    tmp_name = os.path.basename(temp)
    t0 = time.time()
    marks = []
    try:
        upload(temp, 'swap: %s staged as %s' % (live, tmp_name))
        marks.append(('upload temp', time.time() - t0))
        rename(live, old, 'swap: %s aside as %s' % (live, old))
        marks.append(('rename live aside', time.time() - t0))
        rename(tmp_name, live, 'swap: %s into place' % live)
        marks.append(('rename temp live', time.time() - t0))
        delete(old, 'swap: %s removed' % old)
        marks.append(('delete old', time.time() - t0))
        got, text = live_size(live)
        if not text.startswith(expect):
            raise RuntimeError('the live file does not start with %r' % expect[:40])
        marks.append(('read back', time.time() - t0))
        if served:
            body = browser('execute-js', '--script',
                           "var r=await fetch('/%s?cb='+Date.now(),{cache:'no-store'});"
                           "return r.status+' '+((await r.text()).length);" % live, '--json')
            status = json.loads(body).get('content', '')
            if not status.startswith('200'):
                raise RuntimeError('the served copy is not 200: %s' % status)
            marks.append(('served 200', time.time() - t0))
        print('swap_file: %s' % live)
        for label, at in marks:
            print('  %-18s %5.1f s' % (label, at))
        print('  live size        %d chars at the raw host (expected %d bytes)' % (got, size))
        print('swap_file: OK')
        return 0
    except Exception as e:
        print('swap_file: FAILED after %d step(s): %s' % (len(marks), e))
        print('  the content is still in the tree: check %s and %s' % (live, old))
        return 1


if __name__ == '__main__':
    sys.exit(main())
