import re, json, base64, math, os
SITE='/downloads/med7/site/'
rd=lambda f: open(SITE+f,encoding='utf8').read()
wr=lambda f,s: open(SITE+f,'w',encoding='utf8').write(s)

H='eco-aok-missour-onshore-review.html'
TITLE='شركة أسترالية ترصد مؤشرات على نظام بترولي في ميسور شرق المغرب'
SHORT='مؤشرات على نظام بترولي في ميسور شرق المغرب'
DESC='أعلنت شركة «أوستراليان أويل كومباني» المدرجة في بورصة أستراليا أن مراجعتها الأولية للمعطيات التقنية الخاصة بمنطقة ميسور البرية في المغرب أكدت توفر العناصر الأساسية لنظام بترولي عامل، دون أي التزام ببرنامج حفر أو تقدير للاحتياطي.'
DATE='12 دجنبر 2026'
IMG='https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cf/Tidarin_missour_maroc.jpg/1280px-Tidarin_missour_maroc.jpg'
ALT='تلال داكنة على الأفق عند غروب الشمس في منطقة تيدارين بميسور'
CAP='الصورة: غروب الشمس فوق تلال تيدارين في ميسور. تصوير: Medsik، رخصة CC BY-SA 4.0، عبر ويكيميديا كومنز.'
BODY=[
'أعلنت شركة «أوستراليان أويل كومباني» المدرجة في بورصة أستراليا، في بلاغ صادر يوم 10 دجنبر 2026، أن مراجعتها الأولية للمعطيات التقنية الخاصة بمنطقة ميسور البرية في المغرب أكدت توفر العناصر الأساسية لنظام بترولي عامل، من صخور مصدر مثبتة وصخور خزانات وغطاء ملحي إقليمي سميك.',
'وأوضح البلاغ أن الهدف الرئيسي هو الحجر الرملي الثلاثي المحصور تحت الملح والبراكين الثلاثية، وهو النظام نفسه الذي يحتضن حقولا كبيرة للغاز والنفط في الجزائر وتونس، واكتشاف تندرارة للغاز وتطويره بشرق المغرب. وأضاف أن المنطقة تتضمن نظامين آخرين، الأول حجر رملي وكربونات من العصر القديم، والثاني بناءات كربوناتية من العصر الجوراسي، وأن المراجعة حددت «احتمالا» و«هدفا» أوليين يتقاسمان خصائص الخزان والغطاء والمصيدة مع حقول منتجة في المنطقة.',
'وبحسب البلاغ، فإن المعطيات التي جرى تحليلها وفرها المكتب الوطني للهيدروكربورات والمعادن في إطار عقد استكشاف، وتشمل أعمالا حديثة أنجزها صاحبا الرخص السابقان، ريبسول وشل. ونقل البلاغ عن المدير العام للشركة كين مارشال قوله إن الفريق أمضى الأسابيع الثلاثة الماضية في تحليل حزمة المعطيات، وإن المراجعة الأولية تؤكد توفر صخور المصدر والخزان والغطاء الملحي.',
'وفي ما يتصل بالتسويق، ذكر البلاغ أن النفط، في حال اكتشافه، يمكن تصديره بالشاحنات والسفن نحو مصاف بجنوب إسبانيا، وأن الغاز يمكن توجيهه إلى طلب محلي كبير وغير مغطى في المغرب وإلى التصدير نحو أوروبا عبر أنبوب المغرب العربي الأوروبي، ولاحقا عبر أنبوب الغاز الإفريقي الأطلسي. ولم يتضمن البلاغ أي التزام ببرنامج حفر، ولا أي تقدير للاحتياطي، ولا جدولا زمنيا للعمليات.']
SUM=BODY[0]
KEYS=['الهدف الرئيسي حجر رملي ثلاثي محصور تحت الملح والبراكين، وهو النظام نفسه الذي يحتضن حقولا كبيرة في الجزائر وتونس واكتشاف تندرارة بشرق المغرب',
'المعطيات وفرها المكتب الوطني للهيدروكربورات والمعادن وتشمل أعمالا حديثة لريبسول وشل، والمدير العام كين مارشال يؤكد توفر صخور المصدر والخزان والغطاء الملحي',
'البلاغ لا يتضمن أي التزام ببرنامج حفر، ولا تقدير للاحتياطي، ولا جدولا زمنيا للعمليات']
def u(x): return f'<span style="word-break:break-all;overflow-wrap:anywhere">{x}</span>'
ASX='https://www.marketindex.com.au/data-api/api/v1/announcements/XASX:AOK:6A1359883/pdf/inline/geological-prospectivity-review-missour-onshore-morocco'
SRCS='المصادر: بلاغ الشركة إلى بورصة أستراليا، 10 دجنبر 2026 — '+u(ASX)+' — شمالي، 11 دجنبر 2026 — '+u('https://chamaly.ma/')

# related economy cards + next
e=rd('economy.html')
rows=re.findall(r'<a class="row" href="([^"]+)"><div class="ph c-economy th"><img src="([^"]+)" alt="([^"]*)"[^>]*><span>اقتصاد</span></div><div><span class="k">اقتصاد</span><h3>([^<]+)</h3><p>[^<]*</p><small>([^<]+)</small>',e)
assert len(rows)>=4, len(rows)
NEXT=rows[0]
REL=rows[:3]

# ---- article page from the template ----
tpl=rd('world-trump-putin-ukraine-holiday-ceasefires.html')
OT='ترامب: بوتين وافق على هدنتين في أوكرانيا خلال الأعياد وتبادل 3404 أسرى'
OD='أعلن ترامب أن بوتين وافق على هدنتين مؤقتتين في أوكرانيا خلال الأعياد، وعلى ترتيبات لتبادل 3404 أسرى، بينما قال زيلينسكي إن أوكرانيا تدعم الاقتراح دون تأكيد الاتفاق.'
OH='world-trump-putin-ukraine-holiday-ceasefires.html'
OIMG='https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0e/Winter_cityscape_Kiev_Ukraine.jpg/1280px-Winter_cityscape_Kiev_Ukraine.jpg'

s=tpl
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt, (old[:70], s.count(old))
    s=s.replace(old,new)

rep(f'<title>{OT} | موجة 7</title>', f'<title>{TITLE} | موجة 7</title>')
rep(f'<meta name="description" content="{OD}">', f'<meta name="description" content="{DESC}">')
rep(f'<link rel="canonical" href="https://mawja7.com/{OH}">', f'<link rel="canonical" href="https://mawja7.com/{H}">')
rep(f'<meta property="og:url" content="https://mawja7.com/{OH}">', f'<meta property="og:url" content="https://mawja7.com/{H}">')
rep(f'<meta property="og:image" content="{OIMG}">', f'<meta property="og:image" content="{IMG}">')
rep(f'<meta name="twitter:image" content="{OIMG}">', f'<meta name="twitter:image" content="{IMG}">')
rep(f'<meta name="twitter:title" content="{OT} | موجة 7">', f'<meta name="twitter:title" content="{TITLE} | موجة 7">')
rep(f'<meta property="og:title" content="{OT} | موجة 7">', f'<meta property="og:title" content="{TITLE} | موجة 7">')
rep(f'<meta name="twitter:description" content="{OD}">', f'<meta name="twitter:description" content="{DESC}">')
rep(f'<meta property="og:description" content="{OD}">', f'<meta property="og:description" content="{DESC}">')
rep('<a href="index.html">الرئيسية</a> &#8250; <a href="world.html">حول العالم</a>', '<a href="index.html">الرئيسية</a> &#8250; <a href="economy.html">اقتصاد</a>')
rep('<span class="chip">حول العالم</span>', '<span class="chip">اقتصاد</span>')
rep(f'<h1>{OT}</h1>', f'<h1>{TITLE}</h1>')
rep(f'<p class="sub">{OD}</p>', f'<p class="sub">{DESC}</p>')
rep('دقائق القراءة: 2', 'دقائق القراءة: 2')
# next
old_next=re.search(r'<a class="nextb" href="[^"]+"><b>التالي:</b> [^<]+</a>',s).group(0)
rep(old_next, f'<a class="nextb" href="{NEXT[0]}"><b>التالي:</b> {NEXT[3]}</a>')
# summary
old_sum=re.search(r'(<div class="sumbox"><button class="sumh" data-sum>الخلاصة <i>&#9662;</i></button><p>)[^<]*(</p></div>)',s)
rep(old_sum.group(0), old_sum.group(1)+SUM+old_sum.group(2))
# keys
old_keys=re.search(r"<ul class='keys'>.*?</ul>",s,re.S).group(0)
rep(old_keys, "<ul class='keys'>"+''.join(f'<li>{k}</li>' for k in KEYS)+"</ul>")
# figure: credit above the image, economy tint
old_fig=re.search(r'<figure class="fig">.*?</figure>',s,re.S).group(0)
new_fig=(f'<figure class="fig"><figcaption>{CAP}</figcaption>'
         f'<div class="ph c-economy big"><img src="{IMG}" alt="{ALT}" loading="lazy"><span>اقتصاد</span></div></figure>')
rep(old_fig, new_fig)
# body
old_txt=re.search(r'<div class="txt">.*?</div>',s,re.S).group(0)
rep(old_txt, '<div class="txt">'+''.join(f'<p>{p}</p>' for p in BODY)+'</div>')
# sources
old_src=re.search(r'<p class="srcs" dir="auto">.*?</p>',s,re.S).group(0)
rep(old_src, f'<p class="srcs" dir="auto">{SRCS}</p>')
# related cards
old_rel=re.search(r'<div class="g3">.*?</div></div></div>',s,re.S).group(0)
cards=''.join(f'<a class="card" href="{h}"><div class="ph c-economy "><img src="{src}" alt="{alt}" loading="lazy"><span>اقتصاد</span></div><span class="k">اقتصاد</span><h3>{t}</h3><small>{d}</small></a>' for h,src,alt,t,d in REL)
rep(old_rel, '<div class="g3">'+cards+'</div></div></div>')
wr(H,s)

# ---- audio parts ----
clip='/downloads/clip145-4203c0e7.mp3'
b=base64.b64encode(open(clip,'rb').read()).decode()
full='data:audio/mpeg;base64,'+b
k=math.ceil(len(full)/250000); size=math.ceil(len(full)/k)
names=[]
for j in range(k):
    part=full[j*size:(j+1)*size]
    name=f'audio145'+('' if j==0 else 'bcdef'[j-1])+'.js'
    op='=' if j==0 else '+='
    wr(name, f'(window.MED7_AUDIO=window.MED7_AUDIO||[])[144]{op}"{part}";')
    names.append(name)
print('audio parts',names,k)

# ---- manifests ----
def manifest_add(s,key,k):
    m=re.search(r'MED7_PARTS=\{(.*?)\}',s,re.S)
    assert f'"{key}":' not in m.group(1)
    return s[:m.end(1)]+f',"{key}":{k}'+s[m.end(1):]

# ---- homepage ----
i=rd('index.html')
card=(f'<a class="story c-economy" href="{H}" data-au="145" style="background-image:linear-gradient(#0003,#000b),url({IMG})">'
      '<span class="pl"><svg viewBox="0 0 24 24" width="18" height="18" fill="#fff"><path d="M3 9v6h4l5 4V5L7 9H3z"/><path d="M15 8.5a5 5 0 010 7M17.5 6a8.5 8.5 0 010 12" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg></span>'
      f'<b>{SHORT}</b></a>')
assert i.count('<div class="stories">')==1
i=i.replace('<div class="stories">','<div class="stories">'+card,1)
# tline
m=re.search(r'<div class="tline">(.*?)</div></div></section>',i,re.S)
items=re.findall(r'<a href=.*?</a>',m.group(1),re.S)
items=[f'<a href="{H}"><small>{DATE}</small>{TITLE}</a>']+items[:3]
i=i.replace(m.group(0),'<div class="tline">'+''.join(items)+'</div></div></section>')
# hero .tt
m2=re.search(r'<div class="tt">(.*?)</div>',i,re.S)
items2=re.findall(r'<a href=.*?</a>',m2.group(1),re.S)
items2=[f'<a href="{H}"><small>{DATE}</small><span class="thl">{TITLE}</span></a>']+items2[:2]
i=i.replace(m2.group(0),'<div class="tt">'+''.join(items2)+'</div>')
# trim stories to 25
start=i.index('<div class="stories">')+len('<div class="stories">'); end=i.index('</div>',start)
cards=re.findall(r'<a class="story .*?</a>',i[start:end],re.S)
i=i[:start]+''.join(cards[:25])+i[end:]
i=manifest_add(i,'145',k)
wr('index.html',i)

# ---- audio page ----
a=rd('audio.html')
row=(f'<div class="ar-row" data-i="144"><img src="{IMG}" alt="" loading="lazy">'
     f'<div class="ar-t"><a href="{H}">{SHORT}</a></div><button type="button" class="ar-p" aria-label="استمع">&#9654;</button></div>')
a=a.replace('<div class="ar-list">','<div class="ar-list">'+row,1)
a=manifest_add(a,'145',k)
wr('audio.html',a)

# ---- radio page manifest + radio.js playlist ----
r=rd('radio.html'); r=manifest_add(r,'145',k); wr('radio.html',r)
js=rd('radio.js')
m=re.search(r'window\.MED7_RADIO=(\[.*?\]);',js,re.S)
R=json.loads(m.group(1))
R=[x for x in R if x['u']!=H]
R.append({"n":145,"t":SHORT,"u":H,"d":DATE})
R.sort(key=lambda x:-x['n'])
js=js[:m.start(1)]+json.dumps(R,ensure_ascii=False)+js[m.end(1):]
wr('radio.js',js)

# ---- idx.js ----
idx=rd('idx.js')
head='window.IDX=['
assert idx.startswith(head)
entry={"t":TITLE,"u":H,"s":"اقتصاد","d":DESC,"dt":DATE,"x":' '.join(re.sub('<[^>]+>','',p) for p in BODY)}
wr('idx.js', head+json.dumps(entry,ensure_ascii=False)+','+idx[len(head):])

# ---- sitemap ----
sm=rd('sitemap.xml')
assert H not in sm
entry=f'<url><loc>https://mawja7.com/{H}</loc><lastmod>2026-12-12</lastmod><priority>0.7</priority></url>'
lines=sm.split('\n')
for n,l in enumerate(lines):
    mm=re.search(r'<loc>https://mawja7\.com/([^<]*)</loc>',l)
    if mm and mm.group(1) > H:
        lines.insert(n,entry); break
else:
    lines.insert(len(lines)-1,entry)
wr('sitemap.xml','\n'.join(lines))

# ---- checks ----
p=rd(H)
print('article',len(p),'| date',re.search(r'<b>نُشر:</b> ([^<]*)',p).group(1),'| title ok',TITLE in p)
print('figcaption before img:', p.index('figcaption')<p.index('<img'))
print('last para kept:', 'لا جدولا زمنيا للعمليات' in p)
print('sources:', p.count('marketindex'), p.count('chamaly'))
print('stories', rd('index.html').count('<a class="story '), '| au145', 'data-au="145"' in rd('index.html'))
print('audio rows', rd('audio.html').count('class="ar-row"'), '| first i', re.search(r'data-i="(\d+)"',rd('audio.html')).group(1))
for f in ('index.html','audio.html','radio.html'):
    mp=json.loads(re.search(r'MED7_PARTS=(\{.*?\})',rd(f),re.S).group(1))
    print(f,'manifest',len(mp),'145:',mp.get('145'))
R2=json.loads(re.search(r'window\.MED7_RADIO=(\[.*?\]);',rd('radio.js'),re.S).group(1))
print('radio',len(R2),'first',R2[0]['n'],R2[0]['u'][:40])
print('idx',rd('idx.js').count('"u":'),'| sitemap',rd('sitemap.xml').count('<loc>'))

# ---- register the new row, then let the generator write the row list
import json as _json, subprocess
_reg = _json.load(open(SITE + '.build/rows.json', encoding='utf8'))
_sec = 'economy.html'
_key = '%s|%s' % (_sec, H)
_reg['sections'][_sec]['order'].insert(0, H)
_reg['sections'][_sec]['groups'][0] += 1
_reg['rows'][_key] = {'u': H, 'dek': DESC, 'img': '<img src="%s" alt="%s" loading="lazy">' % (IMG, ALT),
                      'chip': 'اقتصاد', 'k': 'اقتصاد', 'cls': 'c-economy th'}
_json.dump(_reg, open(SITE + '.build/rows.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
subprocess.run([sys.executable, SITE + '.build/gen_rows.py'])

# ---- the human list of what is published is rebuilt from the pages, then checked
import subprocess, sys
subprocess.run([sys.executable, SITE + '.build/publish_list.py'])

# ---- preflight: refuse to finish if the site would carry a summary that belongs to another story
rc = subprocess.run([sys.executable, SITE + '.build/check_content.py', '--page', H]).returncode
if rc != 0:
    print('PREFLIGHT FAILED: fix what is listed above before uploading anything')
    sys.exit(1)
print('preflight passed for', H)
