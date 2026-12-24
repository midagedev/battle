"use strict";
// One picture over the whole page: two fingers make it larger, one moves it, and a pull down or the way back closes it. What was
// there stays as it was below it.

const battlePicture = (() => {
  const $ = id => document.getElementById(id), box = $("picture"), it = $("picture-is");
  /// `size` 1 fits it to the page. `x` and `y` are the picture's corner.
  let at = null, url = "", shown = 0;
  const down = new Map();
  let was = null, pressed = 0, turn = null;

  function place(fade = 1) {
    it.style.transform = `translate(${at.x}px, ${at.y}px) scale(${at.fit * at.size})`;
    it.style.opacity = fade;
  }
  /// So that nothing of the page is empty that the picture could fill.
  function hold() {
    const [w, h] = [box.clientWidth, box.clientHeight], [width, height] = [at.width * at.fit * at.size, at.height * at.fit * at.size];
    at.x = width <= w ? (w - width) / 2 : Math.min(0, Math.max(w - width, at.x));
    at.y = height <= h ? (h - height) / 2 : Math.min(0, Math.max(h - height, at.y));
  }
  function fit() {
    if (!at) return;
    // One that is small stays sharp: at most three of the screen's pixels for each of its own.
    at.fit = Math.min(box.clientWidth / at.width, box.clientHeight / at.height, 3);
    hold();
    place();
  }
  /// Larger or smaller around a point of the page.
  function zoom(by, x, y) {
    const size = Math.min(Math.max(8, 4 / at.fit), Math.max(1, at.size * by)), real = size / at.size;
    at.x = x - (x - at.x) * real;
    at.y = y - (y - at.y) * real;
    at.size = size;
  }

  /// `beside` gets 1 or -1 when the finger asks for the next picture or the one before, if there are more than this.
  async function show(bytes, name, beside) {
    const mine = ++shown, address = URL.createObjectURL(bytes);
    it.src = address;
    try { await it.decode(); } catch { URL.revokeObjectURL(address); throw new Error("not a picture"); }
    if (mine !== shown) { URL.revokeObjectURL(address); return; }
    if (url) URL.revokeObjectURL(url);
    url = address;
    it.alt = name;
    turn = beside || null;
    at = { width: it.naturalWidth, height: it.naturalHeight, fit: 1, size: 1, x: 0, y: 0 };
    if (box.hidden) {
      box.hidden = false;
      // The way back of the phone closes it, and doesn't leave the session.
      history.pushState({ picture: true }, "");
    }
    if (document.activeElement) document.activeElement.blur();
    fit();
  }
  function hide() {
    if (box.hidden) return;
    box.hidden = true;
    shown++;
    at = was = null;
    down.clear();
    it.removeAttribute("src");
    URL.revokeObjectURL(url);
    url = "";
  }
  const close = () => { if (history.state && history.state.picture) history.back(); else hide(); };
  addEventListener("popstate", hide);
  addEventListener("resize", fit);
  addEventListener("keydown", event => { if (event.key === "Escape" && !box.hidden) { event.stopImmediatePropagation(); close(); } }, true);
  $("picture-close").addEventListener("click", close);

  /// Where the fingers are: their middle, and how far apart.
  function fingers() {
    const all = [...down.values()], [a, b] = [all[0], all[all.length - 1]];
    return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, far: Math.hypot(a.x - b.x, a.y - b.y), count: all.length };
  }
  box.addEventListener("pointerdown", event => {
    if (event.target.closest("button") || !at || down.size === 2) return;
    box.setPointerCapture(event.pointerId);
    down.set(event.pointerId, { x: event.clientX, y: event.clientY });
    const now = fingers();
    was = { ...now, pull: 0, side: 0, moved: down.size > 1 || !!was && was.moved, from: event.timeStamp };
  });
  box.addEventListener("pointermove", event => {
    if (!down.has(event.pointerId) || !at) return;
    down.set(event.pointerId, { x: event.clientX, y: event.clientY });
    const now = fingers(), dx = now.x - was.x, dy = now.y - was.y;
    if (!was.moved && Math.hypot(dx, dy) < 8) return;
    was.moved = true;
    if (now.count > 1) zoom(now.far / Math.max(1, was.far), now.x, now.y);
    at.x += dx;
    at.y += dy;
    // At its first size there is nothing to move to, so a pull means away with it.
    if (now.count === 1 && at.size === 1) { was.pull += dy; was.side += dx; }
    else hold();
    Object.assign(was, now);
    place(1 - Math.min(.6, Math.max(0, was.pull) / 500));
  });
  function up(event) {
    if (!down.delete(event.pointerId) || !at) return;
    if (down.size) { Object.assign(was, fingers(), { pull: 0, side: 0 }); return; }
    const { pull, side, moved, from, x, y } = was;
    was = null;
    if (event.type === "pointerup" && turn && Math.abs(side) > 60 && Math.abs(side) > Math.abs(pull)) turn(side < 0 ? 1 : -1);
    else if (event.type === "pointerup" && pull > 90) return close();
    if (!moved && event.type === "pointerup") {
      // Twice at the same place: closer, and back.
      if (event.timeStamp - pressed < 350) { zoom(at.size > 1 ? 0 : 2.5, x, y); pressed = 0; } else pressed = from;
    }
    hold();
    place();
  }
  for (const end of ["pointerup", "pointercancel"]) box.addEventListener(end, up);
  box.addEventListener("wheel", event => {
    event.preventDefault();
    if (!at) return;
    if (event.ctrlKey) zoom(Math.exp(-event.deltaY / 100), event.clientX, event.clientY); else { at.x -= event.deltaX; at.y -= event.deltaY; }
    hold();
    place();
  }, { passive: false });

  return { show, hide, get state() { return at && { ...at, name: it.alt }; } };
})();
