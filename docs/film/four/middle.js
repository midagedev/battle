/* The third, fourth and fifth act, in seconds of the film: what asks is answered, the line drops and is back, the lead gives work to another machine; the sheet for
   a new session, whose choice comes forward and is a name; and the end that is meant to be believed. One window and one card, and one way of the camera. */
const LASTS=48,SOON=.25,P={},T={};let OPEN;
const main={pw:640,ph:700},card={pw:520,ph:396};
const at=(x,y,z=0)=>[x-320,350-y,z],mixv=(a,b,p)=>a.map((v,i)=>mix(v,b[i],p)),dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
const PRESS=10,YES=11,CUT=12,BACK=14,LEAD=15.5,TYPED=15.75,SENT=16.75,LAND=17.5,CARD=18.5,FROM=24,YOURS=26,START=27.5,ASK=28,ANSWER=29.5,NAME=31,GONE=33.6;
/* When each agent's name stands. The three that were there before go by; the three new ones each stand still for more than 0.4 s (they are at rest 0.26 s after they start, and 0.75 s apart); from 22.77 to 23.6 s all
   are there together. LEFT is when the last goes up to the others. */
const NAMES=[19.5,19.75,20,20.5,21.25,22],LEFT=22.75,NEW=3;
/* The three lines that studio wrote while it had no line: all are in the one picture of the app after it was back, and the film uncovers them on three beats. */
const FAR=[[BACK,423,19],[BACK+.25,442,38],[BACK+.5,480,19]];
/* Which picture of the app is in the window from when on. */
const SHOWS=[[YES+.25,'yes'],[YES+.5,'answered'],[CUT,'cut'],[BACK,'back'],[LEAD,'lead-00'],...Array.from({length:16},(_,n)=>[TYPED+.05+n*.0625,'lead-'+String(n+1).padStart(2,'0')]),[SENT+.25,'sent-0'],[LAND,'sent-1'],[LAND+.25,'sent-2'],[LAND+.5,'sent-3'],[START+.5,'publish']];
const AG=[['claude','Claude Code',78],['codex','Codex',69],['agy','agy',55],['opencode','OpenCode',93],['tongs','tongs',66],['pi','pi',49]],PR=['Ollama','bloomery','OpenRouter'];
async function prepare(pics,fonts){await letters(fonts+'/Anybody.ttf');
  for(const n of new Set(['list-dark',...SHOWS.map(it=>'acts-'+it[1]),...AG.map(a=>'start-'+a[0]),'start-pi-1','start-pi-2','start-pi-3']))P[n]=await load(`${pics}/${n}.webp`);
  OPEN=await(await fetch(pics+'/open.json')).json();for(const n of new Set(OPEN))P['open/'+n]=await load(`${pics}/open/${n}.webp`);
  const w=(k,s,o={})=>T[k]=word(s,{size:120,wght:780,...o});
  T.demo=word('Demo sessions. battle runs on each machine.',{size:40,wght:520,color:'#98a19f'});T.list=word('One list.',{size:178,wght:800});
  w('drop','Even when\nthe line drops.');w('desk','“Do this on desk.”');w('yours','Your agents.\nYour models.');w('battle','battle',{size:230,wght:840});w('ver','0.4.0',{size:92,wght:560,color:'#9aa3a1'});
  w('one','One list. One thing asks.',{size:64,wght:560,color:'#c9cecc'});w('yes','Yes',{size:120,wght:800,color:'#1b1a14'});w('new','new',{size:64,wght:620,color:'#b9c1bf'});
  AG.forEach(a=>w(a[1],a[1]));PR.forEach(n=>w(n,n))}

/* The camera, from where the second act has left it. Of each place: which point of the window is in the middle, and how many points are to be seen from left to right. */
const see=(x,y,wide,dx=0,dy=0,z=0)=>{const p=at(x,y,z);return[[p[0]+dx,p[1]+dy,z+wide*2.5066],p]};
const WAY=[[8.93,[0,52,2010],[0,52,0],1],[10,...see(330,300,740,-60,10)],[11,...see(400,262,500,70,-20)],[11.55,...see(400,340,505,60,-10)],[12.2,...see(276,528,584,-46,20)],[13.95,...see(280,534,590,16,10)],[14.95,...see(280,526,590,24,0)],
  [16,...see(290,236,612,-40,-30)],[17.15,...see(284,226,592,30,-20)],[17.9,...see(286,236,600,60,10)],[18.7,...see(300,320,650,30,20,120)],[19.5,...see(320,410,584,-34,14,300)],[23.4,...see(320,406,574,34,-10,300)],[24.6,...see(320,408,570,24,-10,300)],[25.8,...see(320,406,584,0,0,300)],[27.3,...see(316,404,598,-30,10,300)],
  [28.3,...see(200,360,520,-50,30,120)],[29.4,...see(146,372,350,-10,14,30)],[30.2,...see(146,372,352,12,6,30)],[31.2,...see(146,380,640,10,0,0)],[32.2,...see(146,380,690,0,0,0),1],[60,...see(146,380,690,0,0,0),1]];

function film(t){const slabs=[],say=(w,x,y,z,k,a=1,m)=>{if(a>0)slabs.push({m:M.mul(m||M.move(0,0,0),M.move(x+w.w*k/2,y-w.h*k/2,z)),w:w.w*k,h:w.h*k,tex:w.tex,sharp:true,alpha:a,mirrors:false,sweeps:false})};
  const c=along(WAY,t),press=(s,d=.09)=>s<0?0:s<d?smooth(s/d):1-outc((s-d)/.26);
  /* The light: down when the line drops, out at the end. */
  const off=smooth(part(t,CUT,.22))*(1-smooth(part(t,BACK,.16))),back=t>BACK?Math.exp(-(t-BACK)*3.2):0,night=smooth(part(t,ASK-.35,1)),out=smooth(part(t,33,.6)),front=smooth(part(t,CARD-.1,.7))*(1-smooth(part(t,START,.6)));
  /* The window. What is behind the card stands back, and is dark but for one row in the end. */
  const away=smooth(part(t,30.6,.5)),B=M.mul(M.move(0,0,3-150*front),M.turn(Qt.of(0,0,0))),on=(x,y,z=0)=>M.mul(B,M.move(x-320,350-y,z));
  let show=null,old=null,from=0;if(t<PRESS-1/60){show='list-dark'}else{const n=clamp(Math.floor((t-PRESS)*60)+6,0,59);show='open/'+OPEN[n]}
  for(const[s,n]of SHOWS)if(t>=s){old=show;show='acts-'+n;from=s}
  const turn=old&&show!='acts-sent-1'?part(t,from,.05):1,pic=(it,x,y,w,h,o={})=>slabs.push({m:on(x+w/2,y+h/2,.5),w,h,r:0,tex:P[old&&turn<1?old:show],tex2:P[show],part:turn,uv:cutout(main,x,y,w,h),mirrors:false,...o});
  const dim=mix(.68*front,1,night),TERM=lin('#1d1f21');
  if(away<1)slabs.push({m:B,w:640,h:700,r:11,thick:12,rim:.8*(1-night),tex:P[old&&turn<1?old:show],tex2:P[show],part:turn,dim,alpha:1-Math.max(away,smooth(part(t,ASK+.45,.7)))});
  /* The far machine's part of it: without its line it has no color, and little light. */
  if(off>0||(back>.02&&t<LEAD)){const o={grey:off,dim:.62*off,lum:1+.35*back};pic(0,281,22,358,667,o);pic(0,1,462,279,227,o)}
  /* What has not been uncovered yet. */
  if(t>=BACK&&t<FAR[2][0]){const y=FAR.find(it=>t<it[0])[1];pic(0,296,y,340,504-y,{tex:null,tex2:null,tint:TERM,grey:off,dim:.62*off,lum:1+.35*back,m:on(466,y+(504-y)/2,.6)})}
  /* The head of studio's rows comes forward while it says so. */
  {const p=spring(t-CUT-.04,2.6,.6)*(1-smooth(part(t,BACK+.75,.4)));if(p>.002&&t>CUT){const k=mix(1,1.72,p),w=170,h=20,x=112,y=463,X=mix(x+w/2,147,p),Y=mix(y+h/2,456,p),yes=t>=BACK,flip=t<BACK+.02?0:1;
    slabs.push({m:on(X+3,Y+9,6),w:w*k-8,h:h*k-4,r:6,shadow:true,blur:16,alpha:.75*clamp(p),mirrors:false});
    slabs.push({m:M.mul(on(X,Y,4+34*p),M.turn(Qt.of(-14*kick(t-BACK,3,.4),0,0))),w:w*k,h:h*k,r:6*p,thick:4*p,rim:.8*p,tex:P['acts-cut'],tex2:P['acts-back'],part:flip,uv:cutout(main,x,y,w,h),lum:1.12+.5*(yes?back:0),mirrors:false})}}
  /* Each line that comes in is bright for a moment. */
  for(const[s,y,h]of[[YES+.25,337,19],[YES+.5,384,38],...FAR]){const a=part(t,s,.04)*Math.exp(-Math.max(0,t-s)*3.6);if(t>=s&&a>.01&&t<LEAD)pic(0,296,y,340,h,{lum:1+1.1*a,grey:off,dim:.62*off,m:on(466+16*(1-outc(part(t,s,.22))),y+h/2,1)})}
  /* What is pressed gives way. */
  for(const[s,x,y,w,h,r]of[[PRESS-.1,0,484,288,46,[0,5]],[YES-.08,302,274,150,19,3],[LEAD-.1,0,24,280,46,0]]){const p=press(t-s);if(p>.01)slabs.push({m:M.mul(on(x+w/2,y+h/2,1),M.size(1-.03*p,1-.06*p,1)),w,h,r,tex:P[old&&turn<1?old:show],tex2:P[show],part:turn,uv:cutout(main,x,y,w,h),lum:1-.2*p,mirrors:false})}
  /* The new row flies from the lead's line into its place on the other machine, as the rows did in the beginning; those below make room. */
  if(t>LAND-.7&&t<LAND+.7){const y=454,room=outc(part(t,LAND-.3,.3)),s=t-LAND;
    if(t<LAND){pic(0,0,y,280,172,{tint:lin('#292a2c'),tex:null,m:on(140,y+86,.4)});pic(0,0,y+47*room,280,172-47*room,{uv:cutout(main,0,y,280,172-47*room),m:on(140,y+47*room+(172-47*room)/2,.6)})}
    const p=part(t,LAND-.55,.55),e=mix(Math.pow(p,1.7),1-Math.pow(1-p,1.15),p),a=at(420,128,0),z=at(140,y+23,0),q=[a,[a[0]+20,a[1]+10,170],[z[0]+190,z[1]+60,210],z],f=1-e,b=[0,1,2].map(i=>f*f*f*q[0][i]+3*f*f*e*q[1][i]+3*f*e*e*q[2][i]+e*e*e*q[3][i]),k=Math.sin(Math.PI*e),in_=smooth(part(t,LAND-.12,.12));
    const m=M.mul(M.move(b[0],b[1],b[2]+4+Math.abs(kick(s,4,.5))*6),M.mul(M.turn(Qt.of(-14*k,22*k,-7*k)),M.size(mix(.45,1,smooth(p*2.2)),mix(.45,1,smooth(p*2.2)),1)));
    if(p>0){if(t<LAND)slabs.push({m:on(b[0]+320+b[2]*.1,350-b[1]+4+b[2]*.3,2),w:272,h:42,r:6,shadow:true,blur:9+b[2]*.35,alpha:.7*smooth(p*3)*(1-clamp(b[2]/520)),mirrors:false});
      slabs.push({m,w:280,h:46,r:7*(1-in_),thick:5*(1-in_),rim:.9*(1-in_),tex:P['acts-sent-3'],uv:cutout(main,0,y,280,46),lum:1+.35*Math.exp(-Math.max(0,s)*4)*(s>0?1:.4),alpha:smooth(p*5),mirrors:false})}}

  /* The sheet for a new session. It hangs by its upper edge. */
  const C=[0,38,300];
  if(t>CARD-.02&&t<START+.75){const p=spring(t-CARD,1.9,.72),go=Math.pow(part(t,START+.04,.5),2.2),plus=at(204,240,0);
    const n=Math.max(0,NAMES.filter(it=>t>=it-SOON).length-1),pr=t<FROM-SOON?-1:clamp(Math.floor((t-FROM+SOON)*2),0,2),pics=pr<0?'start-'+AG[n][0]:'start-pi-'+(pr+1),h=P[pics].h/4;
    const pos=mixv(mixv(plus,[C[0],C[1],C[2]],clamp(p,0,1.2)),[at(146,383)[0],at(146,383)[1],0],go),k=mix(.06,1,p)*mix(1,.03,go),beat=pr<0?t-NAMES[n]:t-FROM-pr*.5,tilt=1.2*kick(beat,3,.45)*(t>NAMES[0]-.01?1:0);
    const Q=M.mul(M.move(...pos),M.mul(M.turn(Qt.of(tilt+26*(1-clamp(p))+30*go,-8*(1-p)+2*Math.sin((t-CARD)*.6),0)),M.size(k,k,1))),lay=(x,y,z=0)=>M.mul(Q,M.move(x-260,-y,z)),fade=smooth(part(t,CARD,.12))*(1-part(t,START+.5,.05));
    slabs.push({m:M.mul(Q,M.move(14,-h/2-34,-60)),w:510,h:h-10,r:14,shadow:true,blur:70,alpha:.75*fade,mirrors:false});
    slabs.push({m:lay(260,h/2),w:520,h,r:12,thick:9,rim:.95,tex:P[pics],alpha:fade});
    const start=press(t-START+.1);if(start>.01)slabs.push({m:M.mul(lay(464,h-28,1),M.size(1-.05*start,1-.08*start,1)),w:80,h:24,r:6,tex:P[pics],uv:cutout({pw:520,ph:h},424,h-40,80,24),lum:1+.7*start,mirrors:false});
    /* What is chosen comes out of its field and is the name above the sheet; when the next one comes, it goes up to the others. */
    const big={x:4,y:-34,h:120*1.46*.8},one=(name,pill,on_,next,slot,al,how=[2.35,.74])=>{const s=t-on_+SOON;if(s<0)return;const w=T[name],K=Math.min(.86,500/w.w),p=spring(s,...how),q=next?smooth(part(t,next-SOON,.27)):0,A=al*(1-smooth(part(t,YOURS-.3,.24)));if(A<=0)return;
        const[px,py,pw,ph]=pill,g=clamp(p,0,1.1),W=mix(pw,w.w*K+18,g),HH=mix(ph,104*K+22,g),x=mix(px,big.x-9,g),y=mix(py,-54-104*K,g)+0,plate=(1-smooth(part(s,.16,.22)))*A;
        if(plate>0)slabs.push({m:lay(x+W/2,y+HH/2,mix(1,34,g)),w:W,h:HH,r:mix(5,14,g),thick:3,rim:.8,tint:mixv(lin('#5a5e60'),lin('#34393b'),clamp(g)),alpha:plate,mirrors:false});
        const k=mix(mix(.115,K,g),.27,q),top=mix(mix(py-4,-56-104*K-4*K,g),slot[1],q),X=mix(mix(px+10,big.x,g),slot[0],q);say(w,X-260,-top,mix(mix(3,40,g),30,q),k,A*mix(1,.62+.38*slot[2],q)*smooth(part(s,.03,.08)),Q)};
    const quit=smooth(part(t,FROM-.4,.3)),row=(l,k=.27)=>{let x=6;return l.map(n=>{const a=x;x+=(T[n].w-8)*k+15;return a})},x1=row(['Claude Code','Codex','agy']),x2=row(['OpenCode','tongs','pi']),x3=row(PR);
    AG.forEach((a,i)=>one(a[1],[83,235,a[2],23],NAMES[i],i<5?NAMES[i+1]:LEFT,i==5?[mix(x2[2],6,smooth(part(t,FROM-.3,.3))),mix(-190,-228,smooth(part(t,FROM-.3,.3))),1]:i<3?[x1[i],-228,0]:[x2[i-3],-190,1],i==5?1:1-quit,[3.2,.85]));
    PR.forEach((n,i)=>one(n,[83,308,218,24],FROM+i*.5,i<2?FROM+(i+1)*.5:0,[x3[i],-190,.5],1));
    {const a=smooth(part(t,NAMES[NEW],.2))*(1-quit);say(T.new,x2[2]+(T.pi.w-8)*.27+12-260,184,30,.32,a*smooth(part(t,LEFT+.02,.15)),Q)}
    if(t>YOURS-.05){const p=expo(part(t,YOURS-.03,.6));say(T.yours,-254,232+24*(1-p),36,Math.min(.68,512/T.yours.w),part(t,YOURS-.03,.08)*(1-smooth(part(t,START-.15,.3))),Q)}}

  /* The last question, alone in the dark: one yellow row, pressed, and it is the answer. */
  if(t>26&&t<NAME+.3){const s=t-ANSWER,pr=press(s+.1),lift=smooth(part(t,ASK,1)),flip=smooth(part(t,ANSWER+.02,.42)),die=smooth(part(t,30.45,.5)),y=383,Z=mix(1,34,lift),turnx=flip<.5?180*flip:180*flip-180,small=1-.03*pr;
    const m=M.mul(on(144,y,Z-10*pr+30*Math.sin(Math.PI*flip)+150*front),M.mul(M.turn(Qt.of(turnx,4*lift*Math.sin(t*1.1),0)),M.size(small,small*(1-.9*die),1)));
    if(t>=ASK&&die<1){slabs.push({m:on(148,y+10+lift*8,2),w:280,h:40,r:9,shadow:true,blur:8+26*lift,alpha:.7*(1-die)*lift,mirrors:false});
      slabs.push({m,w:288,h:46,r:[8*lift,mix(5,8,lift)],thick:6*lift,edge:[.42,.27,.045],...(flip<.5?{tex:P['acts-publish'],uv:cutout(main,0,360.4,288,46)}:{tint:lin('#f0c24b'),lum:1-.0*die}),rim:.7,lum:1+.55*Math.exp(-Math.max(0,t-ASK)*5),dim:die,alpha:1-smooth(part(t,30.8,.2)),mirrors:lift>.5})
      if(flip>.5)say(T.yes,-T.yes.w*.27/2,18.5,1.2,.27,1-smooth(part(t,30.4,.25)),M.mul(m,M.move(0,0,1)))}}
  {const K=.75,w=(T.battle.w-8)*K,k1=w/(T.one.w-8),X=at(146,0)[0]-w/2,Y=at(0,380)[1],a=1-out,p=expo(part(t,NAME-.03,.7)),p2=expo(part(t,NAME+.22,.7)),p3=expo(part(t,NAME+.72,.7));
    if(t>NAME-.05){say(T.battle,X,Y+128-20*(1-p),0,K,part(t,NAME-.03,.08)*a);say(T.ver,X+6,Y+200-16*(1-p2),0,.66,part(t,NAME+.22,.12)*a);say(T.one,X+4,Y-92-16*(1-p3),0,k1,part(t,NAME+.72,.12)*a)}}
  /* What is said over the window. */
  if(t<11.2)say(T.demo,-318,-362,0,.5,1-smooth(part(t,10.05,.3)));
  if(t<11.2)say(T.list,-318,424+T.list.h*.37,0,.74,1-smooth(part(t,10.05,.3)));
  {const a=part(t,CUT+.25,.1)*(1-smooth(part(t,15.15,.3))),p=expo(part(t,CUT+.25,.6));say(T.drop,at(20,0)[0],at(0,646)[1]-18*(1-p),60,.56,a)}
  {const a=part(t,16,.1)*(1-smooth(part(t,CARD-.25,.25))),p=expo(part(t,15.97,.6));say(T.desk,at(6,0)[0],at(0,-88)[1]-18*(1-p),10,.52,a)}
  let f=dist(c.eye,c.look);const depth=mix(0,18,front);
  const k=mix(mix(1,.45,off),.16,night)*(1-smooth(part(t,33.1,.75))),title=smooth(part(t,30.7,.9));
  return{cam:{...c,fov:28,focus:f,lens:depth,roll:0},slabs,words:[],
    room:{wall:lin('#2b3132').map(v=>v*mix(k,.62*(1-smooth(part(t,33.1,.75))),title)),lamp:[60,170,820],glow:1.75+1.1*Math.exp(-(t-8)*2.2)+.9*back*(t<16?1:0),floor:-392,mirror:mix(.34,.08,smooth(part(t,10.6,1))),fade:120,vig:.65}}}
