// node render.cjs TAKES FONTS OUT still T [T]...      stills, as OUT/T.png
// node render.cjs TAKES FONTS OUT movie [FROM TO]     every frame at 60 a second, as OUT/film.mp4
// node render.cjs TAKES FONTS OUT sounds              when what is heard, as OUT/sounds.json
// node render.cjs TAKES FONTS OUT check [draft] [BREAK]   reads every tenth of a second, see check.cjs
// PLAYWRIGHT=the folder of a playwright-core that is already on this Mac; its Chromium is used. ffmpeg makes the movie.
const fs=require('fs'),path=require('path'),{spawn}=require('child_process'),{chromium}=require(process.env.PLAYWRIGHT||'playwright-core');
const [,,takes,fonts,out,what,...more]=process.argv,PAGES=4;
const browser=()=>{const root=process.env.HOME+'/Library/Caches/ms-playwright/';const own=fs.readdirSync(root).filter(it=>/^chromium-\d+$/.test(it)).sort().pop();
  const at=root+own+'/'+fs.readdirSync(root+own).find(it=>it.startsWith('chrome')),app=fs.readdirSync(at).find(it=>it.endsWith('.app'));return`${at}/${app}/Contents/MacOS/${app.slice(0,-4)}`};
(async()=>{const b=await chromium.launch({executablePath:browser(),args:['--allow-file-access-from-files','--force-color-profile=srgb']});
  const open=async(broken='')=>{const p=await b.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>{console.error(e.message);process.exit(2)});p.on('console',m=>m.type()=='error'&&console.error(m.text()));
    await p.goto(`file://${path.join(__dirname,'film.html')}?takes=${takes}&fonts=${fonts}&break=${broken}`);return p};
  fs.mkdirSync(out,{recursive:true});const began=Date.now();
  const shoot=async(p,t,how)=>{await p.evaluate(t=>draw(t),t);return p.screenshot(how)};
  if(what=='still'){const p=await open();for(const t of more)await shoot(p,+t,{path:`${out}/${(+t).toFixed(2).padStart(5,'0')}.png`});return b.close()}
  if(what=='sounds'){const p=await open();fs.writeFileSync(`${out}/sounds.json`,JSON.stringify(await p.evaluate(()=>({lasts:LASTS,sounds:SOUNDS,scenes:SCENES}))));return b.close()}
  if(what=='check'){const good=await require('./check.cjs')(open,more);await b.close();process.exit(good?0:2)}
  const pages=await Promise.all(Array.from({length:PAGES},()=>open())),lasts=await pages[0].evaluate(()=>LASTS);
  const first=Math.round(60*(+more[0]||0)),count=Math.round(60*(+more[1]||lasts))-first,to=`${out}/film.mp4`;
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','60','-c:v','mjpeg','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','4','-preset','slow','-crf','15','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',to],{stdio:['pipe','inherit','inherit']});
  // Each page has every fourth frame; they are written in their order.
  const done=new Map();let next=0,wake=()=>{};const each=pages.map(async(p,i)=>{for(let n=i;n<count;n+=PAGES){while(n-next>16)await new Promise(r=>setTimeout(r,5));done.set(n,await shoot(p,(n+first)/60,{type:'jpeg',quality:98}));wake()}});
  while(next<count){if(!done.has(next)){await new Promise(r=>{wake=r;setTimeout(r,50)});continue}if(!ff.stdin.write(done.get(next)))await new Promise(r=>ff.stdin.once('drain',r));done.delete(next++)}
  await Promise.all(each);ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log(`${to}: ${count} frames in ${((Date.now()-began)/1000).toFixed(1)} s`)})()
