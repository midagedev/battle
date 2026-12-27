"use strict";
// Small pictures beside the names of pictures in the terminal, for who can't open a file by its name on a phone. They lie over cells
// that have nothing in them and never over a letter: the rows and columns are the program's, and it hears nothing of this. term.js
// says what is in view; the Mac says which names are pictures, and decides which of those it opens without being asked by a person.
//
// What a program writes comes before everything here. A picture leaves in the same frame in which something is written under it, and
// it comes only once its place has been left alone for a moment. Nothing runs while nothing is drawn.

const battleThumbs = (() => {
  const layer = document.getElementById("thumbs"), ko = /^ko(-|$)/i.test(navigator.language || "");
  /// A place has to be left alone for QUIET before a picture comes there. Names that are there still are asked for again after AGAIN,
  /// as a program may have written another file by the same name, and only if something was drawn since.
  const QUIET = 300, AGAIN = 5000;
  const MOST = 4, NAMES = 16, AT_ONCE = 2;
  /// What the page keeps of files that it has: a few dozen KB each.
  const FILES = 24, BYTES = 3 << 20;
  /// Rows of a picture, and pixels that a finger needs. With letters so small that it takes more rows, it gets them.
  const LOW = 3, HIGH = 6, FINGER = 44, EDGE = 2, WIDEST = 220;
  /// The columns that a row had letters in lately count as if they still had: a line that counts seconds would push one around.
  const LATELY = 2000;

  let on = null, id = "", all = [], newest = null;
  let timer = 0, due = 0, painted = 0, moved = 0, top = 0, offset = 0, cell = "";
  /// By the mark that the Mac gives a file: `{ url, width, height, bytes }`, or that it is on its way, or that it is none.
  const files = new Map();
  /// The mark for each name in view, or "" for what is no picture.
  let marks = new Map(), stale = false, asked = 0, asking = false, coming = 0, tired = 0;
  let first = new Map(), reach = new Map();

  const row0 = () => { const { engine, info } = on.view(); return engine.firstRow() + info.history - info.frame.offset; };

  // ---- What is written there.

  /// Which cells of a row have nothing in them and nothing behind them, and so nothing to cover.
  function blanks(row) {
    const { engine, info } = on.view(), at = row - top, out = new Uint8Array(info.cols);
    const it = at >= 0 && at < info.rows ? engine.row(at) : engine.read(at - info.frame.offset);
    if (!it) return out;
    const { cells, runs } = it, BEHIND = 16 | 8 | 32 | 128 | 256 | 512 | 1024 | 4096;
    out.fill(1);
    for (let col = 0; col < cells.length && col < out.length; col++) if (cells[col] !== 32 && cells[col] !== 0) out[col] = 0;
    for (let n = 0, col = 0; n < runs.length; n += 5) {
      const end = Math.min(runs[n], out.length);
      if (runs[n + 2] || runs[n + 4] & BEHIND) out.fill(0, col, end);
      col = end;
    }
    const { cursor } = info.frame;
    if (cursor.visible && !info.frame.offset && cursor.row === at) out.fill(0);
    return out;
  }
  /// Those that programs drew there themselves.
  function drawn() {
    const [above, below] = on.beyond();
    return on.view().engine.pictures(above, below).map(it => ({ row: top + it.row, col: it.col, rows: it.rows, cols: it.cols }));
  }
  function isFree(it, others = drawn()) {
    if (others.some(one => one.row < it.row + it.rows && it.row < one.row + one.rows && one.col < it.col + it.cols && it.col < one.col + one.cols)) return false;
    for (let row = it.row; row < it.row + it.rows; row++) {
      const free = blanks(row);
      if (it.col + it.cols > free.length) return false;
      for (let col = it.col; col < it.col + it.cols; col++) if (!free[col]) return false;
    }
    return true;
  }

  const read = (row, from, to) => { const line = row - top - on.view().info.frame.offset; return on.view().engine.copy([line, from], [line, to], false); };

  /// The names of pictures in these rows of the view, from the top.
  function names([from, to]) {
    const view = on.view(), out = [];
    for (let row = from; row < to;) {
      const line = view.lineOn(row);
      if (!line) { row++; continue; }
      for (const [start, end] of on.names(line)) {
        const named = on.named(line, start);
        if (!named) continue;
        const [a, b] = [line.cells[start], line.cells[Math.min(end, line.cells.length) - 1]], cols = view.cols, last = line.row + Math.floor(b / cols), begins = Math.floor(a / cols) === Math.floor(b / cols) ? a % cols : 0;
        if (last < from || last >= to) continue;
        out.push({ ...named, id: JSON.stringify(named.lines), first: top + line.row + Math.floor(a / cols), row: top + last, col: begins, end: b % cols + 1, said: read(top + last, begins, b % cols) });
      }
      row = Math.max(row, line.row + line.rows - 1) + 1;
    }
    return out;
  }

  // ---- Where there is room.

  /// Cells for each of `them`, as far as there are any: over the right end of the rows of its name, or right below or above. All get
  /// lower if that makes room for more of them.
  function arrange(them, range) {
    const rows = new Map(), others = [...drawn(), ...all.filter(it => !it.off).map(it => it.at)];
    let best = null, late = false;
    const row = n => {
      if (!rows.has(n)) {
        const free = blanks(n), had = reach.get(n);
        if (had && had.end > free.lastIndexOf(0) + 1) { free.fill(0, 0, had.end); late = true; }
        for (const it of others) if (n >= it.row && n < it.row + it.rows) free.fill(0, Math.max(0, it.col - 1), it.col + it.cols);
        rows.set(n, free);
      }
      return rows.get(n);
    };
    for (const most of [HIGH, 4, LOW]) {
      const taken = [], places = them.map(it => { const at = place(it, most, range, n => row(n), taken); if (at) taken.push(at); return at; });
      if (!best || places.filter(Boolean).length > best.filter(Boolean).length) best = places;
      if (places.every(Boolean)) break;
    }
    return { places: best || [], late };
  }

  function place(it, most, [from, to], row, taken) {
    const view = on.view(), { width, height } = view.cell, file = files.get(it.mark), { cols } = view, { cursor } = view.info.frame;
    const low = Math.max(LOW, Math.ceil((FINGER + 2 * EDGE) / height)), high = Math.max(low, Math.floor(most * Math.max(16, Math.min(height, 20)) / height));
    /// Free cells to the left of `end`.
    const free = (n, end) => {
      const cells = row(n);
      let col = end;
      while (col > 0 && cells[col - 1] && !taken.some(one => n >= one.row && n < one.row + one.rows && col - 1 >= one.col - 1 && col - 1 < one.col + one.cols)) col--;
      return end - col;
    };
    // To the right end of the terminal, and to whatever stands to the right of the name, as in a frame.
    const ends = new Set([cols]);
    for (let col = it.end + 1; col < cols; col++) if (free(it.row, col) && !free(it.row, col + 1)) ends.add(col - 1);
    let best = null, most_ = 0;
    for (let rows = low; rows <= high; rows++) for (let start = it.first - rows; start <= it.row + 1; start++) {
      if (start < top + from || start + rows > top + to) continue;
      const over = start <= it.row && start + rows > it.first, below = start > it.row;
      // Where the next output goes is no place to stay.
      const next = cursor.visible && !view.info.frame.offset && start + rows > top + cursor.row;
      for (const end of over ? ends : [cols]) {
        let room = end;
        for (let n = start; n < start + rows && room; n++) room = Math.min(room, free(n, end));
        const wide = (room - 1) * width - 2 * EDGE, tall = rows * height - 2 * EDGE;
        if (wide < FINGER) continue;
        const by = Math.min(1, tall / file.height, Math.min(wide, WIDEST, cols * width * .6) / file.width), w = Math.max(1, Math.round(file.width * by)), h = Math.max(1, Math.round(file.height * by));
        if (by < 1 && h < FINGER && !(w >= 2 * FINGER && h >= FINGER / 2)) continue;
        const worth = w * h * (over ? 1 : below ? .7 : .6) * (next ? .2 : 1) * (1 - .02 * Math.abs(start - it.row));
        if (worth <= most_ * 1.001) continue;
        most_ = worth;
        const across = Math.ceil((Math.max(FINGER, w) + 2 * EDGE) / width - .01);
        best = { row: start, rows, col: end - across, cols: across, width: w, height: h, up: !over && !below };
      }
    }
    return best;
  }

  // ---- What is there.

  function put(it) {
    const { width, height } = on.view().cell, { at, box } = it;
    box.style.transform = `translate(${at.col * width}px, ${(at.row - top) * height}px)`;
  }
  function add(name, at, quietly) {
    const file = files.get(name.mark), { width, height } = on.view().cell, box = document.createElement("button"), image = document.createElement("img");
    const it = { ...name, at, box, off: 0 };
    box.type = "button";
    box.className = quietly ? "thumb" : "thumb comes";
    box.setAttribute("aria-label", (ko ? "그림 " : "Picture ") + name.name);
    image.alt = "";
    image.draggable = false;
    image.src = file.url;
    Object.assign(image.style, { width: at.width + "px", height: at.height + "px", [at.up ? "bottom" : "top"]: EDGE + "px" });
    Object.assign(box.style, { width: at.cols * width + "px", height: at.rows * height + "px" });
    box.append(image);
    it.open = () => on.open({ lines: it.lines, name: it.name });
    box.battle = it;
    all.push(it);
    put(it);
    layer.append(box);
  }
  function drop(it) { it.box.remove(); all = all.filter(one => one !== it); }
  function setNewest(it) {
    if ((newest && newest.mark) === (it && it.mark)) return;
    newest = it && { ...it, url: files.get(it.mark).url, open: () => on.open({ lines: it.lines, name: it.name }) };
    on.newest(newest);
  }

  /// After each frame of the terminal: they go with their rows, and what has something else under it now is gone in this frame.
  function follow() {
    if (!id || !on.view()) return;
    const view = on.view(), { info } = view;
    painted = performance.now();
    stale = true;
    // A program is in the middle of drawing, and the frame before is still on screen.
    if (info.modes.synchronizedOutput && all.length) return soon();
    const now = row0(), size = view.cell.width + " " + view.cell.height;
    if (info.frame.offset !== offset && now !== top) moved = painted;
    offset = info.frame.offset;
    top = now;
    if (size !== cell) { cell = size; for (const it of [...all]) drop(it); }
    if (all.length) {
      let found = null;
      const others = drawn();
      for (const it of all) {
        if (read(it.row, it.col, it.end - 1) !== it.said) {
          // The program drew it all anew, or has moved its lines: the name may be in another row now.
          found ||= names(on.seen());
          const to = found.findLast(one => one.name === it.name && one.col === it.col);
          if (to) { it.at.row += to.row - it.row; Object.assign(it, { row: to.row, first: to.first }); }
          hide(it, !to || !isFree(it.at, others));
        } else hide(it, !isFree(it.at, others));
        put(it);
      }
    }
    soon();
  }
  function hide(it, is) {
    if (is === !!it.off) return;
    it.off = is ? painted : 0;
    it.box.hidden = is;
    // It has been seen: back in its place it doesn't come anew.
    it.box.classList.remove("comes");
  }

  /// Looks again in a moment, or sooner if that was wanted already.
  function soon(wait = QUIET) {
    const now = performance.now();
    if (!id || timer && due <= now + wait) return;
    clearTimeout(timer);
    due = now + wait;
    timer = setTimeout(look, wait);
  }

  function look() {
    timer = 0;
    const view = on.view(), now = performance.now();
    if (!id || !view || document.hidden) return;
    const quiet = now - painted >= QUIET - 20;
    // Whoever moves the lines gets what is there, and the rest once they stand still.
    if (on.held() || now - moved < QUIET - 20) return soon();
    // Something was written that is in no frame yet: rows would be taken for others. That frame comes, and looks through them.
    if (row0() !== top || all.some(it => !it.off && read(it.row, it.col, it.end - 1) !== it.said)) return soon(50);
    if (!quiet) soon();
    const range = on.seen(), found = names(range).slice(-NAMES).reverse();
    if (!found.length && !all.length) { reach.clear(); first.clear(); lose(quiet, now); return; }

    const unknown = found.some(it => !marks.has(it.id));
    if (found.length && !asking && (unknown || stale)) {
      const wait = Math.max(tired, unknown ? 0 : asked + AGAIN) - now;
      if (wait <= 0) ask(found); else soon(wait);
    }

    // The last ones that were said, each at the last place where it was.
    const wanted = [];
    for (const it of found) {
      // Until the Mac has said so of the new words around it, it is what it was.
      const mark = marks.get(it.id) ?? all.find(one => one.name === it.name)?.mark ?? (newest && newest.name === it.name ? newest.mark : "");
      if (!mark || wanted.some(one => one.mark === mark)) continue;
      wanted.push({ ...it, mark });
      if (wanted.length === MOST) break;
    }
    for (const it of wanted) if (!files.has(it.mark)) get(it);
    const ready = wanted.filter(it => files.get(it.mark)?.url);

    // Those that stay, stay where they are.
    const gone = [], swapped = new Set();
    for (const it of [...all]) {
      const same = wanted.find(one => one.name === it.name && one.row === it.row && one.col === it.col), newer = same && same.mark !== it.mark;
      const covered = it.off && (quiet || now - it.off >= QUIET);
      // Its name has just left the view at the top, and it is still in it.
      const leaves = !same && !it.off && it.row < top + range[0] && it.at.row + it.at.rows > top + range[0] && !wanted.some(one => one.mark === it.mark);
      if (same && !newer) Object.assign(it, { lines: same.lines, id: same.id });
      if (it.off ? !covered : leaves || same && (!newer || !files.get(same.mark)?.url)) continue;
      if (newer) swapped.add(same.mark);
      gone.push(it);
    }
    const kept = all.filter(it => !gone.includes(it)), fresh = ready.filter(it => !kept.some(one => one.mark === it.mark || one.name === it.name));
    for (const it of gone) drop(it);

    note(range, now);
    const { places, late } = arrange(fresh, range), before = first;
    first = new Map();
    let waits = false;
    /// It is wanted there for a while already.
    const settled = (it, at) => {
      // Seen from its name, as a program that draws all anew may give every line another number.
      const what = [it.mark, at && [at.row - it.row, at.col, at.rows]].join();
      first.set(what, before.get(what) ?? now);
      const is = quiet || swapped.has(it.mark) || now - first.get(what) >= QUIET - 20;
      waits ||= !is;
      return is;
    };
    fresh.forEach((it, n) => { if (places[n] && settled(it, places[n])) add(it, places[n], swapped.has(it.mark)); });
    // The last one of all is always somewhere: with no room beside its name, among the keys.
    const last = fresh.findIndex(it => it.mark === wanted[0]?.mark), homeless = last >= 0 && !places[last] ? fresh[last] : null;
    if (!homeless) lose(quiet || !!newest && all.some(it => it.mark === newest.mark), now);
    else { if (newest) newest.lost = 0; if (settled(homeless, null)) setNewest(homeless); }
    if (waits) soon();
    if (late && places.includes(null)) soon(LATELY);
    trim();
  }

  /// The one among the keys goes once it isn't meant any more, and not for a frame that is half drawn.
  function lose(surely, now) {
    if (!newest) return;
    newest.lost ||= now;
    if (surely || now - newest.lost >= QUIET) setNewest(null); else soon();
  }

  /// How far the letters of each row reach, and lately did.
  function note([from, to], now) {
    const was = reach;
    reach = new Map();
    for (let n = top + from; n < top + to; n++) {
      const end = blanks(n).lastIndexOf(0) + 1, had = was.get(n);
      reach.set(n, had && had.end > end && now - had.time < LATELY ? had : { end, time: now });
    }
  }

  // ---- From the Mac.

  const post = (path, body) => fetch(path, { method: "POST", cache: "no-store", credentials: "omit", redirect: "error", signal: AbortSignal.timeout(30000),
    headers: { ...on.headers(), "Content-Type": "application/json" }, body: JSON.stringify({ session: id, ...body }) });

  async function ask(found) {
    const mine = id;
    asking = true;
    stale = false;
    asked = performance.now();
    try {
      const answer = await post("/api/thumbs", { names: found.map(it => it.lines) });
      if (!answer.ok) throw new Error("status " + answer.status);
      const { pictures } = await answer.json();
      if (mine === id) marks = new Map(found.map((it, n) => [it.id, pictures[n] || ""]));
    } catch { tired = performance.now() + AGAIN; }
    asking = false;
    soon(0);
  }
  /// Nobody waits for one, so if it doesn't come nothing is said. A press says why.
  async function get({ mark, lines }) {
    if (coming >= AT_ONCE || performance.now() < tired) return;
    coming++;
    files.set(mark, {});
    let url = "";
    try {
      const answer = await post("/api/picture", { lines, small: true });
      if (answer.status !== 404) {
        if (!answer.ok) throw new Error("status " + answer.status);
        const bytes = await answer.blob(), image = new Image();
        image.src = url = URL.createObjectURL(bytes);
        await image.decode();
        if (files.has(mark)) files.set(mark, { url, width: image.naturalWidth, height: image.naturalHeight, bytes: bytes.size }); else URL.revokeObjectURL(url);
      }
    } catch {
      URL.revokeObjectURL(url);
      files.delete(mark);
      tired = performance.now() + AGAIN;
    }
    coming--;
    soon(0);
  }
  function trim() {
    let bytes = [...files.values()].reduce((n, it) => n + (it.bytes || 0), 0);
    for (const [mark, it] of files) {
      if (files.size <= FILES && bytes <= BYTES) return;
      if (!it.url || newest && newest.mark === mark || all.some(one => one.mark === mark)) continue;
      bytes -= it.bytes;
      URL.revokeObjectURL(it.url);
      files.delete(mark);
    }
  }

  // ---- What term.js calls.

  function show(session) {
    // A name on another machine isn't one of a file on the Mac.
    id = session && !session.includes("/") ? session : "";
    clearTimeout(timer);
    timer = moved = asked = tired = 0;
    for (const it of [...all]) drop(it);
    marks = new Map();
    first = new Map();
    reach = new Map();
    if (on) setNewest(null);
  }
  /// For a device that is somebody else's.
  function forget() {
    show("");
    for (const { url } of files.values()) if (url) URL.revokeObjectURL(url);
    files.clear();
  }

  /// All that are named in view, also those that have no place for a small one.
  function among() {
    const out = [];
    for (const { id, name, lines } of on.view() ? names(on.seen()) : []) if (marks.get(id) && !out.some(one => one.name === name)) out.push({ name, lines });
    return out;
  }

  return { among, begin(it) { on = it; }, show, follow, soon, forget, get all() { return all; }, get newest() { return newest; }, get kept() { return files; }, isFree };
})();
