#!/usr/bin/env python3
"""Validate one article data file before anything is built from it.

Usage:
    python3 .build/article_schema.py .build/articles/<slug>.json

The data file is the news side's: it carries the article as plain text. This
script says whether the build may use it, and writes nothing.

A file that fails prints one line per problem and exits non-zero. The build runs
this first and stops on any problem, so a bad file never reaches a page.

The last check is the one that matters most: a title, short, dek or summary that
is identical to a published article's stops the build. Not similar, identical.
"""
import json
import os
import re
import sys
import html
import datetime

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'

# section name -> the page it belongs to, and the colour class its blocks carry
SECTIONS = {
    'اقتصاد': ('economy.html', 'c-economy'),
    'مجتمع': ('society.html', 'c-society'),
    'طنجة': ('tangier.html', 'c-tangier'),
    'سياسة': ('politics.html', 'c-politics'),
    'رياضة': ('sports.html', 'c-sports'),
    'ثقافة وفن': ('culture.html', 'c-culture'),
    'حول العالم': ('world.html', 'c-world'),
    'صحة': ('health.html', 'c-health'),
    'علوم وتكنولوجيا': ('tech.html', 'c-tech'),
    # 31 Dec 2026: the video section was withdrawn from the site (video.html deleted, nav entry
    # gone), so its row is removed here too. It had been left as a one-element tuple ('c-video'),
    # which crashed site_text() with 'too many values to unpack' and took every article build with it.
}

# Main, 18 Dec 2026 (a rule as much as a fix): the line under the headline is the day the
# story became READABLE ON THE SITE - the day it first answered publicly with its own
# picture, routed through its section, for a reader who did not know the address. The body
# carries the day the EVENT happened, and the two are never the same line. A story held for
# a picture is dated the day it actually appears, not the day it was written, and not the
# day of the event it reports. check_pubdate() enforces the part a machine can see: a page
# may not claim a publication date earlier than the day it was first committed.
# Drissi, 17 Dec 2026: a story with no usable picture runs without one rather than with an
# unrelated picture, so the picture and its alt text are required together only when the
# story carries a picture.
REQUIRED = ('section', 'title', 'short', 'dek', 'body', 'summary', 'keys',
            'sources', 'slug')
# brief: the desk's one-line attributed brief, shown in the «الأخبار باختصار» strip and
# on brief.html when present. Without one those surfaces use the headline (24 Dec 2026).
# printed_sources: the lines the page prints under the story, exactly as it prints them.
# 2 Jan 2027 (main): a field of the record, not a by-product of which sources carry URLs.
OPTIONAL = ('fignote', 'date', 'clip', 'brief', 'byline', 'imagereview', 'image', 'alt', 'fit', 'maxw', 'aspect', 'seealso',
            'obituary', 'printed_sources')

# Drissi's image rule (14 Dec 2026): every picture is looked at, pixel by pixel, before it
# goes up, and the item records who looked and when. Items dated before that day predate
# the rule and are not backfilled with reviews nobody did.
IMAGE_REVIEW_FROM = (2026, 12, 14)
IMAGE_REVIEW = re.compile(r'^clean\s*[·•|,]\s*(\S.*?)\s*[·•|,]\s*(\d{4})-(\d{2})-(\d{2})$')
MONTHS_AR = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ماي': 5, 'يونيو': 6,
             'يوليوز': 7, 'غشت': 8, 'شتنبر': 9, 'أكتوبر': 10, 'نونبر': 11, 'دجنبر': 12}


def item_date(data):
    """The item's publication day as (y, m, d), from the ISO or the Arabic date line."""
    raw = (data.get('date') or '').strip()
    m = re.match(r'^(\d{4})-(\d{1,2})-(\d{1,2})$', raw)
    if m:
        return tuple(int(x) for x in m.groups())
    m = re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})', raw)
    if m:
        return (int(m.group(3)), MONTHS_AR.get(m.group(2), 0), int(m.group(1)))
    return (0, 0, 0)


def imagereview_problems(data):
    """Why this item's picture review is not recorded, or [] when it is.

    Only items dated on or after IMAGE_REVIEW_FROM are held to it: an older item never had
    its pixels checked by anyone, and a review written for it now would be a fiction.
    """
    if item_date(data) < IMAGE_REVIEW_FROM:
        return []
    raw = data.get('imagereview')
    # Main, 30 Dec 2026 (17:37): the shape is printed, not discovered by being refused. An item
    # that arrives with a prose paragraph gets back the exact line to write, ready to paste.
    example = 'clean · publisher opened the frame at 2400x1350, <what is in it>, <what it is not> · %s' \
              % datetime.date.today().isoformat()
    if not isinstance(raw, str) or not raw.strip():
        return ['imagereview: missing. Write exactly: "%s"' % example]
    m = IMAGE_REVIEW.match(raw.strip())
    if not m:
        return ['imagereview: %r is not the line the schema reads. Write exactly: "%s" — the only '
                'fixed parts are the word clean, the separators ·, and the date at the end.'
                % (raw.strip()[:60], example)]
    who, y, mo, d = m.groups()
    try:
        day = datetime.date(int(y), int(mo), int(d))
    except ValueError:
        return ['imagereview: %s-%s-%s is not a date' % (y, mo, d)]
    if day > datetime.date.today():
        return ['imagereview: %s is in the future' % day.isoformat()]
    if len(who.strip()) < 3:
        return ['imagereview: %r does not name who looked' % who]
    return []

# The only sources a reader is ever told about, and only on the picture itself.
# Drissi's rule (15 Dec 2026): no credit line under any picture; attribution survives
# for a large outlet alone. Local papers and local sites get no mention at all.
MAJOR_OUTLETS = [
    ('reuters', 'Reuters'), ('associated press', 'AP'), ('ap images', 'AP'),
    ('agence france-presse', 'AFP'), ('agence france presse', 'AFP'), ('afp', 'AFP'),
    ('ap', 'AP'),
    ('al jazeera', 'Al Jazeera'), ('cnn', 'CNN'), ('bbc', 'BBC'),
    ('new york times', 'The New York Times'), ('washington post', 'The Washington Post'),
    ('guardian', 'The Guardian'), ('euronews', 'Euronews'), ('sky news', 'Sky News'),
    ('france 24', 'France 24'), ('france24', 'France 24'), ('le monde', 'Le Monde'),
    ('el país', 'El País'), ('el pais', 'El País'), ('bloomberg', 'Bloomberg'),
    ('getty images', 'Getty Images'), ('getty', 'Getty Images'),
    ('shutterstock', 'Shutterstock'), ('financial times', 'Financial Times'),
    ('the telegraph', 'The Telegraph'), ('telegraph', 'The Telegraph'),
    ('los angeles times', 'Los Angeles Times'), ('usa today', 'USA Today'),
    ('nbc news', 'NBC News'), ('cbs news', 'CBS News'), ('abc news', 'ABC News'),
    ('npr', 'NPR'), ('politico', 'Politico'), ('axios', 'Axios'), ('forbes', 'Forbes'),
    ('the times', 'The Times'), ('the atlantic', 'The Atlantic'), ('time magazine', 'TIME'),
    ('xinhua', 'Xinhua'), ('tass', 'TASS'), ('dpa', 'DPA'), ('efe', 'EFE'),
    ('ansa', 'ANSA'), ('anadolu', 'Anadolu Agency'), ('le figaro', 'Le Figaro'),
    ('der spiegel', 'Der Spiegel'), ('the economist', 'The Economist'),
]


def major_outlet(raw):
    """The canonical name of a large outlet named in the credit, or '' for none.

    Short aliases (AP, AFP, CNN) count only as whole words, so a local name that
    happens to contain those letters is not read as a wire service.
    """
    low = (raw or '').lower()
    for alias, canon in MAJOR_OUTLETS:
        if len(alias) <= 4:
            if re.search(r'(?<![a-z])' + re.escape(alias) + r'(?![a-z])', low):
                return canon
        elif alias in low:
            return canon
    return ''



_CREDITS_CACHE = None
# (arrived, canonical) for every licence this validation normalised; the builder writes them back
LICENCE_NORMALISED = []


def credit_photographer(url):
    """The photographer .build/credits.json holds for this picture, or ''.

    Main, 30 Dec 2026: an illustrative frame carries an empty credit line, so a licence that
    needs attribution is satisfied in our own registry instead. The registry is keyed by the
    file's name, sometimes with its images/ folder; a variant suffix or a stem match is enough.
    """
    global _CREDITS_CACHE
    if _CREDITS_CACHE is None:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            '.build', 'credits.json')
        try:
            _CREDITS_CACHE = json.load(open(path, encoding='utf8'))
        except Exception:
            _CREDITS_CACHE = {}
    if not isinstance(url, str) or not url:
        return ''
    name = url.rsplit('/', 1)[-1]
    stem = name.split('.')[0]
    for key, row in _CREDITS_CACHE.items():
        if not isinstance(row, dict):
            continue
        kname = key.rsplit('/', 1)[-1]
        if kname == name or kname.split('.')[0] == stem:
            who = (row.get('photographer') or '').strip()
            if who:
                return who
    return ''

# Main, 30 Dec 2026 (17:37): one canonical list of licences and a mapping into it from the
# forms that actually arrive. Repairing «ملكية عامة» into «Public domain» at publish time twice
# in one evening is a shape nobody wrote down for the person who writes the item, so the shape
# lives here now: a known form is normalised and carried on, an unknown one is refused by name.
LICENCES = {
    # public domain
    'public domain': 'Public domain', 'public domain (nasa)': 'Public domain (NASA)',
    'pd': 'Public domain', 'pd-usgov': 'Public domain', 'pd-usgov-nasa': 'Public domain (NASA)',
    'ملكية عامة': 'Public domain', 'ملكية عامة (nasa)': 'Public domain (NASA)',
    'creative commons zero': 'CC0', 'cc0': 'CC0', 'cc zero': 'CC0',
    # creative commons
    'cc by 2.0': 'CC BY 2.0', 'cc-by 2.0': 'CC BY 2.0', 'cc by 2': 'CC BY 2.0',
    'cc by 3.0': 'CC BY 3.0', 'cc by 4.0': 'CC BY 4.0', 'cc-by-4.0': 'CC BY 4.0',
    'cc by-sa 2.0': 'CC BY-SA 2.0', 'cc by-sa 4.0': 'CC BY-SA 4.0',
    'cc-by-sa-4.0': 'CC BY-SA 4.0', 'cc by sa 4.0': 'CC BY-SA 4.0',
    'رخصة المشاع الإبداعي نَسب المُصنَّف - المشاركة بالمثل 4.0': 'CC BY-SA 4.0',
    'رخصة المشاع الإبداعي نَسب المُصنَّف 4.0': 'CC BY 4.0',
    'رخصة المشاع الإبداعي، نَسب المُصنَّف - المشاركة بالمثل 4.0': 'CC BY-SA 4.0',
    # stock and site licences
    'pexels license': 'Pexels License', 'pexels licence': 'Pexels License',
    'pexels': 'Pexels License', 'رخصة بيكسلز': 'Pexels License',
    'unsplash license': 'Unsplash License',
    # reserved and unknown
    'all rights reserved': 'All rights reserved', 'جميع الحقوق محفوظة': 'All rights reserved',
    'cc by-sa 3.0': 'CC BY-SA 3.0', 'cc by 3': 'CC BY 3.0',
    'public domain (pd-pre1978)': 'Public domain',
    'mawja7': 'Mawja7 (own work)', 'موجة 7': 'Mawja7 (own work)',
    'official photo, all rights reserved': 'All rights reserved',
    'official fifa photo': 'All rights reserved',
    'screenshot of the official portal': 'Screenshot (institutional)',
    'cc by': 'CC BY',
    # Drissi's 28 Dec decision: these frames stay, recorded as outlet-sourced. The licence field
    # names what they are; the outlet itself lives in the credits row and never on a page.
    'hesPress، صورة منبر واحد'.lower(): 'Outlet-sourced (28 Dec decision)',
    'the tribune، صورة صحافية، الإشارة إلى المصدر': 'Outlet-sourced (28 Dec decision)',
    'le matin sports، صورة صحافية من خبر الوفاة، الإشارة إلى المصدر': 'Outlet-sourced (28 Dec decision)',
    'al jazeera net، صورة من الحساب الرسمي للفنان، تنشر مع الإشارة إلى المصدر': 'Outlet-sourced (28 Dec decision)',
    'tanger news، صورة صحافية، الإشارة إلى المصدر': 'Outlet-sourced (28 Dec decision)',
    'reuters، صورة وكالة، الإشارة إلى المصدر': 'Outlet-sourced (28 Dec decision)',
    'who، صورة منبر واحد': 'Outlet-sourced (28 Dec decision)',
    'tanjanews': 'Outlet-sourced (28 Dec decision)',
    'larachenews، صورة الاجتماع، الإشارة إلى المصدر': 'Outlet-sourced (28 Dec decision)',
    'ملك عام (nasa)': 'Public domain (NASA)',
    'unknown': 'Unknown', 'undated': 'Unknown', 'غير معروف': 'Unknown',
    'غير محدد': 'Unknown', 'بدون تاريخ': 'Unknown', '': 'Unknown',
}


def normalise_licence(lic):
    """The canonical licence for a form that arrives, or None when the form is unknown.

    An exact form wins. A form that opens with a canonical licence and then explains itself
    («CC BY 4.0، شكل من مقال علمي مفتوح الوصول…») is that licence: the words after it say where
    the picture came from, not what the terms are. Anything else is refused and named, which is
    how the debt stays visible instead of being guessed into a licence it is not.
    """
    key = re.sub(r'\s+', ' ', (lic or '').strip()).lower()
    if key in LICENCES:
        return LICENCES[key]
    for form, canonical in sorted(LICENCES.items(), key=lambda kv: -len(kv[0])):
        if len(form) < 4 or form in ('pd', 'cc0'):
            continue
        if key.startswith(form) and re.match(r'[\s،,:(—-]', key[len(form):len(form) + 1] or ' '):
            return canonical
    return None


def needs_attribution(lic):
    """A licence whose terms require naming the author: CC BY, CC BY-SA."""
    return bool(re.search(r'CC[\s-]?BY', lic or '', re.I))

# pages that are not articles, so they hold no article fields
LIST_PAGES = ('index.html', 'audio.html', 'radio.html', 'search.html', 'published.html')


def norm(s):
    return re.sub(r'\s+', ' ', (s or '')).strip()


def check_plain(errors, where, value):
    if isinstance(value, str) and ('<' in value or '>' in value):
        errors.append('%s: carries HTML markup; the data file holds plain text' % where)


def site_text(site=SITE):
    """Every field the identity guard compares, read from the pages and the clip list."""
    idx = {'title': {}, 'dek': {}, 'summary': {}, 'short': {}}
    section_pages = {p for p, _ in SECTIONS.values()}
    for name in sorted(os.listdir(site)):
        if not name.endswith('.html') or name in LIST_PAGES or name in section_pages:
            continue
        page = open(site + name, encoding='utf8').read()
        if '<main class="wrap artw">' not in page:
            continue
        for field, pat in (('title', r'<h1>(.*?)</h1>'),
                           ('dek', r'<p class="sub">(.*?)</p>'),
                           ('summary', r'data-sum>.*?</button><p>(.*?)</p>')):
            m = re.search(pat, page, re.S)
            if not m:
                continue
            v = norm(html.unescape(re.sub(r'<[^>]+>', '', m.group(1))))
            if v:
                idx[field].setdefault(v, name)
    audio = site + 'audio.html'
    if os.path.exists(audio):
        for m in re.finditer(r'<div class="ar-t"><a href="([^"]+)">([^<]*)</a></div>',
                             open(audio, encoding='utf8').read()):
            v = norm(html.unescape(m.group(2)))
            if v:
                idx['short'].setdefault(v, m.group(1))
    reg = site + '.build/clips.json'
    if os.path.exists(reg):
        for r in json.load(open(reg, encoding='utf8')):
            v = norm(r.get('t'))
            if v:
                idx['short'].setdefault(v, r.get('u', ''))
    return idx


def validate(data, site=SITE):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ['the file is not a JSON object'], warnings

    for k in data:
        if k not in REQUIRED and k not in OPTIONAL:
            warnings.append('%s: not part of the shape, ignored by the build' % k)
    for k in REQUIRED:
        if k not in data:
            errors.append('%s: missing' % k)
    pic = data.get('image')
    if pic is not None:
        for k in ('image', 'alt'):
            if k not in data:
                errors.append('%s: missing' % k)
    elif norm(data.get('alt') or ''):
        warnings.append('alt: ignored, this story carries no picture')
    if errors:
        return errors, warnings

    for k in ('section', 'title', 'short', 'dek', 'summary', 'slug'):
        v = data.get(k)
        if not isinstance(v, str) or not norm(v):
            errors.append('%s: empty' % k)
        else:
            check_plain(errors, k, v)
    _no_pic = isinstance(data.get('image'), dict) and (data['image'] or {}).get('removed')
    if data.get('fignote') is not None and not (_no_pic and not norm(str(data.get('fignote') or ''))):
        if not isinstance(data['fignote'], str) or not norm(data['fignote']):
            errors.append('fignote: empty')
        else:
            check_plain(errors, 'fignote', data['fignote'])

    if data.get('byline') is not None:
        by = data['byline']
        if not isinstance(by, str):
            errors.append('byline: needs a place name or an empty string')
        elif by.strip():
            if len(by.strip()) > 25 or '<' in by or re.search(r'\d', by):
                errors.append('byline: %r is not a short place name' % by)
            elif by.strip() == 'طنجة' and data.get('section') != 'طنجة':
                warnings.append('byline: طنجة on a %s story; keep it only if the story '
                                'happens in Tangier' % data.get('section'))

    if data.get('section') not in SECTIONS:
        errors.append('section: %r is not one of %s' % (data.get('section'), '، '.join(SECTIONS)))

    slug = data.get('slug') or ''
    if slug and not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', slug):
        errors.append('slug: %r is not a lowercase hyphenated name' % slug)
    elif slug and os.path.exists(site + slug + '.html'):
        errors.append('slug: %s already exists; a new item needs its own name' % (slug + '.html'))

    body = data.get('body')
    if not isinstance(body, list) or not body:
        errors.append('body: needs a list of plain paragraphs')
    else:
        for n, p in enumerate(body, 1):
            if not isinstance(p, str) or not norm(p):
                errors.append('body %d: empty paragraph' % n)
            else:
                check_plain(errors, 'body %d' % n, p)

    keys = data.get('keys')
    if not isinstance(keys, list) or len(keys) < 2:
        errors.append('keys: needs at least two key points')
    else:
        for n, k in enumerate(keys, 1):
            if not isinstance(k, str) or not norm(k):
                errors.append('keys %d: empty' % n)
            else:
                check_plain(errors, 'keys %d' % n, k)

    # 2 Jan 2027 (main): the lines a page prints are the record's own field, so what a page
    # shows is never a by-product of which sources happen to carry URLs.
    _ps = data.get('printed_sources')
    if _ps is not None:
        if not isinstance(_ps, list) or not all(isinstance(x, str) and norm(x) for x in _ps):
            errors.append('printed_sources: must be a list of non-empty strings')
        else:
            try:
                import outlet_names as _ON
                for _x in _ps:
                    for _o in _ON.NAMES:
                        if _o.lower() in _x.lower():
                            errors.append('printed_sources: a printed line names %s' % _o)
            except Exception:
                pass

    srcs = data.get('sources')
    if not isinstance(srcs, list) or not srcs:
        errors.append('sources: needs at least one source')
    else:
        for n, s in enumerate(srcs, 1):
            if not isinstance(s, dict):
                errors.append('sources %d: not an object' % n)
                continue
            # main, 23 Dec 2026 (07:42): the sources block names the institution and the
            # occasion with its date, and carries a link only when that link is the official
            # document itself. So a source without a url is valid; name and date are not.
            # Main, 30 Dec 2026: a guard must never force an invention. A primary document
            # the desk holds without a date is recorded as unknown — None, or a stated
            # "undated"/"غير محدد"/"unknown" — and the record passes; the desk inventing a
            # date to satisfy the schema is the fault, not the fix.
            if not isinstance(s.get('name'), str) or not norm(s.get('name')):
                errors.append('sources %d: name missing' % n)
            _d = s.get('date')
            _undated = _d is None or (isinstance(_d, str) and norm(_d).lower() in
                                      ('undated', 'unknown', 'غير محدد', 'غير معروف', 'بدون تاريخ'))
            if not _undated and (not isinstance(_d, str) or not norm(_d)):
                errors.append('sources %d: date missing (or say "undated")' % n)
            if 'url' in s and (not isinstance(s.get('url'), str) or not norm(s.get('url'))):
                errors.append('sources %d: url is empty' % n)
            if isinstance(s.get('url'), str) and not re.match(r'^https?://', s['url']):
                errors.append('sources %d: url is not http(s)' % n)
            if isinstance(s.get('date'), str) and norm(s['date']) and not _undated \
                    and not re.match(r'^\d{4}-\d{2}-\d{2}$', s['date']):
                errors.append('sources %d: date is not YYYY-MM-DD (or say "undated")' % n)

    img = data.get('image')
    # Main, 30 Dec 2026: a page whose picture could not be licensed loses the picture and its
    # record says why (image.removed). Such a record has no url, no kind and no note by design,
    # so the picture rules do not apply to it — the reason it carries is the whole record.
    if isinstance(img, dict) and img.get('removed'):
        img = None
    if img is None:
        pass
    elif not isinstance(img, dict):
        errors.append('image: not an object')
    else:
        if not isinstance(img.get('url'), str) or not norm(img.get('url')):
            errors.append('image: url missing')
        lic = img.get('licence') if isinstance(img.get('licence'), str) else ''
        credit = img.get('credit') if isinstance(img.get('credit'), str) else ''
        # A local paper or a local site is dropped from the page: no name, no link.
        # The build warns rather than failing, so a busy hour never stops on a credit.
        if norm(credit) and not major_outlet(credit) and not needs_attribution(lic):
            warnings.append('image: credit %r is not a large outlet, so the page carries no '
                            'attribution at all; drop it from the file' % credit.strip())
        # Drissi's main rule (15 Dec 2026): the picture is the event itself. An archive or
        # illustrative picture is only the fallback. The file says which it is, so the build
        # cannot skip the decision, but nothing prints it to the reader.
        kind = img.get('kind')
        if kind not in ('event', 'illustrative'):
            errors.append('image: kind is "event" (the picture is the event itself) or '
                          '"illustrative" (an archive or stock fallback); got %r' % kind)
        note = data.get('fignote') if isinstance(data.get('fignote'), str) else ''
        # 2 Jan 2027: "none" is the documented marker for a frame that carries no note at all
        # (the note no longer renders anywhere). It is not a label to be judged.
        if note.strip().lower() == 'none':
            note = ''
        # Drissi, 15 Dec 2026 (voice 142158674): no label on the picture and none under it.
        # Main, 24 Dec 2026: that was aimed at the bare label, not at the word. Inside a
        # sentence «صورة توضيحية» is the standard Arabic term for an illustrative frame and
        # says more than a bare negation, so the blanket ban became a test for a label that
        # carries nothing else: strip the label phrases and see whether anything is left.
        if note.strip():
            _bare = note
            for _lab in ('صورة توضيحية', 'صورة أرشيفية', 'صورة من الأرشيف', 'صورة تعبيرية',
                         'صورة توضيحية من الأرشيف'):
                _bare = _bare.replace(_lab, '')
            _bare = re.sub(r'[\s.,،؛:—–\-()]+', '', _bare)
            if len(_bare) < 8:
                errors.append('image: the note is only a label (%r); it must say what is '
                              'actually in the frame' % note.strip()[:40])
        # Drissi, 15 Dec 2026: nothing prints on the picture, so a licence that requires
        # attribution is satisfied on the credits page instead (credits.html). That page is
        # built from this data, so a picture under such a licence must carry the photographer
        # and the licence here, and a source URL to point at.
        if needs_attribution(lic):
            if not norm(credit):
                # Main, 30 Dec 2026 (08:32): an illustrative frame keeps its credit line empty,
                # so the photographer cannot live there. The obligation does not disappear with
                # the credit line, so it lives in .build/credits.json instead; the build refuses
                # when that row is missing, which is where the rule should bite.
                if not credit_photographer(img.get('url')):
                    errors.append('image: licence %r requires attribution; the credit line is '
                                  'empty and .build/credits.json holds no photographer for %r, '
                                  'so nothing we keep records the obligation' % (lic, img.get('url')))
            if not norm(img.get('url')):
                errors.append('image: a licensed picture needs its url for the credits page')
        if isinstance(img.get('url'), str) and not re.match(r'^https?://', img['url']):
            errors.append('image: url is not http(s)')
        if img.get('crop') is not None and img.get('crop') not in ('top', 'center', 'bottom'):
            errors.append('image: crop is top, center or bottom')
        if norm(lic):
            canonical = normalise_licence(lic)
            if canonical is None:
                errors.append('image: licence %r is not one we can record. Write one of: %s '
                              '(or tell the publisher the form you need and it is added to the '
                              'table in article_schema.py)' % (lic, ', '.join(sorted(set(LICENCES.values())))))
            elif canonical != lic.strip():
                LICENCE_NORMALISED.append((lic, canonical))

    if pic is not None:
        for problem in imagereview_problems(data):
            errors.append(problem)

    if data.get('date') is not None and not isinstance(data['date'], str):
        errors.append('date: the override is text, as in 12 دجنبر 2026')

    if not errors:
        idx = site_text(site)
        own = (data.get('slug') or '') + '.html'
        for field in ('title', 'short', 'dek', 'summary'):
            v = norm(data.get(field))
            if v and v in idx[field]:
                # 26 Dec 2026: a --rebuild of a published story matches ITSELF in the index.
                # That is not a duplicate; only another page's text is.
                if idx[field][v] == own:
                    continue
                errors.append('%s: identical to %s, which is already published' % (field, idx[field][v]))

    return errors, warnings


def main(argv):
    if len(argv) < 2:
        print('usage: article_schema.py <data.json>')
        return 2
    try:
        data = json.load(open(argv[1], encoding='utf8'))
    except Exception as e:
        print('FAIL: cannot read %s: %s' % (argv[1], e))
        return 1
    errors, warnings = validate(data)
    for w in warnings:
        print('warn:', w)
    for e in errors:
        print('FAIL:', e)
    if errors:
        print('%d problem(s): nothing built' % len(errors))
        return 1
    print('ok: %s (%s, %d paragraphs, %d keys, %d sources)'
          % (data['slug'], data['section'], len(data['body']), len(data['keys']), len(data['sources'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
