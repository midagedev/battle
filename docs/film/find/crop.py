#!/usr/bin/env python3
"""crop.py TAKES OUT: the app's pictures as lossless webp, and what the film has to know of them: talks.json. The lines that each letter finds are those that the app says (find.json);
where they stand on the page of their conversation is read from its picture."""
import sys,json,pathlib
import numpy as np
from PIL import Image
T,O=map(pathlib.Path,sys.argv[1:3]);O.mkdir(parents=True,exist_ok=True);here=pathlib.Path(__file__).parent;S=4
all=[]
for l in(here/'talks.txt').read_text().splitlines():
    if l[0]=='#':all.append({'name':l[2:].split('|')[0].strip(),'repo':l[2:].split('|')[1].strip(),'said':[]})
    else:all[-1]['said'].append((l[0]=='>',l[2:]))
def bands(a):
    """Lines of writing, from the top: y, h, x, w in points, and whether it is the ground of what the person said."""
    g=a[-40*S,8*S].astype(int);on=np.abs(a.astype(int)-g).max(2)>14;on[-14*S:]=False;r=on.any(1);o=[];y=0
    while y<len(r):
        if not r[y]:y+=1;continue
        z=y
        while z<len(r) and r[z:z+12*S].any():z+=1
        c=np.flatnonzero(on[y:z].any(0));o.append([y/S,(z-y)/S,c[0]/S,(c[-1]+1-c[0])/S,bool((on[y:z].mean(0)>.8).sum()>40)]);y=z
    return o
for n,it in enumerate(all):
    i=Image.open(T/f'talk-{n:02}.png').convert('RGB');a=np.asarray(i);b=[x for x in bands(a) if x[1]>7];k=[None]*len(it['said']);left=list(b)
    # From the end back: the answer, the line of small grey letters, and what was asked. A picture that was sent has lines of its own, which are left out.
    if it['name'] not in('label overlap','night colors','bike routes','image sizes','volume jumps','playlists','print styles'):
        for q in range(len(it['said'])-1,-1,-1):
            if not left:break
            x=left.pop();k[q]=x[:4]
            if not it['said'][q][0] and left:left.pop()
        end=b[-1][0]+b[-1][1]+22;top=max(0,b[0][0]-14) if b[0][0]>14 else 0
    else:end,top=358,0
    end=min(end,358);top=0;j=i.crop((0,int(top*S),i.width,int(end*S)));full=it['name']=='new addresses'
    if not full:j=j.resize((j.width*3//4,j.height*3//4),Image.LANCZOS)
    j.save(O/f'talk-{n:02}.webp',lossless=True,method=2);it.update(w=i.width/S,h=end,at=k)
steps=[]
for q,rows in enumerate(json.load(open(T/'find.json'))):
    o=[]
    for r in rows:
        n=next(n for n,it in enumerate(all) if r.startswith(it['name']+', '));w=None
        for m,(me,t) in enumerate(all[n]['said']):
            if any(p.strip('… ') and len(p.strip('… '))>6 and p.strip('… ').rstrip('.') in t for p in [r.split(', ',2)[2].split(f", {all[n]['repo']}, ")[0]]):w=m
        o.append([n,w])
    steps.append(o)
json.dump({'talks':all,'steps':steps},open(O/'talks.json','w'),indent=0)
def webp(i,name,**o):i.save(O/f'{name}.webp',lossless=True,method=2,**o)
for f in T.glob('*.png'):
    if f.name.startswith(('talk','whole')):continue
    i=Image.open(f);n=f.stem
    # The window is wanted at three dots a point.
    if n in('before','there'):i=i.convert('RGB').resize((3600,2160),Image.LANCZOS)
    else:i=i.convert('RGBA')
    webp(i,n)
for f in(T/'pictures').glob('*.png'):webp(Image.open(f),f'picture-{f.stem}')
# The sessions at work: their terminals, 300 points wide, and how far down each is written; and their rows, as the list has them.
import re
more={'acts':{},'write':[],'wrote':[]}
def term(f,name):
    i=Image.open(f).convert('RGB').crop((304*3,14*3,604*3,364*3));a=np.asarray(i).astype(int);on=(np.abs(a-a[-6,6]).max(2)>30).any(1);y=np.flatnonzero(on);webp(i,name);return round((y[-1]+1)/3,1) if len(y) else 0
for f in sorted((T/'turn').glob('*.png')):
    n=f.stem
    if m:=re.match(r'act-(\d)-(\d\d)',n):
        if int(m[2])<90:more['acts'].setdefault(m[1],[]).append(term(f,n))
    elif n.startswith(('write','wrote')):more[n[:5]].append(term(f,n))
    elif n.startswith('win-reply') or n.startswith('win-goes') or n=='win-sent':webp(Image.open(f).convert('RGB').crop((304*3,0,764*3,420*3)),n)
    elif n.startswith('win'):webp(Image.open(f).convert('RGB'),n)
ROWS={'rate limiter':112,'night colors':189,'import from csv':266,'sync notes':313,'slow start':390,'checkout copy':467,'invoice pdf':514,'new addresses':591}
names=['night colors','checkout copy','import from csv','slow start','rate limiter','invoice pdf','sync notes','new addresses']
row=lambda f,y,w:Image.open(T/'turn'/f).convert('RGB').crop((0,y*4,w*4,(y+47)*4))
for n,it in enumerate(names):webp(row('rows-work.png' if n!=1 else 'rows-work-other.png',ROWS[it],300),f'row-{n}')
for m in range(10):webp(row(f'rows-{m:02}.png',591,304),f'turn-{m:02}')
webp(row('rows-10.png',591,308),'turn-10');webp(row('rows-again.png',591,300),'row-again')
# Where the cards of the week are in each picture. The pictures themselves stay where they are.
if (T/'back/cards.json').exists():
    (O/'cards.json').write_text((T/'back/cards.json').read_text())
# The card with the line, at rest: what an agent said has the darker ground, and it is the one of these without a picture. It has to be in the middle.
if (T/'back/cards.json').exists():
    cards=json.load(open(T/'back/cards.json'));last=Image.open(sorted((T/'back').glob('back-*.png'))[len(cards)-1]).convert('L');k=last.width/1000
    front=sorted((c for c in cards[-1]['cards'] if c[5]<.05 and 150<c[3]<500 and 60<c[4]<400 and c[2]+c[4]<470),key=lambda c:c[1]);low=min(c[4] for c in front)
    line=min((c for c in front if c[4]<low*1.3),key=lambda c:last.getpixel((int((c[1]+c[3]-14)*k),int((c[2]+14)*k))))
    more['line']=line[0];print('the line is card',front.index(line)+1,'of',len(front))
    if front.index(line)!=1 or len(front)!=3:raise SystemExit('the line is not in the middle of three')
json.dump(more,open(O/'acts.json','w'))
print(len(all),'conversations;',[len(s) for s in steps],'found by each letter; without a line',[sum(1 for _,w in s if w is None or all[_]['at'][w] is None) for s in steps])
