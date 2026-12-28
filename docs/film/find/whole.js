/* The film of 0.4.1, 48 s without a cut. One line that an agent said, "The old links still work.", is followed: it waits, it is found again, and it is gone back to. The only yellow is on it.
   Seconds: 0 a room of sessions at work; 3.5 one has said its last word and stands still; 10 ten minutes, and its row calls; 10.5 ⌘J; 12.5 it was answered; 14.5 all of it is long ago;
   18 ⌘K; 21 nine letters; 24 the line is in its row; 26 Return; 29 the week; 30 it is turned back; 38 it stops where the line was said; 41 the room again; 43 the end.
   Everything with letters of the app is a picture that the app drew (takes.sh, crop.py). Without the third act (?short=1) what is 41 s here comes after 29. */
const SHORT=new URLSearchParams(location.search).get('short')=='1',BACK=new URLSearchParams(location.search).get('back');
const LASTS=SHORT?36:48,S0=16,STEP=330,HIT=8,LETTERS=[5,5.25,5.5,5.75,6,6.25,6.5,6.75,7],PRESS=10,THERE=10.7,OPENS=2.03,STOP=38,END=41;
const P={},T={};let D,A,C,N,ME,CARD,TURN=29; /* TURN: when looking back begins to open, so that the card with the line stands at STOP */
const GROUND=lin('#2b2e30'),PAGE=lin('#17191a'),TERM=lin('#1d1f21'),SIDE=lin('#2b2c2e'),GP=.006,GR=.052,GT=.0097,GC=.026; /* how bright the grounds are on which the light comes */
const at=(x,y,z=0)=>[x-600,360-y,z],mixv=(a,b,p)=>a.map((v,i)=>mix(v,b[i],p)),dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
const rnd=(n,k)=>{const v=Math.sin(n*127.1+k*311.7+7.3)*43758.5453;return v-Math.floor(v)},pad=(n,k=2)=>String(n).padStart(k,'0');
const main={pw:1200,ph:720};
/* The line, with its ground: on its page, in ⌘K's row, in the window that Return opens, and in the terminal. */
const SAID={x:8.5,y:198,w:152,h:27},BACKTO={x:388.3,y:105.2,w:152,h:27},PANEL={x:320,y:64},ROW={x:4,y:40,w:552,h:36},LINE={x:312,y:196,w:236,h:21};
const TILES=['coast','rivers','weights','wave','climb','covers','paper'],THIS=7,PERSON=1;
/* A session in the room: its row and its terminal. Where the terminal of each is, from that of THIS, which is where it is in the window. */
const TW=300,TH=232,HEAD=47,ORIGIN=[-146,360-14-TH/2,0];
const SEAT=[[-250,262,-760],[-690,-24,20],[150,256,-840],[500,226,-330],[-960,250,-520],[392,-52,110],[-430,0,-420],[0,0,0]];
async function prepare(pics,fonts){await letters(fonts+'/Anybody.ttf');D=await(await fetch(pics+'/talks.json')).json();A=await(await fetch(pics+'/acts.json')).json();C=await(await fetch(pics+'/cards.json')).json();
  const get=async n=>P[n]=await load(`${pics}/${n}.webp`);
  await Promise.all(D.talks.map(async(it,n)=>P['t'+n]=await load(`${pics}/talk-${pad(n)}.webp`)));
  for(const n of Object.keys(A.acts))await Promise.all(A.acts[n].map((_,k)=>get(`act-${n}-${pad(k)}`)));
  await Promise.all([...A.write.map((_,k)=>'write-'+pad(k)),...A.wrote.map((_,k)=>'wrote-'+pad(k)),...[...Array(20).keys()].map(k=>'win-reply-'+pad(k)),...[0,1,2,3,4,5].map(k=>'win-goes-0'+k),'win-sent','win-there','before','there','row-again',...[...Array(11).keys()].map(k=>'turn-'+pad(k)),...[...Array(8).keys()].map(k=>'row-'+k),
    ...TILES.map(it=>'picture-'+it),...[...Array(10).keys()].map(k=>'find-'+k)].map(get));
  const w=(k,s,o={})=>T[k]=word(s,{size:120,wght:780,...o});
  w('done','One of them is done.');w('waits','It is waiting for you.');w('what','You remember what.');w('where','Not where.');w('few','A few words.');w('place','Back to the very place.');w('turn','Or turn back to it.');
  w('battle','battle',{size:230,wght:840});w('ver','0.4.1',{size:92,wght:560,color:'#9aa3a1'});w('say','Keep small delays small.',{size:80,wght:640,color:'#dfe3e1'});
  w('brew','brew install --cask midagedev/tap/battle',{size:44,wght:520,color:'#c9cecc'});w('demo','Demo sessions.',{size:40,wght:520,color:'#98a19f'});
  key('cmd','⌘');key('j','J');key('k','K');
  ME=D.talks.findIndex(it=>it.name=='new addresses');const slot={},slots={},found=D.steps[2].filter(x=>x[1]!=null).map(x=>x[0]);found.forEach((n,i)=>slots[n]=1-2*((i*7)%found.length+.5)/found.length);
  N=D.talks.map((it,n)=>{const by=[];let last=-1;D.steps.forEach((s,q)=>{const f=s.find(x=>x[0]==n);if(q>1)by[q]=f?f[1]??-1:null;if(q>1&&f)last=q});
    const k=slot[last]=(slot[last]||0)+1,side=n*7%2?1:-1,q=last<0?rnd(n,1)*7+1:last,y=((n*.618034+.13)%1-.5)*2,L=by[last]>=0&&it.at[by[last]];
    const lane=L?[side*(170+230*rnd(n,2))-(L[2]+L[3]/2-198),(slots[n]??y)*300-(it.h/2-L[0]-L[1]/2)]:[side*(330+360*rnd(n,2)),y*345];return{...it,n,by,last,lane,z0:-260-rnd(n,3)*620-(k%3)*110-STEP*q-60,q:[y*9,-side*(13+13*rnd(n,4)),(rnd(n,5)-.5)*7]}});hang();landed();
  P.white=(()=>{const c=document.createElement('canvas');c.width=c.height=8;const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,8,8);return picture(c)})()}
/* Two pictures of looking back are kept: the one that is shown, and the next. */
async function need(t){if(SHORT||t<TURN-1||t>END+3)return;const n=backAt(t),name='back-'+pad(n,4);if(P.backAt===n)return;const p=await load(`${BACK}/${name}.png`);if(P.back)drop(P.back);P.back=p;P.backAt=n}
const backAt=t=>{const wait=STOP-TURN-REST,u=t-TURN;return Math.round(clamp((u<.6?u:Math.max(.6,u-wait))*60,0,C.length-1))};
/* The window of the week was 1000 wide, and fills that of 1200. crop.py says which card has the line; the week begins so that it has just come to rest at STOP. */
function landed(){for(const f of C)for(const c of f.cards)for(let i=1;i<5;i++)c[i]*=1.2;
  CARD=C[C.length-1].cards.find(c=>c[0]==A.line);let n=C.length-1;while(n>0){const c=C[n-1].cards.find(c=>c[0]==CARD[0]);if(!c||Math.abs(c[2]-CARD[2])>.6||Math.abs(c[1]-CARD[1])>.6||c[5]>.02)break;n--}
  TURN=29;REST=n/60;console.log('rests at',REST)}
let REST=9;
/* The app's pictures as they came, one after the other; only the first ones, while nothing is turned yet, are held a little longer or shorter. */
/* Where the found lines hang: tried out, so that at each letter they lie clear of one another, of the field, of the line that is looked for, and within the picture. */
function hang(){let seed=11;const R=()=>(seed=(seed*16807)%2147483647)/2147483647,all=N.filter(it=>it.n!=ME&&it.by[it.last]>=0),times=[5.45,5.95,6.2,6.45,6.7,6.95];
  const box=(it,lane,t)=>{const l=it.at[it.by[step(t)]];if(!l)return null;const z=it.z0+travel(t),d=960-z,near=Math.max(0,z+430)/400,f=1+Math.pow(near,1.55),own=it.said[it.by[step(t)]][0],k=1.55/d;
    return{x:(lane[0]*f+(l[2]+l[3]/2-it.w/2)*1.19)/d,y:(lane[1]*(1+near*.35)+it.h/2-l[0]-l[1]/2)/d,w:(l[3]+14)*k/2,h:(l[1]+(own?8:14))*k/2+.004}};
  const fixed=t=>{const m=sunk(t),p=M.at(m,[SAID.x+SAID.w/2-198,179-SAID.y-14,30]),d=960-p[2];return[{x:0,y:.156,w:.31,h:.028},{x:(p[0]-AXIS[0])/d,y:(p[1]-AXIS[1])/d,w:150/d,h:26/d}]};
  const F=times.map(fixed),over=(a,b)=>Math.max(0,a.w+b.w-Math.abs(a.x-b.x))*Math.max(0,a.h+b.h-Math.abs(a.y-b.y));
  const cost=(it,lane)=>{let c=0;times.forEach((t,i)=>{const a=box(it,lane,t);if(!a)return;for(const b of F[i])c+=over(a,b)*3;for(const o of all)if(o!=it){const b=box(o,o.lane,t);if(b)c+=over(a,b)}
    c+=Math.max(0,Math.abs(a.x)+a.w-.42)*.03+Math.max(0,Math.abs(a.y)+a.h-.235)*.05});return c};
  for(let n=0;n<3500;n++){const it=all[n%all.length],now=cost(it,it.lane);if(now<1e-6)continue;const wide=R()<.5?1:.25,q=n%2&&wide<1?it.lane:[0,0],l=[q[0]+(R()*2-1)*860*wide,q[1]+(R()*2-1)*520*wide];if(cost(it,l)<now)it.lane=l}}
/* A key of a keyboard, by its letter. */
function key(k,s){const c=document.createElement('canvas'),x=c.getContext('2d'),u=640;c.width=c.height=u;const g=x.createLinearGradient(0,0,0,u);g.addColorStop(0,'#3a4043');g.addColorStop(1,'#2a2e30');x.fillStyle=g;x.fillRect(0,0,u,u);
  x.fillStyle='#eef0ef';x.textAlign='center';x.textBaseline='middle';x.font=s!='⌘'?'760 330px Anybody':'500 330px -apple-system,"SF Pro Display",system-ui';x.fillText(s,u/2,u/2+12);P['key-'+k]=picture(c)}

/* Each letter pushes the room towards the eye: at once, and then it all but rests until the next one. */
const push=s=>s<=0?0:(1-Math.exp(-s*17))*.86+.14*clamp(s/.25)+.10*Math.max(0,s-.25);
const travel=t=>{let d=60*(t-4)*(t<5?1:0)+60*(t>=5?1:0);LETTERS.forEach((l,i)=>{d+=STEP*Math.min(push(t-l),i<8?1:.42)});return d};
const AXIS=[0,128];
const step=t=>{let n=0;while(n<9&&t>=LETTERS[n])n++;return n};
const fit=(it,q)=>q<2?false:it.by[q]!=null;
/* How it is lit: with a flash when it is found, and out in a tenth of a second. */
function shineOf(it,t){const q=step(t);if(q<2)return{on:0,line:null,flash:0,off:9};const now=fit(it,q),was=fit(it,q-1),s=t-LETTERS[q-1];
  if(now)return{on:was?1:part(t,LETTERS[q-1]+rnd(it.n,6)*.07,.05),line:it.by[q],flash:Math.exp(-s*9)*(was?.35:1),off:0};
  let g=q;while(g>2&&!fit(it,g-1))g--;const lost=g>2&&fit(it,g-1)?t-LETTERS[g-1]:9;return{on:lost<9?1-smooth(lost/.11):0,line:lost<9?it.by[g-1]:null,flash:0,off:lost}}
/* The page itself, its light, and the lines that were found on it. */
function page(slabs,it,m,o={}){const tex=P['t'+it.n],dim=o.dim??0;slabs.push({m,w:it.w,h:it.h,r:10,thick:8,tex,tint:PAGE,rim:(o.rim??.9)*(1-dim*.7),dim,lum:o.lum??1,alpha:o.alpha??1});
  if(o.line>=0&&o.line!=null&&it.at[o.line]&&o.bright>0){let[y,h,x,w]=it.at[o.line];const me=it.said[o.line][0],gold=o.gold&&o.gold[0]>0,k=1+(o.up||0)*.55;if(!me){y-=5;h+=10;x-=6;w+=12}if(it.n==ME&&!me)({x,y,w,h}=SAID);const cx=x+w/2-it.w/2,cy=it.h/2-y-h/2;
    slabs.push({m:M.mul(m,M.mul(M.move(cx*(1+(k-1)*.35),cy,1.2+34*(o.up||0)),M.size(k,k,1))),w,h,r:me||gold?10:0,tex,uv:cutout({pw:it.w,ph:it.h},x,y,w,h),lum:me?1.15+(o.up?1.1:0)+1.6*(o.flash||0):1+.8*(o.flash||0),gold:o.gold,ink:me||gold?0:1,alpha:me?Math.min(1,o.bright):o.bright,rim:me&&o.up?.5:0,mirrors:false})}}

/* A session of the room. `k`: which picture of its terminal; `row`: which of its row; `low`: how much light is gone. */
const scrolls={};
function seat(n){const s=SEAT[n];return[ORIGIN[0]+s[0],ORIGIN[1]+s[1],s[2]]}
function seatM(n,t,calm=0){const p=seat(n),b=(1-calm)*1+calm*1;return M.mul(M.move(p[0]+2.5*Math.sin(t*.7+n*2.1)*(n==THIS?0:1),p[1]+4*Math.sin(t*.9+n*1.7)*(n==THIS?0:1)*b,p[2]),M.turn(Qt.of((n==THIS?0:1)*-(p[1]-ORIGIN[1]-100)*.012,(n==THIS?0:1)*-(p[0]+320)*.012,0)))}
function terminal(n,t){ /* The picture and how far down it is written, now. */
  if(n==PERSON){if(t<1.55)return['act-1-05',A.acts[1][5]];const k=Math.floor((t-1.55)/.058);if(k<20)return['write-'+pad(k),A.write[k]];const q=Math.floor((t-3)/.8);return q<0?['write-19',A.write[19]]:['wrote-'+pad(Math.min(q,A.wrote.length-1)),A.wrote[Math.min(q,A.wrote.length-1)]]}
  if(n==THIS){const s=[0,.55,.85,1.3,1.6,2.2,2.8,3.5];let k=0;while(k<7&&t>=s[k+1])k++;return['act-7-'+pad(k),A.acts[7][k]]}
  const all=A.acts[n],k=clamp(Math.floor((t+1.2+rnd(n,21)*1.6)/(t<6.5?.92+.22*rnd(n,22):.92+.22*rnd(n,22))),0,all.length-1);return[`act-${n}-${pad(k)}`,all[k]]}
/* What was written last moves up as lines do, and not at once. */
function rolled(n,t){const y=u=>Math.max(0,terminal(n,u)[1]+12-TH);let v=0;for(let i=0;i<6;i++)v+=y(t-i*.02);return v/6}
function tile(slabs,n,m,t,o={}){const[tex]=o.tex||terminal(n,t),roll=o.roll??rolled(n,t),dim=o.dim||0,a=o.alpha??1,row=o.row||'row-'+n,rw=row.startsWith('turn')?(row=='turn-10'?308:304):300,pop=o.pop||0;
  slabs.push({m:M.mul(m,M.move(4,-16,-26)),w:TW,h:TH+HEAD,r:12,shadow:true,blur:46,alpha:.55*a*(1-dim),mirrors:false});
  slabs.push({m:M.mul(m,M.move(0,0,0)),w:TW,h:TH,r:0,thick:8,tex:P[tex],uv:cutout({pw:300,ph:350},0,roll,TW,TH),tint:TERM,rim:.35,dim,grey:o.grey||0,alpha:a});
  if(row!='none')slabs.push({m:M.mul(m,M.move((rw-TW)/2+pop*3,TH/2+HEAD/2,1+pop*16)),w:rw*(1+pop*.02),h:HEAD*(1+pop*.02),r:row=='turn-10'?[3,7]:[0,rw>300?6:0],thick:8,tex:P[row],tint:SIDE,rim:.6,dim:o.headDim??dim,grey:row=='turn-10'?0:o.grey||0,lum:o.lum||1,alpha:a});}

/* Where the page with the line lies while nobody knows where: far back and low. */
function sunk(t){const d=travel(Math.min(t,7)),z=Math.min(-760,-760-STEP*8+d-60),y=mix(-150,-205,smooth(part(t,6.6,.8)));return M.mul(M.move(AXIS[0]+90,AXIS[1]+y,z),M.turn(Qt.of(-17+1.5*Math.sin(t),9,-5)))}
/* The path of the line from its page: it comes loose, hangs before the eye for a breath, and falls into its row. */
const HANG=[-6,70,560],LOOSE=7.12,HOLD=7.52,DROP=7.8,KR=.86;
function flight(t){const m=sunk(7.12),from=M.at(m,[SAID.x+SAID.w/2-198,179-SAID.y-SAID.h/2,3]),home=at(PANEL.x+66-8*KR+SAID.w*KR/2,PANEL.y+66.5,2.5);
  const hang=s=>[HANG[0]+9*(s-.15),HANG[1]+8*Math.sin(s*2.2),HANG[2]+46*s],hq=s=>Qt.of(5-10*s,-13+30*s,-2.6+5*s),q0=Qt.of(-17,9,-5);
  if(t<HOLD){const p=part(t,LOOSE,HOLD-LOOSE),e=mix(p*p*(3-2*p),1-Math.pow(1-p,3),p),a=from,b=[from[0]+60,from[1]-90,-160],c=[HANG[0]+90,HANG[1]-130,330],d=hang(0),f=1-e;
    return{p:[0,1,2].map(i=>f*f*f*a[i]+3*f*f*e*b[i]+3*f*e*e*c[i]+e*e*e*d[i]),q:Qt.mul(Qt.mix(q0,hq(0),e),Qt.of(-30*Math.sin(Math.PI*e),34*Math.sin(Math.PI*e),-9*Math.sin(Math.PI*e))),k:1}}
  if(t<DROP)return{p:hang(t-HOLD),q:hq(t-HOLD),k:1};
  const p=part(t,DROP,HIT-DROP),e=p<.3?-.05*Math.sin(p/.3*Math.PI*.5)*Math.cos(p/.3*Math.PI*.5)*2:Math.pow((p-.3)/.7,2.1),a=hang(DROP-HOLD);return{p:mixv(a,home,e),q:Qt.mix(hq(DROP-HOLD),[0,0,0,1],clamp(e*1.05)),k:mix(1,KR,clamp(e))}}

/* A place to look at in the world, how many points of it are in the picture from left to right, and from how far aside. */
const look=(x,y,wide,dx=0,dy=0,z=0)=>[[x+dx,y+dy,z+wide*1.1282],[x,y,z]],see=(x,y,wide,dx,dy)=>look(x-600,360-y,wide,dx,dy);
const WAY=[[-1,...look(-178,292,372,96,-20)],[0,...look(-172,294,362,84,-16)],[.55,...look(-190,290,372,50,-6)],[1.55,...look(-846,204,440,-70,10)],[2.7,...look(-838,200,452,-20,14)],[4.1,...look(-250,338,1240,60,24)],[5.5,...look(-244,334,1190,100,24)],
  [7.4,...look(-262,334,800,90,16)],[9.3,...look(-236,330,664,40,8)],[10.45,...look(-230,330,650,20,6)],[11.2,...look(-120,60,1040,-60,10)],[12,...look(-128,190,560,-24,6)],[12.7,...look(-126,176,548,10,4)],[14.2,...look(-318,446,1690,0,20)],
  [15.1,...look(-156,352,800,30,0)],[16.1,...look(-146,340,720,0,0)],[17.2,[0,132,1160],[0,128,0]],[18,[0,130,1010],[0,128,0]],[21,[0,128,985],[0,128,0],1],[23.1,[0,128,960],[0,128,0]],[24,[0,130,930],[0,130,0],1],
  [25,...see(530,44,720,-26,-6)],[25.9,...see(524,50,690,14,2)],[26.75,...see(520,96,560,-26,0)],[27.5,...see(540,66,740,-10,2)],[28.3,...see(546,70,760,10,4)],[29.3,...see(600,262,1440,-60,10)],
  [31.3,...see(600,266,1400,-60,6)],[32.5,...see(600,362,1240,-170,-24)],[34.4,...see(600,362,1225,-60,-40)],[36.4,...see(600,362,1215,110,-24)],[38,...see(600,356,1215,30,-6)],[39.3,...see(600,354,1200,10,-2)],[40.6,...see(600,352,1190,-10,0)],
  [42.4,...look(-310,300,1960,0,30)],[43.6,...look(-310,300,1910,0,30)],[45.5,...look(-310,300,1870,0,30),1],[60,...look(-310,300,1870,0,30),1]];
const WAY_SHORT=[...WAY.filter(it=>it[0]<28),[29,...see(550,74,780,16,4)],[30.4,...look(-300,300,1950,0,30)],[31.6,...look(-300,300,1900,0,30)],[33.5,...look(-300,300,1860,0,30),1],[60,...look(-300,300,1860,0,30),1]];

function film(tt){const slabs=[],c=along(SHORT?WAY_SHORT:WAY,tt),t=SHORT&&tt>=29?tt+END-29:tt,ft=SHORT&&FT>=29?FT+END-29:FT;const s=t-S0,u=s-HIT,q=step(s);
  let light=1,floor=-392,mirror=.34,focus=dist(c.eye,c.look),lens=0,sweep=[0,1,0];
  const press=(v,d=.09)=>v<0?0:v<d?smooth(v/d):1-outc((v-d)/.26),between=(a,b,i=.3,o=.3)=>part(t,a,i)*(1-smooth(part(t,b-o,o)));
  if(u>0&&u<3){c.eye[1]+=kick(u,7,.3)*5;c.look[1]+=kick(u,7,.3)*4}
  /* Words go with the eye. The picture is 798 wide and 449 high there. */
  const n_=[0,1,2].map(i=>c.eye[i]-c.look[i]),nl=Math.hypot(...n_),HM=M.mul(M.move(...c.eye),M.mul(M.turn(Qt.of(-Math.asin(n_[1]/nl)*57.29578,Math.atan2(n_[0],n_[2])*57.29578,0)),M.move(0,0,-900))),NEAR=M.mul(M.move(...c.eye),M.mul(M.turn(Qt.of(-Math.asin(n_[1]/nl)*57.29578,Math.atan2(n_[0],n_[2])*57.29578,0)),M.mul(M.move(0,0,-90),M.size(.1,.1,.1))));
  const words=[],hud=(w,x,y,wide,a)=>{if(a>0){const k=wide/(w.w-8);words.push({m:M.mul(NEAR,M.move(x+w.w*k/2,y-w.h*k/2,0)),w:w.w*k,h:w.h*k,tex:w.tex,sharp:true,alpha:a,mirrors:false,sweeps:false})}};
  const title=(w,x,y,wide,a,b,o=.25)=>{if(t>a&&t<b){const p=expo(part(t,a,.6));hud(w,x,y-9*(1-p),wide,part(t,a,.1)*(1-smooth(part(t,b-o,o))))}};

  /* 1. The room at work. One has ended its turn, and is passed by; then its row calls. */
  const call=t-10,gone=smooth(part(t,14.35,.8)),again=t>END?smooth(part(t,END+.4,.8)):0,opened=smooth(part(t,10.72,.62))*(1-smooth(part(t,12.95,.8)));
  const calls=call>0?1-smooth(part(t,11.15,.35)):0,hush=call>-.5&&t<12?smooth(part(t,9.45,.35))*(1-smooth(part(t,11.0,.4))):0;
  if(t<15.3||again>0){const last=t>END,wait=smooth(part(t,3.75,1.2))*(1-smooth(part(t,12.6,.6))),breath=.03*Math.sin(t*2.1);floor=mix(92,-392,last?0:opened>0||gone>0?Math.max(opened,gone):0);if(last)floor=-392;
    for(let n=0;n<8;n++){const m=seatM(n,t);if(n==THIS)continue;
      const others=mix(.10+.05*Math.sin(t*1.6+n*2),.22+(SEAT[n][1]>200?.28:0),smooth(part(t,5.6,1.6))*(1-smooth(part(t,12.9,.8))));let d=mix(others,.72,Math.max(hush*.8,opened*.75))+(t>13?breath:0),a=1-gone;if(last){d=mix(1,mix(.18,.92,smooth(part(t,42.7,.7))),again)+breath*.4;a=again}else d=mix(d,1,gone);
      tile(slabs,n,M.mul(m,M.move(0,0,-160*opened-260*gone)),last?13.9:t,{dim:clamp(d),alpha:last?a*(1-.8*smooth(part(t,42.7,.6))):a})}
    const m=seatM(THIS,t);let row=t<3.9?'row-7':'turn-'+pad(clamp(Math.floor((t-4.5)/.5),0,9));if(call>=0)row='turn-10';if(t>12.5)row='row-again';
    const low=wait*.42*(1-smooth(part(t,9.95,.08))),pop=call>0?spring(call,2.6,.45)*(1-smooth(part(t,11,.3))):0;
    if(!last&&(opened<=0||t>10)){const o={dim:mix(low,1,gone),grey:wait*.9*(call<0?1:0),headDim:call>=0?0:mix(low*.75,1,gone),alpha:1-smooth(part(t,14.4,.25)),row,pop,lum:1+(call>0?.45*Math.exp(-call*6):0)};
      if(opened>0)o.row='none';if(t>12.5)o.tex=['win-goes-05'];
      if(opened<=0){if(t>13){o.tex=null;tile(slabs,THIS,m,t,{...o,tex:['act-7-07'],roll:0})}else tile(slabs,THIS,m,t,o)}
      else{ /* Around its terminal the window comes to be, and goes again. The row goes to its place in the list. */
        const e=opened,x0=mix(304,0,e),y0=mix(14,0,e),x1=mix(604,1200,e),y1=mix(14+TH,720,e),X=(a,b)=>a-600,Y=b=>360-b;
        slabs.push({m:M.move((x0+x1)/2-600,360-(y0+y1)/2-16,-30),w:x1-x0,h:y1-y0,r:12,shadow:true,blur:60,alpha:.7,mirrors:false});
        slabs.push({m:M.move((x0+x1)/2-600,360-(y0+y1)/2,0),w:x1-x0,h:y1-y0,r:mix(0,11,e),thick:10,tex:P['win-there'],uv:cutout(main,x0,y0,x1-x0,y1-y0),tint:TERM,rim:.7});
        /* What is written there: the reply, and what comes of it. */
        const k=Math.floor((t-11.55)/.048),name=t<11.55?null:k<20?'win-reply-'+pad(k):t<12.95?'win-sent':'win-goes-0'+Math.min(5,Math.floor((t-12.95)/.12));if(name)slabs.push({m:M.move(304+230-600,360-210,.4),w:460,h:420,r:0,tex:P[name],tint:TERM,mirrors:false});
        const home=t<12?smooth(part(t,10.72,.62)):smooth(part(t,10.72,.62))*(1-smooth(part(t,12.95,.8))),from=[ORIGIN[0]+(t<12?4+pop*3:0),ORIGIN[1]+TH/2+HEAD/2,2+pop*16],to=[t<12?-446:-450,360-614.5,1.5],pos=mixv(from,to,home);pos[2]+=120*Math.sin(Math.PI*home);const rn=t<12?'turn-10':'row-again',land=t<12?smooth(part(t,11.3,.25)):1-smooth(part(t,12.95,.2));
        if(land<1)slabs.push({m:M.mul(M.move(...pos),M.turn(Qt.of(-14*Math.sin(Math.PI*home),0,0))),w:t<12?308:300,h:47,r:[3,7],thick:6*(1-home),tex:P[rn],tint:SIDE,rim:.5,alpha:1-land,lum:1+(call>0?.5*Math.exp(-call*5):0),mirrors:false});
        const g=smooth(part(t,11.14,.2))*(1-smooth(part(t,12.4,.5)));if(g>0)slabs.push({m:M.move(LINE.x+LINE.w/2-600,360-LINE.y-LINE.h/2,1.2),w:LINE.w,h:LINE.h,r:7,tex:P['win-there'],uv:cutout(main,LINE.x,LINE.y,LINE.w,LINE.h),tint:TERM,gold:[1,GT],alpha:g,mirrors:false})}}
    if(last)tile(slabs,THIS,m,t,{tex:['act-7-07'],roll:0,row:'row-again',dim:clamp(mix(1,mix(.18,.92,smooth(part(t,42.7,.7))),again)+breath*.4),alpha:again*(1-.8*smooth(part(t,42.7,.6)))});
    light=last?mix(.9,.62,smooth(part(t,42.7,.8))):mix(mix(1,.42,hush),1,smooth(part(t,12.9,.9)))*(1-gone*.45);
    if(!last){lens=mix(5,9,smooth(part(t,5.5,1.5)))*(1-smooth(part(t,9.6,.6)))*(1-gone)+(t>.5&&t<4?3:0);focus=t<4?dist(c.eye,c.look):dist(c.eye,ORIGIN)}}
  if(t<9){const a=smooth(part(t,1.0,.3))*(1-smooth(part(t,3.0,.3)));hud(T.demo,-376,-184,86,a)}
  title(T.done,-376,200,400,4.0,6.1);title(T.waits,-372,192,372,7.3,9.55,.12);
  /* Two keys, for ⌘J and for ⌘K. */
  const keys=(at0,k,m0,go0)=>{const come=spring(t-at0+.95,1.8,.75),go=Math.pow(part(t,at0+.06,.62),1.8);if(t>at0-.95&&t<at0+.75)[['cmd',-1,at0-.38],[k,1,at0]].forEach(([n,sd,a_],i)=>{const p=t<at0+.05?smooth(part(t,a_-.07,.07)):1-part(t,at0+.05,.1);
      slabs.push({m:M.mul(m0,M.mul(M.move(sd*(78+50*go),-260*(1-come)-560*go,-22*p-300*go*i),M.turn(Qt.of(-24+16*go*(i?-3:2),sd*(5+40*go),sd*go*30)))),w:140,h:140,r:22,thick:34*(1-.55*p),tex:P['key-'+n],rim:1,lum:.85+.5*p,dim:go*.8,edge:[.028,.031,.033],alpha:smooth(part(t,at0-.95,.2))*(1-part(t,at0+.5,.2)),pin:true,mirrors:false})})};
  keys(10.5,'j',M.mul(HM,M.mul(M.move(-136,-84,330),M.size(.55,.55,.55))));keys(18,'k',M.move(AXIS[0],AXIS[1]-10,0));

  /* 2. Long after. The line is all that is still lit; then it is one of many, and nobody knows where. */
  if(t>14.3&&s<2){const me=N[ME],up=smooth(part(t,14.3,.7)),down=smooth(part(t,16.15,1.5)),k=mix(TW/396,1,up),B0=M.mul(M.move(ORIGIN[0]+20*up,ORIGIN[1]+HEAD/2,8*up),M.size(k,k,1)),m1=sunk(s),q1=Qt.of(-17+1.5*Math.sin(s),9,-5);
    const pos=mixv([ORIGIN[0]+20*up,ORIGIN[1]+HEAD/2,8*up],[m1[12],m1[13],m1[14]],down),B=down>0?M.mul(M.move(...pos),M.turn(Qt.mix([0,0,0,1],q1,down))):B0,gold=smooth(part(t,14.55,.5))*(1-smooth(part(t,16.2,.5))),dark=smooth(part(t,16.2,1.1));
    page(slabs,me,B,{dim:mix(mix(.30,.5,up),.95,dark),line:3,bright:gold>0?1:0,flash:.1*gold,gold:[gold,GP],alpha:smooth(part(t,14.38,.25))});
    N.forEach((it,n)=>{if(n==ME)return;const a=n*2.399963,r=470+Math.sqrt((n+1)/40)*760,z=-1300*rnd(n,11)-160,x=-146+Math.cos(a)*r*1.05,y=262+Math.sin(a)*r*.56,rise=spring(t-14.55-rnd(n,13)*.5,1.5,.8),off=smooth(part(t,16.2+rnd(n,14)*.7,.4)),fall=Math.pow(Math.max(0,t-16.2-rnd(n,14)*.7),2)*150;
      if(rise<=0)return;page(slabs,it,M.mul(M.move(x,y-260*(1-rise)-fall,z-260*(1-rise)),M.turn(Qt.of((y-262)*.02,-(x+146)*.02,it.q[2]))),{dim:mix(.5,.96,off),line:(n*5)%it.said.length,bright:(1-off)*.35,alpha:clamp(rise*2)*(1-smooth(part(t,17.2,.6)))})});
    light=mix(mix(.55,.8,up),.24,smooth(part(t,16.3,1.0)));lens=10*(1-dark);focus=dist(c.eye,pos);floor=-392}
  title(T.what,-215,196,430,14.75,16.2,.15);title(T.where,-118,196,236,16.25,17.3);
  if(s>1.4&&s<8.4){const d=travel(s),quiet=smooth(part(s,7.0,.12)),show=smooth(part(s,1.5,1.2));
    for(const it of N){if(it.n==ME)continue;const v=shineOf(it,s);let z=it.z0+d;const near=Math.max(0,z+430)/400,f=1+Math.pow(near,1.55);if(z>900||z<-4600)continue;const fell=v.off<9&&v.off>0?v.off:0,fall=420*fell*fell,ang=it.q;
      const haze=clamp(1+(z+500)/4200,.25,1),x=AXIS[0]+it.lane[0]*f,y=AXIS[1]+it.lane[1]*(1+near*.35)-fall,on=v.on*(1-quiet),idle=q<2?1:Math.exp(-(s-LETTERS[1])*5)*(it.last<0||it.by[2]===null?1:0),left=v.off<9&&v.off>0?1-smooth(v.off/.3):0,al=Math.max(.34*idle,mix(0,.30,Math.max(v.on,left*.6)))*(1-quiet);if(al<.005&&on<.01)continue;
      page(slabs,it,M.mul(M.move(x,y,z),M.turn(Qt.of(ang[0]-fell*26,ang[1],ang[2]+fell*(it.n%2?16:-16)))),{dim:1-mix(.16*show,mix(.42,1,.5*v.flash)*haze,v.on),line:v.line,bright:on*mix(.55,1,haze),flash:v.flash,up:1,rim:1,alpha:al*show})}
    const v=shineOf(N[ME],s),g=smooth(part(s,7.0,.07)),m=sunk(s),loose=s>=LOOSE,left=part(s,LOOSE,.25);
    if(s>=2)page(slabs,N[ME],m,{dim:1-mix(.05*show,.42*clamp(.35+.65*part(s,5,2)),v.on)*(1+.5*g)*(1-.8*smooth(part(s,7.45,.35))),line:loose?null:3,bright:v.on,flash:g>0?.35*Math.exp(-(s-7)*9):v.flash,gold:[g,GP],up:1-smooth(part(s,6.78,.2)),alpha:show*mix(.34,.92,smooth(part(s,6.5,.4)))*(1-smooth(part(s,7.45,.4)))});
    if(loose)slabs.push({m,off:[SAID.x+SAID.w/2-198,179-SAID.y-SAID.h/2,1.3],w:SAID.w+1,h:SAID.h+1,r:10,tint:PAGE.map(v=>v*.35),dim:.6+.4*left,alpha:show*(1-smooth(part(s,7.45,.35))),mirrors:false});
    if(s>=2||t>17.3)light=mix(mix(.24,.20,smooth(part(s,5.2,.15))),.11,quiet);for(const l of LETTERS.slice(1))if(s>=l&&s<7)light+=.16*Math.exp(-(s-l)*9);lens=mix(4.5,3,quiet);focus=dist(c.eye,[AXIS[0],AXIS[1],-720])}

  /* ⌘K: all that is open, and the pictures of all conversations, which come out of the room; with the first letter it is the field alone, as what it finds are the lights in the room; and then the row. */
  const body=Pose([0,0,(u>0?-kick(u,3.1,.36)*24:0)],Qt.of(u>0?-kick(u,3.1,.36)*2.4:0,u>0?-kick(u,2.8,.4)*1.8:0,0)),BM=matrix(body),PW=560;
  const shut=smooth(part(s,PRESS+.05,.18));
  if(s>OPENS-.03&&s<PRESS+.3){const p=spring(s-OPENS,2.3,.62),tex=P['find-'+q],typed=q>0?s-LETTERS[q-1]:9,H0=P['find-0'].h/4,all=smooth(part(s,OPENS+.12,.4))*(1-smooth(part(s,4.42,.4))),grow=s<7.7?0:spring(s-7.72,2.6,.7),h=36+(H0-36)*all+44*grow,K=mix(.18,1,p),beat=q>0&&u<0?-Math.exp(-typed*16)*Math.min(1,typed*60)*3.2:0,cx=mix(AXIS[0]+78,0,clamp(p)),cy=mix(AXIS[1]-(360-PANEL.y-18),0,clamp(p));
    const F=M.mul(M.move(cx,cy+beat,4*beat),BM),lay=(x,y,z=0)=>M.mul(F,M.mul(M.move(PANEL.x+x-600,360-PANEL.y-y,z),M.size(mix(K,1,clamp(p)),K,1)));
    const a=smooth(part(s,OPENS,.08))*(1-shut),glow=u<0?mix(1.0,.8,smooth(part(s,7,.12))):1,L=mix(1.55,1,smooth(part(s,HIT-.02,.5)))*glow;
    slabs.push({m:lay(PW/2+4,h/2+14,-30),w:PW-10,h:h,r:14,shadow:true,blur:44,alpha:.8*a,mirrors:false,pin:true});
    slabs.push({m:lay(PW/2,h/2),w:PW,h,r:9,thick:7,tint:GROUND,rim:1.1,lum:L,alpha:a,pin:true,mirrors:false});
    if(all>.01&&q==0){slabs.push({m:lay(PW/2,h/2,.6),w:PW,h,r:9,tex:P['find-0'],uv:cutout({pw:560,ph:H0},0,0,560,h),tint:GROUND,lum:mix(1.25,1,all),rim:.6,alpha:a,pin:true,mirrors:false});
      const y0=H0-79,wide=68,gap=8,x0=10;TILES.forEach((n,i)=>{const land=2.62+i*.19,p=part(s,land-.8,.8),pic=P['picture-'+n],R=Math.min(wide/pic.w,wide/pic.h),X=x0+i*(wide+gap)+wide/2,Yc=y0+wide/2;
        if(s<land&&h>Yc+wide/2)slabs.push({m:lay(X,Yc,.9),w:wide+1,h:wide+1,r:5,tint:lin('#212426'),alpha:a,mirrors:false,pin:true});
        if(p>0&&s<land+.02){const e=smooth(p),v=1-e,home=at(PANEL.x+X,PANEL.y+Yc,4),st=[(i%2?1:-1)*(620+90*(i%3)),-200+130*(i%4),-900-120*i],b=[st[0]*.8,st[1]+280,330],pos=[0,1,2].map(k=>v*v*st[k]+2*v*e*b[k]+e*e*home[k]);
          slabs.push({m:M.mul(M.move(...pos),M.turn(Qt.of(30*v,(i%2?-50:50)*v,(i%2?14:-14)*v))),w:pic.w*mix(.42,R,e),h:pic.h*mix(.42,R,e),r:3,thick:4*v,tex:pic,rim:.6*v,alpha:smooth(p*6),mirrors:false})}})}
    else slabs.push({m:lay(PW/2,18,.6),w:PW,h:36,r:[9,9],tex,uv:cutout({pw:560,ph:tex.h/4},0,0,560,36),tint:GROUND,lum:L,rim:.5,alpha:a,pin:true,mirrors:false});
    if(grow>.02&&u<0)slabs.push({m:lay(PW/2,40+18*grow,.7),w:ROW.w,h:ROW.h*Math.min(1,grow),r:6,tint:lin('#1f2224'),alpha:a,pin:true,mirrors:false});
    /* What fell into it is the row that the app drew. Its light runs to the ends of the row, and goes out. */
    if(u>=0){const full=cutout({pw:560,ph:80},0,36,560,44);slabs.push({m:lay(PW/2,36+h/2-18,.7),w:PW,h:h-36,r:[9,9],tex:P['find-9'],uv:full,tint:GROUND,rim:.5,alpha:a,pin:true,mirrors:false});
      const die=smooth(part(s,HIT+.12,.28)),re=part(s,PRESS-.02,.06),pr=press(s-PRESS+.08),x0=58,y0=55,w=132,h1=23,on=Math.max(1-die,re);
      if(on>0)slabs.push({m:M.mul(lay(x0+w/2,y0+h1/2,1.4),M.size(1-.02*pr,1-.07*pr,1)),w,h:h1,r:7,tex:P['find-9'],uv:cutout({pw:560,ph:80},x0,y0,w,h1),tint:GROUND,gold:[1,GR],lum:1+.5*Math.exp(-u*9),alpha:a*on,pin:true,mirrors:false})}}
  if(s>=LOOSE&&s<HIT){const f=flight(s),lift=smooth(part(s,LOOSE,.12));if(f.p[2]>-40){const y=f.p[2];slabs.push({m:M.move(f.p[0]+10,f.p[1]-12-y*.06,1.6),w:SAID.w*.9,h:SAID.h*.8,r:10,shadow:true,blur:10+y*.2,alpha:.5*(1-clamp(y/520)),mirrors:false,pin:true})}
    slabs.push({m:M.mul(M.mul(M.move(...f.p),M.turn(f.q)),M.size(f.k,f.k,1)),w:SAID.w,h:SAID.h,r:8,thick:5*lift,edge:[.42,.25,.035],tex:P['t'+ME],uv:cutout({pw:396,ph:N[ME].h},SAID.x,SAID.y,SAID.w,SAID.h),tint:PAGE,gold:[1,GP],rim:.35,lum:1.06,pin:true,mirrors:false})}

  /* The window: as it was, the place of the words, and then the week. */
  if(s>=HIT&&t<END+2){const up=smooth(part(s,HIT+.06,.75)),old=s<THERE-.3?'before':'there',turn=part(s,THERE-.3,.1),week=!SHORT&&t>=29?1:0,away=smooth(part(t,END,1.5));
    const lean=smooth(part(t,30.5,1.6))*(1-smooth(part(t,35.6,2.2))),m=M.mul(M.move(0,-34*(1-up),-10-130*(1-up)-1100*away),M.turn(Qt.of(-7*(1-up)+2*lean,6*lean,0))),a=smooth(part(s,HIT+.04,.2))*(1-smooth(part(t,END+.4,.45))),dim=mix(mix(1,mix(.62,0,shut),up),1,away*.9);
    slabs.push({m:M.mul(m,M.move(6,-20,-40)),w:1190,h:710,r:12,shadow:true,blur:70,alpha:.7*a*up,mirrors:false});
    slabs.push({m,w:1200,h:720,r:11,thick:12,tex:P.before,tex2:P.there,part:smooth(turn),rim:.8,dim,alpha:a});
    if(week>0&&P.back)slabs.push({m:M.mul(m,M.move(0,0,.5)),w:1200,h:720,r:11,tex:P.back,tint:PAGE,rim:.8,dim,alpha:Math.min(a,week)});
    light=mix(light,mix(.7,1,shut),up);
    /* The light stays on the words from the row to their place. */
    if(s>PRESS&&s<12.6){const e=smooth(part(s,PRESS+.08,THERE-PRESS-.08)),k=mix(KR,1,e),a0=at(PANEL.x+66-8*KR+SAID.w*KR/2,PANEL.y+66.5,3),a1=at(BACKTO.x+BACKTO.w/2,BACKTO.y+BACKTO.h/2,-8.4),pos=mixv(a0,a1,e);pos[2]+=150*Math.sin(Math.PI*e);const die=0,out=smooth(part(s,THERE+.12,.28));
      slabs.push({m:M.mul(M.mul(M.move(...pos),M.turn(Qt.of(-10*Math.sin(Math.PI*e),16*Math.sin(Math.PI*e),0))),M.size(k,k,1)),w:SAID.w,h:SAID.h,r:8,thick:4*(1-e),edge:[.42,.25,.035],tex:P['t'+ME],uv:cutout({pw:396,ph:N[ME].h},SAID.x,SAID.y,SAID.w,SAID.h),tint:PAGE,gold:[1-die,GP],rim:.3*(1-die),lum:1.05,alpha:part(s,PRESS+.05,.04)*(1-out),mirrors:false})}
    if(s<PRESS+1)focus=dist(c.eye,[c.look[0],c.look[1],0]);
    if(!SHORT&&t>TURN-.1){
      /* It stops: the light is on the line again, which is a card of the app's there. */
      if(t>STOP&&t<END+1.6){const f=CARD,e=t-STOP,go=smooth(part(t,END+.1,1.2)),pop=spring(e,2.4,.5),p0=[f[1]+f[3]/2-600,360-f[2]-f[4]/2,-9+6*pop],to=[ORIGIN[0],ORIGIN[1]+TH/2+HEAD/2,6],pos=mixv(p0,to,go);pos[2]+=90*Math.sin(Math.PI*go);const k=mix(1+.03*pop,.55,go);
        slabs.push({m:M.move(pos[0]+4,pos[1]-14,pos[2]-3),w:f[3]*k*.96,h:f[4]*k*.9,r:14,shadow:true,blur:26,alpha:.5*part(e,0,.1)*(1-go),mirrors:false});
        slabs.push({m:M.mul(M.move(...pos),M.size(k,k,1)),w:f[3],h:f[4],r:16.8,thick:6*pop,edge:[.42,.25,.035],tex:P.back,uv:cutout(main,f[1],f[2],f[3],f[4]),tint:GROUND,gold:[1,GC],lum:1+.4*Math.exp(-e*5),rim:.3,alpha:part(e,0,.03)*(1-smooth(part(t,END+1.0,.5))),mirrors:false})}}}
  title(T.few,-150,190,300,24.9,26.1);title(T.place,-205,196,410,27.15,28.85);title(T.turn,-190,204,380,29.6,31.5);

  /* 4. The thread of the week goes on to all of the room, which is at rest. */
  if(t>END-.2&&!SHORT){const y0=mix(-256,-40,smooth(part(t,END,1.6))),fade=mix(1,.30,smooth(part(t,42.7,.7))),ink=[.42,.45,.44],line=(p,q,w=2.6)=>{const L=Math.hypot(q[0]-p[0],q[1]-p[1]);if(L>.3)slabs.push({m:M.mul(M.move((p[0]+q[0])/2,(p[1]+q[1])/2,(p[2]+q[2])/2),M.turn(Qt.of(0,0,Math.atan2(q[1]-p[1],q[0]-p[0])*57.29578))),w:L+5,h:w,r:1.2,tint:ink,lum:fade,mirrors:false})};
    /* As in the bar, each leaves the one in the middle, and goes over to its own session. */
    const reach=smooth(part(t,END-.1,1.3));line([mix(-552,-1500,reach),y0,1],[mix(552,900,reach),y0,1],2.4);
    for(let n=0;n<8;n++){const p=seat(n),low=[p[0],p[1]-TH/2-3,p[2]-4],a=[p[0]-210,y0,1],g=smooth(part(t,END+.45+.09*((n*3)%8),1.0)),K=26;
      const bez=v=>{const f=1-v,b=[low[0]-20,y0,0],d=[low[0],mix(y0,low[1],.25),low[2]];return[0,1,2].map(i=>f*f*f*a[i]+3*f*f*v*b[i]+3*f*v*v*d[i]+v*v*v*low[i])};
      for(let i=0;i<K&&i/K<g;i++)line(bez(i/K),bez(Math.min(g,(i+1)/K)));
      if(g>0)slabs.push({m:M.move(a[0],y0,2),w:8,h:8,r:4,tint:[.6,.63,.62],lum:fade,mirrors:false});if(g>=1)slabs.push({m:M.move(low[0],low[1],low[2]+2),w:8,h:8,r:4,tint:[.6,.63,.62],lum:fade,mirrors:false})}}
  {const t0=43,a=part(t,t0,.08),p=expo(part(t,t0-.03,.7)),p2=expo(part(t,t0+.25,.7)),p3=expo(part(t,t0+.98,.7)),x=-196;
    if(a>0){hud(T.ver,x+3,148-5*(1-p2),62,part(t,t0+.25,.12));hud(T.battle,x,118-9*(1-p),392,a);hud(T.say,x+3,-24-6*(1-p3),386,part(t,t0+.98,.12));hud(T.brew,x+3,-78,330,smooth(part(t,44.9,.4)));}}
  slabs.push(...words);const flare=u>0?1.5*Math.exp(-u*2.4):0,stop=t>STOP?.9*Math.exp(-(t-STOP)*2):0,yes=call>0&&t<14?.8*Math.exp(-call*2.2):0;
  return{cam:{...c,fov:28,focus,lens,roll:s>5&&s<HIT?-1.2*Math.sin(part(s,5,3)*Math.PI):0},slabs,words:[],sweep:[mix(-900,1300,outc(part(s,HIT,1.1))),70,u>0&&u<1.1?.12*Math.sin(Math.PI*u/1.1):0],
    room:{wall:lin('#3b4546').map(v=>v*(.10+.90*light)),lamp:[60,170,1000],glow:1.75+flare+stop+yes,floor,mirror,fade:120,vig:.55}}}
