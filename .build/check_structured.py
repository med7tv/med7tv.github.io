#!/usr/bin/env python3
"""The test that the JSON-LD is there and says the right thing, page by page.

What it refuses:
  - a story page with no NewsArticle block, or a second one
  - a block that does not parse as JSON
  - a missing or empty headline, description, date, author, publisher, image, url or section
  - a date that is not YYYY-MM-DD, or that does not match the date the page prints
  - a headline that does not match the <h1>
  - an image, url or logo that is not an absolute https URL on our own host
  - a story page with no BreadcrumbList, or one whose last item is not the page itself
  - a homepage with no WebSite block, a section page with no CollectionPage block
  - a page whose blocks were left behind by an older build (no markers)

Usage:
    python3 .build/check_structured.py           # the checkout
    python3 .build/check_structured.py --live    # what mawja7.com serves
"""
import glob
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE) + '/'
sys.path.insert(0, HERE)
import structured as st

SECTION_PAGES = {'tangier.html', 'politics.html', 'economy.html', 'sports.html', 'culture.html',
                 'world.html', 'society.html', 'health.html', 'tech.html', 'video.html'}
NEEDED = ('headline', 'description', 'datePublished', 'dateModified', 'author', 'publisher',
          'image', 'mainEntityOfPage', 'url', 'articleSection')


def blocks_of(page):
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            out.append(json.loads(m.group(1)))
        except Exception as e:
            out.append({'__error__': str(e)})
    return out


def check_article(name, page, problems):
    blocks = blocks_of(page)
    arts = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'NewsArticle']
    trails = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'BreadcrumbList']
    if any('__error__' in b for b in blocks):
        problems.append('%s: a JSON-LD block does not parse: %s'
                        % (name, [b['__error__'] for b in blocks if '__error__' in b][0]))
        return
    if not arts:
        problems.append('%s: no NewsArticle block' % name)
        return
    if len(arts) > 1:
        problems.append('%s: %d NewsArticle blocks' % (name, len(arts)))
    a = arts[0]
    for k in NEEDED:
        if not a.get(k):
            problems.append('%s: NewsArticle has no %s' % (name, k))
    f = st.page_facts(page)
    for k in ('datePublished', 'dateModified'):
        if a.get(k) and not re.match(r'^\d{4}-\d{2}-\d{2}$', str(a[k])):
            problems.append('%s: %s is not YYYY-MM-DD (%r)' % (name, k, a[k]))
    if a.get('datePublished') and f['date'] and a['datePublished'] != f['date']:
        problems.append('%s: datePublished %s but the page prints %s'
                        % (name, a['datePublished'], f['date']))
    if a.get('headline') and f['title'] and a['headline'] != f['title']:
        problems.append('%s: headline does not match the h1' % name)
    if a.get('articleSection') and f['section'] and a['articleSection'] != f['section']:
        problems.append('%s: articleSection %r is not the page section %r'
                        % (name, a['articleSection'], f['section']))
    for field in ('url', 'image'):
        v = a.get(field)
        v = v[0] if isinstance(v, list) and v else v
        if isinstance(v, str) and not v.startswith('https://mawja7.com/'):
            problems.append('%s: %s is not an absolute URL on our host (%r)' % (name, field, v))
    pub = a.get('publisher') or {}
    logo = (pub.get('logo') or {}).get('url') if isinstance(pub, dict) else ''
    if not logo or not str(logo).startswith('https://mawja7.com/'):
        problems.append('%s: publisher has no logo on our host' % name)
    if not trails:
        problems.append('%s: no BreadcrumbList' % name)
    else:
        items = trails[0].get('itemListElement') or []
        if len(items) < 3:
            problems.append('%s: BreadcrumbList has %d item(s)' % (name, len(items)))
        elif items[-1].get('item') != a.get('url'):
            problems.append('%s: BreadcrumbList does not end on the page itself' % name)


BULLETIN_EDITION = re.compile(r'^bulletin-\d{4}-\d{2}-\d{2}-\d+\.html$')
BULLETIN_INDEX = 'bulletin.html'
BULLETIN_NAME = 'دقيقة مع موجة 7'


def check_bulletin_edition(name, page, problems):
    """A bulletin edition: an Article with the edition's own date, and a trail back to the index.

    It is not a news story, so a NewsArticle block here is a failure, not a pass.
    """
    blocks = blocks_of(page)
    if any(isinstance(b, dict) and b.get('@type') == 'NewsArticle' for b in blocks):
        problems.append('%s: a bulletin edition is an Article, not a NewsArticle' % name)
    arts = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'Article']
    trails = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'BreadcrumbList']
    if any('__error__' in b for b in blocks):
        problems.append('%s: a JSON-LD block does not parse' % name)
        return
    if not arts:
        problems.append('%s: no Article block' % name)
        return
    if len(arts) > 1:
        problems.append('%s: %d Article blocks' % (name, len(arts)))
    a = arts[0]
    for k in ('headline', 'description', 'datePublished', 'dateModified', 'author', 'publisher',
              'image', 'url'):
        if not a.get(k):
            problems.append('%s: Article has no %s' % (name, k))
    f = st.page_facts(page)
    for k in ('datePublished', 'dateModified'):
        if a.get(k) and not re.match(r'^\d{4}-\d{2}-\d{2}$', str(a[k])):
            problems.append('%s: %s is not YYYY-MM-DD (%r)' % (name, k, a[k]))
    if a.get('datePublished') and f['date'] and a['datePublished'] != f['date']:
        problems.append('%s: datePublished %s but the page prints %s'
                        % (name, a['datePublished'], f['date']))
    if a.get('headline') and f['title'] and a['headline'] != f['title']:
        problems.append('%s: headline does not match the h1' % name)
    for field in ('url', 'image'):
        v = a.get(field)
        v = v[0] if isinstance(v, list) and v else v
        if isinstance(v, str) and not v.startswith('https://mawja7.com/'):
            problems.append('%s: %s is not an absolute URL on our host (%r)' % (name, field, v))
    pub = a.get('publisher') or {}
    logo = (pub.get('logo') or {}).get('url') if isinstance(pub, dict) else ''
    if not logo or not str(logo).startswith('https://mawja7.com/'):
        problems.append('%s: publisher has no logo on our host' % name)
    if not trails:
        problems.append('%s: no BreadcrumbList' % name)
    else:
        items = trails[0].get('itemListElement') or []
        if len(items) < 3:
            problems.append('%s: BreadcrumbList has %d item(s)' % (name, len(items)))
        elif items[-1].get('item') != a.get('url'):
            problems.append('%s: BreadcrumbList does not end on the page itself' % name)
        elif (items[1].get('item') or '') != st.SITE + BULLETIN_INDEX:
            problems.append('%s: BreadcrumbList does not go back to %s' % (name, BULLETIN_INDEX))


def check_bulletin_index(name, page, problems):
    """The bulletin front page: a collection of editions, with the editions listed in it."""
    blocks = blocks_of(page)
    colls = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'CollectionPage']
    if not colls:
        problems.append('%s: no CollectionPage block' % name)
        return
    coll = colls[0]
    if coll.get('name') != BULLETIN_NAME:
        problems.append('%s: CollectionPage name is %r' % (name, coll.get('name')))
    if not str(coll.get('url') or '').startswith('https://mawja7.com/'):
        problems.append('%s: CollectionPage url is %r' % (name, coll.get('url')))
    editions = re.findall(r'<a class="bcard" href="([^"]+)"', page)
    items = ((coll.get('mainEntity') or {}).get('itemListElement') or [])
    if editions and len(items) != len(editions):
        problems.append('%s: %d edition card(s) on the page but %d in the ItemList'
                        % (name, len(editions), len(items)))
    if not editions:
        problems.append('%s: the index lists no edition card at all' % name)
    if not any(isinstance(b, dict) and b.get('@type') == 'BreadcrumbList' for b in blocks):
        problems.append('%s: no BreadcrumbList' % name)


def check_home(name, page, problems):
    blocks = blocks_of(page)
    if not any(isinstance(b, dict) and b.get('@type') == 'WebSite' for b in blocks):
        problems.append('%s: no WebSite block' % name)
        return
    site = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'WebSite'][0]
    if site.get('url') != st.SITE:
        problems.append('%s: WebSite url is %r' % (name, site.get('url')))
    if not site.get('potentialAction'):
        problems.append('%s: WebSite has no search action' % name)


def check_section(name, page, problems):
    blocks = blocks_of(page)
    if not any(isinstance(b, dict) and b.get('@type') == 'CollectionPage' for b in blocks):
        problems.append('%s: no CollectionPage block' % name)
    if not any(isinstance(b, dict) and b.get('@type') == 'BreadcrumbList' for b in blocks):
        problems.append('%s: no BreadcrumbList' % name)


def sitemap_gap():
    """Pages the sitemap promises and the tree does not have.

    25 Dec 2026: this guard printed "structured data ok" over 392 pages with index.html moved
    aside, one fewer than it checks normally, and never said a page was missing.
    """
    import re as _re
    sm = SITE + 'sitemap.xml'
    if not os.path.exists(sm):
        return ['sitemap.xml is missing']
    urls = _re.findall(r'<loc>([^<]+)</loc>', open(sm, encoding='utf8').read())
    def page_of(u):
        n = u.rsplit('/', 1)[-1]
        return 'index.html' if not n or not n.endswith('.html') else n
    return sorted(n for n in (page_of(u) for u in urls) if not os.path.exists(SITE + n))


def main():
    live = '--live' in sys.argv
    gap = sitemap_gap()
    if gap:
        print('FAIL structured data: %d page(s) the sitemap lists are missing from the tree: %s'
              % (len(gap), ', '.join(gap[:10])))
        return 1
    pages = {}
    if live:
        for path in sorted(glob.glob(SITE + '*.html')):
            name = os.path.basename(path)
            page = open(path, encoding='utf8').read()
            if not (st.page_facts(page)['article'] or name in SECTION_PAGES or name == 'index.html'):
                continue
            try:
                pages[name] = urllib.request.urlopen(
                    urllib.request.Request('https://mawja7.com/' + name,
                                           headers={'User-Agent': 'Mozilla/5.0'}), timeout=20
                ).read().decode('utf8', 'replace')
            except Exception as e:
                pages[name] = ''
                print('FETCH FAILED', name, e)
    else:
        for path in sorted(glob.glob(SITE + '*.html')):
            name = os.path.basename(path)
            page = open(path, encoding='utf8').read()
            if st.page_facts(page)['article'] or name in SECTION_PAGES or name == 'index.html':
                pages[name] = page

    problems = []
    for name, page in sorted(pages.items()):
        if st.START not in page:
            problems.append('%s: carries no JSON-LD at all' % name)
            continue
        if name == 'index.html':
            check_home(name, page, problems)
        elif name == BULLETIN_INDEX:
            check_bulletin_index(name, page, problems)
        elif BULLETIN_EDITION.match(name):
            check_bulletin_edition(name, page, problems)
        elif name in SECTION_PAGES:
            check_section(name, page, problems)
        else:
            check_article(name, page, problems)
    if problems:
        for p in problems[:40]:
            print('FAIL', p)
        print('structured data: %d problem(s) over %d page(s)' % (len(problems), len(pages)))
        return 1
    print('structured data ok: %d page(s) carry valid JSON-LD' % len(pages))
    return 0


if __name__ == '__main__':
    sys.exit(main())
