"use strict";
// A file of the Mac's over the whole page: what plays, a page, or a text. It comes when a person has pressed its name, and goes the ways
// a picture goes: by its button, by a pull down, or by the way back. A text comes in pieces, as far as one reads.

const battleFile = (() => {
  const $ = id => document.getElementById(id), box = $("file"), body = $("file-is"), other = $("file-other"), end = $("file-end"), save = $("file-save");
  /// About twenty screens of a phone, and a third of it on the way. Of the pieces that are out of sight this many keep their words.
  const PIECE = 64 << 10, KEPT = 4;
  const element = (tag, name, text) => { const it = document.createElement(tag); if (name) it.className = name; if (text !== undefined) it.textContent = text; return it; };
  let at = null;

  // ---- In and out.

  /// `about` is what the Mac says of the file, `post` asks it for more, and `again` for another ticket.
  function show(about, post, again) {
    hide();
    at = { about, post, again, pieces: [] };
    $("file-name").textContent = about.name;
    other.hidden = about.is !== "html";
    end.hidden = true;
    save.hidden = about.is !== "video" && about.is !== "sound";
    saves("");
    box.hidden = false;
    history.pushState({ picture: true }, "");
    if (document.activeElement) document.activeElement.blur();
    if (about.is === "text" || about.line) text(); else if (about.is === "html") page(); else plays();
  }
  function empty() {
    if (at.watch) at.watch.disconnect();
    for (const it of body.querySelectorAll("video, audio")) { it.pause(); it.removeAttribute("src"); it.load(); }
    body.replaceChildren();
    if (window.Highlight) for (const name of ["note", "text", "number", "word", "line"]) CSS.highlights.delete("file-" + name);
    at.pieces = [];
    at.turn = {};
  }
  function hide() {
    if (!at) return;
    empty();
    if (at.stop) at.stop.abort();
    at.post({ ticket: at.about.ticket, close: true }, true).catch(() => {});
    at = null;
    box.hidden = true;
  }
  function close() {
    const mine = !!(history.state && history.state.picture);
    hide();
    // A page may have gone somewhere within itself, and each of its steps is one of the way back.
    if (mine) history.back();
    let left = 8;
    const further = () => { if (!at && left-- && history.state && history.state.picture) { history.back(); setTimeout(further, 60); } };
    setTimeout(further, 150);
  }
  addEventListener("popstate", hide);
  addEventListener("pagehide", event => { if (!event.persisted) hide(); });
  addEventListener("keydown", event => { if (event.key === "Escape" && at) { event.stopImmediatePropagation(); close(); } }, true);
  $("file-close").addEventListener("click", close);
  let from = null;
  box.addEventListener("touchstart", event => {
    const one = event.touches.length === 1 && !(body.contains(event.target) && body.scrollTop > 0);
    from = one ? [event.touches[0].clientX, event.touches[0].clientY] : null;
  }, { passive: true });
  box.addEventListener("touchend", event => {
    if (!from || event.touches.length) return;
    const { clientX, clientY } = event.changedTouches[0], down = clientY - from[1];
    if (down > 90 && Math.abs(clientX - from[0]) < down / 2) close();
    from = null;
  }, { passive: true });

  /// Something to be read in the place of what isn't there, and maybe something to do about it.
  function said(words, act, run) {
    const it = element("p", "note", words);
    if (act) { const button = element("button", "plain", act); button.type = "button"; button.addEventListener("click", () => { it.remove(); run(); }); it.append(button); }
    body.append(it);
    return it;
  }

  // ---- What plays, by the browser's own player.

  const address = () => "/file/" + at.about.ticket + "/";
  function plays() {
    const mine = at, it = element(at.about.is === "sound" ? "audio" : "video");
    Object.assign(it, { controls: true, playsInline: true, preload: "metadata", src: address() });
    let tried = 0;
    it.addEventListener("timeupdate", () => { if (!it.error) tried = 0; });
    // The ticket is worth nothing after a long pause, nor is a connection after the phone was put away.
    it.addEventListener("error", async () => {
      if (at !== mine || !it.getAttribute("src")) return;
      const time = it.currentTime, played = !it.paused;
      if (it.readyState || time || !it.error || it.error.code !== 4) {
        if (!tried++) try {
          const about = await mine.again();
          if (at !== mine) return;
          mine.about = about;
          it.src = address();
          it.currentTime = time;
          if (played) it.play().catch(() => {});
          return;
        } catch { /* said below */ }
        if (at === mine) { it.remove(); said(t("It stopped coming.", "더 오지 않습니다."), t("Try again", "다시"), plays); }
        return;
      }
      it.remove();
      said(t("This browser can't play it.", "이 브라우저가 틀 수 없는 형식입니다."));
    });
    body.className = "plays";
    body.append(it);
  }

  // ---- To keep it on the phone. On an iPhone only the sheet that shares a file leads to Photos, and it takes the whole file from here.
  // Elsewhere, and if it is too long to be held by a page, the browser loads it by itself.

  const HELD = 200 << 20, STEP = 8 << 20;
  function saves(text, isReady) { save.textContent = text || t("Save", "저장"); save.classList.toggle("ready", !!isReady); }
  /// Nothing may be waited for before `share`: it only opens for a finger that was there just now.
  function share(mine) {
    navigator.share({ files: [mine.kept] }).then(() => { if (at === mine) saves(""); }, error => {
      if (at !== mine) return;
      // To put the sheet away is no mistake.
      if (error.name === "AbortError") { mine.isTold = false; saves(""); }
      else if (error.name === "NotAllowedError" && !mine.isTold) { mine.isTold = true; saves(t("Save now", "지금 저장"), true); }
      else unsaved();
    });
  }
  function unsaved() {
    saves("");
    for (const it of body.querySelectorAll(".unsaved")) it.remove();
    said(t("It couldn't be saved.", "저장하지 못했습니다.")).classList.add("unsaved");
  }
  save.addEventListener("click", async () => {
    const mine = at;
    if (!mine || mine.stop) return;
    for (const it of body.querySelectorAll(".unsaved")) it.remove();
    if (mine.kept) { share(mine); return; }
    const stop = mine.stop = new AbortController();
    try {
      // A ticket of its own: that of the player ends with the viewer, and a long one is still on its way then.
      const about = await mine.again(), from = "/file/" + about.ticket + "/";
      if (at !== mine) return;
      if (!("standalone" in navigator && navigator.maxTouchPoints > 0 && navigator.canShare && navigator.canShare({ files: [new File([""], about.name, { type: "video/mp4" })] })) || about.size > HELD) {
        const link = element("a");
        Object.assign(link, { href: from + "?save", download: about.name });
        document.body.append(link);
        link.click();
        link.remove();
        return;
      }
      const answer = await fetch(from, { cache: "no-store", credentials: "omit", redirect: "error", signal: stop.signal });
      if (!answer.ok) throw new Error("status " + answer.status);
      const parts = [], reader = answer.body.getReader();
      let some = [], held = 0, came = 0;
      for (;;) {
        const { value, done } = await reader.read();
        if (value) { some.push(value); held += value.length; came += value.length; }
        // The browser keeps a blob where it likes, and an array in the page's memory.
        if (done || held > STEP) { parts.push(new Blob(some)); some = []; held = 0; }
        if (done) break;
        if (at === mine) saves(Math.floor(came / about.size * 100) + "%");
      }
      if (at !== mine) return;
      if (came !== about.size) throw new Error("short");
      mine.post({ ticket: about.ticket, close: true }).catch(() => {});
      mine.kept = new File(parts, about.name, { type: answer.headers.get("Content-Type") || "" });
      share(mine);
    } catch { if (at === mine) unsaved(); }
    finally { mine.stop = null; }
  });

  // ---- A page of an agent's. It has an origin of its own, and whatever it does stays in there: `policy` in file.rt.

  function page() {
    const it = element("iframe");
    // Before it goes anywhere.
    it.setAttribute("sandbox", "allow-scripts");
    it.title = at.about.name;
    it.referrerPolicy = "no-referrer";
    it.src = address();
    body.className = "page";
    body.append(it);
    end.hidden = true;
    other.textContent = t("Source", "소스");
  }
  other.addEventListener("click", () => {
    const isPage = body.className === "page";
    empty();
    if (isPage) text(); else page();
  });

  // ---- Text. Each piece ends with a line. One far out of sight gives its words back and keeps its height, so nothing moves and a log of
  // any length takes no more than a short one.

  const ending = name => (/\.([a-z0-9]+)$/i.exec(name) || ["", name])[1].toLowerCase();
  /// These are read and not written by the column, so their lines are broken. What else there is has numbers.
  const PROSE = /^(txt|text|md|markdown|mdx|rst|adoc|log|csv|tsv|srt|vtt|out|err|jsonl)$/;
  const HASH = /^(py|sh|bash|zsh|fish|rb|pl|r|toml|ya?ml|conf|cfg|ini|nix|cmake|tf|makefile|dockerfile|gitignore)$/, DASH = /^(sql|lua|hs)$/, MARKS = /^(html?|svg|xml|plist|vue|svelte)$/;
  const WORDS = "abstract|and|as|async|await|break|case|catch|class|const|continue|def|default|defer|delete|do|elif|else|end|enum|except|export|extends|extern|false|final|finally|fn|for|from|func|function|" +
    "go|guard|if|impl|implements|import|in|include|interface|is|lambda|let|loop|match|mod|module|move|mut|new|nil|none|not|null|or|package|pass|private|protected|protocol|pub|public|raise|ref|return|select|self|" +
    "static|struct|super|switch|then|this|throw|trait|true|try|type|typedef|typeof|union|unsafe|use|using|val|var|void|where|while|with|yield";
  function grammar(kind) {
    const note = HASH.test(kind) ? "#.*" : DASH.test(kind) ? "--.*|/\\*[^]*?\\*/" : MARKS.test(kind) ? "<!--[^]*?-->" : "//.*|/\\*[^]*?\\*/";
    // An apostrophe in Rust also begins a lifetime.
    const quoted = /^r[st]$/.test(kind) ? "'(?:\\\\[^']{1,9}|[^'\\\\\\n])'" : "'(?:\\\\.|[^'\\\\\\n])*'|`(?:\\\\.|[^`\\\\])*`";
    return new RegExp(`(${note})|("(?:\\\\.|[^"\\\\\\n])*"|${quoted})|\\b(\\d[\\w.]*)|\\b(${WORDS})\\b`, "g" + (DASH.test(kind) ? "i" : ""));
  }
  const ESCAPES = /\x1b(?:\[[0-?]*[ -\/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|[@-Z\\^_])/g;
  const lines = text => { let n = 0; for (let i = text.indexOf("\n"); i >= 0; i = text.indexOf("\n", i + 1)) n++; return n; };

  /// The text between two places, without a line that is only half there: `first` and `last` say at which end there may be one.
  async function read(from, to, first, last) {
    const mine = at, turn = at.turn, answer = await at.post({ ticket: at.about.ticket, from, to });
    let bytes = new Uint8Array(await answer.arrayBuffer());
    if (at !== mine || at.turn !== turn) return null;
    at.about.size = +answer.headers.get("File-Size");
    const isMiddle = n => (bytes[n] & 0xc0) === 0x80;
    if (first && from > 0) {
      let n = bytes.indexOf(10) + 1;
      if (!n || n === bytes.length) for (n = 0; n < 4 && isMiddle(n);) n++;
      bytes = bytes.subarray(n);
      from += n;
    }
    if (last && from + bytes.length < at.about.size) {
      let n = bytes.lastIndexOf(10) + 1;
      // A line longer than a piece is broken, but no letter.
      if (!n) for (n = bytes.length; n > bytes.length - 4 && isMiddle(n);) n--;
      if (n > 0) bytes = bytes.subarray(0, n);
    }
    return { from, to: from + bytes.length, text: new TextDecoder().decode(bytes) };
  }

  function fill(piece, text) {
    const clean = text.replace(ESCAPES, "").replace(/\r\n?/g, "\n"), words = element("pre", "", clean);
    piece.box.replaceChildren();
    if (piece.line) piece.box.append(element("pre", "numbers", Array.from({ length: lines(clean) + (clean.endsWith("\n") ? 0 : 1) }, (_, n) => piece.line + n).join("\n")));
    if (piece.line) piece.box.firstChild.setAttribute("aria-hidden", "true");
    // One long line that isn't broken is hundreds of thousands of points wide, and with colours in it Safari on an iPhone never comes back.
    const isLong = clean.split("\n").some(it => it.length > 2000);
    if (isLong) body.classList.add("wraps");
    piece.box.append(words);
    piece.box.style.height = "";
    piece.words = words.firstChild;
    if (!isLong) colour(piece, clean);
  }
  /// The browser paints ranges, so that no word needs an element. One that can't has plain text.
  function colour(piece, text) {
    if (!window.Highlight || !at.grammar || !piece.words) return;
    const words = piece.words, all = text.matchAll(at.grammar);
    piece.ranges = [];
    // A few at a time, as Safari takes long over many, and a finger waits for it.
    const some = () => {
      if (piece.words !== words || !at) return;
      for (let n = 0; n < 500; n++) {
        const { value: it, done } = all.next();
        if (done) return;
        const name = "file-" + (it[1] ? "note" : it[2] ? "text" : it[3] ? "number" : "word");
        const range = new StaticRange({ startContainer: piece.words, startOffset: it.index, endContainer: piece.words, endOffset: it.index + it[0].length });
        if (!CSS.highlights.has(name)) CSS.highlights.set(name, new Highlight());
        CSS.highlights.get(name).add(range);
        piece.ranges.push([name, range]);
      }
      setTimeout(some, 16);
    };
    some();
  }
  function drop(piece) {
    piece.box.style.height = piece.box.offsetHeight + "px";
    piece.box.replaceChildren();
    piece.words = null;
    for (const [name, range] of piece.ranges || []) CSS.highlights.get(name)?.delete(range);
    piece.ranges = null;
  }
  function add({ from, to, text }, line, before) {
    const piece = { from, to, line, box: element("div", "piece"), near: true };
    fill(piece, text);
    piece.lines = lines(text);
    if (before) { at.pieces.unshift(piece); body.querySelector(".piece").before(piece.box); } else { at.pieces.push(piece); body.append(piece.box); }
    piece.box.battle = piece;
    at.watch.observe(piece.box);
    return piece;
  }
  /// One at a time, and what goes wrong is said where it would have come.
  async function get(act) {
    const mine = at, turn = at.turn;
    if (at.busy === turn) return;
    at.busy = turn;
    try { await act(); } catch (error) {
      if (at === mine && at.turn === turn) {
        const isGone = error.message === "gone";
        said(isGone ? t("The file has changed since. ", "그사이 파일이 바뀌었습니다. ") : t("The rest didn't come. ", "나머지가 오지 않았습니다. "), isGone ? t("Open it again", "다시 열기") : t("Try again", "다시"),
          () => { if (isGone) anew(); else get(act); });
      }
    }
    if (mine.busy === turn) mine.busy = null;
  }
  async function anew() {
    const mine = at;
    try { const about = await mine.again(); if (at !== mine) return; mine.about = about; empty(); text(); } catch { if (at === mine) said(t("It isn't there any more.", "이제 없습니다.")); }
  }
  async function down() {
    const last = at.pieces[at.pieces.length - 1];
    if (last.to >= at.about.size) return;
    const some = await read(last.to, Math.min(last.to + PIECE, at.about.size), false, true);
    if (some && some.to > some.from) add(some, last.line && last.line + last.lines);
  }
  async function up(button) {
    const first = at.pieces[0], some = await read(Math.max(0, first.from - PIECE), first.from, true, false);
    if (!some) return;
    const height = body.scrollHeight;
    add(some, 0, true);
    if (!some.from) button.remove();
    body.scrollTop += body.scrollHeight - height;
  }

  /// From the beginning, from around the line that came with the name, or up to the end.
  function text(isEnd) {
    const { about } = at, kind = ending(about.name), turn = at.turn = {};
    at.isEnd = !!isEnd;
    body.className = PROSE.test(kind) ? "text wraps" : "text";
    at.grammar = PROSE.test(kind) ? null : grammar(kind);
    other.textContent = t("Page", "화면");
    at.watch = new IntersectionObserver(all => {
      if (!at || at.turn !== turn) return;
      for (const it of all) {
        const piece = it.target.battle;
        piece.near = it.isIntersecting;
        if (!piece.near) continue;
        if (!piece.words && !piece.coming) {
          piece.coming = true;
          read(piece.from, piece.to).then(some => { if (some) fill(piece, some.text); }, () => {}).then(() => { piece.coming = false; });
        }
        if (piece === at.pieces[at.pieces.length - 1]) get(down);
      }
      const far = at.pieces.filter(it => it.words && !it.near);
      for (const it of far.slice(0, Math.max(0, far.length - KEPT))) drop(it);
    }, { root: body, rootMargin: "150% 0px" });
    get(async () => {
      const wanted = isEnd || !about.line ? 0 : about.at, start = isEnd ? Math.max(0, about.size - PIECE) : Math.max(0, wanted - (PIECE >> 2));
      const some = await read(start, Math.min(start + PIECE, about.size), true, !isEnd);
      if (!some) return;
      end.hidden = !isEnd && some.to >= at.about.size;
      end.textContent = isEnd ? t("Start ↑", "처음 ↑") : t("End ↓", "끝 ↓");
      if (!at.about.size) { said(t("The file is empty.", "빈 파일입니다.")); return; }
      if (some.from) {
        const button = element("button", "plain", t("Earlier lines", "지난 줄 더 보기"));
        button.type = "button";
        button.addEventListener("click", () => get(() => up(button)));
        body.append(button);
      }
      const before = wanted ? lines(new TextDecoder().decode(new TextEncoder().encode(some.text).subarray(0, wanted - some.from))) : 0;
      const isCounted = !body.classList.contains("wraps") && !isEnd, piece = add(some, isCounted ? (wanted ? about.line - before : some.from ? 0 : 1) : 0);
      body.scrollTop = isEnd ? body.scrollHeight : 0;
      if (wanted || about.line === 1 && !isEnd) goTo(piece, before);
    });
  }
  /// A line of a piece, by its number in there. It stands a third down, and has a ground of its own.
  function goTo(piece, n) {
    const text = piece.words.data;
    let start = 0;
    for (; n > 0; n--) start = text.indexOf("\n", start) + 1;
    const stop = text.indexOf("\n", start), range = document.createRange();
    range.setStart(piece.words, start);
    range.setEnd(piece.words, stop < 0 ? text.length : stop);
    body.scrollTop += range.getBoundingClientRect().top - body.getBoundingClientRect().top - body.clientHeight / 3;
    if (window.Highlight) CSS.highlights.set("file-line", new Highlight(range));
  }
  end.addEventListener("click", () => { const isEnd = !at.isEnd; at.about.line = 0; empty(); text(isEnd); });

  return { show, hide, close, get state() { return at && { ...at.about, pieces: at.pieces.length, full: at.pieces.filter(it => it.words).length }; } };
})();
