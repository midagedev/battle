/* One space, one camera, one pass of light. Everything is a slab: a rounded rectangle with a thickness and a picture on its face, in points of the app's
   windows. A frame is the mean, in linear light, of many exposures at different moments of an open shutter (180 degrees), from different places on the lens and
   with the raster moved by parts of a pixel: so motion blur, depth of field and smooth edges are one and the same thing, and what stands still in focus is sharp. */
const W=1920,H=1080;
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),mix=(a,b,p)=>a+(b-a)*p,part=(t,from,lasts)=>clamp((t-from)/lasts);
const smooth=p=>{p=clamp(p);return p*p*p*(p*(p*6-15)+10)},outc=p=>1-Math.pow(1-clamp(p),3),expo=p=>p>=1?1:1-Math.pow(2,-10*clamp(p)),inc=p=>Math.pow(clamp(p),3);
/* A damped spring from 0 to 1, in seconds: `f` swings a second, `z` how much each loses. */
const spring=(s,f=3,z=.55)=>{if(s<=0)return 0;const w=2*Math.PI*f,d=w*Math.sqrt(1-z*z);return 1-Math.exp(-z*w*s)*(Math.cos(d*s)+z*w/d*Math.sin(d*s))};
/* What a blow does: nothing before, a kick, and rest again. */
const kick=(s,f=3.2,z=.42)=>{if(s<=0)return 0;const w=2*Math.PI*f;return Math.exp(-z*w*s)*Math.sin(w*Math.sqrt(1-z*z)*s)};
const M={
  mul(a,b){const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++){let s=0;for(let k=0;k<4;k++)s+=a[k*4+r]*b[c*4+k];o[c*4+r]=s}return o},
  move:(x,y,z)=>new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1]),
  size:(x,y,z)=>new Float32Array([x,0,0,0,0,y,0,0,0,0,z,0,0,0,0,1]),
  turn(q){const[x,y,z,w]=q;return new Float32Array([1-2*(y*y+z*z),2*(x*y+z*w),2*(x*z-y*w),0,2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w),0,2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y),0,0,0,0,1])},
  at(m,p){return[0,1,2].map(r=>m[r]*p[0]+m[4+r]*p[1]+m[8+r]*p[2]+m[12+r])}};
const Qt={
  of(rx,ry,rz){const[a,b,c]=[rx,ry,rz].map(d=>d*Math.PI/360),[s1,c1,s2,c2,s3,c3]=[Math.sin(a),Math.cos(a),Math.sin(b),Math.cos(b),Math.sin(c),Math.cos(c)];
    return Qt.mul(Qt.mul([0,s2,0,c2],[s1,0,0,c1]),[0,0,s3,c3])},
  mul:(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]],
  mix(a,b,p){let d=a.reduce((s,v,i)=>s+v*b[i],0);const g=d<0?-1:1;const o=a.map((v,i)=>v*(1-p)+b[i]*g*p),l=Math.hypot(...o);return o.map(v=>v/l)}};
const Pose=(p,q=[0,0,0,1])=>({p,q}),matrix=it=>M.mul(M.move(...it.p),M.turn(it.q));

const cv=document.createElement('canvas');cv.width=W;cv.height=H;document.body.append(cv);
const gl=cv.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true,powerPreference:'high-performance'});
gl.getExtension('EXT_color_buffer_float');gl.getExtension('EXT_float_blend');const AN=gl.getExtension('EXT_texture_filter_anisotropic');
const build=(v,f)=>{const p=gl.createProgram();for(const[k,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const o=gl.createShader(k);gl.shaderSource(o,'#version 300 es\nprecision highp float;\n'+s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(o));gl.attachShader(p,o)}
  gl.linkProgram(p);const u={};for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const n=gl.getActiveUniform(p,i).name;u[n]=gl.getUniformLocation(p,n)}return{p,u}};
const SLAB=build(`uniform mat4 vp,m;uniform vec2 size;uniform float grow,back;out vec2 q;out vec3 wp;
void main(){vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.;q=c*(size*.5+grow);vec4 w=m*vec4(q,-back,1.);wp=w.xyz;gl_Position=vp*w;}`,
`in vec2 q;in vec3 wp;out vec4 o;uniform sampler2D a,b;uniform vec4 ua,ub;uniform vec2 size,rad;uniform float part_,bias,kind,alpha,blur,lum,seed,rim,dim;uniform vec3 tint,eye,nrm,sweep,cut;uniform vec4 wipe;uniform vec3 shine;uniform vec2 gold;uniform float soft,grey,ink;uniform float floorY;
float box(vec2 p,vec2 h,float r){vec2 d=abs(p)-h+r;return length(max(d,0.))+min(max(d.x,d.y),0.)-r;}
/* The film's own light on a line of the app: its ground becomes yellow, and its letters ink. gold: how much, and how bright the ground is without it. */
vec3 lit(vec3 c){if(gold.x<=0.)return c;float k=clamp((dot(c,vec3(.2126,.7152,.0722))-gold.y)/.45,0.,1.);return mix(c,mix(vec3(.871,.539,.070),vec3(.012,.010,.005),pow(k,.75)),gold.x);}
float hash(vec2 p){vec3 v=fract(vec3(p.xyx)*.1031+seed);v+=dot(v,v.yzx+33.33);return fract((v.x+v.y)*v.z);}
void main(){float r=q.x<0.?rad.x:rad.y;
  if(cut.z>.5&&wp.y>floorY)discard;
  if(kind>1.5){ /* a shadow: a rounded box, out of focus */
    float d=box(q,size*.5,r+blur*.35);float s=1.-smoothstep(-blur,blur,d);s*=s*(3.-2.*s)*.5+.5;o=vec4(0.,0.,0.,s*alpha);return;}
  float d=box(q,size*.5,r);if(d>0.)discard;
  vec2 t=vec2(q.x/size.x+.5,.5-q.y/size.y);
  vec3 c=tint;float part=part_,edge=0.;
  if(wipe.w!=0.){ /* the line of light that goes over the window: on one side of it is one picture, on the other the next, and in it both are bent as in glass */
    float u=(q.x-q.y*.22-wipe.x)*sign(wipe.w);part=1.-smoothstep(-1.5,1.5,u);edge=exp(-u*u/(wipe.y*wipe.y));t.x-=sign(wipe.w)*wipe.z*edge*sign(u)*(1.-exp(-abs(u)/6.))/size.x;}
  if(kind<.5){vec4 A=texture(a,mix(ua.xy,ua.zw,t),bias);vec4 B=texture(b,mix(ub.xy,ub.zw,t),bias);vec4 k=mix(A,B,part);c=lit(mix(tint,pow(k.rgb/max(k.a,1e-4),vec3(2.2)),k.a));
    if(tint.x<0.&&soft<.5&&k.a<hash(gl_FragCoord.xy+17.))discard;if(soft>.5){o=vec4(pow(k.rgb/max(k.a,1e-4),vec3(2.2))*lum,k.a*alpha);return;}if(tint.x<0.)c=lit(pow(k.rgb/max(k.a,1e-4),vec3(2.2)));}
  /* Only the letters of a line, without the page that they are on. */
  if(ink>0.){float k=smoothstep(.012,.30,dot(c,vec3(.2126,.7152,.0722)));if(hash(gl_FragCoord.xy+5.)>k*alpha)discard;o=vec4(vec3(.93,.95,.94)*lum,1.);return;}
  /* A large soft light above and to the left, and what the face gives back of it at a slant. Straight on it gives nothing, so the app has its own colors. */
  vec3 v=normalize(eye-wp),n=normalize(nrm);if(kind<.5){float f=n.z;vec3 h=reflect(-v,n);float g=smoothstep(.25,.95,dot(normalize(h),normalize(vec3(-.55,.62,.56))));
    c*=mix(.62,1.,clamp(f*1.02,0.,1.))*lum;c+=vec3(.9,.95,1.)*g*(1.-f)*.16;
    float w=(wp.x*.86+wp.y*-.5-sweep.x)/sweep.y;c+=vec3(1.,.98,.94)*exp(-w*w)*sweep.z*(.35+c*1.6);
    c+=shine*edge*(.35+c*.9);
    if(rim>0.){float e=smoothstep(-1.1,-.35,d);float up=.55+.45*clamp(q.y/size.y*2.,-1.,1.);c=mix(c,c+vec3(.20)*up,e*rim);}}
  else c*=lum;
  c*=1.-dim;c=mix(c,vec3(dot(c,vec3(.2126,.7152,.0722))),grey);
  if(cut.z>.5){float k=floorY-wp.y;o=vec4(c,exp(-k/cut.y)*cut.x*alpha);return;}
  if(alpha<1.&&hash(gl_FragCoord.xy)>alpha)discard;
  o=vec4(c,1.);}`);
const FULL=`out vec2 t;void main(){vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1);t=c;gl_Position=vec4(c*2.-1.,0.,1.);}`;
/* The room: dark, with one soft light on the wall behind, and a floor that takes a little of it. */
const ROOM=build(FULL,`in vec2 t;out vec4 o;uniform mat4 inv;uniform vec3 eye,wall_,lamp_,wall2,lamp2;uniform vec4 flood;uniform float floorY,glow_,glow2;
vec3 shade(vec3 eye,vec3 d,float z,vec3 wall,vec3 lamp,float glow){vec3 p=eye+d*z;vec2 e=(p.xy-lamp.xy)/lamp.z;vec3 c=wall*(.42+glow*exp(-dot(e,e)));
  if(d.y<0.){float k=(floorY-eye.y)/d.y;if(k<z){vec3 g=eye+d*k;vec2 l=(g.xz-vec2(lamp.x*.6,-250.))/vec2(1050.,620.);c=wall*(.38+glow*1.15*exp(-dot(l,l)));c=mix(c,wall*.40,smoothstep(500.,-1500.,g.z)*.35);}}
  return c;}
void main(){vec4 f=inv*vec4(t*2.-1.,1.,1.);vec3 d=normalize(f.xyz/f.w-eye);
  float z=(-1500.-eye.z)/min(d.z,-1e-4),lit=0.;if(flood.z>0.){float far=length((gl_FragCoord.xy-flood.xy)*vec2(1.,.86));lit=1.-smoothstep(max(0.,flood.z-flood.w),flood.z+flood.w,far);lit*=lit;}
  vec3 c=shade(eye,d,z,wall_,lamp_,glow_);if(lit>0.)c=mix(c,shade(eye,d,z,wall2,lamp2,glow2),lit);
  o=vec4(c,1.);}`);
const FLAT=build(`uniform vec4 at;uniform float turn;out vec2 t;void main(){vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1);t=vec2(c.x,1.-c.y);vec2 p=mix(at.xy,at.zw,c);gl_Position=vec4(p,0.,1.);}`,
`in vec2 t;out vec4 o;uniform sampler2D a;uniform float alpha,lum;void main(){vec4 k=texture(a,t);o=vec4(pow(k.rgb/max(k.a,1e-4),vec3(2.2))*lum,k.a*alpha);}`);
const LAST=build(FULL,`in vec2 t;out vec4 o;uniform sampler2D a;uniform float n,seed,vig;
float h(vec2 p){vec3 v=fract(vec3(p.xyx)*.1031+seed);v+=dot(v,v.yzx+33.33);return fract((v.x+v.y)*v.z);}
void main(){vec3 c=texture(a,vec2(t.x,1.-t.y)).rgb/n;vec2 e=t-.5;c*=1.-vig*dot(e,e)*1.1;c=pow(max(c,0.),vec3(1./2.2));vec2 p=floor(t*vec2(${W}.,${H}.));
  c+=(vec3(h(p),h(p+31.),h(p+53.))+vec3(h(p+71.),h(p+97.),h(p+113.))-1.)*1.2/255.;o=vec4(c,1.);}`);
const target=(f,t)=>{const x=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,x);gl.texStorage2D(gl.TEXTURE_2D,1,f,W,H);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.NEAREST);const b=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,b);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,x,0);
  if(t){const d=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,d);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,W,H);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,d)}return{x,b}};
const ONE=target(gl.RGBA16F,true),SUM=target(gl.RGBA32F),OUT=target(gl.RGBA8);
const NONE=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,NONE);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4));
const ADD=build(FULL,`in vec2 t;out vec4 o;uniform sampler2D a;void main(){o=vec4(min(texture(a,t).rgb,vec3(4.)),1.);}`);
function picture(src){const x=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,x);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameterf(gl.TEXTURE_2D,AN.TEXTURE_MAX_ANISOTROPY_EXT,8);gl.texParameterf(gl.TEXTURE_2D,gl.TEXTURE_MAX_LOD,8);return{x,w:src.width,h:src.height}}
const drop=p=>gl.deleteTexture(p.x);
async function load(url){const i=new Image();i.src=url;await i.decode();return picture(i)}
const lin=c=>[1,3,5].map(i=>Math.pow(parseInt(c.slice(i,i+2),16)/255,2.2));

/* Of a scene, for each exposure: camera {eye, look, fov, focus, lens, roll}, slabs, shadows and words. */
let now=null;
const camera=(c,j)=>{const f=1/Math.tan(c.fov*Math.PI/360),n=20,r=9000;let z=[0,1,2].map(i=>c.eye[i]-c.look[i]);const l=Math.hypot(...z);z=z.map(v=>v/l);
  const up=[Math.sin((c.roll||0)*Math.PI/180),Math.cos((c.roll||0)*Math.PI/180),0];const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];let x=cross(up,z);const lx=Math.hypot(...x);x=x.map(v=>v/lx);const y=cross(z,x);
  const e=c.eye.map((v,i)=>v+x[i]*j.lx*c.lens+y[i]*j.ly*c.lens),d=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const V=new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-d(x,e),-d(y,e),-d(z,e),1]),as=W/H,F=c.focus||l;
  const P0=new Float32Array([f/as,0,0,0, 0,f,0,0, -j.px*2/W,-j.py*2/H,(r+n)/(n-r),-1, 0,0,2*r*n/(n-r),0]),e0=c.eye,V0=new Float32Array(V);V0[12]=-d(x,e0);V0[13]=-d(y,e0);V0[14]=-d(z,e0);
  const P=new Float32Array([f/as,0,0,0, 0,f,0,0, 0,0,(r+n)/(n-r),-1, 0,0,2*r*n/(n-r),0]);
  /* What is at the distance of the focus stays where it is; and a part of a pixel for the edges. */
  P[8]=-(j.lx*c.lens)*f/as/F-j.px*2/W-(c.sx||0);P[9]=-(j.ly*c.lens)*f/F-j.py*2/H-(c.sy||0);
  return{vp:M.mul(P,V),still:M.mul(P0,V0),eye:e,z,mid:c.eye,F,open:c.lens*f*H/2}};
function invert(m){const a=Array.from(m),o=[];for(let i=0;i<4;i++)for(let k=0;k<4;k++)o[i*4+k]=i==k?1:0;for(let c=0;c<4;c++){let p=c;for(let r=c;r<4;r++)if(Math.abs(a[r*4+c])>Math.abs(a[p*4+c]))p=r;for(let k=0;k<4;k++){[a[c*4+k],a[p*4+k]]=[a[p*4+k],a[c*4+k]];[o[c*4+k],o[p*4+k]]=[o[p*4+k],o[c*4+k]]}
  const v=a[c*4+c];for(let k=0;k<4;k++){a[c*4+k]/=v;o[c*4+k]/=v}for(let r=0;r<4;r++)if(r!=c){const f=a[r*4+c];for(let k=0;k<4;k++){a[r*4+k]-=f*a[c*4+k];o[r*4+k]-=f*o[c*4+k]}}}return new Float32Array(o)}
/* A smooth way through places in time, [second, eye, look, stop]: where `stop` is, it comes to rest. Everything of it is even in speed, so that there is no seam. */
function along(way,t){let n=0;while(n<way.length-2&&t>=way[n+1][0])n++;const a=way[n],b=way[n+1],z=way[Math.max(0,n-1)],c=way[Math.min(way.length-1,n+2)],d=b[0]-a[0],p=clamp((t-a[0])/d);
  const h=(i,k)=>{const m0=a[3]?0:(b[i][k]-z[i][k])/Math.max(b[0]-z[0],1e-6)*d,m1=b[3]?0:(c[i][k]-a[i][k])/Math.max(c[0]-a[0],1e-6)*d,p2=p*p,p3=p2*p;return(2*p3-3*p2+1)*a[i][k]+(p3-2*p2+p)*m0+(3*p2-2*p3)*b[i][k]+(p3-p2)*m1};
  return{eye:[0,1,2].map(k=>h(1,k)),look:[0,1,2].map(k=>h(2,k))}}
const WHOLE=[0,0,1,1];
function slab(cam,s,mirror){const{p,u}=SLAB;gl.useProgram(p);let m=s.m||matrix(s.pose);if(s.off)m=M.mul(m,M.move(...s.off));
  if(mirror)m=M.mul(mirror,m);gl.uniformMatrix4fv(u.vp,false,s.sharp||s.pin?cam.still:cam.vp);gl.uniformMatrix4fv(u.m,false,m);gl.uniform2f(u.size,s.w,s.h);const r=Array.isArray(s.r)?s.r:[s.r||0,s.r||0];gl.uniform2f(u.rad,...r);
  gl.uniform3fv(u.eye,cam.eye);gl.uniform1f(u.alpha,s.alpha??1);gl.uniform1f(u.lum,s.lum??1);gl.uniform1f(u.seed,now.seed);gl.uniform1f(u.dim,s.dim||0);gl.uniform1f(u.grey,s.grey||0);gl.uniform1f(u.rim,s.rim||0);gl.uniform1f(u.ink,s.ink||0);gl.uniform2f(u.gold,...(s.gold||[0,0]));
  gl.uniform3f(u.nrm,m[8],m[9],m[10]);const w=now.scene.sweep||[0,1,0];gl.uniform3f(u.sweep,...(s.sweeps===false?[0,1,0]:w));gl.uniform1f(u.floorY,now.scene.room.floor);gl.uniform3f(u.cut,...(mirror?[now.scene.room.mirror??.16,now.scene.room.fade??150,1]:[0,0,0]));
  if(s.shadow){gl.uniform1f(u.kind,2);gl.uniform1f(u.blur,s.blur);gl.uniform1f(u.grow,s.blur);gl.uniform1f(u.back,0);gl.uniform3f(u.tint,0,0,0);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.depthMask(true);gl.disable(gl.BLEND);return}
  gl.uniform1f(u.grow,0);gl.uniform1f(u.blur,0);gl.uniform1i(u.a,0);gl.uniform1i(u.b,1);
  if(s.thick&&!mirror){gl.uniform1f(u.kind,1);const n=5,c=s.edge||[.055,.06,.063];for(let i=n;i>0;i--){const k=i==1?1.9:1;gl.uniform3f(u.tint,c[0]*k,c[1]*k,c[2]*k);gl.uniform1f(u.back,s.thick*i/n);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)}}
  gl.uniform4f(u.wipe,...(s.wipe||[0,1,0,0]));gl.uniform3f(u.shine,...(s.shine||[0,0,0]));gl.uniform1f(u.soft,s.sharp?1:0);if(mirror){gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)}if(s.sharp){gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false)}
  gl.uniform1f(u.back,0);gl.uniform1f(u.kind,s.tex?0:1);gl.uniform3f(u.tint,...(s.tint||[-1,-1,-1]));
  if(s.tex){const c=cam.z?Math.abs([0,1,2].reduce((a,i)=>a+(cam.mid[i]-m[12+i])*cam.z[i],0)):cam.F,q=cam.open*2*Math.abs(1/cam.F-1/Math.max(c,50));gl.uniform1f(u.bias,s.sharp||s.pin?0:Math.log2(1+q*2.2/Math.sqrt(now.n)));
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,s.tex.x);gl.uniform1i(u.a,0);gl.uniform4f(u.ua,...(s.uv||WHOLE));gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,(s.tex2||s.tex).x);gl.uniform1i(u.b,1);gl.uniform4f(u.ub,...(s.uv2||s.uv||WHOLE));gl.uniform1f(u.part_,s.part||0)}
  gl.drawArrays(gl.TRIANGLE_STRIP,0,4);if(s.sharp)gl.depthMask(true);if(s.sharp||mirror)gl.disable(gl.BLEND)}
/* Part of a picture, in points of a window that is `it.pw` by `it.ph`. */
const cutout=(it,x,y,w,h)=>[x/it.pw,y/it.ph,(x+w)/it.pw,(y+h)/it.ph];
/* Light that goes out from a place in the room, as a circle in the picture: where, how far it is, and how soft its edge. */
function floodOf(sc,cam){if(!sc.flood)return[0,0,0,1];const[p,far,soft]=sc.flood,m=cam.still,v=[0,1,3].map(r=>m[r]*p[0]+m[4+r]*p[1]+m[8+r]*p[2]+m[12+r]);return[(v[0]/v[2]*.5+.5)*W,(v[1]/v[2]*.5+.5)*H,far,soft]}
const R1=.7548776662466927,R2=.5698402909980532;
/* The moment of the picture itself, without its shutter: for what the app drew sixty times a second. */
let FT=0;
function render(film,t,N=48){FT=t;
  gl.bindFramebuffer(gl.FRAMEBUFFER,SUM.b);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
  for(let i=0;i<N;i++){const a=(i*R1+.31)%1,b=(i*R2+.17)%1,k=((i*11)%N+.5)/N,g=i*2.399963;const rr=Math.sqrt((i+.5)/N);
    const j={px:a-.5,py:b-.5,lx:rr*Math.cos(g),ly:rr*Math.sin(g)};
    const at=t+(k-.5)/120,sc=film(at);now={scene:sc,n:N,seed:(i*.618034+t*7.13)%1};const cam=camera(sc.cam,j);
    gl.bindFramebuffer(gl.FRAMEBUFFER,ONE.b);gl.viewport(0,0,W,H);gl.disable(gl.BLEND);gl.disable(gl.DEPTH_TEST);gl.clear(gl.DEPTH_BUFFER_BIT);
    const o=sc.room;gl.useProgram(ROOM.p);gl.uniformMatrix4fv(ROOM.u.inv,false,invert(cam.vp));gl.uniform3fv(ROOM.u.eye,cam.eye);gl.uniform3f(ROOM.u.wall_,...o.wall);gl.uniform3f(ROOM.u.lamp_,...o.lamp);gl.uniform1f(ROOM.u.floorY,o.floor);gl.uniform1f(ROOM.u.glow_,o.glow);const n=o.next||o,l=floodOf(sc,cam);gl.uniform3f(ROOM.u.wall2,...n.wall);gl.uniform3f(ROOM.u.lamp2,...n.lamp);gl.uniform1f(ROOM.u.glow2,n.glow);gl.uniform4f(ROOM.u.flood,...l);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
    gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
    /* The floor gives back what stands on it, the less sharp the higher that is. */
    if((o.mirror??.16)>.002&&cam.eye[1]>o.floor){const s=.055,tx=j.lx*s,tz=j.ly*s,f=o.floor;const mir=new Float32Array([1,0,0,0, tx,-1,tz,0, 0,0,1,0, -f*tx,2*f,-f*tz,1]);
      for(const s of sc.slabs)if(!s.shadow&&s.mirrors!==false)slab(cam,s,mir);gl.clear(gl.DEPTH_BUFFER_BIT)}
    for(const s of sc.slabs)slab(cam,s);
    gl.disable(gl.DEPTH_TEST);
    for(const w of sc.words||[])if(w.alpha>0){const{p,u}=FLAT;gl.useProgram(p);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,w.tex.x);gl.uniform1i(u.a,0);gl.uniform1f(u.alpha,w.alpha);gl.uniform1f(u.lum,w.lum??1);
      const z=w.z||1,x=w.x+j.px,y=w.y+j.py,ww=w.w*z,hh=w.h*z;gl.uniform4f(u.at,x/W*2-1,1-(y+hh)/H*2,(x+ww)/W*2-1,1-y/H*2);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.disable(gl.BLEND)}
    gl.bindFramebuffer(gl.FRAMEBUFFER,SUM.b);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.useProgram(ADD.p);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,ONE.x);gl.uniform1i(ADD.u.a,0);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.disable(gl.BLEND);gl.bindTexture(gl.TEXTURE_2D,NONE)}
  gl.bindFramebuffer(gl.FRAMEBUFFER,OUT.b);gl.useProgram(LAST.p);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,SUM.x);gl.uniform1i(LAST.u.a,0);gl.uniform1f(LAST.u.n,N);gl.uniform1f(LAST.u.seed,(t*3.7)%1);gl.uniform1f(LAST.u.vig,now.scene.room.vig??.5);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.bindTexture(gl.TEXTURE_2D,NONE);
  const px=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,px);return px}
/* As text, which is how it gets out of the browser. The alpha isn't wanted. */
async function frame(film,t,N){if(window.need)await need(t);const px=render(film,t,N),o=new Uint8Array(W*H*3);for(let i=0,k=0;i<px.length;i+=4){o[k++]=px[i];o[k++]=px[i+1];o[k++]=px[i+2]}
  let s='';for(let i=0;i<o.length;i+=49152)s+=btoa(String.fromCharCode.apply(null,o.subarray(i,i+49152)));return s}

/* Words: drawn once at twice their size, in the letters of the films before (Anybody). */
const faces=[];
async function letters(url){const f=new FontFace('Anybody',`url(${url})`,{weight:'100 900',stretch:'50% 150%'});await f.load();document.fonts.add(f);faces.push(f)}
const WIDE=[[50,'ultra-condensed'],[62.5,'extra-condensed'],[75,'condensed'],[87.5,'semi-condensed'],[100,'normal'],[112.5,'semi-expanded'],[125,'expanded'],[150,'extra-expanded']];
function word(text,{size=100,wght=720,wdth=87.5,color='#eef0ef',family='Anybody',track=0}={}){const c=document.createElement('canvas'),x=c.getContext('2d'),k=2,lines=text.split('\n');
  const font=()=>{x.font=`${wght} ${size*k}px ${family}`;x.fontStretch=WIDE.find(it=>it[0]==wdth)[1];x.letterSpacing=track*k+'px'};font();const wide=Math.max(...lines.map(it=>x.measureText(it).width));
  c.width=Math.ceil(wide)+8*k;c.height=Math.ceil(size*k*(.4+lines.length*1.06));font();x.fillStyle=color;lines.forEach((it,n)=>x.fillText(it,4*k,size*k*(1+n*1.06)));return{tex:picture(c),w:c.width/k,h:c.height/k}}
