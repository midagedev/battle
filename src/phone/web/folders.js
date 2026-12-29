"use strict";
// Where the next session is to start: every project that the Mac knows, on a page of its own. docs/WHY.md 235.

const battleFolders = (() => {
  const $ = id => document.getElementById(id);
  /// How many are called recent. The others go by time as well, but nobody has to read them one by one.
  const RECENT = 12;
  let on = null, t = english => english, many = one => one;

  // ---- Finding. Every letter is the key that makes it on a Korean keyboard. So a syllable that isn't finished begins a finished one, and what was
  // written with the keyboard in the other language is the same as if it wasn't.

  const FIRST = "r r s e e f a q q t t d w w c z x v g".split(" "), MIDDLE = "k o i o j p u p h hk ho hl y n nj np nl b m ml l".split(" ");
  const LAST = ["", ..."r r rt s sw sg e f fr fa fq ft fx fv fg a q qt t t d w c z x v g".split(" ")];
  const ALONE = [..."r r rt s sw sg e e f fr fa fq ft fx fv fg a q q qt t t d w w c z x v g".split(" "), ...MIDDLE];
  const small = text => text.normalize("NFC").toLowerCase();
  const syllable = c => { const at = c.charCodeAt(0) - 0xac00; return at >= 0 && at < 11172 ? at : -1; };
  function keys(text) {
    let out = "";
    for (const c of small(text)) {
      const at = syllable(c);
      out += at >= 0 ? FIRST[Math.floor(at / 588)] + MIDDLE[Math.floor(at % 588 / 28)] + LAST[at % 28] : ALONE[c.charCodeAt(0) - 0x3131] || c;
    }
    return out;
  }
  const initials = text => [...small(text)].map(c => syllable(c)).filter(at => at >= 0).map(at => FIRST[Math.floor(at / 588)]).join("");
  const wordsOf = text => small(text).split(/\s+/).filter(Boolean).map(word => ({ keys: keys(word), are: /^[ㄱ-ㅎ]+$/.test(word) }));

  const begins = (text, at) => !at || !/[\p{L}\p{N}]/u.test(text[at - 1]);
  /// The fewest slips with which `word` is somewhere in `text`. Two letters in the wrong order are one.
  function slips(word, text) {
    let two = [], one = new Array(text.length + 1).fill(0);
    for (let i = 1; i <= word.length; i++) {
      const row = [i];
      for (let j = 1; j <= text.length; j++) {
        row[j] = Math.min(one[j] + 1, row[j - 1] + 1, one[j - 1] + (word[i - 1] !== text[j - 1]));
        if (i > 1 && j > 1 && word[i - 1] === text[j - 2] && word[i - 2] === text[j - 1]) row[j] = Math.min(row[j], two[j - 2] + 1);
      }
      [two, one] = [one, row];
    }
    return Math.min(...one);
  }
  function isShort(word, name) {
    let at = [...name].findIndex((c, n) => c === word[0] && begins(name, n));
    for (let n = 1; at >= 0 && n < word.length; n++) at = name.indexOf(word[n], at + 1);
    return at >= 0;
  }
  const NEARLY = 4;
  /// How well a word fits, 0 the best, or `Infinity`. From [`NEARLY`] on it isn't there as it was written.
  function fit({ keys: word, are }, it) {
    // Consonants alone are most likely meant as such.
    if (are && it.initials.includes(word)) return 0;
    let at = it.name.indexOf(word), isIn = at >= 0;
    if (!at) return are ? 1 : 0;
    for (; at >= 0; at = it.name.indexOf(word, at + 1)) if (begins(it.name, at)) return 1;
    if (isIn) return 2;
    if (it.path.includes(word)) return 3;
    if (word.length > 3 && slips(word, it.name) <= (word.length > 7 ? 2 : 1)) return NEARLY;
    return word.length > 1 && isShort(word, it.name) ? NEARLY + 1 : Infinity;
  }
  const known = new WeakMap();
  function lettersOf(f) {
    if (!known.has(f)) known.set(f, { name: keys(f.name), initials: initials(f.name), path: keys(f.path) });
    return known.get(f);
  }
  /// Those that fit, the best first, and what is only nearly it if nothing else is there.
  function find(all, text) {
    const words = wordsOf(text);
    const found = all.map(f => [Math.max(...words.map(word => fit(word, lettersOf(f)))), f]).filter(it => it[0] < Infinity).sort((a, b) => a[0] - b[0]);
    const exact = found.filter(it => it[0] < NEARLY);
    return (exact.length ? exact : found).map(it => it[1]);
  }

  // ---- What one reads

  /// So much of the way to a folder as tells it from the others with its name, or else the folder that it is in.
  function above(f, all) {
    const way = path => path.split(/[/\\]/).slice(0, -1), own = way(f.path), others = all.filter(it => it !== f && it.name === f.name).map(it => way(it.path));
    let n = 1;
    while (n < own.length && others.some(it => it.slice(-n).join("/") === own.slice(-n).join("/"))) n++;
    return own.slice(-n).filter(Boolean).join("/") || "/";
  }

  function row(f, all, twice, showsWay) {
    const it = document.createElement("button"), put = (name, text) => { if (!text) return; const one = document.createElement("span"); one.className = name; one.textContent = text; it.append(one); };
    it.type = "button";
    it.className = "folder";
    put("name", f.name);
    put("of", showsWay || twice.has(f.name) ? above(f, all) : "");
    const open = on.count(f);
    put("how", [open && many("{n} open", "{n} open", { n: open }), !f.near && f.at && on.ago(f.at)].filter(Boolean).join(" · "));
    if (f === on.now()) it.setAttribute("aria-current", "true");
    it.addEventListener("click", () => on.choose(f));
    return it;
  }
  const title = text => { const it = document.createElement("h2"); it.textContent = text; return it; };

  let shown = [];
  function draw() {
    const all = on.all(), text = $("folders-words").value.trim(), box = $("folders-all"), names = new Set(), twice = new Set();
    for (const f of all) { if (names.has(f.name)) twice.add(f.name); names.add(f.name); }
    const one = (f, showsWay) => row(f, all, twice, showsWay);
    if (text) {
      shown = find(all, text);
      const words = wordsOf(text), byWay = f => words.some(word => fit(word, lettersOf(f)) === 3);
      box.replaceChildren(...shown.map(f => one(f, byWay(f))));
      if (!shown.length) { const none = document.createElement("p"); none.className = "small"; none.textContent = t("No project is called that. One that battle doesn't know yet has to be opened on the Mac once."); box.append(none); }
      return;
    }
    const used = all.filter(f => !f.near), recent = used.slice(0, RECENT), rest = [...used.slice(RECENT), ...all.filter(f => f.near)].sort((a, b) => (b.at || 0) - (a.at || 0));
    shown = [...recent, ...rest];
    box.replaceChildren(...recent.length ? [title(t("Recent", { as: "projects" })), ...recent.map(f => one(f))] : [], ...rest.length ? [title(t("Other projects")), ...rest.map(f => one(f))] : []);
  }

  function open() {
    $("folders-words").value = "";
    draw();
    $("folders-all").scrollTop = 0;
  }
  function begin(hooks) {
    on = hooks;
    ({ t, many } = hooks);
    $("folders-words").addEventListener("input", () => { draw(); $("folders-all").scrollTop = 0; });
    // The best of what was found, with the keyboard alone.
    $("folders-seek").addEventListener("submit", event => { event.preventDefault(); if ($("folders-words").value.trim() && shown.length) on.choose(shown[0]); });
  }
  return { begin, open, draw, find, above };
})();
