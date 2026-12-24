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
  const blank = (id, agent = "", name = "", main = null) => ({ id, agent, name, main, file: "", begin: 0, end: 0, said: [], ran: 0, edited: [], used: [], agents: [], pictures: [] });
  let hooks = null, at = null, stuck = true, timer = 0, late = 0;

  /// What is near is told by how long ago it was, and what is further away by its time, with its day if that isn't today.
  /// Beside something of the same day, `by`, the day isn't said again.
  const clock = (at, now = Date.now(), by = 0) => {
    const seconds = Math.floor((now - at) / 1000), minutes = Math.floor(seconds / 60);
    if (seconds < 10) return t("just now", "방금");
    if (seconds < 60) return t(Math.floor(seconds / 10) * 10 + " s ago", Math.floor(seconds / 10) * 10 + "초 전");
    if (minutes < 60) return t(minutes + " min ago", minutes + "분 전");
    const it = new Date(at), days = Math.round((new Date(now).setHours(0, 0, 0, 0) - new Date(at).setHours(0, 0, 0, 0)) / 86400000), language = t("en-US", "ko-KR");
    const time = it.toLocaleTimeString(language, { hour: "numeric", minute: "2-digit" });
    if (days < 1 || by && new Date(by).toDateString() === it.toDateString()) return time;
    if (days === 1) return t("yesterday ", "어제 ") + time;
    return it.toLocaleDateString(language, { month: t("short", "long"), day: "numeric", year: it.getFullYear() === new Date(now).getFullYear() ? undefined : "numeric" }) + " " + time;
  };
  const when = (at, by = 0) => { const it = element("time", "", clock(at, undefined, by)); it.dateTime = new Date(at).toISOString(); it.its = at; it.by = by; return it; };
  const button = (name, text, act) => { const it = element("button", name, text); it.type = "button"; it.addEventListener("click", act); return it; };
  setInterval(() => {
    if (!at || document.hidden) return;
    for (const it of list.querySelectorAll("time")) { const text = clock(it.its, undefined, it.by); if (it.textContent !== text) it.textContent = text; }
  }, 10000);
  const count = (n, one, many, korean) => t(n === 1 ? "1 " + one : n + " " + many, korean + " " + n);
  const long = ms => {
    const s = Math.max(1, Math.round(ms / 1000)), m = Math.floor(s / 60), h = Math.floor(m / 60);
    if (h) return t(h + " h " + m % 60 + " min", h + "시간 " + m % 60 + "분");
    if (m && !(s % 60)) return t(m + " min", m + "분");
    return m ? t(m + " min " + s % 60 + " s", m + "분 " + s % 60 + "초") : t(s + " s", s + "초");
  };
  const short = n => n < 1000 ? String(n) : n < 1e6 ? (n < 1e5 ? (n / 1000).toFixed(1).replace(/\.0$/, "") : Math.round(n / 1000)) + "k" : (n / 1e6).toFixed(1).replace(/\.0$/, "") + "M";
  const bare = text => text.replace(/\s+/g, " ").trim();

  // ---- What an agent writes has marks for headings, lists, tables and code. All of it goes on the page as text.

  const INLINE = /`([^`\n]+)`|\*\*(.+?)\*\*|!?\[([^\]\n]*)\]\((?:<([^>\n]+)>|((?:[^()\s]|\([^()\s]*\))+))(?:\s+"[^"\n]*")?\)/g;
  /// In code nearly anything may be the name of a file, as the Mac is asked whether there is one.
  const NAME = /^(?=.*[.\/])[\p{L}\p{N}_.@+~\/ -]{2,200}(:\d+(-\d+)?)?$/u;
  /// Where a link goes that has no scheme is a file on the Mac, by the rules of whoever wrote it: with `%20`, and the line as `#L12`.
  function link(to, text) {
    if (/^[a-z][a-z0-9+.-]+:/i.test(to) && !/^[\w.-]+\.\w+:\d+(:\d+)?$/.test(to)) return hooks.link(to, text || to);
    if (to.startsWith("#")) return text;
    let path = to;
    try { path = decodeURIComponent(to); } catch { /* it is meant as it is */ }
    path = path.replace(/#L?(\d+)(?:[-:]?[LC]?\d+)*$/, ":$1").replace(/(:\d+){2,}$/, it => it.match(/:\d+/)[0]);
    return hooks.file(path, text || path);
  }
  function inline(text) {
    const all = [];
    let from = 0;
    for (const it of text.matchAll(INLINE)) {
      all.push(...hooks.linked(text.slice(from, it.index)));
      if (it[1]) { const code = element("code"); code.append(...(NAME.test(it[1]) ? [hooks.file(it[1].replace(/(:\d+)-\d+$/, "$1"), it[1])] : hooks.linked(it[1]))); all.push(code); }
      else if (it[2]) { const strong = element("b"); strong.append(...inline(it[2])); all.push(strong); }
      else all.push(link(it[4] || it[5], it[3]));
      from = it.index + it[0].length;
    }
    all.push(...hooks.linked(text.slice(from)));
    return all;
  }
  const cells = line => line.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/).map(it => it.trim());
  function words(text) {
    const out = document.createDocumentFragment(), lines = text.split("\n");
    let block = null;
    const add = (tag, name, words) => { const it = element(tag, name); it.append(...inline(words)); out.append(it); return it; };
    for (let n = 0; n < lines.length; n++) {
      const line = lines[n], fence = /^\s*(```+|~~~+)/.exec(line);
      if (fence) {
        const code = [];
        while (++n < lines.length && !lines[n].trim().startsWith(fence[1])) code.push(lines[n]);
        const box = element("div", "code"), copy = element("button", "", t("Copy", "복사")), said = code.join("\n");
        copy.type = "button";
        copy.addEventListener("click", async () => {
          let good = true;
          try { await navigator.clipboard.writeText(said); } catch { good = false; }
          copy.textContent = good ? t("Copied", "복사함") : t("Not allowed", "막혔습니다");
          setTimeout(() => { copy.textContent = t("Copy", "복사"); }, 1500);
        });
        box.append(element("pre", "", said), copy);
        out.append(box);
        block = null;
        continue;
      }
      if (!line.trim()) { block = null; continue; }
      if (line.trim().startsWith("|") && /^[\s|:-]+$/.test(lines[n + 1] || "") && lines[n + 1].includes("-")) {
        const wide = element("div", "wide"), table = element("table"), head = element("tr");
        for (const it of cells(line)) { const cell = element("th"); cell.append(...inline(it)); head.append(cell); }
        table.append(head);
        for (n += 2; n < lines.length && lines[n].trim().startsWith("|"); n++) {
          const row = element("tr");
          for (const it of cells(lines[n])) { const cell = element("td"); cell.append(...inline(it)); row.append(cell); }
          table.append(row);
        }
        n--;
        wide.append(table);
        out.append(wide);
        block = null;
        continue;
      }
      const head = /^#{1,6}\s+(.*)$/.exec(line), item = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(line);
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) { out.append(element("hr")); block = null; }
      else if (head) { add("p", "head", head[1]); block = null; }
      else if (item) {
        const it = add("p", "item", item[3]);
        it.prepend(element("span", "mark", /\d/.test(item[2]) ? item[2] : "•"));
        if (item[1].length > 1) it.classList.add("in");
        block = it;
      }
      else if (block) block.append(" ", ...inline(line.trim().replace(/^>\s?/, "")));
      else block = add("p", /^\s*>/.test(line) ? "quiet" : "", line.trim().replace(/^>\s?/, ""));
    }
    return check(out);
  }

  // ---- Which names are files. They look like the words around them until the Mac says that a press would open something. The letters stay
  // the same, so nothing moves.

  const files = new Map();
  let queue = [], asking = false;
  function check(all) {
    const v = at;
    for (const it of all.querySelectorAll("a[data-name]")) { it.classList.add("maybe"); queue.push([v, it]); }
    if (!asking) names();
    return all;
  }
  async function names() {
    asking = true;
    // What is drawn in one go is asked in one.
    await null;
    while (queue.length) {
      const v = queue[0][0], some = queue.filter(it => it[0] === v), id = it => v.id + " " + it, now = Date.now();
      queue = queue.filter(it => it[0] !== v);
      // One that wasn't there may have been made since.
      const isKnown = name => { const it = files.get(id(name)); return it && now - it.at < (it.is ? 300000 : 5000); };
      const all = [...new Set(some.map(it => it[1].dataset.name))].filter(it => !isKnown(it));
      try {
        for (let n = 0; n < all.length; n += 64) {
          const part = all.slice(n, n + 64), said = await hooks.files(v.id, part);
          part.forEach((name, k) => files.set(id(name), { at: now, is: said[k] }));
        }
      } catch { /* a press says what is the matter */ }
      if (files.size > 2000) files.clear();
      for (const [, it] of some) {
        const known = files.get(id(it.dataset.name));
        if (known && known.is === null) it.replaceWith(...it.childNodes);
        else if (known && known.is) it.replaceWith(hooks.file(known.is, it.textContent));
        else it.classList.toggle("maybe", !/^[~\/]/.test(it.dataset.name));
      }
    }
    asking = false;
  }

  // ---- Pictures, out of the record: what the person sent, and what the agent looked at. A place has its size before the picture is there,
  // so that nothing moves, and it asks for its picture when it comes near.

  const SHOWN = 4, KEPT = 60, small = new Map(), wanted = new WeakMap();
  const near = new IntersectionObserver(all => { for (const it of all) if (it.isIntersecting) { near.unobserve(it.target); wanted.get(it.target)?.(); } }, { root: box, rootMargin: "400px 0px" });
  async function look1(v, [line, n]) {
    const id = [v.id, v.file, line, n].join();
    if (!small.has(id)) {
      small.set(id, hooks.picture(v.id, { ...own(v), file: v.file, line, n, small: 1 }).then(it => URL.createObjectURL(it)));
      small.get(id).catch(() => small.delete(id));
      if (small.size > KEPT) { const [old, address] = small.entries().next().value; small.delete(old); address.then(it => URL.revokeObjectURL(it), () => {}); }
    }
    return small.get(id);
  }
  async function large(v, all, n) {
    const next = by => { if (all[n + by]) large(v, all, n + by); };
    await hooks.show(hooks.picture(v.id, { ...own(v), file: v.file, line: all[n][0], n: all[n][1] }), t("Picture ", "그림 ") + (n + 1) + " / " + all.length, all.length > 1 ? next : null);
  }
  function pictures(it) {
    const v = at, all = it.pictures || [], strip = element("div", "pictures");
    // Of many the last ones, as they are what it came to.
    const from = Math.max(0, all.length - SHOWN);
    all.slice(from).forEach((one, k) => {
      const tile = element("button", ""), img = element("img");
      tile.type = "button";
      tile.setAttribute("aria-label", t("Picture ", "그림 ") + (from + k + 1) + " / " + all.length);
      img.alt = "";
      tile.append(img);
      if (!k && from) tile.append(element("span", "", "+" + from));
      const get = async () => {
        tile.classList.remove("failed");
        try { img.src = await look1(v, one); await img.decode(); tile.classList.add("there"); } catch { tile.classList.add("failed"); }
      };
      wanted.set(tile, get);
      near.observe(tile);
      tile.addEventListener("click", () => tile.classList.contains("failed") ? get() : large(v, all, from + k));
      strip.append(tile);
    });
    return strip;
  }

  // ---- One text of either. Of an agent's turn only the last one stands there whole when the page comes: the others are one press away.
  // One that comes while somebody looks stays as it is, so that nothing folds under their eyes.

  const isLast = (all, n) => !all[n + 1] || all[n + 1].me;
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
    const whole = () => { const all = element("div", "words"); if (it.pictures && it.pictures.length) all.append(pictures(it)); all.append(words(it.text)); return all; };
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
    for (const it of v.said) { if (it.me || !all.length) all.push({ me: it.me ? it : null, its: [] }); if (!it.me) all[all.length - 1].its.push(it); }
    const shown = all.findLast(it => it.its.length);
    for (const turn of all) if (turn.its.length) work(v, turn, turn === shown, turn === all[all.length - 1]);
  }
  function work(v, { me, its }, isNow, isLast) {
    // It belongs to what the person said. The first page can begin after that.
    const key = me || (v.loose ||= {}), last = its[its.length - 1], goesOn = isLast && !v.agent && hooks.works();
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
    if (took) parts.push(element("span", "", t("Took ", "") + long(took) + t("", " 걸림")));
    if (used) parts.push(element("span", "", t(short(used) + " tokens", "토큰 " + short(used))));
    if (ran) parts.push(element("span", "", count(ran, "command", "commands", "명령")));
    const opens = (name, text) => { const it = button("", text, () => { key.panel = key.panel === name ? "" : name; turns(); }); it.setAttribute("aria-expanded", String(key.panel === name)); parts.push(it); };
    if (edited.length) opens("files", count(edited.length, "edit", "edits", "고침"));
    if (agents.length) opens("agents", count(agents.length, "agent", "agents", "에이전트"));
    if (its.length > 1) { const it = button("", count(its.length - 1, "text between", "texts between", "사이의 말"), () => { key.open = !key.open; turns(); }); it.setAttribute("aria-expanded", String(key.open)); parts.push(it); }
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
      const it = all.find(it => it.call === call), title = name || t("Agent", "에이전트");
      if (!it) return element("p", "", title);
      const row = button("agent", "", () => enter(it.id, title));
      const how = it.over ? [t("done", "끝남"), it.began && it.moved ? long(it.moved - it.began) : ""] : [t("last moved ", "마지막 움직임 ") + clock(it.moved || now, now)];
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
    of.firstElementChild.textContent = t("‹ Back", "‹ 돌아가기");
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
      Object.assign(v, { file: page.file, begin: page.begin, end: page.end, said: page.said, ran: page.ran, edited: page.edited, pictures: page.pictures || [], used: page.used, agents: page.agents });
      after(page);
      if (v === at) fill();
      return;
    }
    if (page.end === v.end) return;
    v.end = page.end;
    after(page, v.said[v.said.length - 1]);
    if (page.said.length) {
      page.said[0].ran += v.ran;
      for (const name of ["edited", "used", "agents"]) page.said[0][name].unshift(...v[name]);
      // What the agent looked at belongs to its next words, also when the person said something meanwhile.
      const its = page.said.find(it => !it.me);
      if (its) its.pictures = [...v.pictures, ...its.pictures];
      Object.assign(v, { ran: page.ran, edited: page.edited, used: page.used, agents: page.agents, pictures: its ? page.pictures : [...v.pictures, ...page.pictures] });
      v.said.push(...page.said);
      if (v === at) {
        list.append(...page.said.map(it => row(it, true)));
        if (!stuck) fresh += page.said.length;
      }
    } else { v.ran += page.ran; for (const name of ["edited", "used", "agents"]) v[name].push(...page[name]); v.pictures.push(...page.pictures); }
    if (v === at) tail();
  }

  const own = v => v.agent ? { agent: v.agent } : {};
  async function look() {
    clearTimeout(timer);
    timer = 0;
    const v = at;
    if (!v || document.hidden) return;
    if (v.reads) { v.again = true; return; }
    v.reads = true;
    try {
      const page = await hooks.ask(v.id, { ...own(v), ...v.file ? { file: v.file, after: v.end } : {} });
      if (kept.get(v.id) === (v.main || v)) take(v, page);
    } catch (error) { if (error.body && error.body.error === "no_chat" && v === at && !v.agent) { v.reads = false; return hooks.none(v.id); } }
    v.reads = false;
    if (v.again) { v.again = false; soon(); }
  }
  /// The screen changes many times while one text is written. After its last change the record can still be behind, so one look comes later.
  function soon() {
    if (!at) return;
    if (!timer) timer = setTimeout(look, 700);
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
        if (v.said.length) { v.said[0].ran += page.ran; for (const name of ["edited", "used", "agents"]) v.said[0][name].unshift(...page[name]); const its = v.said.find(it => !it.me); if (its) its.pictures = [...page.pictures, ...its.pictures]; }
        after(page);
        // What stood there without its beginning may have it now, and stays open or shut as it was.
        const loose = v.loose, open = page.said.findLast(it => it.me);
        if (loose && page.said.length && !v.said[0]?.me) { loose.work?.remove(); if (open) { open.open = loose.open; v.loose = null; } }
        v.said.unshift(...page.said);
        v.begin = page.begin;
        const height = box.scrollHeight, top = box.scrollTop;
        list.prepend(...page.said.map((it, n) => row(it, isLast(v.said, n))));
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
    down.textContent = fresh ? t(fresh + " new ↓", "새 말 " + fresh + " ↓") : t("Newest ↓", "맨 아래로 ↓");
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
  const grows = new ResizeObserver(() => { if (stuck && at) toEnd(); });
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
    stuck = false;
    field.value = "";
    arrows();
    found();
    // A phone brings its keyboard only in the press itself.
    field.focus();
  });
  function stop() {
    if (!finds) return;
    finds = null;
    clearTimeout(types);
    document.body.classList.remove("finds");
    hits.hidden = true;
    hits.replaceChildren();
    if (window.CSS && CSS.highlights) CSS.highlights.delete("found");
    field.blur();
    arrows();
  }
  /// From the end, or on from where the last look stopped.
  async function seek(more) {
    const f = finds, v = at, q = more ? f.asked : field.value.trim();
    if (!more && q === f.asked && f.is !== "failed") return;
    const turn = ++f.turn, isOn = () => finds === f && f.turn === turn;
    let all = more ? f.hits : [], begin = more ? f.begin : null;
    const want = all.length + 30, tell = is => { Object.assign(f, { asked: q, hits: all, begin, is }); found(); };
    if (!more) f.n = -1;
    if (!q) { begin = 0; return tell(""); }
    // The last list stays until there is another one, so that it doesn't flicker under each letter.
    f.is = "looks";
    count1();
    try {
      while (begin !== 0 && all.length < want) {
        const page = await hooks.find(v.id, { ...own(v), q, ...begin === null ? {} : { before: begin } });
        if (!isOn()) return;
        all = [...all, ...page.hits];
        begin = page.begin === begin ? 0 : page.begin;
        tell(begin !== 0 && all.length < want ? "looks" : "");
      }
    } catch { if (isOn()) tell("failed"); }
  }
  function count1() {
    const f = finds, n = f.hits.length;
    $("chat-count").textContent = f.is === "looks" && !n ? "…" : !f.asked ? "" : (f.n < 0 ? "" : f.n + 1 + " / ") + n + (f.begin ? "+" : "");
    $("chat-older").disabled = !n || f.n + 1 >= n && !f.begin;
    $("chat-newer").disabled = f.n < 1;
  }
  const small1 = text => text.toLowerCase();
  function found() {
    const f = finds, q = small1(f.asked);
    count1();
    if (!f.asked) { hits.hidden = true; hits.replaceChildren(); return; }
    // A list that only grew keeps what it has, and with that its place.
    if (hits.its !== f.hits[0] || !f.hits.length) { hits.replaceChildren(); hits.scrollTop = 0; }
    hits.its = f.hits[0];
    hits.querySelector("p")?.remove();
    for (let n = hits.childNodes.length; n < f.hits.length; n++) {
      const it = f.hits[n], line = element("span"), text = bare(/[*`#]/.test(q) ? it.text : it.text.replace(/[*`#]/g, "")), low = small1(text), about = element("small", "", it.me ? t("You · ", "나 · ") : t("Agent · ", "에이전트 · "));
      let from = 0;
      for (let k = low.indexOf(q); k >= 0; k = low.indexOf(q, from)) { line.append(text.slice(from, k), element("b", "", text.slice(k, k + q.length))); from = k + q.length; }
      line.append(text.slice(from));
      about.append(clock(it.at));
      const row = button("", "", () => go(n));
      row.append(about, line);
      hits.append(row);
    }
    const said = f.is === "failed" ? t("The Mac didn't answer. Search again.", "Mac이 답하지 않았습니다. 다시 찾아 주세요.") : f.is === "looks" ? t("Looking further back…", "더 앞을 찾는 중…") : f.hits.length ? "" : t("Nobody said that here.", "이 대화에 그런 말이 없습니다.");
    if (said) hits.append(element("p", "small", said));
    if (f.n < 0) hits.hidden = false;
  }
  /// To one of them.
  async function go(n) {
    const f = finds, v = at;
    if (!f) return;
    if (n >= f.hits.length && f.begin) await seek(true);
    const it = f.hits[n];
    if (finds !== f || !it) return;
    f.n = n;
    field.blur();
    count1();
    if (it.line >= v.end) await look();
    while (finds === f && f.n === n && v === at && v.begin > it.line) {
      const was = v.begin;
      if (v.earlier) await new Promise(done => setTimeout(done, 50)); else { await earlier(it.line); if (v.begin === was) break; }
    }
    if (finds !== f || f.n !== n || v !== at) return;
    hits.hidden = true;
    const its = v.said.filter(one => one.line === it.line)[it.n];
    if (!its) return;
    if (its.key) its.key.open = true;
    turns();
    its.unfold();
    const place = mark(its.row, small1(f.asked)) || its.row;
    stuck = false;
    box.scrollTop += place.getBoundingClientRect().top - box.getBoundingClientRect().top - box.clientHeight * .3;
    arrows();
  }
  /// Marks the words in one text, and gives the place of the first.
  function mark(row, q) {
    const walk = document.createTreeWalker(row.querySelector(".said, .words") || row, NodeFilter.SHOW_TEXT), nodes = [];
    let all = "";
    while (walk.nextNode()) { nodes.push([all.length, walk.currentNode]); all += walk.currentNode.data; }
    const low = small1(all), ranges = [], place = at => { const [from, node] = nodes.findLast(it => it[0] <= at); return [node, Math.min(at - from, node.length)]; };
    for (let k = low.indexOf(q); k >= 0 && ranges.length < 200; k = low.indexOf(q, k + q.length)) { const it = new Range(); it.setStart(...place(k)); const [node, end] = place(k + q.length - 1); it.setEnd(node, Math.min(end + 1, node.length)); ranges.push(it); }
    if (window.CSS && CSS.highlights && window.Highlight) CSS.highlights.set("found", new Highlight(...ranges));
    return ranges[0];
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
    },
    /// The session that is on the page as a conversation, or none.
    show(id) {
      if ((at && at.id) === (id || null) || !at && !id) return;
      clearTimeout(timer);
      clearTimeout(late);
      timer = 0;
      of.hidden = true;
      stop();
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
