// What the terminal of the phone makes of fingers when a browser leaves a signal out, sends it late or twice, or in another order, as iOS
// does when another app comes in front. It is the page's own code: every order of up to `most` signals goes into it, each from a page at
// rest, with a clock that this file moves. After each there is a short rest, and then what a person does next has to work at once.
//
// Of an order it finds: the press after it is one press, a push moves the lines, and the browser's place and the lines agree again.
window.everyOrder = async (most, listens) => {
  const box = $("term"), lane = $("lane"), view = battleTerm.view, high = view.cell.height;
  const real = { set: window.setTimeout, clear: window.clearTimeout, now: performance.now, fetch: window.fetch, picture: view.pictureAt, link: view.linkAt };
  let clock = 0, count = 0, timers = new Map(), presses = 0, x = 0, y = 0;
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
  const fake = is => {
    window.setTimeout = is ? (run, ms = 0, ...more) => { timers.set(--count, { at: clock + ms, run, more }); return count; } : real.set;
    window.clearTimeout = is ? id => { if (!timers.delete(id)) real.clear.call(window, id); } : real.clear;
    performance.now = is ? () => real.now.call(performance) + clock : real.now;
    window.fetch = is ? async () => new Response("{}") : real.fetch;
    view.pictureAt = is ? () => { presses++; return null; } : real.picture;
    view.linkAt = is ? () => null : real.link;
    if (is) return;
    // What the page still waits for goes on with the real clock.
    for (const it of timers.values()) real.set.call(window, it.run, Math.max(0, it.at - clock), ...it.more);
    timers.clear();
  };
  // Where nothing is written, far from the cursor: such a press does nothing else.
  const at = box.getBoundingClientRect(), left = at.right - 12, above = at.top + 60;
  const pointer = (type, isPrimary = true) => box.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, pointerId: isPrimary ? 71 : 72, pointerType: "touch", isPrimary, clientX: x, clientY: y }));
  const one = id => new Touch({ identifier: id, target: box, clientX: x, clientY: y });
  const touch = (type, touches, changed) => box.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true, touches, targetTouches: touches, changedTouches: changed }));
  const roll = by => { lane.scrollTop += by; lane.dispatchEvent(new Event("scroll")); };
  const signals = {
    down: () => { x = left; y = above; pointer("pointerdown"); },
    start: () => touch("touchstart", [one(1)], [one(1)]),
    move: () => { y += 20; pointer("pointermove"); touch("touchmove", [one(1)], [one(1)]); },
    roll: () => roll(-3 * high),
    cancel: () => pointer("pointercancel"),
    up: () => pointer("pointerup"),
    end: () => touch("touchend", [], [one(1)]),
    second: () => { pointer("pointerdown", false); touch("touchstart", [one(1), one(2)], [one(2)]); },
    first: () => touch("touchend", [one(2)], [one(1)]),
    click: () => box.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, detail: 1, clientX: x, clientY: y })),
    moment: () => wait(100),
    pause: () => wait(500),
  };
  const press = () => { for (const it of ["down", "start", "up", "end", "click"]) signals[it](); };
  const line = () => view.info.history - view.info.offset;
  const rest = () => { wait(1000); if (view.hasSelection) press(); view.scrollToBottom(); view.scrollBy(-20); $("latest").click(); signals.start(); signals.end(); wait(1000); };
  const names = Object.keys(signals), wrong = {};
  let orders = 0;
  const bad = (what, order) => { (wrong[what] ||= []).push(order.join(" ")); };
  const agrees = () => listens ? Math.abs(lane.scrollTop - 100000) < 2 * high + 1e3 : Math.abs(lane.scrollTop - line() * high) <= 2 * high;
  const check = order => {
    orders++;
    let rolled = false;
    for (const it of order) {
      if (it === "down") rolled = false;
      if (it === "roll") rolled = true;
      const before = presses;
      signals[it]();
      if (it === "click" && rolled && presses > before) bad("a push was taken for a press", order);
    }
    wait(200);
    // One that ends a selection does only that.
    if (view.hasSelection) press();
    const before = presses;
    press();
    if (presses !== before + 1) bad("the press after it did nothing", order);
    wait(200);
    signals.down();
    signals.start();
    const from = line(), stood = lane.scrollTop;
    roll(-3 * high);
    signals.cancel();
    if (!listens && from > 3 && line() !== from - 3) bad("the push after it moved " + (from - line()) + " lines", order);
    signals.end();
    wait(1000);
    if (!agrees()) bad("the browser's place isn't that of the lines", order);
    rest();
  };
  let last = real.now.call(performance);
  fake(true);
  try {
    rest();
    for (let size = 0; size <= most; size++) {
      for (let n = 0; n < names.length ** size; n++) {
        const order = [];
        for (let left = n, i = 0; i < size; i++, left = Math.floor(left / names.length)) order.push(names[left % names.length]);
        check(order);
        if (real.now.call(performance) - last > 200) { fake(false); await new Promise(done => real.set.call(window, done)); fake(true); last = real.now.call(performance); }
      }
    }
  } finally { fake(false); }
  const kinds = Object.entries(wrong).map(([what, all]) => `${what}: ${all.length}, such as [${all.slice(0, 4).join("] [")}]`);
  return JSON.stringify({ orders, wrong: kinds });
};
