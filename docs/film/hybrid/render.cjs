// node render.cjs TAKES OUT still FPS T...   stills of the film, as OUT/T.png; FPS is that of the pictures in TAKES, and in
//                                            phone/ beside it, which are those of `phone_page DIR reel`
// node render.cjs TAKES OUT movie FPS        all of it at 60 frames a second, as OUT/film.mp4, and OUT/sounds.json for ../launch/sound.py
// PLAYWRIGHT=the folder of a playwright-core that is on this Mac.
const fs=require('fs'),path=require('path'),{spawn}=require('child_process'),{chromium}=require(process.env.PLAYWRIGHT||'playwright-core');
const [,,takes,out,what,fps,...more]=process.argv,PAGES=4;
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files','--force-color-profile=srgb']});
  const open=async()=>{const p=await b.newPage({viewport:{width:1080,height:1350}});p.on('pageerror',e=>{console.error(e.message);process.exit(2)});
    await p.addInitScript(it=>{[window.EDGES,window.TAPS]=it},[`${takes}/edge.txt`,`${takes}/../phone/taps.txt`].map(it=>fs.readFileSync(it,'utf8')));await p.goto(`file://${path.join(__dirname,'film.html')}?takes=${takes}&fps=${fps}`);return p};
  fs.mkdirSync(out,{recursive:true});const shoot=async(p,t,how)=>{await p.evaluate(t=>draw(t),t);return p.screenshot(how)};
  if(what=='still'){const p=await open();for(const t of more)await shoot(p,+t,{path:`${out}/${(+t).toFixed(2).padStart(5,'0')}.png`});return b.close()}
  const pages=await Promise.all(Array.from({length:PAGES},open)),[lasts,sounds]=await pages[0].evaluate(()=>[LASTS,SOUNDS]),count=Math.round(lasts*60);
  fs.writeFileSync(`${out}/sounds.json`,JSON.stringify({lasts,sounds}));
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','60','-c:v','mjpeg','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','4','-preset','slow','-crf','15','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',`${out}/film.mp4`],{stdio:['pipe','inherit','inherit']});
  // Each page has every fourth frame; they are written in their order.
  const done=new Map();let next=0;const each=pages.map(async(p,i)=>{for(let n=i;n<count;n+=PAGES){while(n-next>16)await new Promise(r=>setTimeout(r,5));done.set(n,await shoot(p,n/60,{type:'jpeg',quality:98}))}});
  while(next<count){if(!done.has(next)){await new Promise(r=>setTimeout(r,4));continue}if(!ff.stdin.write(done.get(next)))await new Promise(r=>ff.stdin.once('drain',r));done.delete(next++)}
  await Promise.all(each);ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log(`${count} frames`)})();
