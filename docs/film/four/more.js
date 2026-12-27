/* The sixth act: the film is over and it is quiet; one more thing. The row of studio is lit again, the camera goes along the edge of its window, and for the first
   time there is the whole window that has been answered all along. Its three buttons light up one after the other, as the three yellow rows did in the beginning. The
   row asks whether to draw the day, too. At DROP the light goes over the window, and out of it into the room, which is full of day on the beat NOON; there the words
   stand. Then the row is pressed, asked and answered, and over it is what to write, and for which machines. All are real pictures of battle on Windows 11
   (windows.sh), of a window as large as studio's was in the beginning. What is 0 here is 34 s in the film. */
const LASTS=14,DROP=4,OVER=.6,NOON=5,PRESS=8,YES=8.5,DONE=9,NAMED=9.5,REST=11.5,P={};let T0,L1,L2,L3,L4,L5,L6;
const ww=640,wh=440,pt={pw:ww,ph:wh},ROW={x:0,y:111.75,w:287.5,h:46},BUTTON=[[524,3],[570,3.25],[616,3.5]];
async function prepare(at,fonts){await letters(fonts+'/Anybody.ttf');for(const it of['asks-dark','asks-light','open-light','yes-light','done-light'])P[it]=await load(`${at}/win-${it}.webp`);
  /* What is drawn on each button, without its ground. */
  const i=new Image();i.src=at+'/win-asks-dark.webp';await i.decode();P.sign=BUTTON.map(([x])=>{const c=document.createElement('canvas');c.width=36*4;c.height=22*4;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(i,(x-18)*4,4.5*4,144,88,0,0,144,88);
    const d=g.getImageData(0,0,144,88),v=d.data;for(let n=0;n<v.length;n+=4){const a=clamp((v[n]-40)/190);v[n]=v[n+1]=v[n+2]=245;v[n+3]=255*a}g.putImageData(d,0,0);return picture(c)});
  L3=word('battle',{size:200,wght:840,color:'#121415'});L4=word('brew install --cask midagedev/tap/battle',{size:46,wght:600,color:'#1d2122'});L5=word('Mac · Windows beta',{size:46,wght:560,color:'#4c5553'});
  L6=word('Demo sessions. battle runs on each machine.',{size:46,wght:560,color:'#5b6462'});
  T0=word('One more thing.',{size:60,wght:560,color:'#c9cecc'});L1=word('Now on\nWindows.',{size:150,wght:800,color:'#121415'});L2=word('Beta',{size:60,wght:600,color:'#4c5553'})}
const by=(a,k)=>a.map(v=>v*k),mixv=(a,b,p)=>a.map((v,i)=>mix(v,b[i],p)),skew=p=>{p=clamp(p);return 1-Math.pow(1-p,3.4)*(1+3.4*p)};
/* Which point of the window is in the middle, and how many points are to be seen from left to right. */
const see=(x,y,wide,dx=0,dy=0)=>{const p=[x-ww/2,wh/2-y,0];return[[p[0]+dx,p[1]+dy,wide*2.5066],p]};
const DARK=[[-1,...see(144,124,470,30,0),1],[1.8,...see(146,125,462,30,4),1],[2.5,...see(150,122,456,26,6)],[3.2,...see(468,84,446,-50,20)],[4.05,...see(502,76,430,-70,24)]];
const DAY=[[4,...see(320,72,770,0,10),1],[5.4,...see(320,68,756,0,4)],[6.2,...see(320,70,742,0,0)],[7.7,...see(276,206,572,50,-10)],[8.9,...see(300,180,604,40,-6)],[10,...see(320,78,716,6,0)],[REST,...see(320,72,734,0,0),1],[60,...see(320,72,734,0,0),1]];
function film(t){const slabs=[],b=part(t,DROP,OVER),X=mix(ww/2+420,-ww/2-420,smooth(b)*.75+b*.25);
  const lit=outc(part(t,2,.22)),blow=kick(t-DROP,3,.4),all=skew(part(t,DROP-.06,1.3)),go=smooth(part(t,2.45,.95)),rc=[ROW.x+ROW.w/2-ww/2,wh/2-ROW.y-ROW.h/2];
  const press=(s,d=.09)=>s<0?0:s<d?smooth(s/d):1-outc((s-d)/.26);
  /* Along the upper edge to where the three buttons are, near enough to see them come; and at the blow all of it. */
  const d0=along(DARK,t),d1=along(DAY,t),eye=mixv(d0.eye,d1.eye,all),look=mixv(d0.look,d1.look,all);
  const turn=smooth(part(t,6.6,1.2))*(1-smooth(part(t,9,2))),m=M.mul(M.move(0,0,-blow*14),M.turn(Qt.of(mix(-4,0,all)+2*blow,mix(mix(11,-11,go),0,all)+6*turn,0))),on=(x,y,z)=>M.mul(m,M.move(x-ww/2,wh/2-y,z));
  /* Only what is lit can be seen: first its edge, then its buttons, and what is in it is a dim guess. */
  const edge=smooth(part(t,2.3,1.2)),dim=mix(1,.955,smooth(part(t,2.4,1.4)));
  const s={m,w:ww,h:wh,r:8,thick:8,sweeps:false,rim:t<DROP?edge*1.5:1,tex:P['asks-dark'],uv:WHOLE,uv2:WHOLE,dim:t<DROP?dim:0,alpha:smooth(part(t,1.7,.6))};
  if(t>=DROP)Object.assign(s,{tex2:P['asks-light'],wipe:[X,16,40,-1],shine:b<1?[.9,.92,.9]:[0,0,0],dim:.955*(1-smooth(part(t,DROP,.35)))});
  if(t>=DROP+OVER+.1){let old='asks-light',show=old,from=0;for(const[at,n]of[[PRESS,'open-light'],[YES,'yes-light'],[DONE,'done-light']])if(t>=at){old=show;show=n;from=at}
    delete s.wipe;Object.assign(s,{tex:P[old],tex2:P[show],part:part(t,from,.06),dim:0});
    const hit=press(t-PRESS+.1);if(hit>.01&&t<PRESS+.06)slabs.push({m:M.mul(on(ROW.x+ROW.w/2,ROW.y+ROW.h/2,1),M.size(1-.03*hit,1-.06*hit,1)),w:ROW.w,h:ROW.h,r:[0,5],tex:P['asks-light'],uv:cutout(pt,ROW.x,ROW.y,ROW.w,ROW.h),lum:1-.1*hit,mirrors:false,sweeps:false})}
  if(t>1.65)slabs.push(s);
  if(t<DROP+.3&&t>1.9){const glow=lit*(1-part(t,DROP,.25));
    if(glow>0)slabs.push({m:on(ROW.x+ROW.w/2,ROW.y+ROW.h/2,.6),w:ROW.w,h:ROW.h,r:[0,5],tex:P['asks-dark'],uv:cutout(pt,ROW.x,ROW.y,ROW.w,ROW.h),lum:.25+.75*lit,alpha:glow,mirrors:false,sweeps:false});
    BUTTON.forEach(([x,at],n)=>{const a=part(t,at,.05)*(1-part(t,DROP,.25)),k=1+1.3*Math.exp(-(t-at)*8);if(a>0)slabs.push({m:on(x,15.5,1),w:36*k,h:22*k,tex:P.sign[n],lum:1+1.2*Math.exp(-(t-at)*6),alpha:a,sharp:true,mirrors:false,sweeps:false})})}
  const say=(A,x,y,k,a,up=0)=>{if(a>0)slabs.push({m:M.move(x+A.w*k/2,y-up-A.h*k/2,0),w:A.w*k,h:A.h*k,tex:A.tex,sharp:true,alpha:a,mirrors:false,sweeps:false})};
  say(T0,rc[0]-T0.w*.4,rc[1]+T0.h*.4,.8,smooth(part(t,.7,.35))*(1-smooth(part(t,1.65,.3))));
  const x0=-ww/2-2,leaves=1-smooth(part(t,6.3,.4));
  if(t>NOON-.03){const p=expo(part(t,NOON-.03,.6));say(L1,x0,wh/2+346,.9,part(t,NOON-.03,.07)*leaves,34*(1-p))}
  say(L2,x0+4,-wh/2-22,.8,smooth(part(t,NOON+.5,.25))*leaves);
  [[L3,.98,300,NAMED],[L4,.66,92,NAMED+.5],[L5,.66,50,NAMED+1]].forEach(([w,k,up,at])=>{const p=expo(part(t,at-.03,.6));say(w,x0,wh/2+up,k,part(t,at-.03,.12),18*(1-p))});
  say(L6,x0+4,-wh/2-12,.4,smooth(part(t,NAMED+1.5,.3)));
  /* The room has no light until that of the window goes out into it. */
  const f=part(t,DROP+.12,NOON-DROP-.17),day=f>=1,k=.10*smooth(part(t,.1,1))+.16*smooth(part(t,2.2,1.6)),dark={wall:by(lin('#2b3132'),k),lamp:[60,170,820],glow:1.75},light={wall:lin('#cdd3d1'),lamp:[60,170,1500],glow:.42};
  return{cam:{eye,look,fov:28,lens:0,focus:Math.hypot(...eye.map((v,i)=>v-look[i])),roll:0},slabs,words:[],flood:f>0&&!day?[M.at(m,[120,40,0]),1500*Math.pow(f,1.7),120+520*f]:null,
    room:{...(day?light:dark),next:light,floor:-300,mirror:mix(.34,.26,f),fade:130,vig:mix(.65,.3,f)}}}
