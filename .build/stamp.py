#!/usr/bin/env python3
"""The «آخر تحديث» line, written by the generators, in Morocco local time.

GitHub Pages serves HTML with max-age=600 behind a CDN, so a reader can hold an old
edition with no sign it is old (Drissi, 25 Dec 2026). The line is generated, never
patched into output, so the next push cannot revert it.
"""
import datetime
import re

MONTHS = ('يناير', 'فبراير', 'مارس', 'أبريل', 'ماي', 'يونيو', 'يوليوز', 'غشت',
          'شتنبر', 'أكتوبر', 'نونبر', 'دجنبر')
PAT = re.compile(r'<p class="updated">.*?</p>', re.S)


def _now():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo('Africa/Casablanca'))
    except Exception:
        return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1)))


def line(now=None):
    t = now or _now()
    return ('<p class="updated">آخر تحديث: %d %s %d، %02d:%02d</p>'
            % (t.day, MONTHS[t.month - 1], t.year, t.hour, t.minute))


def apply(s, now=None):
    """Put the line under the page heading, replacing one that is already there."""
    ln = line(now)
    if PAT.search(s):
        return PAT.sub(ln, s, count=1)
    m = re.search(r'</h1>', s)
    if not m:
        return s
    return s[:m.end()] + ln + s[m.end():]
