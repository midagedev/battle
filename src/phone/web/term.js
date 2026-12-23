"use strict";
// The terminal of a session, as its program draws it. The engine that reads the program's output and the painter come from yeoul
// (/yeoul.wasm and /view.js); here is the stream that feeds them, the size, and what fingers do. app.js says which session, and
// when it is on screen.
//
// A session has one size. While this terminal is on screen it borrows that, for its own few columns, and the Mac gets it back when
// the stream ends or somebody uses the session there. Only opening it and typing borrow it: a page that is just looked at takes
// nothing away from the Mac.

const battleTerm = (() => {
  const $ = id => document.getElementById(id);
  const box = $("term"), glass = $("glass"), thumbs = $("thumbs");
  /// Kinds of frames: those of tarae, and two of the phone's server.
  const OUTPUT = 1, REPAINT = 2, ENDED = 3, PICTURE = 4, SIZE = 5, ABOUT = 0x40;
  const FAMILY = 'ui-monospace, "SF Mono", Menlo, Consolas, "Roboto Mono", "Apple SD Gothic Neo", "Noto Sans KR", monospace';
  /// Letters of 13 give 46 columns on a phone of 390.
  const USUAL = 13, SMALLEST = 7, LARGEST = 26, SIDE = 8;
  /// Lines above the screen: at first, and once somebody is at the top of those.
  const SOME = 1500, ALL = 10000;
  /// Bytes of pictures in the engine, which has only small ones itself. Of the others it has a stand-in: the first 24 bytes of a
  /// PNG file, which say how large it is, and then the 32 letters of the name to ask the Mac for it by.
  const PICTURES = 8 << 20, STANDS = 56;

  let on = { token: () => "", change() {}, forgotten() {}, copied() {}, link() {}, write() {}, tint() {}, reading() {}, picture() {}, newest() {}, live: () => true, failed() {} };

  // ---- Its parts, which come only when a terminal is wanted for the first time.

  let parts = null, broken = typeof WebAssembly !== "object";
  function load() {
    return parts ||= Promise.all([import("/view.js"), fetch("/yeoul.wasm").then(it => { if (!it.ok) throw new Error("status " + it.status); return it.arrayBuffer(); })])
      .then(async ([made, bytes]) => ({ TerminalView: made.TerminalView, module: await WebAssembly.compile(bytes).catch(error => { broken = true; throw error; }) }))
      .catch(error => { parts = null; throw error; });
  }

  // ---- What is on screen now.

  /// `whose`: 0 the Mac has its own size, 1 another phone has it, 2 this one. `top` and `left` are what a finger has moved the
  /// terminal to, where it is larger than its place; `null` is wherever something is going on.
  let at = null, view = null, size = USUAL, base = 0;
  try { size = Math.min(LARGEST, Math.max(SMALLEST, +localStorage.getItem("battle.letters") || USUAL)); } catch { /* as usual */ }
  const cells = new Map();
  const fresh = id => ({ id, stop: null, stream: "", token: "", lends: true, whose: 0, cols: 0, rows: 0, asked: "", history: SOME, mac: false, sent: 0, told: 0,
    live: 0, began: false, wait: 300, timer: 0, top: null, left: 0, zoom: 1, edge: null, shown: false, over: false, waited: 0, faults: 0, draws: false });

  /// The size of a cell with letters of this size.
  function cellOf(letters) {
    const key = letters + " " + devicePixelRatio;
    if (!cells.has(key)) {
      const was = view.settings.fontSize;
      if (was !== letters) view.setFont({ fontSize: letters });
      cells.set(key, view.cell);
      if (was !== letters) view.setFont({ fontSize: was });
    }
    return cells.get(key);
  }

  /// The columns and rows that have room here. A keyboard, a panel, answers and notes only cover some of it: a program that had to
  /// draw all anew for each of them would never hold still.
  function own() {
    const { width, height } = cellOf(size), cols = Math.floor((box.clientWidth - 2 * SIDE) / width + .01), rows = Math.floor(base / height + .01);
    return { cols: Math.min(400, Math.max(20, cols)), rows: Math.min(200, Math.max(4, rows)) };
  }
  const isOwn = () => !!at && at.whose === 2;

  function layout() {
    if (!view || !at || !box.clientWidth || !at.cols) return;
    const width = box.clientWidth - 2 * SIDE;
    let letters = size;
    if (cellOf(size).width * at.cols > width + .5) {
      // The Mac's columns, as small as it takes, and larger by as much as two fingers want.
      letters = size * width / (cellOf(size).width * at.cols);
      if (view.settings.fontSize !== letters * at.zoom) {
        view.setFont({ fontSize: letters });
        while (view.cell.width * at.cols > width + .5 && letters > 1) view.setFont({ fontSize: letters *= .96 });
        at.fits = letters;
        if (at.zoom > 1) view.setFont({ fontSize: letters * at.zoom });
      }
    } else {
      at.zoom = 1;
      if (view.settings.fontSize !== size) view.setFont({ fontSize: size });
    }
    place();
  }

  /// The last row with something in it, counted from 1.
  function filled() {
    let row = view.rows;
    const drawn = Math.min(row, Math.max(1, ...view.engine.pictures().map(it => it.row + it.rows)));
    while (row > drawn && !view.engine.copy([row - 1, 0], [row - 1, view.cols - 1], false).trim()) row--;
    return row;
  }
  const room = () => ({ x: Math.max(0, view.cols * view.cell.width + 2 * SIDE - box.clientWidth), y: Math.max(0, view.rows * view.cell.height - box.clientHeight) });

  /// Where the terminal is higher than its place, one sees its last lines, but always the row with the cursor. At a question the
  /// answers are buttons below, so the row before them is the last one.
  function resting() {
    const hidden = room().y, high = view.cell.height;
    if (at.edge !== null && !view.info.offset) return Math.min(hidden, at.edge * high - box.clientHeight);
    if (!hidden) return 0;
    const { cursor } = view.info.frame, shown = cursor.visible && !view.info.offset;
    let top = Math.min(hidden, Math.max(0, Math.max(view.info.offset ? view.rows : filled(), shown ? cursor.row + 1 : 0) * high - box.clientHeight));
    if (shown && cursor.row * high < top) top = Math.max(0, cursor.row * high - box.clientHeight / 3);
    return top;
  }
  let placed = "", beyond = [0, 0], reading = false;
  function place() {
    if (!view || !at || !at.cols) return;
    const hidden = room(), top = at.top === null ? resting() : Math.min(hidden.y, at.top);
    at.left = Math.min(hidden.x, Math.max(0, at.left));
    const x = hidden.x ? SIDE - at.left : Math.max(SIDE, (box.clientWidth - view.cols * view.cell.width) / 2);
    const now = `translate(${Math.round(x)}px, ${-Math.round(top)}px)`;
    at.now = top;
    if (now !== placed) { shift(placed = now); small.soon(); }
    glass.style.width = view.cols * view.cell.width + "px";
    grips();
    $("latest").hidden = !view.info.offset;
    view.setBeyond(...isOwn() ? beyond : [0, 0]);
    // Not before there are lines for all of the room below, and until one is at the end again.
    const { offset } = view.info, is = offset > 0 && beyond[1] > 0 && isOwn() && (reading || offset >= beyond[1]);
    if (is !== reading) on.reading(reading = is);
  }

  function shift(to) { for (const it of [glass, thumbs]) it.style.transform = to; }

  // ---- Pictures that programs draw. The view asks for one when its place comes into view, and keeps it by its name.

  function apart({ format, data }) {
    if (format !== 2 || data.length !== STANDS) return null;
    const name = String.fromCharCode(...data.subarray(24));
    return /^[\da-f]{32}$/.test(name) ? { name, file: () => drawn(name) } : null;
  }
  async function drawn(name) {
    const it = at;
    if (!it || !it.stream) throw new Error("no stream");
    const answer = await fetch(`/api/drawn?stream=${it.stream}&name=${name}`, { headers: headers(), signal: AbortSignal.timeout(30000), cache: "no-store", credentials: "omit", redirect: "error" });
    if (!answer.ok) throw new Error("status " + answer.status);
    return answer.blob();
  }

  // ---- The stream.

  const headers = () => ({ Authorization: "Bearer " + on.token() });
  function say(what) {
    const it = at;
    if (!it || !it.stream) return Promise.resolve();
    it.told = Date.now();
    it.acked = it.sent;
    return fetch("/api/screen", { method: "POST", cache: "no-store", credentials: "omit", redirect: "error", keepalive: true,
      headers: { ...headers(), "Content-Type": "application/json" }, body: JSON.stringify({ stream: it.stream, got: it.sent, ...what }) })
      .then(answer => { if (answer.status === 404 && it === at && it.stop) it.stop.abort(); }).catch(() => {});
  }
  /// Asks for the size that is wanted here.
  function ask() {
    const { cols, rows } = at.mac ? { cols: 0, rows: 0 } : own();
    at.asked = cols + " " + rows;
    say({ cols, rows });
  }

  function theme(it) {
    const names = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"], all = { background: it.back, foreground: it.fore, cursor: it.cursor, cursorAccent: it.back, selectionBackground: it.selected };
    names.forEach((name, n) => { all[name] = it.ansi[n]; all["bright" + name[0].toUpperCase() + name.slice(1)] = it.ansi[n + 8]; });
    view.setTheme(all, it.contrast);
    box.style.background = it.back;
    box.style.color = it.fore;
    // What is around the terminal has its ground too, if the phone is as light or dark as the Mac: its letters are those of the phone.
    const light = color => { const [r, g, b] = color.match(/[\da-f]{2}/gi).map(it => parseInt(it, 16)); return .3 * r + .6 * g + .1 * b > 127; };
    const page = getComputedStyle($("app")).getPropertyValue("--page").trim(), same = /^#[\da-f]{6}$/i.test(page) && light(page) === light(it.back);
    if (same) $("session").style.setProperty("--back", it.back); else $("session").style.removeProperty("--back");
    on.tint();
  }

  /// `again`: by itself, after the stream broke. If the Mac had its own size then, that stays so.
  async function run(it, again) {
    clearTimeout(it.timer);
    const stop = it.stop = new AbortController(), wanted = it.mac || again && it.live && it.whose !== 2 ? { cols: 0, rows: 0 } : own();
    it.asked = wanted.cols + " " + wanted.rows;
    it.stream = "";
    it.sent = it.acked = 0;
    it.heard = Date.now();
    let status = 0;
    try {
      // By itself it takes the size only if nobody has used the session on the Mac since it had it.
      const had = again && it.live ? `&had=${Date.now() - it.live}` : "";
      const answer = await fetch(`/api/screen?session=${encodeURIComponent(it.id)}&history=${it.history}&cols=${wanted.cols}&rows=${wanted.rows}${had}`,
        { headers: headers(), signal: stop.signal, cache: "no-store", credentials: "omit", redirect: "error" });
      status = answer.status;
      if (status === 401) on.forgotten();
      if (answer.ok) await follow(it, answer.body.getReader());
    } catch { /* what comes next is the same for all of them */ }
    if (it !== at || it.stop !== stop) return;
    if (it.draws) { it.draws = false; if (++it.faults >= 3) return giveUp(); }
    it.stream = "";
    if (it.over || [400, 401, 403, 404, 409].includes(status)) { it.over = true; on.change(); return; }
    setTimeout(() => { if (it === at && !it.stream) box.classList.add("old"); }, 1500);
    it.timer = setTimeout(() => { if (it === at && !document.hidden) run(it, true); }, it.wait);
    it.wait = Math.min(it.wait * 1.7, 5000);
  }

  async function follow(it, reader) {
    let rest = new Uint8Array(0), picture = null;
    for (;;) {
      const { done, value } = await reader.read();
      if (done || it !== at) return;
      it.heard = Date.now();
      let all = value;
      if (rest.length) { all = new Uint8Array(rest.length + value.length); all.set(rest); all.set(value, rest.length); }
      const data = new DataView(all.buffer, all.byteOffset, all.length);
      let from = 0;
      while (all.length - from >= 5) {
        const kind = data.getUint8(from), length = data.getUint32(from + 1, true);
        if (all.length - from - 5 < length) break;
        const some = all.subarray(from + 5, from + 5 + length);
        from += 5 + length;
        if (kind === ABOUT) {
          const said = JSON.parse(new TextDecoder().decode(some));
          theme(said);
          it.lends = said.lends;
          // A picture takes as many cells as on the Mac, so it is laid out by the Mac's cell.
          view.setPictures({ bytes: PICTURES, cell: said.cell || [10, 20], load: apart });
          if (it.stream !== said.stream) { it.stream = said.stream; it.told = Date.now(); }
          resized();
        } else if (kind === SIZE) {
          const was = it.whose;
          it.whose = some[4];
          if (was !== it.whose) on.change();
        } else if (kind === PICTURE) {
          const length = data.getUint32(from - some.length + 4, true);
          picture = { cols: some[0] + 256 * some[1], rows: some[2] + 256 * some[3], left: length, all: [] };
          if (!length) { draw(it, picture); picture = null; }
        } else if (kind === REPAINT || kind === OUTPUT) {
          it.draws = true;
          if (picture) {
            picture.all.push(some.slice());
            picture.left -= some.length;
            if (picture.left <= 0) { draw(it, picture); picture = null; }
          } else if (it.shown) view.write(some);
          it.draws = false;
        } else if (kind === ENDED) it.over = true;
      }
      rest = all.slice(from);
      it.sent += value.length;
      if (it.sent - it.acked > 65536) say({});
    }
  }

  /// A picture is all of the terminal, with the lines above the screen, so it takes the place of what was there in one step.
  function draw(it, { cols, rows, all }) {
    const length = all.reduce((n, some) => n + some.length, 0), whole = new Uint8Array(length);
    let n = 0;
    for (const some of all) { whole.set(some, n); n += some.length; }
    const offset = it.cols === cols && it.shown ? view.info.offset : 0, count = Math.min(offset, view.rows), was = offset ? lines(offset, count) : "";
    it.cols = cols;
    it.rows = rows;
    view.replace(cols, rows, whole);
    if (offset) view.scrollBy(-Math.max(1, since(offset, count, was)));
    Object.assign(it, { shown: true, live: Date.now(), wait: 300 });
    glass.hidden = false;
    box.classList.remove("old");
    layout();
    on.change();
  }

  /// The lines in view that are above the screen, where nothing changes any more: `count` from `offset` rows up. By them the place is
  /// found again where one was reading, as more lines may have come since.
  const lines = (offset, count) => view.engine.copy([-offset, 0], [count - 1 - offset, view.cols - 1], false);
  function since(offset, count, was) {
    if (was.trim()) for (let more = 0; more < 2000 && offset + more <= view.info.history; more++) if (lines(offset + more, count) === was) return offset + more;
    return offset;
  }

  /// The words of the session are still there, and are shown instead. The person can have the terminal tried again.
  function giveUp() {
    if (!at) return;
    const { id } = at;
    show(null);
    on.failed(id);
  }
  // Whatever it is that doesn't come or can't be drawn: with a connection and no terminal after 7 seconds there won't be one.
  setInterval(() => {
    if (!at || at.shown || at.over || document.hidden || !on.live()) return;
    if (++at.waited >= 14) giveUp();
  }, 500);

  // The Mac ends a stream from which it hears nothing, and here silence means that the network is gone.
  setInterval(() => {
    const it = at;
    if (!it || document.hidden || !it.stream) return;
    it.live = Date.now();
    if (it.live - it.heard > 22000) it.stop.abort();
    else if (it.live - it.told > 8000) say({});
  }, 2000);

  // ---- What app.js calls.

  /// Shows the session, or goes on showing it. `null`: nothing is on screen, and the Mac has its size again soon.
  async function show(id) {
    if (at && at.id === id) return;
    if (at) {
      clearTimeout(at.timer);
      const old = at;
      if (old.stream && old.whose === 2) say({ cols: 0, rows: 0 });
      at = null;
      if (old.stop) old.stop.abort();
      drop();
    }
    if (reading) on.reading(reading = false);
    small.show(null);
    if (!id) return;
    const it = at = fresh(id);
    glass.hidden = true;
    $("latest").hidden = true;
    box.classList.remove("old");
    try {
      const { TerminalView, module } = await load();
      if (it !== at) return;
      if (!view) {
        view = new TerminalView(module, { interactive: false, fontFamily: FAMILY, fontSize: size, lineHeight: 1.12, scrollback: ALL, cursorBlink: false, markLinks: true }, {
          paint() { if (at && at.top === null) place(); if (at && at.shown) small.follow(); }, failure() { if (at && at.stop) { at.faults++; at.stop.abort(); if (at.faults >= 3) setTimeout(giveUp); } } });
        view.setActive(true);
        view.addLinks(text => [...battleLink.find(text), ...battleLink.pictures(text)].map(it => ({ ...it, activate() {} })));
        glass.append(view.element);
      }
    } catch {
      if (it !== at) return;
      return giveUp();
    }
    measure();
    small.show(id);
    if (!document.hidden) run(it, false);
  }

  /// The place for the terminal when nothing covers a part of it. It is counted and not measured, as a keyboard, a field that is
  /// open or a strip that has slid away would make it another one.
  function measure() {
    const look = getComputedStyle(document.body), of = name => parseFloat(look.getPropertyValue(name)) || 0, folds = document.body.classList.contains("folds");
    base = document.documentElement.clientHeight - of("--notch") - of("--bar") - of("--low") - (folds ? of("--safe") : Math.max(12, of("--safe")));
    // What slides away has lines behind it: as many above and below as it is high.
    const high = cellOf(size).height, rest = base - Math.floor(base / high + .01) * high;
    beyond = folds ? [Math.ceil(of("--bar") / high), Math.ceil((of("--low") + of("--safe") + rest) / high)] : [0, 0];
  }
  let sizing = 0;
  /// Another room, as after the phone was turned.
  function resized() {
    if (!at || !view) return;
    measure();
    layout();
    clearTimeout(sizing);
    sizing = setTimeout(() => {
      if (!at || !at.stream || at.whose !== 2 || at.mac) return;
      const { cols, rows } = own();
      if (at.asked !== cols + " " + rows) ask();
    }, 200);
  }
  new ResizeObserver(resized).observe(box);

  /// The person types here, so it is this terminal that is in use.
  function used() {
    if (!at || !view) return;
    drop();
    at.top = null;
    view.scrollToBottom();
    place();
    if (!at.mac && at.whose !== 2 && at.lends && at.stream) ask();
  }

  function toggle() {
    if (!at || !view) return;
    at.mac = isOwn();
    at.zoom = 1;
    at.left = 0;
    at.top = null;
    ask();
  }

  document.addEventListener("visibilitychange", () => {
    if (!at) return;
    if (document.hidden) { clearTimeout(at.timer); stopGlide(); if (at.stop) at.stop.abort(); at.stop = null; at.stream = ""; }
    else if (view && !at.over) { at.wait = 300; measure(); run(at, false); }
  });
  addEventListener("online", () => { if (at && view && !at.stream && !at.over && !document.hidden) run(at, true); });

  // ---- Fingers. One moves what is above the screen, or turns the wheel of a program that has one; two make the letters larger; one
  // that rests on a word selects it.

  /// Milliseconds after which a finger rests.
  const REST = 450;
  const down = new Map();
  let drag = null, holding = 0, glide = 0, turned = 0, wheels = 0, turning = false;
  const stopGlide = () => { cancelAnimationFrame(glide); glide = 0; };

  /// `y` pixels down, as the finger goes: towards what is earlier.
  function move(y, x, place_) {
    if (!view || !at || !at.shown) return;
    const hidden = room(), now = at.now || 0, high = view.cell.height;
    if (x && hidden.x) at.left -= x;
    const local = view.info.modes.mouse === "none" && !view.info.modes.alternateScreen;
    if (y > 0 && now > 0) { const some = Math.min(y, now); at.top = now - some; y -= some; }
    else if (y < 0 && now < hidden.y && !(local && view.info.offset)) { const some = Math.min(-y, hidden.y - now); at.top = now + some; y += some; }
    if (at.top !== null && Math.abs(at.top - resting()) < 1) at.top = null;
    turned += y;
    const rows = Math.trunc(turned / high);
    if (rows) {
      turned -= rows * high;
      if (local) {
        if (rows > 0 && view.info.offset + rows >= view.info.history && view.info.history >= at.history && at.history < ALL) more();
        view.scrollBy(-rows);
      } else wheel(rows, place_);
    }
    place();
  }
  /// The lines above those that it began with.
  function more() {
    at.history = ALL;
    if (at.stop) { at.stop.abort(); at.stop = null; }
    run(at, true);
  }

  async function wheel(rows, [x, y]) {
    wheels = Math.max(-64, Math.min(64, wheels + rows));
    if (turning) return;
    turning = true;
    while (wheels && at) {
      const some = Math.max(-32, Math.min(32, wheels)), { row, col } = view.cellAt(x, y);
      wheels -= some;
      try {
        const answer = await fetch("/api/wheel", { method: "POST", cache: "no-store", credentials: "omit", redirect: "error", signal: AbortSignal.timeout(5000),
          headers: { ...headers(), "Content-Type": "application/json" }, body: JSON.stringify({ session: at.id, up: some > 0, rows: Math.abs(some), row, col }) });
        if (!answer.ok) wheels = 0;
      } catch { wheels = 0; }
    }
    turning = false;
  }

  /// The name of a picture under a finger, with the lines that say it. A program that breaks its lines itself leaves a name in two,
  /// and which of them belong together only shows by what there is, so the Mac gets each way to read it.
  function nameAt(x, y) {
    const it = view.lineAt(x, y);
    return it && nameIn(it, it.at);
  }
  /// Rows that one name may take on a phone.
  const MOST_ROWS = 8;
  /// Whether a program may have broken a word between these two lines: the first is full, or what comes next up to where a word may be
  /// broken had no room in it.
  const roomIn = line => view.cols - 1 - line.cells[line.cells.length - 1] % view.cols;
  function goesOn(line, next) {
    if (!line || !next || !line.text.trim() || !next.text.trim()) return false;
    const room = roomIn(line);
    return room <= 4 || room < /^[^\s/_.-]*[/_.-]?/.exec(next.text.trimStart())[0].length;
  }
  /// The text of the lines before or after `it` that a word may come from or go on in, the nearest first. Any but the last of them is
  /// one word from end to end. `sure`: no letter had room in any that is broken.
  function around(it, down) {
    const all = [];
    all.sure = true;
    for (let own = view.lineOn(it.row); all.length < MOST_ROWS;) {
      const other = view.lineOn(down ? own.row + own.rows : own.row - 1);
      if (!(down ? goesOn(own, other) : goesOn(other, own))) break;
      all.sure &&= !roomIn(down ? own : other);
      all.push(down ? other.text.trimStart() : other.text.trimEnd());
      if (/\s/.test(other.text.trim())) break;
      own = other;
    }
    return all;
  }
  function nameIn(it, at) {
    const [before, after] = [it.text.slice(0, at), it.text.slice(at)], start = before.trimStart();
    const above = /\s/.test(start) ? [] : around(it, false), below = /\s/.test(after.trimEnd()) ? [] : around(it, true);
    /// With so many of the lines above, and all below or none.
    const way = (up, down) => up || down ? [above.slice(0, up).reverse().map((text, n) => n ? text.trimStart() : text).join("") + (up ? start : before), down ? after.trimEnd() + below.join("") : after] : [before, after];
    const own = way(0, false), whole = way(above.length, true), ways = above.sure && below.sure ? [whole, own] : [own, whole];
    // The word may also begin at any of these lines, or end in this one.
    for (let up = above.length - 1; up >= 0; up--) ways.push(way(up, true));
    ways.push(way(above.length, false));
    const lines = [];
    let name = "";
    for (const [before, after] of ways) {
      const text = before + after, found = battleLink.pictures(text).find(one => one.start <= before.length && before.length < one.end);
      if (!found || lines.length === MOST_ROWS || lines.some(one => one.before + one.after === text) || text.length > 1300) continue;
      name ||= text.slice(found.start, found.end);
      lines.push({ before, after });
    }
    return lines.length ? { lines, name } : null;
  }

  // ---- Pictures beside their names.

  /// Should the browser not take that file, a press on a name still shows its picture.
  const small = (() => { try { return battleThumbs; } catch { return { begin() {}, show() {}, follow() {}, soon() {}, forget() {} }; } })();
  small.begin({
    view: () => view, headers, held: () => down.size > 0 || !!glide,
    open: it => on.picture(it), newest: it => on.newest(it),
    /// Rows above and below those of the terminal that are drawn too.
    beyond: () => reading ? beyond : [0, 0],
    /// The rows that one sees whole, from the first of the terminal.
    seen() {
      const high = view.cell.height, y = at ? at.now || 0 : 0, [above, below] = reading ? beyond : [0, 0];
      return [Math.max(0, Math.ceil(y / high - .01)) - above, Math.min(view.rows, Math.floor((y + box.clientHeight) / high + .01)) + below];
    },
    /// Where names of pictures start and end in a line, also one that its program has broken.
    names(line) {
      const all = battleLink.pictures(line.text), next = around(line, true).join(""), own = line.text.trimEnd(), length = own.length;
      const over = next ? battleLink.pictures(own + next).filter(it => it.start < length && it.end > length && !all.some(one => one.start === it.start)) : [];
      return [...all, ...over].map(it => [it.start, it.end]);
    },
    /// What the Mac is asked by, without what stands far from it: it is sent again and again.
    named(line, at) {
      const it = nameIn(line, at), whole = text => text.replace(/^[\udc00-\udfff]|[\ud800-\udbff]$/g, "");
      return it && { ...it, lines: it.lines.map(({ before, after }) => ({ before: whole(before.slice(-200)), after: whole(after.slice(0, 300)) })) };
    },
  });

  /// Where the program is written to. One that draws a cursor of its own has the real one below its field.
  function nearCursor(row) {
    const { cursor } = view.info.frame;
    return !view.info.offset && row >= cursor.row - (cursor.visible ? 1 : 4) && row <= cursor.row + 1;
  }
  /// Whether a press here is for the program: it listens to the mouse, and what it shows now is what one sees.
  function hears(x, y) {
    const { left, right, top, bottom } = view.screen.getBoundingClientRect();
    return view.info.modes.mouse !== "none" && !view.info.offset && !!at.stream && !at.over && on.live() && x >= left && x < right && y >= top && y < bottom;
  }
  /// Sent once and never again, whatever becomes of it: a press may decide something. What one sees goes along, and the Mac sends
  /// nothing if something else is there by now. A second one meanwhile would be for a screen that the first may change.
  let pressing = false;
  async function press({ row, col }) {
    if (pressing) return;
    pressing = true;
    try {
      const seen = Array.from({ length: view.rows }, (_, n) => view.engine.copy([n, 0], [n, view.cols - 1], false).trimEnd());
      const request = [...crypto.getRandomValues(new Uint8Array(16))].map(n => n.toString(16).padStart(2, "0")).join("");
      await fetch("/api/click", { method: "POST", cache: "no-store", credentials: "omit", redirect: "error", signal: AbortSignal.timeout(8000),
        headers: { ...headers(), "Content-Type": "application/json" }, body: JSON.stringify({ request, session: at.id, row, col, cols: view.cols, seen }) });
    } catch { /* nobody knows whether it arrived, and the screen will show it */ }
    pressing = false;
  }

  /// A press that did nothing else is one for a link, if there is one, then one for the program, and next to the cursor one to write.
  /// `brief`: the finger didn't rest there.
  let tapped = false, brief = false;
  box.addEventListener("click", event => {
    // A press ends at the terminal, which has the finger; one of a key, or of a screen reader, at the picture itself.
    const thumb = (event.detail ? document.elementFromPoint(event.clientX, event.clientY) : event.target)?.closest(".thumb");
    if (thumb && (tapped || !event.detail)) { tapped = false; return thumb.battle.open(); }
    if (!tapped || event.target.closest("button:not(.thumb)") || !view || !at || !at.shown) return;
    tapped = false;
    const drawn = view.pictureAt(event.clientX, event.clientY);
    if (drawn) return on.picture({ file: drawn.file, name: "" });
    const named = nameAt(event.clientX, event.clientY);
    if (named) return on.picture(named);
    const it = view.linkAt(event.clientX, event.clientY);
    if (it && battleLink.isPicture(it.uri)) return on.picture({ url: it.uri, name: it.text });
    if (!it) {
      const { row, col } = view.cellAt(event.clientX, event.clientY), had = view.info.offset;
      if (brief && hears(event.clientX, event.clientY)) {
        press({ row, col });
        // Below the cursor are lists, and not the field.
        const line = view.info.frame.cursor.row;
        if (row === line || row === line - 1) on.write();
        return;
      }
      if (!view.engine.copy([row - had, col], [row - had, col], false).trim()) { if (nearCursor(row)) on.write(); return; }
      view.selectAt(event.clientX, event.clientY, "word");
      const word = view.selectedText().replace(/[.,:;]+$/, "");
      drop();
      if (battleLink.isFile(word)) on.link({ uri: word, text: word, marked: false, file: true }); else if (nearCursor(row)) on.write();
      return;
    }
    // A program that breaks its lines itself leaves an address in two, and nobody can say for sure that the next line belongs to it.
    let more = "";
    if (!it.marked && it.end.col >= view.cols - 3 && it.end.row + 1 < view.rows) {
      const below = view.engine.copy([it.end.row + 1 - view.info.offset, 0], [it.end.row + 1 - view.info.offset, view.cols - 1], false);
      more = (/^\s*([^\s"<>`{}|\\^]+)/.exec(below) || ["", ""])[1];
      const all = more && battleLink.find(it.uri + more)[0];
      more = all && all.end > it.uri.length && !/^[a-z]+:\/\//i.test(more) ? (it.uri + more).slice(0, all.end) : "";
    }
    on.link({ ...it, more });
  });

  box.addEventListener("pointerdown", event => {
    tapped = false;
    if (event.target.closest("button:not(.thumb)") || event.button) return;
    const glided = !!glide;
    stopGlide();
    down.set(event.pointerId, [event.clientX, event.clientY]);
    box.setPointerCapture(event.pointerId);
    clearTimeout(holding);
    // Two fingers do nothing, and neither does the one that is left of them.
    if (down.size > 1) { drag = null; return; }
    const end = event.target.dataset.end;
    drag = { x: event.clientX, y: event.clientY, moved: false, still: !glided && !view?.hasSelection, speed: 0, time: event.timeStamp, selects: end || (event.pointerType === "mouse" ? "mouse" : "") };
    turned = 0;
    if (!end && event.pointerType !== "mouse") holding = setTimeout(() => {
      if (!drag || drag.moved || !view || !at || !at.shown) return;
      drag.selects = view.selectAt(drag.x, drag.y, "word") ? "to" : "";
      if (!drag.selects) view.clearSelection();
      grips();
    }, REST);
  });
  box.addEventListener("pointermove", event => {
    if (!down.has(event.pointerId)) return;
    const point = [event.clientX, event.clientY];
    down.set(event.pointerId, point);
    if (!drag) return;
    const dx = point[0] - drag.x, dy = point[1] - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 8) return;
    clearTimeout(holding);
    if (drag.selects) {
      if (drag.selects === "mouse") { view.selectAt(drag.x, drag.y, "cell"); drag.selects = "to"; }
      drag.selects = view.moveSelection(drag.selects, ...point);
      drag.moved = true;
      grips();
      return;
    }
    const time = Math.max(1, event.timeStamp - drag.time);
    drag.speed = .7 * dy / time + .3 * drag.speed;
    Object.assign(drag, { x: point[0], y: point[1], time: event.timeStamp, moved: true });
    move(dy, dx, point);
  });
  function up(event) {
    if (!down.delete(event.pointerId)) return;
    clearTimeout(holding);
    const it = drag;
    drag = null;
    if (!it || event.type !== "pointerup") return;
    if (!it.moved) { brief = event.timeStamp - it.time < REST; tapped = it.still && (!it.selects || it.selects === "mouse"); if (!it.selects || it.selects === "mouse") drop(); return; }
    if (it.selects || event.timeStamp - it.time > 60 || Math.abs(it.speed) < .15) return;
    let speed = Math.max(-4, Math.min(4, it.speed)), last = performance.now();
    const on = now => {
      const time = Math.min(50, now - last);
      last = now;
      move(speed * time, 0, [it.x, it.y]);
      speed *= Math.exp(-time / 325);
      glide = Math.abs(speed) > .03 ? requestAnimationFrame(on) : 0;
    };
    glide = requestAnimationFrame(on);
  }
  for (const end of ["pointerup", "pointercancel"]) box.addEventListener(end, up);
  box.addEventListener("contextmenu", event => event.preventDefault());
  box.addEventListener("wheel", event => {
    event.preventDefault();
    stopGlide();
    move(-event.deltaY * (event.deltaMode ? 19 : 1), -event.deltaX, [event.clientX, event.clientY]);
  }, { passive: false });

  /// One step larger or smaller. With this phone's own columns other letters mean other columns; with the Mac's it is only looked at
  /// more closely, about the middle.
  function letterSize(step) {
    if (!view || !at) return;
    if (isOwn() || at.cols * cellOf(size).width <= box.clientWidth) {
      size = Math.min(LARGEST, Math.max(SMALLEST, Math.round(size) + step));
      try { localStorage.setItem("battle.letters", size); } catch { /* this visit only */ }
      layout();
      resized();
      return;
    }
    const x = box.clientWidth / 2, y = box.clientHeight / 2;
    const before = view.cell, across = (x - SIDE + at.left) / before.width, along = (y + (at.now || 0)) / before.height;
    // A canvas has a largest size, on an iPhone 16 million pixels.
    const fits = at.fits || view.settings.fontSize, most = Math.sqrt(15e6 / (view.screen.width * view.screen.height)) * view.settings.fontSize / fits;
    at.zoom = Math.max(1, Math.min(at.zoom * 1.25 ** step, LARGEST / fits, most));
    view.setFont({ fontSize: fits * at.zoom });
    at.left = across * view.cell.width + SIDE - x;
    at.top = at.zoom === 1 ? null : Math.min(room().y, Math.max(0, along * view.cell.height - y));
    place();
  }

  // ---- What is selected.

  function drop() { if (view) view.clearSelection(); grips(); }
  function grips() {
    const it = view && at && view.selected, copy = $("copy");
    copy.hidden = !it;
    for (const end of ["from", "to"]) {
      const grip = $("grip-" + end);
      grip.hidden = !it;
      if (!it) continue;
      const { row, col } = it[end], { width, height } = view.cell, [x, y] = /translate\((-?\d+)px, (-?\d+)px\)/.exec(placed).slice(1).map(Number);
      const left = x + (col + (end === "to" ? 1 : 0)) * width, top = y + (row + (end === "to" ? 1 : 0)) * height;
      grip.style.transform = `translate(${left}px, ${top}px)`;
      if (end === "from") copy.style.transform = `translate(${Math.min(box.clientWidth - 88, Math.max(8, left))}px, ${top > 60 ? top - 56 : Math.min(box.clientHeight - 52, top + 40)}px)`;
    }
  }
  $("copy").addEventListener("click", async () => {
    const text = view.selectedText().replace(/[ \t]+$/gm, "");
    try { await navigator.clipboard.writeText(text); on.copied(true); } catch { on.copied(false); }
    drop();
  });
  $("latest").addEventListener("click", () => { if (at && view) { stopGlide(); at.top = null; view.scrollToBottom(); place(); } });

  const letters = text => (text.match(/[\p{L}\p{N}]+/gu) || []).join("").replace(/\d+/g, "0");
  return {
    begin(all) { on = { ...on, ...all }; },
    /// Whether this browser can show one.
    can: () => !broken,
    show, used, toggle, letterSize, layout: resized,
    isOwn, lends: () => !!at && at.lends, isOver: id => !!at && at.id === id && at.over,
    /// The number of the row above which everything has to be seen, or `null`.
    edge(row) { if (at && at.edge !== row) { at.edge = row; at.top = null; place(); } },
    /// Whether these are the words on it, but for what counts by itself.
    agrees(text) { return !!at && at.shown && letters(view.engine.copy([0, 0], [view.rows - 1, view.cols - 1], false)) === letters(text); },
    /// For tests.
    get view() { return view; },
    get state() { return at; },
  };
})();
