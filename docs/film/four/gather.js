/* The second act by itself, 8 s: the end of the first, the rows of three machines come together in one list, and the app goes on from there.
   HIT is where the beat drops; in the film it is at 8 s, here at 5. */
const HIT=5,LASTS=8; /* what is 0 here is 3 s in the film; from 9.2 s on middle.js goes on */
const P={};let R=[],HEAD=[],T0,T1,T2,TD;
const ground='#292a2c',GROUND=lin(ground),TERM=lin('#1d1f21');
const main={pw:640,ph:700};
const near=(x,y,z=0)=>[x-320,350-y,z];
async function prepare(at,fonts){await letters(fonts+'/Anybody.ttf');
  for(const it of['list-dark','mac-asks','desk-asks','studio-asks'])P[it]=await load(`${at}/${it}.webp`);
  const j=await(await fetch(at+'/list.json')).json(),own={};for(const k of['mac','desk','studio'])own[k]=await(await fetch(`${at}/${k}.json`)).json();
  /* The list without its rows, and the terminal without what stands out over it. */
  const im=new Image();im.src=at+'/list-dark.webp';await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);x.fillStyle=ground;x.fillRect(0,86*4,280*4,614*4);x.fillStyle='#1d1f21';x.fillRect(280*4,0,16*4,700*4);P.tray=picture(c);
  const land=[2.5,2.75,3,3.25,3.5,3.75,HIT,4,4.25],long=[1.35,1.4,1.4,1.4,1.45,1.5,2.35,1.5,1.45];
  R=j.rows.map((r,i)=>{const k=r.machine||'mac',o={...own[k].rows.find(it=>it.name==r.name)};o.w=[2,3,6].includes(i)?288:280;return{...r,k,o,i,land:land[i],go:land[i]-long[i],strip:i==6}});
  HEAD=[[112,'mac',2.5],[236,'mac',3],[313,'desk',3.25],[484,'studio',4]].map(([y,k,t])=>({y:y-24,h:19,t:t-.12}));
  TD=word('Demo sessions. battle runs on each machine.',{size:40,wght:520,color:'#98a19f'});T0=word('Your agents\nare everywhere.',{size:108,wght:760});T1=word('You are not.',{size:118,wght:760});T2=word('One list.',{size:178,wght:800})}

/* Where the three windows are. They hang in the room, and breathe a little. What studio is, nobody asks: its upper right stands behind desk. */
const SHELL={mac:{p:[-95,215,-640],q:[2,14,-1.2],pic:'mac-asks',leaves:1.95},desk:{p:[425,60,190],q:[2,-20,1.4],pic:'desk-asks',leaves:2.75},studio:{p:[30,-275,-40],q:[-6,-12,1],pic:'studio-asks',leaves:3.05}};
function shell(k,t){const s=SHELL[k],w=smooth(part(t,s.leaves,1.3)),n=k.length;return{pose:Pose([s.p[0]*(1+.25*w)+6*Math.sin(t*.7+n),s.p[1]+7*Math.sin(t*.9+n*2)-60*w,s.p[2]-1100*w*w],Qt.of(s.q[0]+.6*Math.sin(t*.8+n),s.q[1]+.8*Math.sin(t*.6+n*3)+s.q[1]*.8*w,s.q[2])),w}}

const bez=(a,b,c,d,p)=>{const q=1-p;return[0,1,2].map(i=>q*q*q*a[i]+3*q*q*p*b[i]+3*q*p*p*c[i]+p*p*p*d[i])};
/* Slow to come loose, and then it falls into its place: it doesn't brake, the list does that. */
const fall=p=>{p=clamp(p);return mix(Math.pow(p,1.9),1-Math.pow(1-p,1.12),smooth(p)*.8)};
/* From where each comes down. */
const SIDE=[[-330,150,430],[260,-60,560],[-240,-220,480],[320,190,420],[-300,60,560],[250,-230,470],[0,0,0],[-290,-150,500],[270,-190,460]];
const SPIN=[[-16,30,9],[-12,-26,-8],[-18,24,-10],[-14,-34,8],[-10,28,-9],[-16,-30,10],[0,0,0],[-12,30,-8],[-15,-26,9]];
const HOVER=[-230,-88,300];
function hoverPose(t){const s=t-3.95;return Pose([HOVER[0]+3*Math.sin(s*1.4),HOVER[1]+5*Math.sin(s*1.9),HOVER[2]],Qt.of(7-4*s,-24+10*s,-3+1.6*s))}
const wave=(r,t)=>{const far=Math.abs(r.y-484)/47,s=t-HIT-.035*far;return r.i==6||s<=0?0:Math.max(0,kick(s,2.7,.4))*30*Math.exp(-far*.16)};
function flight(r,t){const home=near(r.x+r.w/2,r.y+r.h/2,3.2),sh=shell(r.k,Math.min(t,r.go+.5)),m=matrix(sh.pose),from=M.at(m,[r.o.x+r.o.w/2-320,220-r.o.y-r.o.h/2,4]),out=M.at(m,[r.o.x+r.o.w/2-320+SIDE[r.i][0]*.8,220-r.o.y-r.o.h/2+SIDE[r.i][1]*.8,360]);
  if(t>=r.land){const s=t-r.land;return{pose:Pose([home[0],home[1],home[2]+Math.abs(kick(s,4,.5))*5+wave(r,t)],[0,0,0,1]),p:1,air:0}}
  if(r.i==6){ /* The yellow one hangs in front of everything for a breath, and then goes last. */
    const a=part(t,r.go,3.95-r.go),h=hoverPose(t);
    if(t<4.7){const e=smooth(Math.pow(a,.9)),b=bez(from,[out[0]-60,out[1]+40,out[2]+140],[HOVER[0]+190,HOVER[1]-60,HOVER[2]+40],h.p,e);return{pose:Pose(b,Qt.mul(Qt.mix(sh.pose.q,h.q,e),Qt.of(-26*Math.sin(Math.PI*e),20*Math.sin(Math.PI*e),-8*Math.sin(Math.PI*e)))),p:.5*a,air:a>0?1:0}}
    const d=part(t,4.7,HIT-4.7),z=-.42*Math.sin(Math.PI*clamp(d/.45))*(d<.45?1:0),e=d<.45?z*.18:Math.pow((d-.45)/.55,2);return{pose:Pose([0,1,2].map(i=>mix(h.p[i],home[i],e)),Qt.mix(h.q,[0,0,0,1],clamp(e*1.05))),p:.5+.5*d,air:1}}
  const a=part(t,r.go,r.land-r.go),e=fall(a),p=bez(from,out,[home[0]+SIDE[r.i][0],home[1]+SIDE[r.i][1],home[2]+SIDE[r.i][2]],home,e),w=Math.sin(Math.PI*Math.pow(e,.85)),s=SPIN[r.i];
  return{pose:Pose(p,Qt.mul(Qt.mix(sh.pose.q,[0,0,0,1],smooth(e*1.1)),Qt.of(s[0]*w,s[1]*w,s[2]*w))),p:a,air:a>0?1:0}}

/* Each blow moves the list a little: back, and round the place where it was hit. */
function body(t){let z=0,rx=0,ry=0;for(const r of R){const s=t-r.land;if(s<=0||s>1.6)continue;const f=r.i==6?3.2:1,c=350-r.y-r.h/2,k=kick(s,3.1,.36);z-=k*6.5*f;rx-=k*c/350*1.15*Math.min(f,1.6);ry+=k*.7*Math.min(f,1.6)}
  const c=1-smooth(part(t,1.55,1.05));return Pose([-40*c,-150*c,z-900*c],Qt.of(rx-24*c,ry+38*c,0))}
/* As long as what is in it. */
function tall(t){let h=100+0*t;const add=[[2.38,61],[2.63,47],[2.88,78],[3.13,77],[3.38,47],[3.63,47],[3.88,125],[4.13,48],[4.86,70]];for(const[at,by]of add)h+=by*spring(t-at,2.6,.62);return h}

/* The camera: a smooth way through these, and the one step back when the list is whole. */
/* The three seconds before 0 are the first act: near one yellow row, and then there are three. */
/* First from one yellow row to the next, each in half a second and none long enough; then away from them, and there are three windows. */
const row=(k,t,wide,x,y,dx=0,dy=0)=>{const m=matrix(shell(k,t).pose);return[M.at(m,[x-320+dx,220-y+dy,wide*2.5066]),M.at(m,[x-320,220-y,0])]};
const HURRY=[[-3.2,...row('studio',-3,318,146,138,40,-34),1],[-2.68,...row('studio',-2.7,292,140,136,10,-14),1],[-2.46,...row('desk',-2.4,318,146,138,-60,30),1],[-2.18,...row('desk',-2.2,296,142,136,-40,20),1],[-1.96,...row('mac',-1.9,330,146,260,50,24),1],[-1.7,...row('mac',-1.7,312,142,259,34,14),1],[-1.0,[-165,22,2360],[60,42,-300],1]];
const WAY=[[-1.6,[-190,10,2330],[60,40,-300]],[-.6,[-150,30,2400],[60,45,-300]],[1,[0,60,2200],[60,40,-300]],[2.45,[-560,240,1330],[-172,120,0]],[3.4,[-590,60,1200],[-176,10,0]],[4.25,[-470,-70,1165],[-168,-92,0]],[4.8,[-430,-90,1130],[-166,-96,0]],[5.6,[-380,-80,1100],[-160,-90,0]],[9,[-380,-80,1100],[-160,-90,0]]];
function way(t){let n=0;while(n<WAY.length-2&&t>=WAY[n+1][0])n++;const a=WAY[n],b=WAY[n+1],z=WAY[Math.max(0,n-1)],c=WAY[Math.min(WAY.length-1,n+2)],d=b[0]-a[0],p=clamp((t-a[0])/d);
  const h=(i,k)=>{const m0=(b[i][k]-z[i][k])/Math.max(b[0]-z[0],1e-6)*d,m1=(c[i][k]-a[i][k])/Math.max(c[0]-a[0],1e-6)*d,p2=p*p,p3=p2*p;return(2*p3-3*p2+1)*a[i][k]+(p3-2*p2+p)*m0+(3*p2-2*p3)*b[i][k]+(p3-p2)*m1};
  return{eye:[0,1,2].map(k=>h(1,k)),look:[0,1,2].map(k=>h(2,k))}}
const skew=p=>{p=clamp(p);return 1-Math.pow(1-p,3.4)*(1+3.4*p)};
const mixv=(a,b,p)=>a.map((v,i)=>mix(v,b[i],p)),dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);

function film(t){const slabs=[],words=[],B=body(t),Bm=matrix(B),on=(x,y,z)=>M.mul(Bm,M.move(x,y,z)),whole=t>=HIT;
  /* The camera. */
  let c=way(t);if(t<-1.0){const h=along(HURRY,t),p=smooth(part(t,-1.35,.35));c={eye:mixv(h.eye,c.eye,p),look:mixv(h.look,c.look,p)}}const back=skew(part(t,4.88,1.05));c={eye:mixv(c.eye,[0,52,2010],back),look:mixv(c.look,[0,52,0],back)};
  const shake=whole?kick(t-HIT,7,.3)*5:0;c.eye[1]+=shake;c.look[1]+=shake*.8;
  const F1=M.at(matrix(shell('desk',t).pose),[-180,-20,0]),F2=M.at(matrix(shell('studio',t).pose),[-180,80,0]);
  const spot=mixv(mixv(F1,F2,smooth(part(t,.1,.75))),[-160,60,60],smooth(part(t,1.35,.9)));let f=dist(c.eye,t<0?mixv(F2,mixv(F1,M.at(matrix(shell('mac',t).pose),[-180,-60,0]),smooth(part(t,-1.7,.5))),smooth(part(t,-2.5,.6))):spot);if(t<0)f=mix(f,dist(c.eye,F1),smooth(part(t,-.6,.6)));if(t<-1)f=mix(dist(c.eye,c.look),f,smooth(part(t,-1.6,.5)));const Y=flight(R[6],t).pose.p;f=mix(f,dist(c.eye,Y),smooth(part(t,3.45,.6))*(1-smooth(part(t,4.95,.3))));f=mix(f,dist(c.eye,c.look),smooth(part(t,4.95,.3)));
  const lens=mix(mix(t<0?mix(6,24,smooth(part(t,-1.9,1.2))):24,9,smooth(part(t,1.2,1.2))),0,smooth(part(t,4.9,.7)));
  const cam={...c,fov:28,focus:f,lens,roll:-1.6*Math.sin(clamp((t-1)/3.8)*Math.PI)};
  /* The windows of the three machines, dark where a row has left. */
  for(const k of['mac','studio','desk']){const s=shell(k,t);if(s.w>=1)continue;const gone=smooth(part(t,SHELL[k].leaves,1.15));const m=matrix(s.pose),dim=clamp(gone*1.02)*.96,al=1-smooth(part(t,SHELL[k].leaves+.45,.8));
    slabs.push({m,w:640,h:440,r:k=='studio'?8:11,thick:9,tex:P[SHELL[k].pic],rim:1,dim,alpha:al});
    for(const r of R)if(r.k==k&&t>r.go)slabs.push({m,off:[r.o.x+145-320,220-r.o.y-r.o.h/2,.8],w:290,h:r.o.h+2,r:0,tint:mixv(GROUND,[0,0,0],.45*part(t,r.go,.1)),lum:1,dim,alpha:al,mirrors:false})}
  /* The list as it grows, and the terminal that opens like the page of a book. */
  const settled=part(t,HIT+.75,.35);
  if(t>1.5&&settled<1){const h=tall(t),n=smooth(part(t,1.6,.8));
    slabs.push({m:on(-180,350-h/2,0),w:280,h,r:whole?[11,2]:[11,mix(11,2,part(t,4.85,.12))],thick:10,tex:P.tray,uv:cutout(main,0,0,280,h),tint:GROUND,rim:.8,alpha:n});
    for(const it of HEAD){const p=outc(part(t,it.t,.42));if(p>0)slabs.push({m:on(-40-280*p/2,350-it.y-it.h/2,.7),w:280*p,h:it.h,r:0,tex:P['list-dark'],uv:cutout(main,280-280*p,it.y,280*p,it.h),alpha:part(t,it.t,.15),mirrors:false})}
    if(t>HIT-.01){const a=(1-spring(t-HIT+.03,1.7,.62))*96,q=Qt.of(0,a,0);const m=M.mul(on(-40,0,0),M.mul(M.turn(q),M.move(180,0,0)));slabs.push({m,w:360,h:700,r:[2,11],thick:10,tex:P.tray,uv:cutout(main,280,0,360,700),rim:.8,sweeps:false})}}
  /* The rows. */
  if(settled<1)for(const r of R){const it=flight(r,t),away=t>=r.go;if(!away&&!it.air){continue}
    const down=t>=r.land,z=it.pose.p[2],m=down?on(it.pose.p[0],it.pose.p[1],it.pose.p[2]-B.p[2]*0):matrix(it.pose),loose=part(t,r.go,.16),in_=smooth(part(t,r.land-.16,.16)),turn=smooth(part(t,r.go+(r.land-r.go)*.5,(r.land-r.go)*.28));
    const w=mix(r.o.w,r.strip?288:280,in_),dx=(w-292)/2,k=r.strip?5:0;
    if(t>1.9&&z<520&&z>0){const up=Math.max(0,z);slabs.push({m:on(it.pose.p[0]+dx+up*.10,it.pose.p[1]-3-up*.30,.5),w:w-6,h:r.h-4,r:6,shadow:true,blur:9+up*.42,alpha:.72*Math.pow(1-clamp(up/520),1.6)*(down&&!r.strip?1-part(t,r.land,.12):1),mirrors:false})}
    const src=P[SHELL[r.k].pic],top=r.i==7?3:0,uv=cutout({pw:640,ph:440},r.o.x,r.o.y+top,w,r.o.h-top),uv2=cutout(main,r.x,r.y+top,w,r.h-top),y=r.i==6;
    slabs.push({m,off:[dx,-top/2,down?(r.strip?1:0):0],w,h:mix(r.h-1,r.h-(r.strip?1:0),in_)-top,r:[7*(1-in_)*loose,mix(8*loose,k,in_)],thick:down?(r.strip?1.5:0):5*loose,edge:y||(turn<.5&&(r.i==2||r.i==3))?[.42,.27,.045]:[.075,.08,.085],tex:src,uv,tex2:P['list-dark'],uv2,part:turn,rim:.9*loose*(1-in_)+(r.strip?.25*in_:0),lum:1+.10*loose*(1-in_)})}
  /* From here on it is the app itself, as it drew it. */
  if(settled>0)slabs.push({m:on(0,0,3),w:640,h:700,r:11,thick:12,tex:P['list-dark'],rim:.8,alpha:settled});
  /* What is said. */
  const say=(w,x,y,z,k,a,q=[0,0,0,1])=>slabs.push({m:M.mul(M.move(x,y,z),M.mul(M.turn(q),M.move(w.w*k/2,0,0))),w:w.w*k,h:w.h*k,r:0,tex:w.tex,alpha:a,sharp:true,mirrors:false,sweeps:false});
  const u=t-HIT;if(t<-.2)say(T0,-372,510,-330,1.0,part(t,-1.53,.12)*(1-part(t,-.4,.16)));if(t<2.6&&t>-.25)say(T1,-372,478,-330,1.24,part(t,-.25,.1)*(1-smooth(part(t,1.0,.45))));
  if(u>.6)say(TD,-318,-362-TD.h*.25,0,.5,smooth(part(u,.7,.4)));
  if(u>-.02){const p=expo(part(u,.02,.6));say(T2,-318,424+26*(1-p),0,.74,clamp((u+.02)/.05))}
  const sw=part(t,HIT-.02,1.05);
  return{cam,slabs,words,sweep:[mix(-620,900,outc(sw)*.6+sw*.4),60,whole&&sw<1?.13*Math.sin(Math.PI*Math.min(1,sw*1.15+.1)):0],
    room:{wall:lin('#2b3132'),lamp:[60,170,820],glow:1.75+1.1*(whole?Math.exp(-(t-HIT)*2.2):0),floor:-392,mirror:.34,fade:120,vig:.65}}}
