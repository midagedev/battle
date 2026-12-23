// What may not be in the film. render.cjs calls it with a way to open the page. FACTS=facts.md holds what is said on screen and
// why it is true: a table whose first column is the words themselves. CLAIMS_FILE=claims.md is what the comparison allows.
// It looks at every tenth of a second, and less often at a film that is broken on purpose. `draft` lets the placeholders of claims.js through, and says so.
const fs=require('fs');
const BANNED=/\b(adhd|focus|productiv|symptom|cure|heal|blazing|supercharge|revolution|seamless|effortless|fastest|lightest|best|only app|claude|anthropic|codex|cursor|orca|rex|conductor|accounts?)|⌘/i;
module.exports=async(open,more)=>{
  const draft=more.includes('draft'),broken=more.find(it=>it!='draft')||'',p=await open(broken),found=new Map();
  const facts=fs.readFileSync(process.env.FACTS,'utf8'),claims=process.env.CLAIMS_FILE&&fs.existsSync(process.env.CLAIMS_FILE)?fs.readFileSync(process.env.CLAIMS_FILE,'utf8'):'';
  const said=new Set(facts.split('\n').filter(it=>it.startsWith('| ')).map(it=>it.split('|')[1].trim()));
  const names=(claims.match(/^names: (.*)$/m)||['',''])[1].split(',').map(it=>it.trim()).filter(Boolean);
  const bad=(what,t)=>{if(!found.has(what))found.set(what,t)};
  const lasts=await p.evaluate(()=>LASTS);let frames=0,shown=0,half=0,full=0;
  for(let n=0;n<lasts*10;n+=broken?7:1){const t=n/10,scene=await p.evaluate(t=>draw(t),t),s=await p.evaluate(()=>state());frames++;
    if(s.saw){shown++;if(s.saw.share>.5)half++;if(s.saw.share>.6)full++;
      if(s.saw.X<s.edge[0]-1&&s.saw.Y+s.saw.h>s.edge[1])bad(`${scene}: the lines about this Mac are in the picture`,t)}
    if(s.placeholder&&scene=='weigh')bad('placeholder: claims.js has no numbers yet',t);
    const still=s.words.filter(it=>!it.moves&&!it.texture);
    if(still.length>({light:2,fast:2,pour:4,engine:4,rush:4}[scene]||1)&&scene!='weigh'&&scene!='end')bad(`${scene}: ${still.length} things to read at once`,t);
    for(const it of s.words){const text=it.text.trim();
      if(/240, 198, 84/.test(it.color))bad(`the yellow of waiting in "${text}"`,t);
      if(BANNED.test(text)&&!names.includes(text))bad(`a word that may not be there: "${text}"`,t);
      if(it.texture)continue;
      if(it.size<40)bad(`${it.size} px is too small: "${text}"`,t);
      if(!it.moves&&(it.x<0||it.right>it.clip[2]+1||it.y<it.clip[0]-1||it.bottom>it.clip[1]+1||it.bottom>1080))bad(`cut off: "${text}"`,t);
      const numbers=text.match(/\d[\d.,]*/g)||[];
      if(scene=='weigh'){if(!it.moves)for(const one of numbers)if(!new RegExp(`(^|[^\\d.])${one.replace('.','\\.')}($|[^\\d])`,'m').test(claims))bad(`a number without a source: "${text}"`,t)}
      else if(!it.moves&&!said.has(text))bad(`not in facts.md: "${text}"`,t)}}
  // The two big words and the bars take the rest: "fast." 3 beats of the 96, "light." 4, and the act about weight 12.
  const share=n=>Math.round(n/frames*100);if(share(half)<78)bad(`the app has most of the picture for ${share(half)} % only`,0);
  const all=[...found].filter(([what])=>!(draft&&what.startsWith('placeholder')));
  for(const [what,t] of found)console.log(`${t.toFixed(1)} s  ${what}${draft&&what.startsWith('placeholder')?'  (let through: a draft)':''}`);
  console.log(`${broken||'film'}: ${frames} frames, the app in ${share(shown)} %, with more than half of the picture in ${share(half)} % and three fifths in ${share(full)} %, ${all.length} wrong`);
  return all.length==0};
