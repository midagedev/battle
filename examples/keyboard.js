// That the field where one writes isn't under the keyboard of an iPhone, shown with the page's own code and not with a copy of it.
//
// `lift`, the rule, is run for every height of a keyboard and every way that iOS may have moved the page, by thirds of a point.
// `room`, which uses it, is run in every order of up to `most` of the things that iOS and a person may do, with a clock that this file
// moves and the real layout. After each order all goes quiet, and either the figures are right by then, or iOS has moved the page.
// Then the field has to be in sight. That is all that is taken for granted of iOS: not when it speaks, or in which order, or whether.
//
// `first` is what has happened before each order. `rule` stands in for the page's own: with one that is wrong, this has to say so.
window.everyKeyboard = async (most, open, first = [], rule = null) => {
  const wrong = {}, bad = (what, where) => { (wrong[what] ||= []).push(where); };

  const own_ = lift;
  if (rule) lift = rule;
  // ---- The rule. In thirds, as a screen of three pixels to a point has them. A little is for the sums of a computer.
  let rules = 0;
  const all = 874, little = 1e-9;
  if (!rule) for (let c = -60; c <= 1800; c++) for (let t = -60; t <= 1800; t++) {
    const covered = c / 3, top = t / 3, it = lift(all, all - covered, top, 1, true), no = lift(all, all - covered, top, 1, false);
    rules++;
    if (Math.max(0, top) + it.under < covered - little) bad("the rule leaves some of it covered", [covered, top]);
    if (top >= covered && it.under > little) bad("the rule makes room where iOS has", [covered, top]);
    if (it.over > Math.max(0, top) + little) bad("more above than is out of sight", [covered, top]);
    if (it.strays) bad("the rule moves the page while somebody writes", [covered, top]);
    if (no.under || no.over || no.is) bad("room for a keyboard that isn't there", [covered, top]);
  }

  // ---- Every order. `truth` is the phone, `told` what it says of itself, `top` how far iOS has moved the page.
  const HIGH = 336, tall = document.documentElement.clientHeight, foot = $("foot");
  const real = { set: window.setTimeout, clear: window.clearTimeout, to: window.scrollTo, now: performance.now, seen: Object.getOwnPropertyDescriptor(window, "visualViewport") };
  let clock = 0, count = 0, timers = new Map(), up = false, told = 0, top = 0, moved = false;
  const seen = visualViewport, own = {};
  for (const [name, get] of [["height", () => tall - told], ["offsetTop", () => top], ["scale", () => 1]]) { own[name] = Object.getOwnPropertyDescriptor(seen, name); Object.defineProperty(seen, name, { configurable: true, get }); }
  window.setTimeout = (run, ms = 0, ...more) => { timers.set(--count, { at: clock + ms, run, more }); return count; };
  window.clearTimeout = id => { if (!timers.delete(id)) real.clear.call(window, id); };
  window.scrollTo = () => { if (writesNow()) bad("the page was moved back under somebody who writes", now.join(" ")); top = 0; moved = false; };
  const wait = ms => {
    for (const end = clock + ms; ;) {
      let next = null;
      for (const [id, it] of timers) if (it.at <= end && (!next || it.at < next[1].at)) next = [id, it];
      if (!next) { clock = end; return; }
      timers.delete(next[0]);
      clock = next[1].at;
      next[1].run(...next[1].more);
    }
  };
  const say = what => seen.dispatchEvent(new Event(what)), finger = n => dispatchEvent(Object.assign(new Event(n ? "touchstart" : "touchend"), { touches: { length: n } }));
  const does = {
    focus: () => { open(); },
    blur: () => { if (writesNow()) document.activeElement.blur(); },
    rises: () => { up = true; },
    falls: () => { up = false; moved = false; },
    tells: () => { told = up ? HIGH : 0; say("resize"); },
    silent: () => { told = up ? HIGH : 0; },
    early: () => say("resize"),
    moves: () => { if (up && writesNow()) { top = HIGH; moved = true; } else top = 0; say("scroll"); },
    unsaid: () => { if (up && writesNow()) { top = HIGH; moved = true; } },
    down: () => finger(1),
    lifts: () => finger(0),
    back: () => document.dispatchEvent(new Event("visibilitychange")),
    moment: () => wait(100),
    pause: () => wait(700),
  };
  const names = Object.keys(does);
  let now = [], orders = 0, looks = 0;
  const watch = new MutationObserver(() => {});
  watch.observe(document.documentElement, { attributes: true, attributeFilter: ["style"] });
  const begin = () => { finger(0); does.blur(); up = false; told = 0; top = 0; moved = false; say("resize"); wait(1000); timers.clear(); watch.takeRecords(); };
  // How much of the field is below what the keyboard leaves. The page itself isn't moved here, so what iOS moved is taken off.
  // Where it slides to counts.
  const hidden = () => (looks++, foot.getAnimations().forEach(it => it.finish()), foot.getBoundingClientRect().bottom - top - (tall - HIGH));
  const look = order => {
    if (!up || !writesNow()) return;
    // iOS has done its part and says nothing true: nobody may have undone it.
    if (moved) { wait(1000); if (hidden() > 1) bad("covered though iOS had moved the page", order.join(" ")); }
    // iOS did nothing, or somebody lost it, and the figures are right in the end.
    does.tells();
    wait(1000);
    if (hidden() > 1) bad("covered though the figures are right", order.join(" "));
    // iOS put its figures right without a word, and later than anything here waits: the next letter or touch has to be enough.
    for (const [what, act] of [["a letter", () => document.activeElement.dispatchEvent(new Event("input", { bubbles: true }))], ["a touch", () => { finger(1); finger(0); }]]) {
      top = 0; moved = false; told = 0; say("resize"); wait(1000);
      told = HIGH;
      act();
      wait(1000);
      if (hidden() > 1) bad("covered after " + what, order.join(" "));
    }
    if ([...timers.values()].some(it => it.run === room)) bad("it goes on looking when all is quiet", order.join(" "));
  };
  const run = (before, order) => {
    begin();
    now = [...before, ...order];
    for (const name of now) does[name]();
    orders++;
    look(now);
  };
  const go = (before, order) => { if (order.length) run(before, order); if (order.length < most) for (const name of names) go(before, [...order, name]); };
  const from = performance.now();
  go(first, []);
  const ms = performance.now() - from;

  // ---- What it costs: a keyboard that comes as it should, and one word of iOS where nothing changed.
  begin();
  for (const it of ["focus", "rises", "tells", "moment", "moves", "pause"]) does[it]();
  const writesOfOne = watch.takeRecords().length, at = real.now.call(performance);
  for (let n = 0; n < 20000; n++) say("scroll");
  const each = (real.now.call(performance) - at) / 20;
  const idle = watch.takeRecords().length;
  begin();
  watch.disconnect();
  lift = own_;
  Object.assign(window, { setTimeout: real.set, clearTimeout: real.clear, scrollTo: real.to });
  for (const name in own) if (own[name]) Object.defineProperty(seen, name, own[name]); else delete seen[name];
  for (const what in wrong) wrong[what] = { times: wrong[what].length, first: wrong[what].slice(0, 3) };
  return JSON.stringify({ rules, orders, looks, seconds: +(ms / 1000).toFixed(1), styles: writesOfOne, idle, microseconds: +each.toFixed(2), wrong });
};
