#!/usr/bin/env python3
"""pictures.py OUT: the six pictures and the report that were sent in the made-up conversations, drawn here from nothing but numbers, as OUT/NAME.png and .b64."""
import base64,math,random,sys,pathlib
from PIL import Image,ImageDraw,ImageFilter,ImageFont
O=pathlib.Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True);F=str(pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '.')/'Anybody.ttf');S=2
def new(w,h,c):i=Image.new('RGB',(w*S,h*S),c);return i,ImageDraw.Draw(i)
def font(s,w=620):
    f=ImageFont.truetype(F,s*S)
    try:f.set_variation_by_axes([w,90] if f.get_variation_axes()[0]['maximum']>200 else [90,w])
    except Exception:pass
    return f
def keep(i,n):i=i.resize((i.width//S,i.height//S),Image.LANCZOS);i.save(O/f'{n}.png',optimize=True);(O/f'{n}.b64').write_text(base64.b64encode((O/f'{n}.png').read_bytes()).decode())
def curve(p,n=24):
    o=[]
    for k in range(len(p)-1):
        a,b,c,d=p[max(0,k-1)],p[k],p[k+1],p[min(len(p)-1,k+2)]
        for i in range(n):t=i/n;o.append(tuple(S*.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in(0,1)))
    return o+[tuple(S*v for v in p[-1])]
def coastline(seed,base,amp,w,step=26):r=random.Random(seed);ph=[r.random()*6 for _ in range(5)];return[(x,base+sum(amp/(k+1)*math.sin(x/w*(k+1)*4.3+ph[k]) for k in range(5))) for x in range(-step,w+2*step,step)]
def land(seed,sea,ground,shades,road,W=800,H=600,base=360,amp=70):
    i,d=new(W,H,sea);c=curve(coastline(seed,base,amp,W))
    for n,s in enumerate(shades):d.line([(x,y+(len(shades)-n)*13*S) for x,y in c],fill=s,width=16*S)
    d.polygon(c+[(W*S+99,-9),(-99,-9)],fill=ground);r=random.Random(seed+5)
    for k in range(5):
        x,y=r.randrange(80,W-80),r.randrange(40,250);d.polygon(curve([(x+math.cos(a)*r.randrange(34,74),y+math.sin(a)*r.randrange(20,48)) for a in [q*math.pi/4 for q in range(8)]]+[(x+50,y)]),fill=shades[-1] if k%2 else road[1])
    # Streets: a net that leans and bends a little, as towns have, with two wide roads through it.
    bend=lambda x,y:(x+26*math.sin(y/90+seed)+.22*y,y+20*math.sin(x/130+seed*2)-.10*x+40)
    for k in range(-3,14):q=curve([bend(k*72+r.randrange(-12,12),y) for y in range(-120,330,50)]);d.line(q,fill=road[0],width=(7 if k in(3,8) else 2)*S,joint='curve')
    for k in range(-2,6):q=curve([bend(x,k*58+r.randrange(-8,8)) for x in range(-160,1000,70)]);d.line(q,fill=road[0],width=(7 if k==2 else 2)*S,joint='curve')
    # The sea is over the streets.
    d.polygon(c+[(W*S+99,H*S+99),(-99,H*S+99)],fill=sea)
    for n,s_ in enumerate(shades):d.line([(x,y+(len(shades)-n)*13*S-8*S) for x,y in c],fill=s_,width=16*S)
    return i,d
# coast: the coast at night
i,d=land(3,'#0d1b26','#1f2a2c',['#123140','#17465a','#1f6076'],('#c9a86a','#26383a'))
for n,x,y in(('Harrow Bay',250,196),('Low Ness',560,120)):d.text((x*S,y*S),n,font=font(24),fill='#e6e2d4',stroke_width=3*S,stroke_fill='#1f2a2c')
keep(i,'coast')
# rivers: a name, and a river that stops before it
i,d=land(11,'#9cc9d6','#eee9da',['#b4d8e0','#c5e2e6','#d6eae9'],('#ffffff','#cfe0b8'),base=470,amp=50)
p=curve([(90,-20),(150,90),(260,150),(300,250),(430,300),(470,390),(520,452)]);d.line(p,fill='#5fa9c4',width=17*S,joint='curve')
d.rounded_rectangle((208*S,170*S,420*S,226*S),14*S,fill='#eee9da');d.text((222*S,178*S),'Alder Ford',font=font(36,700),fill='#33413f');keep(i,'rivers')
# climb: two ways, and how high they climb
i,d=new(800,520,'#f4f1ea');W=[(60+x*7,400-(math.exp(-((x-48)/17)**2)*270+9*math.sin(x/7)-12)) for x in range(0,98,7)];V=[(60+x*7,400-(52+30*math.sin(x/15)+x*.35)) for x in range(0,98,7)]
for k in range(5):d.line((60*S,(400-k*75)*S,746*S,(400-k*75)*S),fill='#ddd7ca',width=S)
for p,c,g in((W,'#d9694a','#f3d2c5'),(V,'#2f8f83','#c3e0d8')):q=curve(p);d.polygon(q+[(q[-1][0],400*S),(60*S,400*S)],fill=g);d.line(q,fill=c,width=7*S,joint='curve')
d.text((330*S,74*S),'142 m',font=font(32,720),fill='#d9694a');d.text((610*S,250*S),'82 m',font=font(32,720),fill='#2f8f83');d.text((60*S,424*S),'Over the hill',font=font(25),fill='#d9694a');d.text((560*S,424*S),'Along the river',font=font(25),fill='#2f8f83');keep(i,'climb')
# weights: a report, not a picture: a page that the agent wrote (front-page.html). In ⌘K the app draws it; as it flies there it is as the same Quick Look has it.
import subprocess,tempfile
with tempfile.TemporaryDirectory() as t:
    page=pathlib.Path(__file__).parent/'front-page.html';subprocess.run(['qlmanage','-t','-s','1200','-o',t,str(page)],check=True,capture_output=True);i=Image.open(f'{t}/{page.name}.png').convert('RGB');k=i.width
    # Its first corner, as ⌘K shows so small a page.
    keep(i.crop((k*5//1000,k*3//1000,k*619//1000,k*617//1000)).resize((1120,1120),Image.LANCZOS),'weights')
(O/'front-page.html').write_bytes(page.read_bytes())
# wave: two songs
i,d=new(900,430,'#17151f');r=random.Random(4)
for x in range(150):
    e=.18+.12*math.sin(x/9)if x<70 else .62+.3*math.sin(x/5.3)*math.sin(x/17);h=max(4,(abs(e)*.6+.4*abs(e)*r.random())*190);d.rounded_rectangle(((30+x*5.6)*S,(215-h)*S,(33.6+x*5.6)*S,(215+h)*S),2*S,fill='#8f86e0'if x<70 else'#ef8d6c')
keep(i,'wave')
# covers: twelve covers in their order
i,d=new(840,640,'#101214');C=[('#e4572e','#f3a712'),('#29335c','#db2b39'),('#669bbc','#f1faee'),('#2a9d8f','#e9c46a'),('#6d597a','#e56b6f'),('#355070','#eaac8b'),('#cad2c5','#354f52'),('#bc4749','#f2e8cf'),('#386641','#a7c957'),('#f4d58d','#001427'),('#5f0f40','#fb8b24'),('#0f4c5c','#e36414')]
for k,(a,b) in enumerate(C):
    x,y=30+k%4*200,30+k//4*200;t=Image.new('RGB',(180*S,180*S),a);q=ImageDraw.Draw(t);m=k%4
    if m==0:q.ellipse((40*S,40*S,140*S,140*S),fill=b)
    elif m==1:[q.rectangle((0,j*36*S,180*S,(j*36+16)*S),fill=b) for j in range(5)]
    elif m==2:q.polygon([(0,180*S),(90*S,30*S),(180*S,180*S)],fill=b)
    else:[q.ellipse(((90-z)*S,(180-z)*S,(90+z)*S,(180+z)*S),outline=b,width=9*S) for z in range(20,170,28)]
    i.paste(t,(x*S,y*S))
keep(i,'covers')
# paper: a page, as it is printed
i,d=new(560,740,'#8b9490');d.rectangle((52*S,44*S,520*S,712*S),fill='#6d7673');d.rectangle((40*S,32*S,508*S,700*S),fill='#fbfaf6');d.text((84*S,76*S),'Folders',font=font(46,760),fill='#22282a');r=random.Random(9);y=156
for b in(4,0,3,5):
    if b==0:
        d.rectangle((84*S,(y+4)*S,464*S,(y+120)*S),outline='#8d9694',width=S);[d.rectangle((102*S,(y+24+j*26)*S,(102+w)*S,(y+33+j*26)*S),fill='#5d6866') for j,w in enumerate((170,250,130))];y+=146;continue
    for j in range(b):w=380 if j<b-1 else r.randrange(120,300);d.rectangle((84*S,y*S,(84+w)*S,(y+8)*S),fill='#b9bfbb');y+=22
    y+=20
keep(i,'paper')
