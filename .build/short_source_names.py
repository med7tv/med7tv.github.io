"""Keep a source link short: the outlet's name, never a headline."""
import glob, html, re
from urllib.parse import urlparse

SRC_BLOCK = re.compile(r'(<p class="srcs"[^>]*>)(.*?)(</p>)', re.S)
LINK = re.compile(r'<a ([^>]*?)>(.*?)</a>', re.S)

NAMES = {
    'hespress.com': 'هسبريس', 'al3omk.com': 'العمق المغربي', 'frmf.ma': 'الجامعة الملكية المغربية لكرة القدم',
    'ons.gov.uk': 'مكتب الإحصاءات الوطنية البريطاني', 'lesoir.be': 'لوسوار', 'rtbf.be': 'RTBF',
    'reuters.com': 'رويترز', 'apnews.com': 'أسوشيتد برس', 'bbc.com': 'بي بي سي', 'bbc.co.uk': 'بي بي سي',
    'cnn.com': 'CNN', 'abcnews.com': 'ABC نيوز', 'timesofisrael.com': 'تايمز أوف إسرائيل',
    'knesset.gov.il': 'الكنيست', 'cafonline.com': 'الكاف', 'anthropic.com': 'أنثروبيك',
    'straitstimes.com': 'ستريتس تايمز', 'yna.co.kr': 'يونهاب', 'aljazeera.net': 'الجزيرة نت',
    'guinnessworldrecords.com': 'غينيس', 'grg-supercentenarians.org': 'GRG',
    'emsa.europa.eu': 'الوكالة الأوروبية للسلامة البحرية', 'cg.gov.ma': 'رئاسة الحكومة',
    'men.gov.ma': 'وزارة التربية الوطنية', 'sante.gov.ma': 'وزارة الصحة', 'map.ma': 'وكالة المغرب العربي للأنباء',
    'maroc.ma': 'البوابة الرسمية للمملكة', 'sgg.gov.ma': 'الأمانة العامة للحكومة', 'bam.ma': 'بنك المغرب',
    'ocpgroup.ma': 'المكتب الشريف للفوسفاط', 'worldbank.org': 'البنك الدولي', 'imf.org': 'صندوق النقد الدولي',
    'who.int': 'منظمة الصحة العالمية', 'un.org': 'الأمم المتحدة', 'fao.org': 'منظمة الأغذية والزراعة',
    'lemonde.fr': 'لوموند', 'france24.com': 'فرانس 24', 'rfi.fr': 'RFI', 'lefigaro.fr': 'لوفيغارو',
    'nytimes.com': 'نيويورك تايمز', 'theguardian.com': 'الغارديان', 'washingtonpost.com': 'واشنطن بوست',
    'fifa.com': 'الفيفا', 'uefa.com': 'اليويفا',
    'le360.ma': 'لوكوم', 'assabah.ma': 'الصباح', 'akhbarona.com': 'أخبارنا', 'snrtnews.com': 'SNRT News',
    'alalam.ma': 'العلم', 'almassae.ma': 'المساء', 'almaghribtoday.net': 'المغرب اليوم',
    '2m.ma': 'القناة الثانية', 'medias24.com': 'ميدياس 24', 'telquel.ma': 'تيلكيل',
}

def name_for(url):
    host = urlparse(url).netloc.lower()
    if host.startswith('www.'):
        host = host[4:]
    for dom, nm in NAMES.items():
        if host == dom or host.endswith('.' + dom):
            return nm
    return host

changed = 0
for f in sorted(glob.glob('*.html')):
    s = open(f, encoding='utf8').read()
    def fix_block(m):
        global changed
        inner = m.group(2)
        def fix_link(lm):
            global changed
            attrs, text = lm.group(1), re.sub(r'<[^>]+>', '', lm.group(2)).strip()
            if len(text) <= 40:
                return lm.group(0)
            href = re.search(r'href="([^"]+)"', attrs)
            if not href:
                return lm.group(0)
            new = name_for(html.unescape(href.group(1)))
            changed += 1
            print(f'{f}: {len(text)} chars -> {new}')
            return '<a %s>%s</a>' % (attrs, new)
        return m.group(1) + LINK.sub(fix_link, inner) + m.group(3)
    s2 = SRC_BLOCK.sub(fix_block, s)
    if s2 != s:
        open(f, 'w', encoding='utf8').write(s2)
print('links shortened:', changed)
