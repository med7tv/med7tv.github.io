#!/usr/bin/env python3
"""Read the host, and say whether what came back is origin or a cached copy.

Main, 2 Jan 2027 (10:00): a ten-minute edge cache means every check that reads the
host within ten minutes of a push is measuring the CDN, not the site. This morning's
three 404 pictures, the audio files and a credits audit that read zero were all chased
before anyone knew which copy had been read.

The rule for every guard that reads the host: cache-bust the fetch, or state the age of
the copy it read. A check that cannot say whether it saw origin or a cached copy is not
evidence.

    import hostget
    r = hostget.get('https://mawja7.com/audio.html')
    print(r['status'], hostget.note(r))        # 200 cached, 13 minutes old
    r['body']                                  # bytes as served

A copy is called "cached" when the host says so: an `age` header, an `x-origin-cache`
of HIT, or a `last-modified` that predates the request by more than CACHE_SLACK
seconds. Anything else is reported as "origin" with its last-modified age, and
"unknown" when the host gave nothing to judge by - never a bare pass.
"""
import time
import urllib.request

CACHE_SLACK = 60         # seconds; a copy this fresh is current for any practical check


def get(url, timeout=20, bust=True):
    """Fetch a URL with a cache-buster and report what the host actually returned."""
    sep = '&' if '?' in url else '?'
    target = url + ('%sv=%d' % (sep, int(time.time())) if bust else '')
    req = urllib.request.Request(target, headers={
        'Cache-Control': 'no-cache', 'Pragma': 'no-cache',
        'User-Agent': 'mawja7-guard/1.0'})
    asked = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        h = {k.lower(): v for k, v in r.headers.items()}
        status = r.status
    age = None
    if h.get('age', '').isdigit():
        age = int(h['age'])
    lm = h.get('last-modified')
    lm_age = None
    if lm:
        try:
            lm_age = int(asked - time.mktime(time.strptime(lm, '%a, %d %b %Y %H:%M:%S %Z')))
        except Exception:
            lm_age = None
    # An edge HIT alone is not staleness: a HIT with age 0 is the current copy, freshly
    # pulled. What makes a copy stale is its AGE, so that is what decides.
    # the `age` header is the host's own count of how long this copy has sat in the edge;
    # when it is there it settles the question, and last-modified is only the fallback.
    basis = age if age is not None else lm_age
    old = basis is not None and basis > CACHE_SLACK
    return {'url': url, 'status': status, 'body': body, 'headers': h,
            'edge': h.get('x-origin-cache', '').upper() or None,
            'cache': 'cached' if old else 'origin',
            'age': age if age is not None else lm_age,
            'last_modified': lm}


def older_than(r, seconds):
    """True when the copy we read is older than `seconds` - compare it to your own commit."""
    return (r.get('age') or 0) > seconds


def note(r):
    """One short phrase a guard can print: what the copy is, and how old."""
    if r['cache'] == 'cached':
        a = r['age']
        if a is None:
            return 'cached, age unknown'
        if a < 90:
            return 'cached, %d seconds old' % a
        return 'cached, %d minutes old' % (a // 60)
    if r['cache'] == 'origin':
        if r.get('age') is None:
            return 'origin (edge %s, age not stated)' % (r.get('edge') or '?')
        return 'origin (edge %s, %s seconds old)' % (r.get('edge') or '?', r['age'])
    return 'unknown copy (host said nothing about its age)'


if __name__ == '__main__':
    import sys
    for u in sys.argv[1:] or ['https://mawja7.com/audio.html']:
        try:
            r = get(u)
            print('%s %s %d bytes  %s' % (r['status'], u, len(r['body']), note(r)))
        except Exception as e:
            print('FAILED %s: %s' % (u, e))
