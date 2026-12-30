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
  const box = $("term"), lane = $("lane"), past = $("past"), glass = $("glass"), thumbs = $("thumbs"), since = $("since");
  /// Kinds of frames: those of tarae, and two of the phone's server.
  const OUTPUT = 1, REPAINT = 2, ENDED = 3, PICTURE = 4, SIZE = 5, ABOUT = 0x40;
  const FAMILY = 'ui-monospace, "SF Mono", Menlo, Consolas, "Roboto Mono", ' + getComputedStyle(document.documentElement).getPropertyValue("--han") + ', monospace';
  /// Letters of 13 give 46 columns on a phone of 390.
  const USUAL = 13, SMALLEST = 7, LARGEST = 26, SIDE = 8;
  /// Lines above the screen: at first, and once somebody is at the top of those.
  const SOME = 1500, ALL = 10000;
  /// Bytes of pictures in the engine, which has only small ones itself. Of the others it has a stand-in: the first 24 bytes of a
  /// PNG file, which say how large it is, and then the 32 letters of the name to ask the Mac for it by.
  const PICTURES = 8 << 20, STANDS = 56;

  let on = { painted() {}, token: () => "", ask: async () => ({ ok: false, status: 0 }), change() {}, copied() {}, link() {}, write() {}, tint() {}, reading() {}, picture() {}, newest() {}, live: () => true, asks: () => false, failed() {} };

  // ---- Its parts, which come only when a terminal is wanted for the first time.

  let parts = null, broken = typeof WebAssembly !== "object";
  function load() {
    return parts ||= Promise.all([import("/view.js"), fetch("/yeoul.wasm").then(it => { if (!it.ok) throw new Error("status " + it.status); return it.arrayBuffer(); })])
      .then(async ([made, bytes]) => ({ TerminalView: made.TerminalView, module: await WebAssembly.compile(bytes).catch(error => { broken = true; throw error; }) }))
      .catch(error => { parts = null; throw error; });
  }

  // ---- What is on screen now.

  /// `whose`: 0 the Mac has its own size, 1 another phone has it, 2 this one. `top` and `left` are what of the terminal, or of the first
  /// row in view, is out of sight; a `top` of `null` is wherever something is going on. `up`: the view's offset when that was so.
  let at = null, view = null, size = USUAL, base = 0;
  try { size = Math.min(LARGEST, Math.max(SMALLEST, +localStorage.getItem("battle.letters") || USUAL)); } catch { /* as usual */ }
  const cells = new Map();
  const fresh = id => ({ id, stop: null, stream: "", token: "", lends: true, whose: 0, cols: 0, rows: 0, asked: "", history: SOME, mac: false, sent: 0, told: 0,
    live: 0, began: false, wait: 300, timer: 0, top: null, up: 0, left: 0, zoom: 1, edge: null, shown: false, over: false, waited: 0, faults: 0, draws: false,
    resumes: true, tries: 0, still: 0, mark: null, seen: null, upTo: null });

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
    if (!gliding) settle();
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
  let hides = 0, placed = [0, 0], beyond = [0, 0], spare = 1, drawnTop = 0, reading = false;
  function place() {
    if (!view || !at || !at.cols) return;
    const hidden = room(), high = view.cell.height, { offset } = view.info;
    // Something else than a finger moved it: to the end, or away from there.
    if (at.up && !offset) at.top = null; else if (offset && at.top === null) at.top = 0;
    at.up = offset;
    const top = at.now = at.top === null ? resting() : Math.min(offset ? Math.max(high, hidden.y) : hidden.y, at.top);
    at.left = Math.min(hidden.x, Math.max(0, at.left));
    // A program that is in the middle of drawing still has the rows from before on screen.
    const y = top + (offset ? (topRow() - drawnTop) * high : 0), sharp = it => Math.round(it * devicePixelRatio) / devicePixelRatio;
    const now = [sharp(hidden.x ? SIDE - at.left : Math.max(SIDE, (box.clientWidth - view.cols * view.cell.width) / 2)), sharp(-y)];
    if (now.join() !== placed.join()) { shift(`translate(${(placed = now)[0]}px, ${now[1]}px)`); small.soon(); watch(); }
    // Below a conversation nothing says why the first row would be cut in half, so it isn't there until a finger moves the terminal.
    const cut = at.top === null && !offset ? Math.ceil(y / high - .02) * high - y : 0;
    if (cut !== hides) box.style.setProperty("--cut", (hides = cut) + "px");
    glass.style.width = since.style.width = view.cols * view.cell.width + "px";
    grips();
    $("latest").hidden = !offset;
    view.setBeyond(isOwn() ? beyond[0] : 0, isOwn() ? beyond[1] + spare : 1);
    // Not before there are lines for all of the room below, and until one is at the end again.
    // Nor before a finger moves anything, where it was opened further up: one has to see first which session this is.
    const is = offset > 0 && beyond[1] > 0 && isOwn() && !at.still && (reading || offset >= beyond[1]);
    if (is !== reading) on.reading(reading = is);
    if (at.top === null && !offset && !at.draws && !view.info.modes.synchronizedOutput) atEnd();
    keep();
  }

  /// The rows that one sees whole, from the first of the terminal.
  function inView() {
    const high = view.cell.height, y = at ? at.now || 0 : 0, [above, below] = reading ? beyond : [0, 0];
    return [Math.max(0, Math.ceil(y / high - .01)) - above, Math.min(view.rows, Math.floor((y + box.clientHeight) / high + .01)) + below];
  }

  function shift(to) { for (const it of [glass, thumbs, since]) it.style.transform = to; }

  // ---- Pictures that programs draw. The view asks for one when its place comes into view, and keeps it by its name.

  function apart({ format, data }) {
    if (format !== 2 || data.length !== STANDS) return null;
    const name = String.fromCharCode(...data.subarray(24));
    return /^[\da-f]{32}$/.test(name) ? { name, file: () => drawn(name) } : null;
  }
  async function drawn(name) {
    const it = at;
    if (!it || !it.stream) throw new Error("no stream");
    const answer = await on.ask(`/api/drawn?stream=${it.stream}&name=${name}`);
    if (!answer.ok) throw new Error("status " + answer.status);
    return answer.blob();
  }

  // ---- The stream.

  function say(what) {
    const it = at;
    if (!it || !it.stream) return Promise.resolve();
    it.told = Date.now();
    it.acked = it.sent;
    // Only the last one has to outlive the page. Chrome refuses more than 64 KB of such in all, and counts each until its answer was read or its time
    // is over. With all of them so, a thousand in half a minute were too much, and the Mac heard no longer how far this is, and stopped.
    return on.ask("/api/screen", { stream: it.stream, got: it.sent, ...what }, { keepalive: what.cols === 0 })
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
    $("session").style.setProperty("--fore", it.fore);
    $("session").style.setProperty("--under", it.back);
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
      const answer = await on.ask(`/api/screen?session=${encodeURIComponent(it.id)}&history=${it.history}&cols=${wanted.cols}&rows=${wanted.rows}${had}`, null, { signal: stop.signal });
      status = answer.status;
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
          } else if (it.shown) { const top = view.info.offset ? topRow() : null; view.write(some); if (!it.resumes) hold(it, false, top); else if (!view.info.modes.synchronizedOutput) resume(it); }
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
    const offset = it.shown ? view.info.offset : 0, count = Math.min(offset, view.rows), same = it.cols === cols, was = offset && same ? lines(offset, count) : "", above = offset ? endAt(-offset) : "";
    it.cols = cols;
    it.rows = rows;
    view.replace(cols, rows, whole);
    renumbered(it);
    if (offset) {
      const found = !was.trim() ? 0 : again(offset, count, was), line = found || !above ? null : after(find([above]));
      const up = found || (line !== null ? -line : same ? offset : 0);
      if (up > 0) view.scrollBy(-up);
    }
    Object.assign(it, { shown: true, live: Date.now(), wait: 300 });
    glass.hidden = false;
    box.classList.remove("old");
    layout();
    if (it.resumes) resume(it); else hold(it, !it.still && offset > 0);
    on.change();
  }

  /// The lines in view that are above the screen, where nothing changes any more: `count` from `offset` rows up. By them the place is
  /// found again where one was reading, as more lines may have come since. With other columns it is found by the text before it.
  const lines = (offset, count) => view.engine.copy([-offset, 0], [count - 1 - offset, view.cols - 1], false);
  function again(offset, count, was) {
    for (let more = 0; more < 2000 && offset + more <= view.info.history; more++) if (lines(offset + more, count) === was) return offset + more;
    return 0;
  }

  // ---- How far one has seen it. Opened again, it begins there if more has come since than there is room for.
  //
  // A row is seen once it stood in view, with the same letters, for DWELL. The phone keeps where the text ended at each of the last
  // rows that were seen, as a hash of the letters and figures before: the last SPAN of them, or all since the session began. Letters
  // stay the same when lines break elsewhere, and below what is new nothing has the same ones before it any more. So the lowest of
  // those that is found, and in one place only, is where the new lines begin, and a field or a spinner at the end is none.

  const DWELL = 700, STEP = 175, SPAN = 600, MARKS = 60, SESSIONS = 60, AGE = 30 * 86400e3;
  /// Rows of what one has seen that stay above the new ones. How long a program may take to draw all anew. How soon after opening
  /// a question still leads to the end, and the place is looked for.
  const BEFORE = 2, REDRAWS = 1500, SOON = 2000, LATE = 1000, FADES = 300;
  const A = 0x9e3779b1 | 0, B = 0x85ebca77 | 0;
  const power = by => { let all = 1; for (let n = 0; n < SPAN; n++) all = Math.imul(all, by); return all; }, AS = power(A), BS = power(B);
  const nameOf = (a, b, count) => (a >>> 0).toString(36) + "." + (b >>> 0).toString(36) + (count < SPAN ? "." + count : "");

  /// Frames, bullets and spinners are no letters: they change with the columns and by themselves.
  const isLetter = it => it > 47 && it < 58 || it > 96 && it < 123 || it > 64 && it < 91 || it >= 0xaa && it < 0x2000 || it >= 0x2e80 && !(it >= 0x3000 && it < 0x3040);
  /// The letters of these rows, counted as `engine.read` does, with how many there are up to the end of each row.
  function letterRows(from, to) {
    const { engine, cols } = view, codes = new Uint32Array((to - from) * cols), ends = new Uint32Array(to - from), empty = new Uint8Array(to - from);
    let count = 0;
    for (let line = from; line < to; line++) {
      const cells = engine.read(line)?.cells || [];
      let is = 1;
      for (let n = 0; n < cells.length; n++) {
        // The second half of a wide one, and one of several signs.
        if (cells[n] & (4194304 | 8388608)) continue;
        const code = cells[n] & 0x1fffff;
        if (code !== 32 && code) is = 0;
        if (isLetter(code)) codes[count++] = code;
      }
      ends[line - from] = count;
      empty[line - from] = is;
    }
    return { from, count, codes, ends, empty };
  }
  /// Goes through all of them, with the hashes of what ends there.
  function roll({ codes, count }, each) {
    let a = 0, b = 0;
    for (let n = 0; n < count; n++) {
      a = Math.imul(a, A) + codes[n] | 0;
      b = Math.imul(b, B) + codes[n] | 0;
      if (n >= SPAN) { a = a - Math.imul(codes[n - SPAN], AS) | 0; b = b - Math.imul(codes[n - SPAN], BS) | 0; }
      each(n + 1, a, b);
    }
  }
  /// Whether the lines go back to where the session began.
  const isAll = () => view.info.history < at.history;

  /// The names of where the text ends at each of these rows, which go up.
  function ends(rows) {
    const { history } = view.info, first = rows[0], last = rows[rows.length - 1];
    let it, more = 40;
    do { it = letterRows(Math.max(-history, first - more), last + 1); more *= 2; } while (it.from > -history && it.ends[first - it.from] < SPAN);
    const names = new Map(), wanted = new Set(rows.map(line => it.ends[line - it.from]));
    roll(it, (count, a, b) => { if (wanted.has(count) && (count >= SPAN || it.from === -history && isAll())) names.set(count, nameOf(a, b, count)); });
    return [...names.values()];
  }
  /// The same for all that is above a row.
  function endAt(line) { return line > -view.info.history ? ends([line - 1])[0] || "" : ""; }

  /// Where the first of `names` is that is there once. One that is there twice says nothing.
  function find(names) {
    const it = letterRows(-view.info.history, view.rows), whole = isAll(), long = new Map(), short = new Map();
    const all = names.map(name => { const [a, b, count] = name.split("."), one = { a: parseInt(a, 36), b: parseInt(b, 36), times: 0, at: 0 }; if (count) short.set(+count, one); else long.set(one.a, one); return one; });
    roll(it, (count, a, b) => {
      const one = count >= SPAN ? long.get(a >>> 0) : whole ? short.get(count) : null;
      if (one && one.a === a >>> 0 && one.b === b >>> 0) { one.times++; one.at = count; }
    });
    const n = all.findIndex(one => one.times === 1);
    return n < 0 ? null : { ...it, at: all[n].at, name: names[n] };
  }
  /// The first row that has something after that place, or `null`.
  function after(found) {
    if (!found || found.at >= found.count) return null;
    const last = found.ends.findIndex(end => end >= found.at), next = found.ends.findIndex(end => end > found.at);
    let row = Math.min(next, last + 1);
    while (row < next && found.empty[row]) row++;
    return found.from + row;
  }

  const numberOf = line => view.engine.firstRow() + view.info.history + line, lineOf = row => row - numberOf(0), topRow = () => numberOf(-view.info.offset);
  /// The letters of one row, as a number.
  function saidIn(line) { let said = 0; roll(letterRows(line, line + 1), (_, a) => { said = a; }); return said; }
  /// One that has all of the screen, or that a finger turns the wheel of, has no lines to go back to.
  const isPlain = () => !!at && !!view && at.shown && !view.info.modes.alternateScreen && view.info.modes.mouse === "none";

  let looks = [], watching = 0;
  /// From now on, until nothing changes any more.
  function watch() { if (!watching && at && at.shown && !at.draws && !document.hidden) glance(); }
  function glance() {
    clearTimeout(watching);
    watching = 0;
    if (!isPlain()) { looks = []; return; }
    hold(at);
    if (at.mark && at.mark.lost) watching ||= setTimeout(glance, STEP);
    // It is in the middle of drawing.
    if (view.info.modes.synchronizedOutput) { watching ||= setTimeout(glance, STEP); return; }
    const time = performance.now(), [from, to] = inView(), { offset } = view.info, said = new Map();
    for (let row = from; row < to; row++) said.set(numberOf(row - offset), saidIn(row - offset));
    looks.push({ time, said });
    while (looks.length > 1 && time - looks[1].time >= DWELL - 20) looks.shift();
    const [first] = looks;
    if (time - first.time >= DWELL - 20) {
      const rows = [...said].filter(([row, it]) => it && looks.every(one => one.said.get(row) === it)).map(([row]) => row);
      if (rows.length) saw(rows);
      if (first.said.size === said.size && [...said].every(([row, it]) => looks.every(one => one.said.get(row) === it))) { looks = []; return; }
    }
    watching ||= setTimeout(glance, STEP);
  }
  function saw(rows) {
    const it = at, last = rows[rows.length - 1];
    // Who reads further up again has still seen what is below.
    if (view.info.offset || it.top !== null) {
      if (it.upTo === null || it.upTo < numberOf(-view.info.history)) {
        const found = find(it.seen || kept()[it.id]?.marks || []);
        it.upTo = found ? numberOf(found.from + found.ends.findIndex(end => end >= found.at)) : Infinity;
      }
      if (last <= it.upTo) return;
    }
    it.upTo = last;
    it.seen = ends(rows.slice(-MARKS).map(lineOf)).reverse();
  }
  function renumbered(it) { looks = []; it.upTo = null; if (it.mark) Object.assign(it.mark, { said: NaN, lost: it.mark.lost || performance.now() }); }

  /// What this phone remembers: by session, when that was and the names.
  let memory = "{}";
  function kept() {
    try { memory = localStorage.getItem("battle.seen") || "{}"; } catch { /* this visit only */ }
    try { return JSON.parse(memory) || {}; } catch { return {}; }
  }
  /// One leaves it.
  function leave() {
    const it = at;
    if (!it || !it.shown) return;
    glance();
    clearTimeout(watching);
    watching = 0;
    looks = [];
    if (!it.seen || !it.seen.length || !on.token()) return;
    const all = { ...kept(), [it.id]: { time: Date.now(), marks: it.seen } };
    memory = JSON.stringify(Object.fromEntries(Object.entries(all).filter(([, one]) => Date.now() - one.time < AGE).sort(([, a], [, b]) => b.time - a.time).slice(0, SESSIONS)));
    try { localStorage.setItem("battle.seen", memory); } catch { /* this visit only */ }
  }
  addEventListener("pagehide", leave);

  function goTo(line) {
    seek((view.info.history + line) * view.cell.height);
    place();
  }
  function resume(it) {
    const marks = kept()[it.id]?.marks, found = marks && isPlain() && !on.asks() ? find(marks) : null, line = after(found);
    // It may have come while the program was drawing all of it anew for these columns, with some of the new lines or none so far.
    it.tries ||= performance.now() + LATE;
    it.resumes = !!marks && isPlain() && !on.asks() && performance.now() < it.tries;
    if (line === null || line >= Math.floor(resting() / view.cell.height + .01)) return;
    it.resumes = false;
    forget();
    it.mark = { name: found.name, row: numberOf(line), said: saidIn(line), from: -BEFORE, lost: 0, over: false };
    it.still = performance.now();
    since.lastElementChild.textContent = t("New lines from here");
    goTo(line - BEFORE);
    trace();
  }
  /// Finds the place again after its rows were written anew, before that is drawn. `stays`: only the line, as what is in view was
  /// found already. `top`: the row that was the first in view, if that has to be it still. Rows may get the numbers that they had.
  function hold(it, stays, top = null) {
    const { mark } = it;
    if (!mark) return;
    const line = lineOf(mark.row), is = line >= -view.info.history && line < view.rows && saidIn(line) === mark.said;
    if (is && !mark.lost && (top === null || topRow() === top)) return;
    // Until it is found, nothing is measured by its old row.
    const now = performance.now();
    mark.lost ||= now;
    if (view.info.modes.synchronizedOutput) return;
    const to = after(find([mark.name]));
    if (to !== null) {
      Object.assign(mark, { row: numberOf(to), said: saidIn(to), lost: 0 });
      if (!mark.over && !stays) goTo(to + mark.from);
    } else if (now - mark.lost > REDRAWS) {
      forget();
      if (it.still) toEnd();
    }
    trace();
  }
  /// The line goes with its row, in the same frame.
  function trace() {
    const mark = at && at.mark;
    // What is on screen is still the frame before.
    if (!mark || mark.lost && view.info.modes.synchronizedOutput) return;
    const { info, cell } = view, row = mark.row - (view.engine.firstRow() + info.history - info.frame.offset), [above, below] = reading ? beyond : [0, 0];
    if (!mark.lost && !mark.over) mark.from = topRow() - mark.row;
    since.firstElementChild.style.transform = `translateY(${row * cell.height}px)`;
    since.firstElementChild.hidden = !!mark.lost || row < -above || row > view.rows + below;
  }
  /// All of it is read.
  function atEnd() {
    const { mark } = at;
    if (!mark || mark.over || mark.lost) return;
    at.still = 0;
    mark.over = true;
    since.classList.add("goes");
    setTimeout(() => { if (at && at.mark === mark) forget(); }, FADES);
  }
  function forget() {
    if (at) at.mark = null;
    since.firstElementChild.hidden = true;
    since.classList.remove("goes");
    since.lastElementChild.textContent = "";
  }
  function toEnd() { at.top = null; at.still = 0; at.resumes = false; view.scrollToBottom(); place(); settle(); }

  /// The words of the session are still there, and are shown instead. The person can have the terminal tried again.
  function giveUp() {
    if (!at) return;
    const { id } = at;
    show(null);
    on.failed(id);
  }
  // Whatever it is that doesn't come or can't be drawn: with a connection and no terminal after 7 seconds there won't be one. While the Mac has none to the
  // machine of the session either, nothing can come.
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
    if (at && at.id === id) {
      // It wasn't known yet when this was opened.
      if (at.still && performance.now() - at.still < SOON && on.asks()) toEnd();
      return;
    }
    if (at) {
      leave();
      forget();
      clearTimeout(at.timer);
      const old = at;
      if (old.stream && old.whose === 2) say({ cols: 0, rows: 0 });
      at = null;
      if (old.stop) old.stop.abort();
      drop();
    }
    if (reading) on.reading(reading = false);
    small.show(null);
    gliding = false;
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
          paint() {
            if (at && !view.info.modes.synchronizedOutput) drawnTop = view.engine.firstRow() + view.info.history - view.info.frame.offset;
            if (at && !at.draws) place();
            on.painted();
            if (at && at.shown) { if (!at.draws) trace(); small.follow(); watch(); }
          }, failure() { if (at && at.stop) { at.faults++; at.stop.abort(); if (at.faults >= 3) setTimeout(giveUp); } } });
        view.setActive(true);
        view.addLinks(text => [...battleLink.find(text), ...battleLink.pictures(text), ...battleLink.shown(text)].map(it => ({ ...it, activate() {} })));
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
    spare = folds ? 1 : 2;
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
    toEnd();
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
    if (document.hidden) { leave(); clearTimeout(at.timer); fingers = 0; if (at.stop) at.stop.abort(); at.stop = null; at.stream = ""; }
    else if (view && !at.over) { at.wait = 300; at.tries = 0; at.resumes ||= at.shown && !view.info.offset && at.top === null; measure(); run(at, false); }
  });
  addEventListener("online", () => { if (at && view && !at.stream && !at.over && !document.hidden) run(at, true); });

  // ---- Moving, which is the browser's: `#lane` is as high as all the lines, and says where it stands. What it says is only looked at as
  // so many pixels from where it stood before. So lines may come or go at either end meanwhile, and what is in view stays; its own
  // place is put right only once it has come to rest, as that would end the movement.

  /// A program that has the lines itself gets the turns of a wheel. The place for that is so long that no finger comes to its end, and it
  /// begins in the middle again after each.
  const RUN = 100000;
  const turns = () => view.info.modes.mouse !== "none" || view.info.modes.alternateScreen;
  let stood = 0, length = 0, wide = 0, gliding = false, rests = 0, fingers = 0, rolled = 0, turned = 0, wheels = 0, turning = false, point = [0, 0];
  /// Where it ought to stand, and how far it goes.
  function ought() {
    const { history, offset } = view.info, high = view.cell.height, hidden = room().y;
    return turns() ? [RUN + at.now, 2 * RUN + hidden] : [Math.max(0, (history - offset) * high + at.now), history * high + hidden];
  }
  const stretch = to => past.style.setProperty("--past", (length = to) + "px");
  function settle() {
    clearTimeout(rests);
    rests = 0;
    if (fingers || !at || !view || !at.cols || !box.clientWidth) return;
    gliding = false;
    turned = 0;
    const [top, all] = ought(), across = room().x;
    if (all !== length) stretch(all);
    if (across !== wide) past.style.setProperty("--wide", (wide = across) + "px");
    lane.classList.toggle("turns", turns());
    // With nothing to move, the finger would move the page.
    lane.style.touchAction = all >= 1 || across ? "" : "none";
    lane.classList.toggle("rests", all < 1 && !across);
    if (Math.abs(lane.scrollTop - top) >= 1) lane.scrollTop = top;
    if (Math.abs(lane.scrollLeft - at.left) >= 1) lane.scrollLeft = at.left;
    // It may say half a pixel more than there is.
    stood = Math.min(length, lane.scrollTop);
  }
  /// After each change. While lines come, that isn't worth a layout for each: a finger or a wheel puts it right before it moves anything.
  function keep() {
    const [top, all] = ought();
    if (gliding && length - stood < all - top) stretch(stood + all - top);
    if (!rests && (Math.abs(stood - top) >= 1 || length !== all)) rests = setTimeout(settle, 500);
  }
  /// Milliseconds after which nothing goes on by itself any more.
  const CALM = 150;
  function soonSettled() { clearTimeout(rests); rests = setTimeout(settle, CALM); }

  /// Goes to so many pixels below the first line.
  function seek(to) {
    const { history, offset } = view.info, high = view.cell.height;
    to = Math.min(history * high + room().y, Math.max(0, to));
    const up = Math.min(history, Math.max(0, Math.ceil(history - to / high - .001)));
    view.scrollBy(offset - up);
    at.up = up;
    at.top = Math.max(0, to - (history - up) * high);
    if (!up && Math.abs(at.top - resting()) < 1.5) at.top = null;
  }
  lane.addEventListener("scroll", () => {
    // Beyond its ends it only gives way.
    const y = Math.min(length, Math.max(0, lane.scrollTop)), by = y - stood, x = lane.scrollLeft;
    if (!at || !view || !at.shown || !box.clientWidth || Math.abs(by) < 1 && Math.abs(x - at.left) < 1) return;
    stood = y;
    gliding = true;
    rolled = performance.now();
    clearTimeout(holding);
    // The browser says so too, but maybe later than it lets go.
    if (finger && !finger.selects) finger.moved = true;
    tapped = false;
    soonSettled();
    at.still = 0;
    at.resumes = false;
    at.left = x;
    const high = view.cell.height, { history, offset } = view.info;
    if (turns()) {
      const to = at.now + by;
      at.top = Math.min(room().y, Math.max(0, to));
      turned += to - at.top;
      const rows = Math.trunc(turned / high);
      turned -= rows * high;
      if (rows) wheel(-rows);
      if (!offset && Math.abs(at.top - resting()) < 1.5) at.top = null;
    } else {
      const to = (history - offset) * high + at.now + by;
      if (by < 0 && to < EARLY * high && history >= at.history && at.history < ALL) more();
      seek(to);
    }
    place();
  }, { passive: true });
  box.addEventListener("touchstart", event => {
    if (event.touches.length === event.changedTouches.length) { fingers = 0; settle(); }
    fingers = event.touches.length;
  }, { passive: true });
  for (const end of ["touchend", "touchcancel"]) box.addEventListener(end, event => { fingers = event.touches.length; if (!fingers) soonSettled(); }, { passive: true });
  box.addEventListener("wheel", event => { point = [event.clientX, event.clientY]; if (!gliding) settle(); }, { passive: true });

  /// The lines above those that it began with. They are asked for so many rows before one gets there.
  const EARLY = 200;
  function more() {
    at.history = ALL;
    if (at.stop) { at.stop.abort(); at.stop = null; }
    run(at, true);
  }

  async function wheel(rows) {
    wheels = Math.max(-64, Math.min(64, wheels + rows));
    if (turning) return;
    turning = true;
    while (wheels && at) {
      const some = Math.max(-32, Math.min(32, wheels)), { row, col } = view.cellAt(...point);
      wheels -= some;
      try {
        const answer = await on.ask("/api/wheel", { session: at.id, up: some > 0, rows: Math.abs(some), row, col }, { signal: AbortSignal.timeout(5000) });
        if (!answer.ok) wheels = 0;
      } catch { wheels = 0; }
    }
    turning = false;
  }

  /// The name of a picture under a finger, with the lines that say it. A program that breaks its lines itself leaves a name in two,
  /// and which of them belong together only shows by what there is, so the Mac gets each way to read it.
  function nameAt(x, y, find) {
    const it = view.lineAt(x, y);
    return it && nameIn(it, it.at, find);
  }
  /// The name of another file there. Not in an answer that the program waits for, nor a mere word where one writes.
  function fileAt(x, y, row) {
    const it = view.lineAt(x, y), { cursor } = view.info.frame;
    if (!it || on.asks() && /^\s*[\u276f\u203a>]?\s*\d+[.)]\s/.test(it.text)) return null;
    const named = nameIn(it, it.at, battleLink.files), writes = cursor.visible ? !view.info.offset && row === cursor.row : nearCursor(row);
    return named && writes && !battleLink.isFile(named.name) ? null : named;
  }
  /// Rows that one name may take on a phone.
  const MOST_ROWS = 8;
  /// Whether a program may have broken a word between these two lines: the first is full, or what comes next up to where a word may be
  /// broken had no room in it. Some keep a margin on the right, as Claude Code does around what a tool says, and how wide it is
  /// doesn't show. So the end of what looks like a path may go on wherever it stands.
  const roomIn = line => view.cols - 1 - line.cells[line.cells.length - 1] % view.cols;
  function goesOn(line, next) {
    if (!line || !next || !line.text.trim() || !next.text.trim()) return false;
    const room = roomIn(line);
    return room <= 4 || room < /^[^\s/_.-]*[/_.-]?/.exec(next.text.trimStart())[0].length || /\/\S*$|\S{20}$/.test(line.text.trimEnd()) && !battleLink.isPicture(line.text.trim());
  }
  /// The text of the lines before or after `it` that a word may come from or go on in, the nearest first. Any but the last of them is
  /// one word from end to end. `sure`: no letter had room in any that is broken.
  function around(it, down) {
    const all = [];
    all.sure = true;
    // While a program pours it can be gone already.
    for (let own = view.lineOn(it.row); own && all.length < MOST_ROWS;) {
      const other = view.lineOn(down ? own.row + own.rows : own.row - 1);
      if (!(down ? goesOn(own, other) : goesOn(other, own))) break;
      all.sure &&= !roomIn(down ? own : other);
      all.push(down ? other.text.trimStart() : other.text.trimEnd());
      if (/\s/.test(other.text.trim())) break;
      own = other;
    }
    return all;
  }
  function nameIn(it, at, find = battleLink.pictures) {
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
      const text = before + after, found = find(text).find(one => one.start <= before.length && before.length < one.end);
      if (!found || lines.length === MOST_ROWS || lines.some(one => one.before + one.after === text) || text.length > 1300) continue;
      name ||= text.slice(found.start, found.end);
      lines.push({ before, after });
    }
    return lines.length ? { lines, name } : null;
  }

  // ---- Pictures beside their names.

  /// Should the browser not take that file, a press on a name still shows its picture.
  const small = (() => { try { return battleThumbs; } catch { return { begin() {}, show() {}, follow() {}, soon() {}, forget() {}, among: () => [] }; } })();
  small.begin({
    view: () => view, ask: (...all) => on.ask(...all), held: () => fingers > 0 || gliding,
    open: it => on.picture({ ...it, all: small.among() }), newest: it => on.newest(it),
    /// Rows above and below those of the terminal that are drawn too.
    beyond: () => reading ? beyond : [0, 0],
    seen: () => inView(),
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
    at.still = 0;
    at.resumes = false;
    try {
      const seen = Array.from({ length: view.rows }, (_, n) => view.engine.copy([n, 0], [n, view.cols - 1], false).trimEnd());
      const request = [...crypto.getRandomValues(new Uint8Array(16))].map(n => n.toString(16).padStart(2, "0")).join("");
      await on.ask("/api/click", { request, session: at.id, row, col, cols: view.cols, seen }, { signal: AbortSignal.timeout(8000) });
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
    if (named) return on.picture({ ...named, all: small.among() });
    let it = view.linkAt(event.clientX, event.clientY);
    const file = it && it.marked ? null : fileAt(event.clientX, event.clientY, view.cellAt(event.clientX, event.clientY).row);
    if (file) return on.link({ uri: file.name, text: file.name, marked: false, file: true, lines: file.lines });
    // The name of a file has a line below it too, and is no address.
    if (it && !it.marked && !battleLink.find(it.uri).length) it = null;
    const path = it && it.marked && battleLink.place(it.uri);
    if (path && battleLink.isPicture(path)) return on.picture({ lines: [{ before: '"', after: path + '"' }], name: it.text });
    if (path) return on.link({ uri: path, text: it.text, marked: true, file: true });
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

  // ---- Fingers. One that rests on a word selects it, and one that leaves where it came was a press. The rest is the browser's, which says
  // `pointercancel` when it takes a finger to move something.

  /// Milliseconds after which a finger rests.
  const REST = 450;
  let finger = null, holding = 0;
  box.addEventListener("pointerdown", event => {
    tapped = false;
    clearTimeout(holding);
    // Two fingers do nothing, and neither does the one that is left of them.
    if (!event.isPrimary) { finger = null; return; }
    if (event.target.closest("button:not(.thumb)") || event.button) return;
    const end = event.target.dataset.end, isMouse = event.pointerType === "mouse";
    point = [event.clientX, event.clientY];
    // A press that stops the lines, or ends a selection, does only that. That a finger has left may never have been said, so what counts
    // is when they last moved.
    finger = { x: event.clientX, y: event.clientY, time: event.timeStamp, moved: false, still: !(gliding && performance.now() - rolled < CALM) && !on.glides() && !view?.hasSelection, selects: end || (isMouse ? "mouse" : "") };
    if (finger.selects) box.setPointerCapture(event.pointerId);
    else holding = setTimeout(() => {
      if (!finger || !view || !at || !at.shown) return;
      finger.selects = view.selectAt(finger.x, finger.y, "word") ? "to" : "";
      if (!finger.selects) view.clearSelection();
      grips();
    }, REST);
  });
  box.addEventListener("pointermove", event => {
    if (!finger || !event.isPrimary || !finger.moved && Math.hypot(event.clientX - finger.x, event.clientY - finger.y) < 8) return;
    clearTimeout(holding);
    finger.moved = true;
    if (!finger.selects) return;
    if (finger.selects === "mouse") { view.selectAt(finger.x, finger.y, "cell"); finger.selects = "to"; }
    finger.selects = view.moveSelection(finger.selects, event.clientX, event.clientY);
    grips();
  });
  // What selects moves nothing, and neither do two fingers.
  box.addEventListener("touchmove", event => { if ((finger && finger.selects || event.touches.length > 1) && event.cancelable) event.preventDefault(); }, { passive: false });
  for (const end of ["pointerup", "pointercancel"]) box.addEventListener(end, event => {
    const it = finger;
    if (!event.isPrimary) return;
    clearTimeout(holding);
    finger = null;
    if (!it || end !== "pointerup" || it.moved) return;
    brief = event.timeStamp - it.time < REST;
    tapped = it.still && (!it.selects || it.selects === "mouse");
    if (!it.selects || it.selects === "mouse") drop();
  });
  box.addEventListener("contextmenu", event => event.preventDefault());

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
    const before = view.cell, across = (x - SIDE + at.left) / before.width, along = view.info.history - view.info.offset + (y + (at.now || 0)) / before.height;
    // A canvas has a largest size, on an iPhone 16 million pixels.
    const fits = at.fits || view.settings.fontSize, most = Math.sqrt(15e6 / (view.screen.width * view.screen.height)) * view.settings.fontSize / fits;
    at.zoom = Math.max(1, Math.min(at.zoom * 1.25 ** step, LARGEST / fits, most));
    view.setFont({ fontSize: fits * at.zoom });
    at.left = across * view.cell.width + SIDE - x;
    if (at.zoom === 1 && !view.info.offset) at.top = null; else seek(along * view.cell.height - y);
    place();
    settle();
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
      const { row, col } = it[end], { width, height } = view.cell, [x, y] = placed;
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
  // With a mouse one copies as anywhere. The field that has the keys has nothing selected.
  document.addEventListener("copy", event => {
    if (!view || !at || !view.selected || !getSelection().isCollapsed || !event.clipboardData) return;
    const from = document.activeElement;
    if (from && "selectionStart" in from && from.selectionStart !== from.selectionEnd) return;
    event.preventDefault();
    event.clipboardData.setData("text/plain", view.selectedText().replace(/[ \t]+$/gm, ""));
    on.copied(true);
  });
  $("latest").addEventListener("click", () => { if (at && view) toEnd(); });

  const letters = text => (text.match(/[\p{L}\p{N}]+/gu) || []).join("").replace(/\d+/g, "0");
  return {
    begin(all) { on = { ...on, ...all }; },
    isSelected: () => !!(view && at && view.selected),
    /// Whether this browser can show one.
    can: () => !broken,
    show, used, toggle, letterSize, layout: resized,
    isOwn, lends: () => !!at && at.lends, isOver: id => !!at && at.id === id && at.over,
    /// The number of the row above which everything has to be seen, or `null`.
    edge(row) { if (at && at.edge !== row) { at.edge = row; at.top = null; place(); } },
    /// To its last lines, as it is only to be looked at below a conversation.
    toEnd() { if (at && view && at.shown) toEnd(); },
    /// Whether it has ever been drawn, and stays though nothing comes any more.
    isShown: () => !!at && at.shown,
    /// Whether it is this one that is drawn, of whatever age.
    shows: id => !!at && at.id === id && !!at.shown,
    /// Now is a good time to try, sooner than it would by itself.
    wake() { if (at && !at.stream && !at.over && at.timer) { if (at.stop) at.stop.abort(); at.wait = 300; run(at, true); } },
    /// Whether there is anything on it yet.
    isWritten: () => !!at && !!view && at.shown && !!letters(view.engine.copy([0, 0], [view.rows - 1, view.cols - 1], false)),
    /// What is on it, line by line.
    lines: () => !at || !view || !at.shown ? [] : Array.from({ length: view.rows }, (_, n) => view.engine.copy([n, 0], [n, view.cols - 1], false)),
    /// What the keyboard of the phone is still making, where the program will write it. `sent` stays until the program has drawn it.
    compose(text, sent) { if (view) view.compose(text, sent); },
    /// How far down the row of the cursor is on the page.
    cursorAt: () => at && view && at.shown ? layout() ?? view.screen.getBoundingClientRect().top + view.info.frame.cursor.row * view.cell.height : 0,
    marksPastes: () => !!(at && view && at.shown && view.info.modes.bracketedPaste),
    /// Whether these are the words on it, but for what counts by itself.
    agrees(text) { return !!at && at.shown && letters(view.engine.copy([0, 0], [view.rows - 1, view.cols - 1], false)) === letters(text); },
    /// For tests.
    get view() { return view; },
    get state() { return at; },
  };
})();
