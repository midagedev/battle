// node render.cjs FILM OUT still N T [T]...   stills, as OUT/T.png     node render.cjs FILM OUT movie N [FROM TO]   60 a second, as OUT/FILM-silent.mp4
// N is how many exposures a frame is made of. PLAYWRIGHT=the folder of a playwright-core that is on this Mac. WORK is the folder with
// SHORT=1 is the film without its third act.
// pics/ (takes.sh and crop.py) and fonts/Anybody.ttf (SIL Open Font License, from Google Fonts). Nothing but the film is written to the disk.
const fs=require('fs'),path=require('path'),{spawn}=require('child_process'),{chromium}=require(process.env.PLAYWRIGHT||process.env.HOME+'/node_modules/playwright-core');
const [,,film,out,what,n,...more]=process.argv,here=__dirname,work=path.resolve(process.env.WORK||'.'),W=1920,H=1080;
const png=['-f','rawvideo','-pix_fmt','rgb24','-s',`${W}x${H}`];
(async()=>{const root=process.env.HOME+'/Library/Caches/ms-playwright/',own=fs.readdirSync(root).filter(it=>/^chromium-\d+$/.test(it)).sort().pop(),at=root+own+'/'+fs.readdirSync(root+own).find(it=>it.startsWith('chrome')),app=fs.readdirSync(at).find(it=>it.endsWith('.app'));
  const b=await chromium.launch({executablePath:`${at}/${app}/Contents/MacOS/${app.slice(0,-4)}`,args:['--allow-file-access-from-files','--use-angle=metal','--force-color-profile=srgb','--enable-gpu','--ignore-gpu-blocklist']});
  const p=await b.newPage({viewport:{width:W,height:H}});p.on('pageerror',e=>{fs.writeSync(2,String(e.stack||e.message||e)+'\n');process.exit(2)});const said=new Set();p.on('console',m=>{const s=m.text().replace(/^\[.*?\] /,'');if(!said.has(s)){said.add(s);console.error(s)}});
  await p.goto(`file://${here}/space.html?film=${film}&pics=file://${work}/pics&fonts=file://${work}/fonts&back=file://${path.resolve(process.env.TAKES||here+'/../../../out/f41')}/back${process.env.SHORT?'&short=1':''}`);await p.evaluate(()=>window.ready);
  console.log(await p.evaluate(()=>{const e=gl.getExtension('WEBGL_debug_renderer_info');return gl.getParameter(e?e.UNMASKED_RENDERER_WEBGL:gl.RENDERER)}));
  fs.mkdirSync(out,{recursive:true});const shoot=async t=>Buffer.from(await p.evaluate(([t,n])=>frame(film,t,n),[t,+n]),'base64'),began=Date.now();
  // `way`: where the camera is, sixty times a second, and where its speed jumps (none of it may be a cut).
  if(what=='way'){const w=await p.evaluate(()=>{const o=[];for(let i=0;i<=LASTS*60;i++){const c=film(i/60).cam;o.push([...c.eye,...c.look,c.focus||0,c.lens])}return o});
    for(let i=2;i<w.length;i++){const size=Math.hypot(w[i][0]-w[i][3],w[i][1]-w[i][4],w[i][2]-w[i][5]),jerk=Math.hypot(...[0,1,2,3,4,5].map(k=>w[i][k]-2*w[i-1][k]+w[i-2][k]))/size,go=Math.hypot(...[0,1,2,3,4,5].map(k=>w[i][k]-w[i-1][k]))/size;if(jerk>.02||Math.abs(w[i][6]-w[i-1][6])>.12*size)console.log((i/60).toFixed(3),'jump',jerk.toFixed(3),'speed',go.toFixed(3),'focus',w[i-1][6].toFixed(0),w[i][6].toFixed(0))}}
  else if(what=='still'){for(const t of more){const f=spawn('ffmpeg',['-v','error','-y',...png,'-i','-','-frames:v','1',`${out}/${(+t).toFixed(3).padStart(6,'0')}.png`],{stdio:['pipe','inherit','inherit']});f.stdin.end(await shoot(+t));await new Promise(r=>f.on('close',r))}}
  else{const lasts=await p.evaluate(()=>LASTS),first=Math.round(60*(+more[0]||0)),count=Math.round(60*(+more[1]||lasts))-first,to=`${out}/${film}-silent.mp4`;
    const ff=spawn('ffmpeg',['-v','error','-y',...png,'-framerate','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp:sws_dither=ed,format=yuv420p','-c:v','libx264','-threads','4','-preset','slow','-crf',process.env.CRF||'14','-x264-params','aq-mode=3:aq-strength=1.1:deblock=-1,-1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',to],{stdio:['pipe','inherit','inherit']});
    for(let i=0;i<count;i++){const f=await shoot((i+first)/60);if(!ff.stdin.write(f))await new Promise(r=>ff.stdin.once('drain',r));if(i%60==0)console.log(i,((Date.now()-began)/1000).toFixed(1)+' s')}
    ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log(`${to}: ${count} frames in ${((Date.now()-began)/1000).toFixed(1)} s`)}
  await b.close()})()
