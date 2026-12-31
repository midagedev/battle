"use strict";
// A session as a conversation: what both said, from the record that the agent keeps, and below that its terminal. What the person writes goes where it always goes, to the terminal. Nothing here guesses what a program does: the lines of
// the terminal are shown as they are, and a question is answered in the terminal itself.

const battleChat = (() => {
  const $ = id => document.getElementById(id), box = $("chat"), list = $("chat-is"), now = $("chat-now"), lines = $("chat-lines"), of = $("chat-of"), up = $("chat-up"), down = $("chat-down"), bar = $("chat-bar"), moves = $("chat-moves"), seeks = $("chat-seeks"), field = $("chat-words"), hits = $("chat-hits");
  const element = (tag, name, text) => { const it = document.createElement(tag); if (name) it.className = name; if (text !== undefined) it.textContent = text; return it; };
  /// By session.
  const kept = new Map();
  /// `fresh` counts what came while the person read further up.
  let fresh = 0;
  const blank = (id, agent = "", name = "", main = null) => ({ id, agent, name, main, file: "", begin: 0, end: 0, said: [], ran: 0, edited: [], used: [], agents: [], letters: [], pictures: [], gave: [], shown: [], made: new Map() });
  const sent = element("div", "words");
  list.after(sent);
  let hooks = null, at = null, stuck = true, timer = 0, late = 0;

  /// What is near is told by how long ago it was, and what is further away by its time, with its day if that isn't today.
  /// Beside something of the same day, `by`, the day isn't said again.
  const clock = (at, now = Date.now(), by = 0) => {
    const minutes = Math.floor((now - at) / 60000);
    if (minutes < 60) return ago(at, now);
    const it = new Date(at), days = Math.round((new Date(now).setHours(0, 0, 0, 0) - new Date(at).setHours(0, 0, 0, 0)) / 86400000), language = battleLocale;
    const time = it.toLocaleTimeString(language, { hour: "numeric", minute: "2-digit" });
    if (days < 1 || by && new Date(by).toDateString() === it.toDateString()) return time;
    if (days === 1) return t("yesterday {time}", { time: time });
    return it.toLocaleDateString(language, { month: "short", day: "numeric", year: it.getFullYear() === new Date(now).getFullYear() ? undefined : "numeric" }) + " " + time;
  };
  const when = (at, by = 0) => { const it = element("time", "", clock(at, undefined, by)); it.dateTime = new Date(at).toISOString(); it.its = at; it.by = by; return it; };
  const button = (name, text, act) => { const it = element("button", name, text); it.type = "button"; it.addEventListener("click", act); return it; };
  setInterval(() => {
    if (!at || document.hidden) return;
    for (const it of list.querySelectorAll("time")) { const text = clock(it.its, undefined, it.by); if (it.textContent !== text) it.textContent = text; }
  }, 10000);
  const long = ms => {
    const s = Math.max(1, Math.round(ms / 1000)), m = Math.floor(s / 60), h = Math.floor(m / 60);
    if (h) return t("{h} h {m} min", { h, m: m % 60 });
    if (m && !(s % 60)) return t("{n} min", { n: m });
    return m ? t("{m} min {s} s", { m, s: s % 60 }) : t("{n} s", { n: s });
  };
  const tenths = n => n.toLocaleString(battleLocale, { maximumFractionDigits: 1, useGrouping: false });
  // The steps that `words::steps` has.
  const [SMALL, LARGE] = /^(ko|ja|zh)/.test(battleLanguage) ? [1e4, 1e8] : [1e3, 1e6];
  const few = n => n < 100 ? tenths(n) : String(Math.round(n));
  const short = n => n < SMALL ? String(n) : n < LARGE ? t("{much}k", { much: few(n / SMALL) }) : t("{much}M", { much: few(n / LARGE) });
  const bare = text => text.replace(/\s+/g, " ").trim();

  // ---- Pictures, out of the record: what the person sent, and what the agent looked at. A place has its size before the picture is there,
  // so that nothing moves, and it asks for its picture when it comes near.

  const SHOWN = 4, KEPT = 60, small = new Map(), wanted = new WeakMap();
  const nears = (root, rootMargin) => { const it = new IntersectionObserver(all => { for (const one of all) if (one.isIntersecting) { it.unobserve(one.target); wanted.get(one.target)?.(); } }, { root, rootMargin }); return it; }, near = nears(box, "400px 0px");
  /// Two in a row, of an odd number the first alone. They are equally high, so each is as wide as its shape says, and none is cut. How
  /// high that may be is the style's. A shape beyond these would leave too little of it.
  const shape = ([, , w, h]) => w && h ? Math.min(6, Math.max(.2, w / h)) : 4 / 3;
  function rows(all) {
    const out = [];
    for (let n = 0; n < all.length;) { const to = n + (n || all.length % 2 === 0 ? 2 : 1); out.push(all.slice(n, to)); n = to; }
    return out.map(its => {
      const row = element("div", "");
      row.style.setProperty("--wide", its.reduce((sum, it) => sum + shape(it), 0));
      row.style.setProperty("--own", Math.max(72, ...its.map(it => it[3] || 1e4)) + "px");
      return row;
    });
  }
  async function look1(v, [line, n]) {
    const id = [v.id, v.file, line, n].join();
    if (!small.has(id)) {
      small.set(id, hooks.picture(v.id, { ...own(v), file: v.file, line, n, small: 1 }).then(it => URL.createObjectURL(it)));
      small.get(id).catch(() => small.delete(id));
      if (small.size > KEPT) { const [old, address] = small.entries().next().value; small.delete(old); address.then(it => URL.revokeObjectURL(it), () => {}); }
    }
    return small.get(id);
  }
  function large(v, all, n) {
    const get = (n, whole) => hooks.picture(v.id, { ...own(v), file: v.file, line: all[n][0], n: all[n][1], ...whole });
    hooks.among(all.map((_, n) => (next, isTurn) => hooks.show({ file: get(n), whole: () => get(n, { whole: 1 }), name: t("Picture {n} / {count}", { n: n + 1, count: all.length }), next, isTurn })), n);
  }
  function pictures(it) {
    const v = at, all = it.pictures || [], strip = element("div", "pictures");
    // Of many the last ones, as they are what it came to.
    const from = Math.max(0, all.length - SHOWN);
    const shown = all.slice(from), lines = rows(shown);
    strip.append(...lines);
    shown.forEach((one, k) => {
      const tile = element("button", ""), img = element("img");
      tile.type = "button";
      tile.setAttribute("aria-label", t("Picture {n} / {count}", { n: from + k + 1, count: all.length }));
      img.alt = "";
      tile.append(img);
      tile.style.aspectRatio = shape(one);
      tile.style.flexGrow = 100 * shape(one);  // Less than 1 of it would leave room.
      if (!k && from) tile.append(element("span", "", "+" + from));
      const get = async () => {
        tile.classList.remove("failed");
        try { img.src = await look1(v, one); await img.decode(); tile.classList.add("there"); } catch { tile.classList.add("failed"); }
      };
      wanted.set(tile, get);
      near.observe(tile);
      tile.addEventListener("click", () => tile.classList.contains("failed") ? get() : large(v, all, from + k));
      lines[(k + shown.length % 2) >> 1].append(tile);
    });
    return strip;
  }

  // ---- Files that a turn handed over, as they look. `said.rt` has the same rules: what was sent, a page that was written anew, and what was
  // made or changed and then spoken of. One that came up more than once stands with the last turn.

  const CARDS = 4, SEEN = /\.(html?|md|markdown|pdf|mp4|m4v|mov|svg|png|jpe?g|gif|webp|heic|heif|tiff?|bmp)$/i, isPage = path => /\.html?$/i.test(path);
  const covers = new Map(), name = path => path.split("/").pop();
  function hand(v) {
    const had = new Set();
    let until = Infinity, last = null;
    // Artifacts: a call says what it publishes, and what it gave back where that is. Each stands once, where it was changed last.
    const asked = new Map(), shown = new Map();
    [...v.said, v].forEach((it, n) => { for (const [call, file, url, title] of it.shown || []) {
      if (!url) { asked.set(call, [file, title]); continue; }
      if (!asked.has(call)) continue;
      const [path, name] = asked.get(call), had = shown.get(url);
      asked.delete(call);
      shown.delete(url);
      shown.set(url, { url, n: Math.min(n, v.said.length - 1), title: title || name || (had ? had.title : ""), calls: [[call, path], ...had ? had.calls : []] });
    } });
    for (let end = v.said.length; end > 0;) {
      let from = end - 1;
      while (from > 0 && !begins(v.said[from])) from--;
      const of = v.said.slice(from, end), its = of.filter(it => !it.me), began = of[0].at, isLast = end === v.said.length;
      const gave = new Set([...of.flatMap(it => it.gave || []), ...isLast ? v.gave : []].map(it => it[0])), edited = new Set([...of.flatMap(it => it.edited || []), ...isLast ? v.edited : []]);
      const found = [];
      for (const [path, [born, moved]] of v.made) {
        if (had.has(path) || !SEEN.test(path)) continue;
        const isIn = at => at + 1000 >= began && at < until;
        let place = null;
        for (let n = its.length - 1; n >= 0 && !place; n--) { const at = its[n].text.indexOf(name(path)); if (at >= 0) place = [its.length - n, at]; }
        if (gave.has(path) || isPage(path) && edited.has(path) && isIn(born) || place && (isIn(born) || isIn(moved) || edited.has(path))) found.push({ path, moved, place: place || [Infinity, 0] });
      }
      found.sort((a, b) => a.place[0] === b.place[0] ? a.place[1] - b.place[1] : a.place[0] - b.place[0]);
      for (const it of found) had.add(it.path);
      const own = [...shown.values()].filter(it => it.n >= from && it.n < end), all = [...own, ...found.filter(it => !own.some(one => one.calls.some(call => call[1] === it.path)))];
      const row = its.length ? its[its.length - 1] : null;
      for (const it of its) if (it !== row && it.cards) { it.cards.remove(); it.cards = null; }
      if (row) cards(v, row, all);
      [until, end] = [began, from];
    }
  }
  /// Below the last words of a turn. The same ones stay as they are.
  function cards(v, it, all) {
    const now = JSON.stringify([all.map(it => it.url ? [it.url, it.title, it.calls[0][0]] : [it.path, it.moved]), !!it.opened]);
    if (it.cards ? it.cards.its === now && it.cards.parentNode === it.row : !all.length) return;
    const box = it.cards ||= element("div", "cards");
    box.its = now;
    if (box.parentNode !== it.row) it.row.append(box);
    // Two in a row. In the place of a word for one more, that one can stand itself.
    const more = all.length === CARDS + 1 ? 0 : all.length - CARDS, shown = it.opened || !more ? all : all.slice(0, CARDS);
    box.replaceChildren(...shown.map(it => card(v, it)));
    if (more > 0) box.append(button("more", it.opened ? t("Show less") : many("{n} more file", "{n} more files", { n: more }), () => { it.opened = !it.opened; cards(v, it, all); }));
    for (const row of it.row.querySelectorAll(".gave a")) row.hidden = all.some(it => it.path === row.dataset.name);
  }
  function card(v, { path, moved, url, title, calls }, by = near) {
    const called = url ? title || t("Artifact") : name(path), it = url ? hooks.link(url, "") : hooks.file(path, ""), sheet = element("span", "sheet"), img = element("img"), long = element("small"), dark = matchMedia("(prefers-color-scheme: dark)").matches;
    img.alt = "";
    sheet.append(img);
    if (url) { sheet.append(element("b", "", called)); long.textContent = t("Artifact"); }
    it.append(sheet, element("span", "", called), long);
    wanted.set(sheet, async () => {
      const id = url ? [v.id, url, calls[0][0]].join() : [v.id, path, moved, dark].join();
      if (!covers.has(id)) {
        covers.set(id, hooks.cover(v.id, url || path, dark, calls, v.agent).then(([bytes, long]) => [URL.createObjectURL(bytes), long]));
        covers.get(id).catch(() => covers.delete(id));
        if (covers.size > KEPT) { const [old, had] = covers.entries().next().value; covers.delete(old); had.then(it => URL.revokeObjectURL(it[0]), () => {}); }
      }
      try {
        const [address, [pages, seconds]] = await covers.get(id);
        img.src = address;
        await img.decode();
        // One of nearly the same shape, such as a film, loses a little at its sides instead of having two thin bars.
        const own = img.naturalWidth / img.naturalHeight / 1.6;
        img.style.objectFit = Math.max(own, 1 / own) < 1.15 ? "cover" : "contain";
        sheet.classList.add("there");
        if (!url) long.textContent = pages ? many("{n} page", "{n} pages", { n: pages }) : seconds ? (seconds >= 3600 ? Math.floor(seconds / 3600) + ":" + String(Math.floor(seconds / 60) % 60).padStart(2, "0") : Math.floor(seconds / 60)) + ":" + String(seconds % 60).padStart(2, "0") : "";
      } catch { }
    });
    by.observe(sheet);
    return it;
  }

  /// Files that the agent sent: a press opens one, and from there a finger goes to the next.
  function files(all) {
    const out = element("div", "gave");
    for (const [path, size] of all) {
      const it = hooks.file(path, "");
      it.append(element("span", "", path.split("/").pop()), element("small", "", size >= 1e6 ? t("{n} MB", { n: decimal(size / 1e6) }) : t("{n} KB", { n: Math.max(1, Math.round(size / 1000)) })));
      out.append(it);
    }
    return out;
  }

  // ---- One text of either. Of an agent's turn only the last one stands there whole when the page comes: the others are one press away.
  // One that comes while somebody looks stays as it is, so that nothing folds under their eyes.

  /// A turn begins with what the person said, or with a letter that woke the agent.
  const begins = it => it.me || it.letters.some(it => it.wakes);
  const isLast = (all, n) => !all[n + 1] || begins(all[n + 1]);
  function draw(it, isWhole) {
    const row = element("div", it.me ? "me" : "it"), about = element("p", "small");
    about.append(it.time = when(it.at));
    if (it.me) {
      const said = element("div", "said", it.text);
      if (it.text.length > 400 || it.text.split("\n").length > 8) { said.classList.add("long"); said.addEventListener("click", () => { if (!String(getSelection())) said.classList.toggle("long"); }); }
      if (it.pictures && it.pictures.length) row.append(pictures(it));
      if (it.text) row.append(said);
      it.unfold = () => said.classList.remove("long");
      row.append(about);
      return row;
    }
    const whole = () => { const all = element("div", "words"); if (it.pictures && it.pictures.length) all.append(pictures(it)); if (it.gave && it.gave.length) all.append(files(it.gave)); all.append(battleWords.make(it.text, { id: at.id, root: box })); return all; };
    const folded = element("button", "first");
    folded.type = "button";
    folded.append(element("span", "", bare(it.text.replace(/[*`#]|^\s*[-|]+/gm, "")).slice(0, 300)));
    const turn = open => {
      row.classList.toggle("folds", !open);
      row.replaceChildren(about, open ? whole() : folded);
    };
    folded.addEventListener("click", () => turn(true));
    about.addEventListener("click", () => { if (!row.classList.contains("folds")) turn(false); });
    turn(isWhole);
    it.unfold = () => { if (row.classList.contains("folds")) turn(true); };
    return row;
  }

  // ---- What a turn came to, above its texts: how long it took, what the model wrote, and what was done. Of a turn before the last one only
  // the answer stands there, and the texts on the way to it are one press away.

  const row = (it, isWhole) => it.row = draw(it, isWhole);
  function turns() {
    const v = at, all = [];
    for (const it of v.said) { if (begins(it) || !all.length) all.push({ me: it.me ? it : null, its: [] }); if (!it.me) all[all.length - 1].its.push(it); }
    const shown = all.findLast(it => it.its.length);
    for (const turn of all) if (turn.its.length) work(v, turn, turn === shown, turn === all[all.length - 1], turn === all[0]);
    for (const it of v.said) if (it.letters.length) {
      const before = it.row.previousSibling, first = before && before.className === "work" ? before : it.row, its = posted(it, it.letters);
      if (first.previousSibling !== its) first.before(its);
    }
    if (v.letters.length) { const its = posted(v, v.letters); if (list.lastChild !== its) list.append(its); } else if (v.posted) v.posted.remove();
  }

  // ---- Letters between sessions stand where they came, also when the texts around them are folded.

  function posted(of, letters) {
    const box = of.posted ||= element("div", "posted"), now = letters.map(it => (it.mine ? "m" : "") + it.number).join(" ");
    if (box.its !== now) { box.its = now; box.replaceChildren(...letters.map(letter)); }
    return box;
  }
  /// What the person's terminal says of a command that this agent asked for: `Ran` in talk.rt writes it.
  function outcome(text) {
    const [, command, code, took] = /^command: (.*)\nexit code: (\d+)[^\n]*\ntook: (\d+) s$/.exec(text) || [], time = long(Math.max(1, took) * 1000);
    return command === undefined ? null : [command, code === "0" ? t("Succeeded in {time}", { time }) : code === "130" ? t("Stopped after {time}", { time }) : t("Failed with code {code} after {time}", { code, time })];
  }
  function whose({ mine, kind, id, who }) {
    if (kind === "result") return t("From your terminal");
    const it = who || (id ? t("session {id}", { id: id }) : t("somebody outside"));
    if (mine) return kind === "question" ? t("Question to {name}", { name: it }) : kind === "answer" ? t("Answer to {name}", { name: it }) : t("Letter to {name}", { name: it });
    return kind === "question" ? t("Question from {name}", { name: it }) : kind === "answer" ? t("Answer from {name}", { name: it }) : t("Letter from {name}", { name: it });
  }
  function letter(it) {
    // Its row is made anew when it moves from the end to the text after it.
    if (it.row) return it.row;
    const row = it.row = element("div", it.mine ? "letter sent" : "letter"), goes = !!it.id && hooks.hasSession(it.id, it.who), head = goes ? button("head", "", () => hooks.session(it.id)) : element("p", "head");
    const mark = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS(mark.namespaceURI, "path");
    mark.setAttribute("viewBox", "0 0 20 20"); mark.setAttribute("aria-hidden", "true");
    path.setAttribute("d", "M2.5 5.5a1 1 0 0 1 1-1h13a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-13a1 1 0 0 1-1-1zM3 5.5l7 5.5 7-5.5");
    mark.append(path);
    head.append(mark, element("b", "", whose(it)), when(it.at));
    const words = element("div", "text"), text = it.text.trim(), ran = it.kind === "result" && outcome(text), isLong = text.length > 280 || text.split("\n").length > 5;
    const show = open => { row.classList.toggle("long", !open); words.replaceChildren(open || !isLong ? battleWords.make(text, { id: at.id, root: box }) : text.replace(/[*`#]/g, "").replace(/\n\s*\n/g, "\n").slice(0, 400)); };
    if (ran) words.append(element("code", "", ran[0]), element("br"), ran[1]); else if (text) show(!isLong); else words.textContent = t("Its text is not kept any more");
    row.append(head, words);
    if (isLong && !ran) { const more = button("more", t("Show all"), () => { const open = row.classList.contains("long"); show(open); more.textContent = open ? t("Show less") : t("Show all"); }); row.append(more); }
    return row;
  }
  function work(v, { me, its }, isNow, isLast, isFirst) {
    // It belongs to what the person said, or to the first text where a letter began the turn. The first page can begin after either.
    const key = me || (isFirst ? v.loose ||= {} : its[0]), last = its[its.length - 1], goesOn = isLast && !v.agent && hooks.works();
    if (key.open === undefined) key.open = isNow;
    for (const it of its) { it.key = key; if (me && it.time.by !== me.at) { it.time.by = me.at; it.time.textContent = clock(it.at, undefined, me.at); } it.row.hidden = !key.open && it !== last; it.row.classList.toggle("alone", its.length === 1); }
    const of = [...(me ? [me] : []), ...its], sum = name => of.flatMap(it => it[name] || []), ran = of.reduce((n, it) => n + it.ran, 0), edited = sum("edited"), agents = sum("agents");
    const used = [...new Map(sum("used")).values()].reduce((n, it) => n + it, 0), said = of.reduce((n, it) => n + (it.took || 0), 0), between = me ? last.at - me.at : 0;
    // The clock of the agent leaves out when it only waited. A turn into which the person spoke has none of its own.
    const took = goesOn ? 0 : said && between ? Math.min(said, between + 2000) : said || between;
    const now = JSON.stringify([last.at, took, used, ran, edited.length, agents.length, its.length, key.open, key.panel]);
    const box = key.work ||= element("div", "work");
    if (its[0].row.previousSibling !== box) its[0].row.before(box);
    if (box.its === now) return;
    box.its = now;
    const line = element("p", "small"), panel = element("div", "panel"), parts = [];
    // The time of the only text stands here, not once more above it.
    if (its.length === 1) parts.push(when(last.at, me ? me.at : 0));
    if (took) parts.push(element("span", "", t("Took {time}", { time: long(took) })));
    if (used) parts.push(element("span", "", t("{much} tokens", { much: short(used) })));
    if (ran) parts.push(element("span", "", many("{n} command", "{n} commands", { n: ran })));
    const opens = (name, text) => { const it = button("", text, () => { key.panel = key.panel === name ? "" : name; turns(); }); it.setAttribute("aria-expanded", String(key.panel === name)); parts.push(it); };
    if (edited.length) opens("files", many("{n} edit", "{n} edits", { n: edited.length }));
    if (agents.length) opens("agents", many("{n} agent", "{n} agents", { n: agents.length }));
    if (its.length > 1) { const it = button("", many("{n} text between", "{n} texts between", { n: its.length - 1 }), () => { key.open = !key.open; turns(); }); it.setAttribute("aria-expanded", String(key.open)); parts.push(it); }
    line.append(...parts);
    box.hidden = !parts.length;
    box.replaceChildren(line);
    clearInterval(key.asks);
    if (key.panel === "files") for (const path of new Set(edited.filter(Boolean))) { const it = element("p"); it.append(hooks.file(path, hooks.short(path))); panel.append(it); }
    if (key.panel === "agents") {
      handed(v, panel, agents);
      key.asks = setInterval(() => { if (v !== at || !panel.isConnected) clearInterval(key.asks); else if (!document.hidden) handed(v, panel, agents); }, 5000);
    }
    if (key.panel) box.append(panel);
  }

  /// Agents to which it handed work, and how they are by their own records.
  async function handed(v, panel, agents) {
    let all = [];
    if (!panel.childNodes.length) panel.append(...agents.map(([, name]) => element("p", "", name)));
    try { all = await hooks.agents(v.id, agents.map(it => it[0])); } catch { return; }
    const now = Date.now();
    panel.replaceChildren(...agents.map(([call, name]) => {
      const it = all.find(it => it.call === call), title = name || t("Agent");
      if (!it) return element("p", "", title);
      const row = button("agent", "", () => enter(it.id, title));
      const how = it.over ? [t("done"), it.began && it.moved ? long(it.moved - it.began) : ""] : [t("last moved {time}", { time: clock(it.moved || now, now) })];
      row.append(element("span", "", title), element("small", "", how.filter(Boolean).join(" · ")));
      return row;
    }));
  }
  /// The conversation of one of them, in the place of the session's. The phone's own way back leads back.
  function enter(agent, name) {
    const main = at;
    main.top = box.scrollTop;
    // One way back leads out of both.
    history[finds ? "replaceState" : "pushState"]({ agent }, "");
    stop();
    turn(blank(main.id, agent, name, main));
  }
  function leave() { const v = at.main; turn(v); stuck = false; box.scrollTop = v.top; arrows(); }
  function turn(v) {
    clearTimeout(timer);
    clearTimeout(late);
    timer = 0;
    at = v;
    stuck = true;
    fresh = 0;
    of.hidden = !v.agent;
    of.firstElementChild.textContent = t("‹ Back");
    of.lastElementChild.textContent = v.name;
    fill();
    look();
  }
  of.firstElementChild.addEventListener("click", () => history.back());
  addEventListener("popstate", ({ state }) => {
    if (finds && !(state && (state.find || state.picture))) stop();
    if (at && at.agent && !(state && (state.agent || state.picture))) leave();
  });

  function fill() {
    const v = at;
    v.loose = null;
    for (const it of v.said) it.work = undefined;
    list.replaceChildren(...v.said.map((it, n) => row(it, isLast(v.said, n) || bare(it.text).length < 90)));
    $("chat-more").hidden = !v.begin;
    tail();
  }
  /// After anything that moves the end.
  function tail() {
    if (!at) return;
    now.hidden = !!at.agent || !hooks.pane() && !hooks.works();
    hand(at);
    // What it sent and has said nothing after.
    sent.hidden = !at.gave.length;
    sent.replaceChildren(...at.gave.length ? [files(at.gave)] : []);
    turns();
    if (stuck) toEnd();
    arrows();
  }
  const toEnd = () => { box.scrollTop = box.scrollHeight; stuck = true; };

  /// What is told after the text that it is of. That may have come before.
  function after(page, last) {
    const of = n => n ? page.said[n - 1] : last;
    for (const [n, ms] of page.took) { const it = of(n); if (it) it.took = (it.took || 0) + ms; }
    for (const [n, answer, tokens] of page.spent) { const it = of(n); if (it) it.used.push([answer, tokens]); }
  }
  function take(v, page) {
    if (!page.next || v.file !== page.file) {
      Object.assign(v, { file: page.file, begin: page.begin, end: page.end, said: page.said, ran: page.ran, edited: page.edited, pictures: page.pictures || [], gave: page.gave || [], shown: page.shown || [], used: page.used, agents: page.agents, letters: page.letters, made: new Map((page.made || []).map(([path, ...at]) => [path, at])) });
      after(page);
      if (v === at) fill();
      return;
    }
    if (page.end === v.end) return;
    for (const [path, ...at] of page.made || []) v.made.set(path, at);
    v.end = page.end;
    after(page, v.said[v.said.length - 1]);
    if (page.said.length) {
      page.said[0].ran += v.ran;
      for (const name of ["edited", "used", "agents", "letters"]) page.said[0][name].unshift(...v[name]);
      // What the agent looked at belongs to its next words, also when the person said something meanwhile.
      const its = page.said.find(it => !it.me);
      if (its) { its.pictures = [...v.pictures, ...its.pictures]; its.gave = [...v.gave, ...its.gave]; its.shown = [...v.shown, ...its.shown || []]; }
      Object.assign(v, { ran: page.ran, edited: page.edited, used: page.used, agents: page.agents, letters: page.letters, pictures: its ? page.pictures : [...v.pictures, ...page.pictures], gave: its ? page.gave : [...v.gave, ...page.gave], shown: its ? page.shown || [] : [...v.shown, ...page.shown || []] });
      v.said.push(...page.said);
      if (v === at) {
        list.append(...page.said.map(it => row(it, true)));
        if (!stuck) fresh += page.said.length;
      }
    } else { v.ran += page.ran; for (const name of ["edited", "used", "agents", "letters"]) v[name].push(...page[name]); v.pictures.push(...page.pictures); v.gave.push(...page.gave); v.shown.push(...page.shown || []); }
    if (v === at) tail();
  }

  const own = v => v.agent ? { agent: v.agent } : {};
  /// Where the words will be, as long as there are none.
  function waits(v, text) { if (v !== at) return; $("chat-wait").textContent = text; $("chat-wait").hidden = !text; }
  async function look() {
    clearTimeout(timer);
    timer = 0;
    const v = at;
    if (!v || document.hidden) return;
    if (v.reads) { v.again = true; return; }
    v.reads = true;
    // From another machine it takes a moment.
    const host = hooks.host(v.id), slow = host && !v.file && setTimeout(() => waits(v, t("Getting the conversation from {host}…", { host })), 250);
    try {
      const page = await hooks.ask(v.id, { ...own(v), ...v.file ? { file: v.file, after: v.end } : {} });
      clearTimeout(slow);
      waits(v, "");
      if (kept.get(v.id) === (v.main || v)) take(v, page);
    } catch (error) {
      clearTimeout(slow);
      const why = error.body && error.body.error;
      if ((why === "no_chat" || why === "too_old") && v === at && !v.agent) { v.reads = false; waits(v, ""); return hooks.none(v.id, why === "too_old"); }
      if (host && !v.file) waits(v, t("The Mac can't reach {host}", { host }));
    }
    v.reads = false;
    if (v.again) { v.again = false; soon(); }
  }
  /// The screen changes many times while one text is written. After its last change the record can still be behind, so one look comes later.
  function soon() {
    if (!at) return;
    if (!timer) timer = setTimeout(look, hooks.host(at.id) ? 2000 : 700);
    clearTimeout(late);
    late = setTimeout(look, 3000);
  }

  /// On an iPhone a finger loses its hold, and what still rolls stops, when a script moves the page under it.
  let finger = false, rolled = 0;
  const rests = async () => { while (finger || Date.now() - rolled < 150) await new Promise(done => setTimeout(done, 50)); };
  for (const [kind, is] of [["touchstart", true], ["touchend", false], ["touchcancel", false]]) box.addEventListener(kind, () => { finger = is; }, { passive: true });

  /// `to`: all of it back to that place.
  async function earlier(to) {
    const v = at;
    if (!v || !v.begin || v.earlier) return;
    v.earlier = true;
    try {
      const page = await hooks.ask(v.id, { ...own(v), file: v.file, before: v.begin, ...to === undefined ? {} : { to } });
      await rests();
      if (v === at && page.file === v.file && page.begin < v.begin) {
        if (v.said.length) { v.said[0].ran += page.ran; for (const name of ["edited", "used", "agents", "letters"]) v.said[0][name].unshift(...page[name]); const its = v.said.find(it => !it.me); if (its) { its.pictures = [...page.pictures, ...its.pictures]; its.gave = [...page.gave, ...its.gave]; its.shown = [...page.shown || [], ...its.shown || []]; } }
        after(page);
        // What stood there without its beginning may have it now, and stays open or shut as it was.
        const loose = v.loose, open = page.said.findLast(it => it.me);
        if (loose && page.said.length && !v.said[0]?.me) { loose.work?.remove(); if (open) { open.open = loose.open; v.loose = null; } }
        v.said.unshift(...page.said);
        v.begin = page.begin;
        for (const [path, ...at] of page.made || []) if (!v.made.has(path)) v.made.set(path, at);
        const height = box.scrollHeight, top = box.scrollTop;
        list.prepend(...page.said.map((it, n) => row(it, isLast(v.said, n))));
        hand(v);
        turns();
        $("chat-more").hidden = !v.begin;
        box.scrollTop = top + box.scrollHeight - height;
      }
    } catch { /* it can be pressed again */ }
    v.earlier = false;
  }

  // ---- The words at the end of the terminal, where it can't be drawn, without the field that Claude Code has there between two rules.

  const RULE = /^\s*[─━╌]{8,}/u;
  function screen(rows) {
    if (!at) return;
    // The terminal itself is there.
    if (hooks.pane()) { lines.textContent = ""; return; }
    let all = rows.map(it => it.trimEnd());
    const rules = all.flatMap((it, n) => RULE.test(it) ? [n] : []), [a, b] = rules.slice(-2);
    if (b - a > 1 && b - a < 14 && all.length - b < 12) all = all.slice(0, a);
    // What the record has by now stands above.
    const plain = text => text.replace(/[\s*`#|⏺•─-]+/gu, ""), last = plain(at.said.slice(-3).map(it => it.text).join(" "));
    let from = all.findLastIndex(it => plain(it).length > 7 && last.includes(plain(it))) + 1;
    // The end of a line that the terminal broke can be one short word.
    while (from && plain(all[from] || "") && last.includes(plain(all[from]))) from++;
    all = all.slice(from);
    all = all.filter((it, n) => it.trim() || (all[n - 1] || "").trim());
    while (all.length && !all[all.length - 1].trim()) all.pop();
    lines.textContent = all.slice(-14).join("\n");
    tail();
  }

  // ---- Moving through it: from one thing that the person said to the one before.

  const mine = () => [...list.querySelectorAll(".me")], topOf = it => it.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop;
  function arrows() {
    const end = box.scrollHeight - box.scrollTop - box.clientHeight < 40;
    if (end) fresh = 0;
    bar.hidden = end && !finds;
    if (bar.hidden) return;
    moves.hidden = !!finds;
    seeks.hidden = !finds;
    up.disabled = !mine().length || box.scrollTop < 8 && !(at && at.begin);
    down.classList.toggle("fresh", fresh > 0);
    down.textContent = fresh ? t("{n} new ↓", { n: fresh }) : t("Newest ↓");
  }
  let seen = 0, size = "";
  box.addEventListener("scroll", () => {
    const end = box.scrollHeight - box.scrollTop - box.clientHeight, was = size;
    size = box.clientHeight + " " + box.scrollHeight;
    // A keyboard or the terminal that comes in moves it too, and that isn't somebody who reads further up.
    if (end < 40) stuck = true; else if (box.scrollTop < seen && was === size) stuck = false;
    else if (stuck && was !== size) toEnd();
    seen = box.scrollTop;
    rolled = Date.now();
    if (seen < 300 && !stuck) earlier();
    arrows();
  }, { passive: true });
  /// The terminal goes down with the conversation that one reads back, or stays below it. Either way both are as long as they are, so nothing
  /// moves when that is changed. The line above the terminal has to know how high that is.
  const docks = () => box.classList.contains("docks");
  function dock(is) { box.classList.toggle("docks", is); beside(); }
  const beside = () => bar.style.setProperty("--docked", (docks() && !finds ? Math.floor(now.getBoundingClientRect().height) : 0) + "px");
  const grows = new ResizeObserver(() => { beside(); if (stuck && at) toEnd(); });
  grows.observe(box);
  grows.observe(list);
  grows.observe(now);

  // ---- The edge above the terminal, which a finger moves. Two taps on it give back the halves.

  const edge = $("chat-edge"), pane = () => edge.nextElementSibling;
  let held = null, tapped = 0;
  // What `cqh` counts from.
  const all = () => { const it = getComputedStyle(box); return box.clientHeight - parseFloat(it.paddingTop) - parseFloat(it.paddingBottom); };
  function part(much) {
    const it = pane(), had = it.offsetHeight;
    it.classList.toggle("parted", much > 0);
    it.style.setProperty("--part", much);
    // What is below the edge stays where it is, also for who reads further up.
    box.scrollTop += it.offsetHeight - had;
  }
  const keep = () => { const it = pane(); store.set("part", it.classList.contains("parted") ? (it.offsetHeight / all() * 100).toFixed(1) : ""); };
  edge.addEventListener("pointerdown", e => {
    if (e.button || !pane()) return;
    e.preventDefault();
    held = { id: e.pointerId, y: e.clientY, high: pane().offsetHeight, moved: false };
    edge.setPointerCapture(e.pointerId);
    edge.classList.add("held");
  });
  edge.addEventListener("pointermove", e => {
    if (!held || e.pointerId !== held.id) return;
    const by = held.y - e.clientY;
    if (!held.moved && Math.abs(by) < 4) return;
    held.moved = true;
    part(Math.max(1, (held.high + by) / all() * 100));
  });
  for (const kind of ["pointerup", "pointercancel"]) edge.addEventListener(kind, e => {
    if (!held || e.pointerId !== held.id) return;
    const { moved } = held;
    held = null;
    edge.classList.remove("held");
    if (!moved && kind === "pointerup") {
      if (Date.now() - tapped > 400) { tapped = Date.now(); return; }
      part(0);
    }
    tapped = 0;
    keep();
  });
  edge.addEventListener("keydown", e => {
    const by = { ArrowUp: 5, ArrowDown: -5 }[e.key];
    if (!by || !pane()) return;
    e.preventDefault();
    part(Math.max(1, pane().offsetHeight / all() * 100 + by));
    keep();
  });

  up.addEventListener("click", () => {
    const before = mine().filter(it => topOf(it) < box.scrollTop - 4).pop();
    stuck = false;
    if (before) box.scrollTo({ top: topOf(before) - 8, behavior: "smooth" }); else earlier();
  });
  down.addEventListener("click", () => { stuck = true; box.scrollTo({ top: box.scrollHeight, behavior: "smooth" }); });
  $("chat-more").addEventListener("click", () => earlier());

  // ---- Finding something. The Mac looks through the whole record; the page has only its end. What was found stands in a list, and a press
  // leads to its place, as far back as that is.

  let finds = null, types = 0;
  $("chat-find").addEventListener("click", () => {
    if (!at || finds) return;
    finds = { asked: "", hits: [], begin: null, n: -1, turn: 0, is: "" };
    history.pushState({ ...at.agent ? { agent: at.agent } : {}, find: true }, "");
    document.body.classList.add("finds");
    beside();
    stuck = false;
    field.value = "";
    arrows();
    found();
    // A phone brings its keyboard only in the press itself.
    field.focus();
    offer("");
  });
  function stop() {
    if (!finds) return;
    finds = null;
    clearTimeout(types);
    document.body.classList.remove("finds");
    beside();
    hits.hidden = true;
    hits.replaceChildren();
    ring(null);
    unmark();
    offered([]);
    field.blur();
    arrows();
  }
  /// From the end, or on from where the last look stopped.
  async function seek(more) {
    const f = finds, v = at, q = more ? f.asked : field.value.trim();
    if (!more && q === f.asked && f.is !== "failed") return;
    const turn = ++f.turn, isOn = () => finds === f && f.turn === turn;
    let all = more ? f.hits : [], begin = more ? f.begin : null, count = more ? f.count : 0, isNear = more && f.isNear, read = more ? f.read : "";
    const want = all.length + 30, tell = is => { Object.assign(f, { asked: q, hits: all, begin, is, count, isNear, read }); found(); };
    if (!more) { f.n = -1; unmark(); }
    if (!q) { begin = 0; tell(""); return offer(""); }
    // The last list stays until there is another one, so that it doesn't flicker under each letter.
    f.is = "looks";
    count1();
    try {
      while (begin !== 0 && all.length < want) {
        const page = await hooks.find(v.id, { ...own(v), q, ...begin === null ? {} : { before: begin } });
        if (!isOn()) return;
        all = [...all, ...page.hits];
        [count, isNear, read] = [page.all, page.how === "near", page.read];
        begin = page.begin === begin ? 0 : page.begin;
        tell(begin !== 0 && all.length < want ? "looks" : "");
      }
      // What was handed over never keeps the words waiting.
      if (!more) offer(q);
    } catch { if (isOn()) tell("failed"); }
  }
  function count1() {
    const f = finds, n = f.hits.length;
    $("chat-count").textContent = f.is === "looks" && !n ? "…" : !f.asked ? "" : (f.n < 0 ? "" : f.n + 1 + " / ") + (f.count || n);
    $("chat-older").disabled = !n || f.n + 1 >= n && !f.begin;
    $("chat-newer").disabled = f.n < 1;
  }
  function found() {
    const f = finds;
    count1();
    if (!f.asked) { hits.hidden = true; hits.replaceChildren(); return; }
    // A list that only grew keeps what it has, and with that its place.
    if (hits.its !== f.hits[0] || !f.hits.length) { hits.replaceChildren(); hits.scrollTop = 0; }
    hits.its = f.hits[0];
    for (const it of hits.querySelectorAll("p")) it.remove();
    for (let n = hits.childNodes.length; n < f.hits.length; n++) {
      // What isn't marked and what is, in turns.
      const it = f.hits[n], line = element("span"), about = element("small", "", it.me ? t("You") + " · " : t("Agent") + " · ");
      line.append(...it.text.map((text, n) => n % 2 ? element("b", "", text) : text));
      about.append(clock(it.at));
      const row = button("", "", () => go(n));
      row.append(about, line);
      hits.append(row);
    }
    const said = f.is === "failed" ? t("The Mac didn't answer. Search again.") : f.is === "looks" ? t("Looking further back…", { as: "on the phone" }) : f.hits.length ? "" : t("Nobody said that here.");
    if (said) hits.append(element("p", "small", said));
    // Next to the field, as it is about what stands in that.
    if (f.isNear && f.hits.length) hits.prepend(element("p", "small", f.read ? t("Found as “{words}”", { words: f.read }) : t("Only close matches")));
    if (f.n < 0) hits.hidden = false;
  }
  /// To one of them.
  async function go(n) {
    const f = finds;
    if (!f) return;
    if (n >= f.hits.length && f.begin) await seek(true);
    const it = f.hits[n];
    if (finds !== f || !it) return;
    f.n = n;
    ring(null);
    const its = await reach(it.line, it.n);
    if (its) stand(mark(its, it) || its.row);
  }
  /// Has a text on the page, as it is as a whole. None if there is something else to do by then.
  async function reach(line, n) {
    const f = finds, v = at, turn = f.goes = (f.goes || 0) + 1, isOn = () => finds === f && f.goes === turn && v === at;
    field.blur();
    count1();
    if (line >= v.end) await look();
    while (isOn() && v.begin > line) {
      const was = v.begin;
      if (v.earlier) await new Promise(done => setTimeout(done, 50)); else { await earlier(line); if (v.begin === was) break; }
    }
    if (!isOn()) return null;
    hits.hidden = true;
    const all = v.said.filter(one => one.line === line), its = all[n] || all[0];
    if (!its) return null;
    if (its.key) its.key.open = true;
    turns();
    its.unfold();
    return its;
  }
  function stand(place) {
    stuck = false;
    box.scrollTop += place.getBoundingClientRect().top - box.getBoundingClientRect().top - box.clientHeight * .3;
    arrows();
  }
  const unmark = () => { if (window.CSS && CSS.highlights) for (const it of ["found", "others"]) CSS.highlights.delete(it); };
  /// Marks what was found in one text, and more faintly in the others that are here. Gives the place of the first.
  function mark(its, hit) {
    const own = places(its.row, hit.words), others = [];
    if (window.CSS && CSS.highlights && window.Highlight) {
      for (const it of finds.hits) if (it !== hit) { const one = at.said.filter(one => one.line === it.line)[it.n]; if (one && !one.row.hidden) others.push(...places(one.row, it.words)); }
      CSS.highlights.set("others", new Highlight(...others, ...own.slice(1)));
      CSS.highlights.set("found", new Highlight(...own.slice(0, 1)));
    }
    return own[0];
  }
  /// Where these words are. The Mac has said how they are written there, so nothing is compared here but the same letters.
  function places(row, words) {
    const walk = document.createTreeWalker(row.querySelector(".said, .words") || row, NodeFilter.SHOW_TEXT), nodes = [], ranges = [];
    let all = "";
    while (walk.nextNode()) { nodes.push([all.length, walk.currentNode]); all += walk.currentNode.data; }
    const place = at => { const [from, node] = nodes.findLast(it => it[0] <= at); return [node, Math.min(at - from, node.length)]; };
    for (const q of words) for (let k = all.indexOf(q); k >= 0 && ranges.length < 200; k = all.indexOf(q, k + q.length)) { const it = new Range(); it.setStart(...place(k)); const [node, end] = place(k + q.length - 1); it.setEnd(node, Math.min(end + 1, node.length)); ranges.push([k, it]); }
    return ranges.sort((a, b) => a[0] - b[0]).map(it => it[1]);
  }

  // ---- What went to and fro in the conversation, above the field, the last one first. A press goes to where it was given, and there it
  // opens as always. Its place is as high as ever or not there at all, and only what is in sight asks for its picture. A picture is as wide as its own
  // shape asks for, so the first ones are waited for a moment. `docs/WHY.md` 218 and 220.

  const given = element("div");
  given.id = "chat-given";
  given.hidden = true;
  given.setAttribute("role", "group");
  bar.prepend(given);
  const sight = nears(given, "0px 160px");
  const shapes = new Map();
  let ringed = null;
  async function offer(q) {
    const f = finds, v = at, turn = f.turn;
    try {
      const all = (await hooks.find(v.id, { ...own(v), things: 1, ...q ? { q } : {} })).given;
      if (finds === f && f.turn === turn && v === at) await offered(all, () => finds === f && f.turn === turn && v === at);
    } catch { }
  }
  async function offered(all, isOn) {
    const now = JSON.stringify(all);
    if (given.its === now) return;
    // Those that were handed over with the same words have them once.
    const groups = [];
    for (const one of all) { const last = groups.at(-1)?.[0]; if (last && last.picture && one.picture && last.line === one.line && last.n === one.n) groups.at(-1).push(one); else groups.push([one]); }
    const tiles = groups.map(all => {
      const its = all.map(offer1);
      if (its.length === 1) return its[0];
      const box = element("div", "group");
      box.append(...its);
      its[0].classList.add("leads");
      return box;
    });
    // Their shapes, or a moment.
    const first = tiles.slice(0, 5).flatMap(it => [it, ...it.querySelectorAll("button")]).filter(it => it.shape).slice(0, 5);
    if (first.length) await Promise.race([Promise.all(first.map(it => { const sheet = it.querySelector(".sheet"); sight.unobserve(sheet); return wanted.get(sheet)(); })), new Promise(done => setTimeout(done, 300))]);
    if (isOn && !isOn()) return;
    given.its = now;
    given.setAttribute("aria-label", t("Pictures, files and links"));
    for (const it of given.querySelectorAll(".sheet")) sight.unobserve(it);
    given.replaceChildren(...tiles);
    given.scrollLeft = 0;
    given.hidden = !all.length;
  }
  function offer1(one) {
    const v = at, { name, more, picture, path, seen, url, calls, said = "" } = one;
    let it;
    // Pages and documents are sheets, and a picture has its own shape.
    const wide = is => it.style.setProperty("--shape", Math.min(1.8, Math.max(.6, is)));
    if (path && seen || calls) {
      it = card(v, { path, moved: (v.made.get(path) || [])[1] || 0, url, title: name, calls }, sight);
      if (/\.(png|jpe?g|gif|webp|heic|bmp|tiff?)$/i.test(path || "")) { const img = it.querySelector("img"); if (shapes.has(path)) wide(shapes.get(path)); else it.shape = true; img.addEventListener("load", () => { shapes.set(path, img.naturalWidth / img.naturalHeight); wide(shapes.get(path)); }); }
    } else {
      const sheet = element("span", "sheet"), host = url && url.replace(/^\w+:\/\//, "").split("/")[0];
      it = picture ? button("", "", () => large(v, [picture], 0)) : url ? hooks.link(url, "") : hooks.file(path, "");
      if (picture) {
        const img = element("img");
        img.alt = "";
        sheet.append(img);
        const key = [v.id, v.agent, ...picture].join(), shape = is => { shapes.set(key, is); wide(is); };
        if (shapes.has(key)) shape(shapes.get(key));
        it.shape = !shapes.has(key);
        wanted.set(sheet, async () => { try { img.src = await look1(v, picture); await img.decode(); shape(img.naturalWidth / img.naturalHeight); sheet.classList.add("there"); } catch { } });
        sight.observe(sheet);
      } else sheet.append(element("i", "", host || name.split(".").pop().toUpperCase()));
      // Its host stands above that.
      it.append(sheet, element("span", "", picture ? said || (one.at ? clock(one.at) : "") : url && !more ? name.slice(host.length + 1) || host : name));
    }
    it.setAttribute("aria-label", [name, more, one.at ? clock(one.at) : "", said].filter(Boolean).join(COMMA));
    // Before what a press on it does elsewhere. With ⌘, where there is a keyboard, it does that.
    it.addEventListener("click", event => { if (event.metaKey) return; event.preventDefault(); event.stopImmediatePropagation(); goGiven(one, it); }, true);
    return it;
  }
  async function goGiven(one, tile) {
    finds.n = -1;
    unmark();
    ring(null);
    tile.classList.add("gone");
    const its = await reach(one.line, one.n || 0);
    if (!its) return;
    const from = at.said.indexOf(its), next = at.said.findIndex((it, n) => n > from && begins(it)), turn = at.said.slice(from, next < 0 ? undefined : next);
    const look = () => {
      if (one.picture) { const n = (its.pictures || []).findIndex(it => it[0] === one.picture[0] && it[1] === one.picture[1]), all = its.row.querySelectorAll(".pictures button"); return n < 0 ? null : all[Math.max(0, n - (its.pictures.length - all.length))]; }
      const bare = it => (it || "").replace(/\/$/, "");
      for (const { row } of turn) for (const it of row.querySelectorAll("a")) if (it.checkVisibility() && (one.path ? it.dataset.name === one.path : bare(it.getAttribute("href")) === bare(one.url))) return it;
      return null;
    };
    let place = look();
    // It may be one of the cards that a turn has folded.
    if (!place) { for (const it of turn) if (it.cards && !it.opened) { it.opened = true; hand(at); } place = look(); }
    ring(place, tile);
    stand(place || its.row);
  }
  function ring(place, tile) {
    if (ringed) ringed.classList.remove("ringed");
    for (const it of given.querySelectorAll(".gone")) if (it !== tile) it.classList.remove("gone");
    ringed = place;
    if (place) place.classList.add("ringed");
  }

  field.addEventListener("input", () => { clearTimeout(types); if (finds) { finds.n = -1; types = setTimeout(() => seek(), 250); } });
  field.addEventListener("focus", () => { if (finds && finds.asked) hits.hidden = false; });
  seeks.addEventListener("submit", event => { event.preventDefault(); clearTimeout(types); field.blur(); seek(); });
  hits.addEventListener("scroll", () => { if (finds && finds.begin && !finds.is && hits.scrollHeight - hits.clientHeight + hits.scrollTop < 300) seek(true); }, { passive: true });
  $("chat-count").addEventListener("click", () => { if (finds && finds.asked) hits.hidden = !hits.hidden; });
  $("chat-older").addEventListener("click", () => go(finds.n + 1));
  $("chat-newer").addEventListener("click", () => go(finds.n - 1));
  $("chat-done").addEventListener("click", () => history.back());

  return {
    begin(all) {
      hooks = all;
      const much = +store.get("part"), it = $("term");
      if (much > 0) { it.classList.add("parted"); it.style.setProperty("--part", much); }
      dock(store.get("dock") === "1");
    },
    /// By the person's hand, and it stays so on this phone.
    dock(is) { store.set("dock", is ? "1" : "0"); dock(is); arrows(); },
    get docks() { return docks(); },
    /// The session that is on the page as a conversation, or none.
    show(id) {
      if ((at && at.id) === (id || null) || !at && !id) return;
      clearTimeout(timer);
      clearTimeout(late);
      timer = 0;
      of.hidden = true;
      stop();
      $("chat-wait").hidden = true;
      if (!id) { at = null; list.replaceChildren(); return; }
      if (!kept.has(id)) kept.set(id, blank(id));
      lines.textContent = "";
      turn(kept.get(id));
    },
    /// The person writes or presses a key, which goes to the terminal: that has to be in view.
    used() { if (at && (at.agent || finds)) history.go(-!!at.agent - !!finds); if (at && !at.agent) { stuck = true; toEnd(); soon(); } },
    look, soon, screen, tail, clock,
    /// A press that stops it does only that.
    glides: () => !!at && Date.now() - rolled < 150,
    get state() { return at && { said: at.said.length, begin: at.begin, end: at.end, pictures: at.pictures.length }; },
  };
})();
