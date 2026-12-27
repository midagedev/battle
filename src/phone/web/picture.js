"use strict";
// One picture over the whole page: two fingers make it larger, one moves it, and a pull down or the way back closes it. What was
// there stays as it was below it.

/// The two buttons that lead to the file before and the one after, and the number of this one. `it`: `{ n, of, go }`, or none.
const battleBeside = box => {
  const said = document.createElement("span"), ko = /^ko(-|$)/i.test(navigator.language || "");
  let its = null;
  const [before, after] = [["‹", -1, ko ? "앞의 것" : "Before"], ["›", 1, ko ? "다음 것" : "Next"]].map(([sign, by, label]) => {
    const it = document.createElement("button");
    it.type = "button";
    it.textContent = sign;
    it.setAttribute("aria-label", label);
    it.addEventListener("click", () => { if (its) its.go(by); });
    return it;
  });
  box.append(before, said, after);
  return it => {
    its = it;
    box.hidden = !it;
    if (!it) return;
    said.textContent = it.n + 1 + " / " + it.of;
    before.disabled = !it.n;
    after.disabled = it.n + 1 === it.of;
  };
};
/// The two buttons to speak of what one looks at. `it`: `{ path, copy, speak }`, of which `path` is a promise of the path on the Mac and
/// `speak` puts it into what one writes, or none. The Mac may only have the path once it is asked for, and a browser copies nothing but
/// in the press itself, so it gets the promise.
const battleSpeak = box => {
  const ko = /^ko(-|$)/i.test(navigator.language || ""), words = ko ? ["주소 복사", "이걸로 말하기"] : ["Copy path", "Talk about it"];
  let its = null, turn = 0;
  const [copy, speak] = words.map(text => { const it = document.createElement("button"); it.type = "button"; it.textContent = text; box.append(it); return it; });
  copy.setAttribute("aria-live", "polite");
  copy.addEventListener("click", async () => {
    const mine = ++turn, path = Promise.resolve(its.path());
    let isIn = true;
    path.catch(() => {});
    try {
      if (window.ClipboardItem && navigator.clipboard.write) await navigator.clipboard.write([new ClipboardItem({ "text/plain": path.then(it => new Blob([it], { type: "text/plain" })) })]);
      else await navigator.clipboard.writeText(await path);
    } catch { try { await navigator.clipboard.writeText(await path); } catch { isIn = false; } }
    if (mine !== turn) return;
    copy.textContent = isIn ? ko ? "복사했습니다" : "Copied" : ko ? "복사하지 못했습니다" : "Not copied";
    setTimeout(() => { if (mine === turn) copy.textContent = words[0]; }, 1800);
  });
  speak.addEventListener("click", () => its && its.speak());
  return it => { its = it; turn++; copy.textContent = words[0]; box.hidden = !it; };
};
/// Only on an iPhone or iPad: there the sheet that shares a file is the way to Photos. Elsewhere the browser saves it by itself.
const battleSheet = (name, type) => "standalone" in navigator && navigator.maxTouchPoints > 0 && !!navigator.canShare && navigator.canShare({ files: [new File([""], name, { type })] });
const battleLoad = (href, name) => {
  const link = document.createElement("a");
  Object.assign(link, { href, download: name });
  document.body.append(link);
  link.click();
  link.remove();
};

const battlePicture = (() => {
  const $ = id => document.getElementById(id), box = $("picture"), it = $("picture-is"), save = $("picture-save"), beside = battleBeside($("picture-beside")), speaks = battleSpeak($("picture-speak"));
  /// `size` 1 fits it to the page. `x` and `y` are the picture's corner.
  let at = null, url = "", shown = 0, hooks = { shut() {}, say() {}, turned() {} };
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

  /// `next` leads to those beside it, and `speak` is as in `battleSpeak`. `whole` gets all of it, if this is less. `isTurn`: it takes the place of what was looked at.
  async function show(bytes, name, { next, whole, isTurn, speak } = {}) {
    const mine = ++shown, address = URL.createObjectURL(bytes);
    it.src = address;
    try { await it.decode(); } catch { URL.revokeObjectURL(address); throw new Error("not a picture"); }
    if (mine !== shown) { URL.revokeObjectURL(address); return; }
    if (url) URL.revokeObjectURL(url);
    url = address;
    it.alt = name;
    turn = next || null;
    beside(turn);
    speaks(speak || null);
    at = { bytes, whole, width: it.naturalWidth, height: it.naturalHeight, fit: 1, size: 1, x: 0, y: 0 };
    if (box.hidden) {
      box.hidden = false;
      // The way back of the phone closes it, and doesn't leave the session.
      if (isTurn) { hooks.turned(); history.replaceState({ picture: true }, ""); } else history.pushState({ picture: true }, "");
    }
    saves("");
    if (document.activeElement && !box.contains(document.activeElement)) document.activeElement.blur();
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
    beside(null);
    hooks.shut();
  }

  // ---- To keep it on the phone. The bytes are here already, unless the Mac had to make it smaller.

  function saves(text, isReady) { save.textContent = text || t("Save", "저장"); save.classList.toggle("ready", !!isReady); }
  const ENDINGS = { "image/png": "png", "image/jpeg": "jpg", "image/gif": "gif", "image/webp": "webp", "image/heic": "heic", "image/svg+xml": "svg" };
  /// By its own name, with the ending of what it is. "Picture 3 / 6" has none.
  function named(name, type) {
    const own = /^(.*)\.(png|jpe?g|gif|webp|heic|svg)$/i.exec(name.split("/").pop()), ending = ENDINGS[type] || "png";
    if (own) return own[2].toLowerCase().replace("jpeg", "jpg") === ending ? own[0] : own[1] + "." + ending;
    return (name.replace(/\s*\/\s*\d+$/, "").replace(/[\s\/\\:]+/g, "-") || "battle") + "." + ending;
  }
  save.addEventListener("click", async () => {
    const mine = at, name = it.alt;
    if (!mine || mine.isSaving) return;
    mine.isSaving = true;
    hooks.say(null);
    try {
      if (!mine.kept) {
        if (mine.whole) saves("…");
        // Nothing may be waited for before `share` if that can be: it only opens for a finger that was there just now.
        const bytes = mine.whole ? await mine.whole() : mine.bytes;
        if (at !== mine) return;
        mine.kept = new File([bytes], named(name, bytes.type), { type: bytes.type });
      }
      const { kept } = mine;
      if (battleSheet(kept.name, kept.type)) await navigator.share({ files: [kept] });
      else { const address = URL.createObjectURL(kept); battleLoad(address, kept.name); setTimeout(() => URL.revokeObjectURL(address), 60000); }
      if (at === mine) saves("");
    } catch (error) {
      if (at !== mine) return;
      // To put the sheet away is no mistake.
      if (error.name === "NotAllowedError" && !mine.isTold) { mine.isTold = true; saves(t("Save now", "지금 저장"), true); return; }
      saves("");
      if (error.name !== "AbortError") hooks.say(t("It couldn't be saved.", "저장하지 못했습니다."));
    } finally { mine.isSaving = false; }
  });
  const close = () => { if (history.state && history.state.picture) history.back(); else hide(); };
  addEventListener("popstate", hide);
  addEventListener("resize", fit);
  addEventListener("keydown", event => { if (event.key === "Escape" && !box.hidden) { event.stopImmediatePropagation(); close(); } }, true);
  addEventListener("keydown", event => { const by = { ArrowLeft: -1, ArrowRight: 1 }[event.key]; if (by && turn && !box.hidden) { event.preventDefault(); turn.go(by); } });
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
    if (event.type === "pointerup" && turn && Math.abs(side) > 60 && Math.abs(side) > Math.abs(pull)) turn.go(side < 0 ? 1 : -1);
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

  return { begin(all) { hooks = all; }, show, hide, get state() { return at && { ...at, name: it.alt }; } };
})();
