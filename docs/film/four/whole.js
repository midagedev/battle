/* The whole film, 48 s without a cut: gather.js to 9.2 s, middle.js to 34 s, more.js to the end. At 34 s there is no light at all, and so nothing to be seen of the change of place. */
const LASTS=48;let GA,MI,MO;
const act=async n=>new Function(await(await fetch(n+'.js')).text()+'\nreturn{prepare,film}')();
async function prepare(at,fonts){[GA,MI,MO]=await Promise.all(['gather','middle','more'].map(act));for(const it of[GA,MI,MO])await it.prepare(at,fonts)}
const film=t=>t<9.2?GA.film(t-3):t<34?MI.film(t):MO.film(t-34);
