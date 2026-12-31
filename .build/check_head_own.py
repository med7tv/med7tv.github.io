#!/usr/bin/env python3
"""Every head element that names the page must be the page's own.

Main, 30 Dec 2026 19:16, after three faults in one day with one shape: "a page may inherit
what is identical on every page, and must write everything that names the page itself."

The three faults, for the record:
  1. build_article's template carried the previous article's JSON-LD (date and picture);
  2. build_bulletin's edition inherited the shell's og:image, so a reservoir sat under a
     programme title;
  3. gen_deep's archive pages inherited the section front's structured-data url, so four
     pages declared themselves to be the front.

This guard is the cheap version of that rule: it does not care how a page was built, only
whether what it says about itself is true of itself. The allowlist below is the set of head
elements that may be inherited because they are the same on every page.

    python3 .build/check_head_own.py            # check every page
    python3 .build/check_head_own.py page.html  # check one page
"""
import glob, html as H, json, os, re, sys

SITE = 'https://mawja7.com/'

# May be inherited: identical on every page, so inheriting them says nothing false.
INHERITABLE = ('og:type', 'og:site_name', 'og:locale', 'theme-color', 'manifest',
               'apple-touch-icon', 'application-name', 'format-detection')
# The site's own mark is not a picture of any story, so it is honest on any page.
SITE_MARKS = ('icon-512.png', 'og.png', 'logo-600.png', 'favicon')

URL_KEYS = ('url', '@id', 'mainEntityOfPage', 'item', 'id')


def head_of(s):
    i = s.find('</head>')
    return s[:i + 7] if i > 0 else ''


def h1_of(s):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''


def meta(head, key):
    for attr in ('property', 'name'):
        m = re.search(r'<meta %s="%s" content="([^"]*)"' % (attr, re.escape(key)), head)
        if m:
            return m.group(1)
    return None


def ld_blocks(head):
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', head, re.S):
        try:
            out.append(json.loads(m.group(1)))
        except Exception as e:
            out.append({'__error__': str(e)})
    return out


def self_urls(obj):
    """The addresses a block claims AS ITSELF.

    Only these: a trail's items, a publisher's logo and an isPartOf site legitimately name
    other pages, and a guard that counted them would fail every page on the site.
    """
    out = []
    if not isinstance(obj, dict):
        return out
    for k in ('url', '@id'):
        if isinstance(obj.get(k), str):
            out.append(obj[k])
    mep = obj.get('mainEntityOfPage')
    if isinstance(mep, str):
        out.append(mep)
    elif isinstance(mep, dict) and isinstance(mep.get('@id'), str):
        out.append(mep['@id'])
    return out


def stem(u):
    """The picture a URL points at, ignoring the size suffix the pipeline adds.

    ...07t.jpg is the thumbnail of ...07.jpg, and -c, -p and -og are the card, portrait and
    social crops. They are one picture; a guard that counted them as two would cry wolf on
    every card on the site.
    """
    b = u.split('/')[-1]
    b = re.sub(r'-(?:t|c|p|og|b)(\.jpe?g)$', r'\1', b)
    b = re.sub(r'(\d)t(\.jpe?g)$', r'\1\2', b)
    return b


def body_images(s):
    body = s[s.find('</head>'):]
    found = re.findall(r'(?:src|url\()="?(https://mawja7\.com/[^")\s]+)', body)
    return {stem(u) for u in found}


def check(name, s, others):
    """Return a list of faults for one page. `others` maps page name -> (h1, description)."""
    out = []
    # a page the site tells search engines not to index (404, offline) is not a page the
    # site publishes, so it owes no canonical, no social card and no description; it still
    # may not claim to be another page, which the two checks below it cover.
    noindex = 'name="robots" content="noindex"' in head_of(s)
    own = SITE if name == 'index.html' else SITE + name
    head = head_of(s)
    if not head:
        return ['%s: no head' % name]
    h1 = h1_of(s)

    can = re.search(r'<link rel="canonical" href="([^"]*)"', head)
    if noindex:
        pass
    elif not can:
        out.append('%s: no canonical' % name)
    elif can.group(1) != own and not noindex:
        out.append('%s: canonical names %s' % (name, can.group(1)))

    for key in ('og:url',):
        v = meta(head, key)
        if noindex:
            break
        if not v:
            out.append('%s: no %s' % (name, key))
        elif v != own:
            out.append('%s: %s names %s' % (name, key, v))

    blocks = ld_blocks(head)
    if any('__error__' in b for b in blocks):
        out.append('%s: a JSON-LD block does not parse' % name)
    for b in blocks:
        if '__error__' in b:
            continue
        for u in self_urls(b):
            if u.startswith(SITE) and u != own:
                out.append('%s: structured data names %s' % (name, u))
                break

    imgs = body_images(s)
    for key in ('og:image', 'twitter:image'):
        v = meta(head, key)
        if noindex:
            break
        if not v:
            out.append('%s: no %s' % (name, key))
        elif (not any(m in v for m in SITE_MARKS) and stem(v) not in imgs
              and not v.split('/')[-1].startswith(name[:-5])):
            out.append('%s: %s is %s, which is not this page\'s own picture'
                       % (name, key, v.split('/')[-1]))

    is_article = '<b>نُشر:</b>' in s
    if h1 and is_article:
        for key in ('og:title', 'twitter:title'):
            v = meta(head, key)
            if v is not None and h1 not in v:
                out.append('%s: %s does not carry this page\'s h1' % (name, key))
        t = re.search(r'<title>(.*?)</title>', head, re.S)
        if t and h1 not in t.group(1):
            out.append('%s: <title> does not carry this page\'s h1' % name)

    desc = meta(head, 'description')
    if noindex:
        return out
    # 31 Dec 2026: the reel page went up carrying the clip-415 dek in og:description and
    # twitter:description, which is what Telegram builds the preview from, so the first
    # person to receive the link read another story's summary. The two share tags must say
    # what the page's own description says. brief.html and published.html are utility
    # pages with no story of their own, so they are named here rather than fixed.
    if not noindex and name not in ('brief.html', 'published.html'):
        own_desc = meta(head, 'description')
        for key in ('og:description', 'twitter:description'):
            v = meta(head, key)
            if v is None:
                out.append('%s: no %s' % (name, key))
            elif own_desc and v != own_desc:
                out.append('%s: %s does not carry this page\'s own description' % (name, key))

    if not desc:
        out.append('%s: no description' % name)
    elif h1:
        twins = [n for n, (oh, od) in others.items()
                 if n != name and od == desc and oh != h1]
        if twins:
            out.append('%s: description is %s\'s, word for word' % (name, twins[0]))
    return out


def main(argv):
    only = [a for a in argv[1:] if a.endswith('.html')]
    pages = {}
    for f in sorted(glob.glob('*.html')):
        if only and f not in only:
            continue
        s = open(f, encoding='utf8').read()
        pages[f] = s
    facts = {}
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf8').read()
        facts[f] = (h1_of(s), meta(head_of(s), 'description'))
    problems = []
    for f, s in sorted(pages.items()):
        problems += check(f, s, facts)
    if problems:
        for p in problems:
            print('FAIL', p)
        print('head ownership: FAILED, %d fault(s) over %d page(s)' % (len(problems), len(pages)))
        return 1
    print('head ownership: OK, %d page(s) name themselves and nothing else' % len(pages))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
