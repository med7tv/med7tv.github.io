#!/usr/bin/env python3
"""The outlet names the site may not print, in one place.

main, 23 Dec 2026 (09:09): the count of pages naming an outlet must not drift, so the list
lives in the repo and every check and every desk brief reads it from here.

Two tiers, because Arabic has words that are also outlet names:
  NAMES  - an outlet and nothing else; a hit anywhere in the page text is a violation.
  WORDS  - also ordinary Arabic or a common Latin fragment; a hit counts only beside an
           attribution verb (ATTRIB_VERB), so «العمق» as depth or «الصباح» as morning never
           counts.
«فبراير» is deliberately absent: it is the month far more often than it is the outlet, and a
page that names the month is not a violation (main, 23 Dec 2026, 08:57).
"""

NAMES = [
    'هسبريس', 'hespress', 'le360', 'زوايا 24', 'zawaya24', 'اليوم 24', 'alyaoum24',
    'لوماتان', 'lematin', 'طنجة 24', 'tanja24', 'الجزيرة نت', 'ميديا 24', 'medias24',
    'كفا بريس', 'بيان اليوم', 'febrayer', 'le12', 'h24info', 'barlamane', 'telquel',
    'lavieeco', 'hibapress', 'menara', 'yabiladi', 'bladi', 'chouftv', 'snrt', '2m.ma',
    'oujdacity', 'marocdip', 'العمق المغربي',
]

WORDS = ['العمق', 'أخبار', 'الصباح', 'المساء', 'الأحداث', 'المنتخب', 'medias', 'map', 'ماب']

# A bare «عن» or «حسب» drags in half the corpus; these are the real attribution markers.
ATTRIB_VERB = ('أوردت', 'أوردته', 'نقلت', 'نقلته', 'تصريح', 'حوار', 'أفادت', 'ذكرت',
               'نشرت', 'بحسب ما', 'وفق ما')

# Pages that are not articles and hold no article text.
NOT_SWEPT = ('credits.html', 'about.html')
