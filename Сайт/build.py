"""Курс/ папкасындағы конспектілер мен гайдтарды index.html ішіне жинайды.
Іске қосу: python3 Сайт/build.py"""
import re, json, glob, os, html
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def inline(t):
    t=html.escape(t,quote=False)
    t=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t)
    t=re.sub(r'`(.+?)`',r'<code>\1</code>',t)
    return t
def md(src):
    out=[];lines=src.strip('\n').split('\n');i=0
    while i<len(lines):
        l=lines[i].rstrip()
        if not l or l.strip()=='---': i+=1;continue
        if l.startswith('### '): out.append(f'<h3>{inline(l[4:])}</h3>');i+=1;continue
        if l.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].startswith('|'):
                cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?',c) for c in cells): rows.append(cells)
                i+=1
            h='<table><tr>'+''.join(f'<th>{inline(c)}</th>' for c in rows[0])+'</tr>'
            for r in rows[1:]: h+='<tr>'+''.join(f'<td>{inline(c)}</td>' for c in r)+'</tr>'
            out.append(h+'</table>');continue
        if l.startswith('>'):
            buf=[]
            while i<len(lines) and lines[i].startswith('>'): buf.append(lines[i][1:].strip());i+=1
            out.append('<div class="star">'+'<br>'.join(inline(b) for b in buf)+'</div>');continue
        if re.match(r'- \[ \] ',l):
            buf=[]
            while i<len(lines) and re.match(r'- \[ \] ',lines[i]): buf.append(lines[i][6:]);i+=1
            out.append('<div class="chk">'+''.join(f'<label><input type="checkbox"><span>{inline(b)}</span></label>' for b in buf)+'</div>');continue
        if re.match(r'[-*] ',l):
            buf=[]
            while i<len(lines) and re.match(r'\s*[-*] ',lines[i]): buf.append(re.sub(r'^\s*[-*] ','',lines[i]));i+=1
            out.append('<ul>'+''.join(f'<li>{inline(b)}</li>' for b in buf)+'</ul>');continue
        if re.match(r'\d+\. ',l):
            buf=[]
            while i<len(lines) and re.match(r'\s*\d+\. ',lines[i]): buf.append(re.sub(r'^\s*\d+\. ','',lines[i]));i+=1
            out.append('<ol>'+''.join(f'<li>{inline(b)}</li>' for b in buf)+'</ol>');continue
        buf=[]
        while i<len(lines) and lines[i].strip() and not re.match(r'(#|\||>|[-*] |\d+\. |---)',lines[i]): buf.append(lines[i].strip());i+=1
        out.append('<p>'+'<br>'.join(inline(b) for b in buf)+'</p>')
    return ''.join(out)
L={}
for f in glob.glob(os.path.join(ROOT,'Курс','*-модуль','*.md')):
    n=int(re.match(r'(\d+)-',os.path.basename(f)).group(1)); s=open(f,encoding='utf-8').read()
    dur=re.search(r'\*\*Видео ұзақтығы:\*\*\s*([^\n(]+)',s); con=s.split('## 📒 КОНСПЕКТ',1)[1]
    L[n]={'youtube':'','min':dur.group(1).strip() if dur else '','html':md(con)}
# YouTube сілтемелері: Сайт/videos.json  {"1":"https://youtu.be/XXXX", ...}
vj=os.path.join(ROOT,'Сайт','videos.json')
if os.path.exists(vj):
    for k,v in json.load(open(vj,encoding='utf-8')).items():
        m=re.search(r'(?:youtu\.be/|v=|shorts/|embed/|live/)([\w-]{11})',v)
        if m and int(k) in L: L[int(k)]['youtube']=m.group(1)
G=[]
for f in sorted(glob.glob(os.path.join(ROOT,'Курс','Гайдтар','*.md')),key=lambda f:int(re.match(r'(\d+)-',os.path.basename(f)).group(1))):
    s=open(f,encoding='utf-8').read(); t=s.split('\n',1)[0].lstrip('# ').strip()
    G.append({'t':t,'html':md(s.split('\n',1)[1])})
p=os.path.join(ROOT,'Сайт','index.html'); h=open(p,encoding='utf-8').read()
data='/*DATA*/const L='+json.dumps(L,ensure_ascii=False)+';\nconst GUIDES='+json.dumps(G,ensure_ascii=False)+';/*/DATA*/'
if '/*DATA*/' in h: h=re.sub(r'/\*DATA\*/.*?/\*/DATA\*/',lambda m:data,h,flags=re.S)
else:
    a=h.index('const L = {'); b=h.index('`}\n};',a)+5; h=h[:a]+data+h[b:]
open(p,'w',encoding='utf-8').write(h)
print('сабақ:',len(L),'гайд:',len(G),'видео:',sum(1 for v in L.values() if v['youtube']))
