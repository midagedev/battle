"use strict";
// Text with marks for headings, lists, tables and code, as an agent writes it: in a conversation, and in a file that ends in `.md`. All of it
// goes on the page as text and never as HTML. Code has its colours here too, also that of a file.

const battleWords = (() => {
  const element = (tag, name, text) => { const it = document.createElement(tag); if (name) it.className = name; if (text !== undefined) it.textContent = text; return it; };
  let hooks = null;

  // ---- Colours. The browser paints ranges, so that no word needs an element. One that can't has plain text.

  const HASH = /^(py|sh|bash|zsh|fish|rb|pl|r|toml|ya?ml|conf|cfg|ini|nix|cmake|tf|makefile|dockerfile|gitignore)$/, DASH = /^(sql|lua|hs)$/, MARKS = /^(html?|svg|xml|plist|vue|svelte)$/;
  const WORDS = "abstract|and|as|async|await|break|case|catch|class|const|continue|def|default|defer|delete|do|elif|else|end|enum|except|export|extends|extern|false|final|finally|fn|for|from|func|function|" +
    "go|guard|if|impl|implements|import|in|include|interface|is|lambda|let|loop|match|mod|module|move|mut|new|nil|none|not|null|or|package|pass|private|protected|protocol|pub|public|raise|ref|return|select|self|" +
    "static|struct|super|switch|then|this|throw|trait|true|try|type|typedef|typeof|union|unsafe|use|using|val|var|void|where|while|with|yield";
  /// As people name them above code, where that isn't the ending of a file.
  const NAMED = { rust: "rs", rattle: "rt", python: "py", shell: "sh", console: "sh", shellscript: "sh", ruby: "rb", perl: "pl", haskell: "hs", docker: "dockerfile", make: "makefile", hcl: "tf", patch: "diff" };
  const PARTS = ["note", "text", "number", "word", "gone"];
  function grammar(name) {
    const kind = NAMED[name] || name;
    if (kind === "diff") return /^((?:diff |index |--- |\+\+\+ ).*)|^(\+.*)|^(@@.*)|(?!)(.)|^(-.*)/gm;
    const note = HASH.test(kind) ? "#.*" : DASH.test(kind) ? "--.*|/\\*[^]*?\\*/" : MARKS.test(kind) ? "<!--[^]*?-->" : "//.*|/\\*[^]*?\\*/";
    // An apostrophe in Rust also begins a lifetime.
    const quoted = /^r[st]$/.test(kind) ? "'(?:\\\\[^']{1,9}|[^'\\\\\\n])'" : "'(?:\\\\.|[^'\\\\\\n])*'|`(?:\\\\.|[^`\\\\])*`";
    return new RegExp(`(${note})|("(?:\\\\.|[^"\\\\\\n])*"|${quoted})|\\b(\\d[\\w.]*)|\\b(${WORDS})\\b`, "g" + (DASH.test(kind) ? "i" : ""));
  }
  /// `node` is the text on the page. What comes back is for `unpaint`.
  function paint(node, how) {
    const it = { ranges: [], is: true };
    if (!window.Highlight || !how || !node) return it;
    const all = node.data.matchAll(how);
    // A few at a time, as Safari takes long over many, and a finger waits for it.
    const some = () => {
      if (!it.is) return;
      for (let n = 0; n < 500; n++) {
        const { value: found, done } = all.next();
        if (done) return;
        const part = "file-" + PARTS[PARTS.findIndex((_, k) => found[k + 1])];
        const range = new StaticRange({ startContainer: node, startOffset: found.index, endContainer: node, endOffset: found.index + found[0].length });
        if (!CSS.highlights.has(part)) CSS.highlights.set(part, new Highlight());
        CSS.highlights.get(part).add(range);
        it.ranges.push([part, range]);
      }
      setTimeout(some, 16);
    };
    some();
    return it;
  }
  function unpaint(it) {
    if (!it) return;
    it.is = false;
    for (const [name, range] of it.ranges) CSS.highlights.get(name)?.delete(range);
    it.ranges = [];
  }

  // ---- What costs something waits until it is nearly in sight, and what has gone from the page gives everything back.

  const watches = new WeakMap(), wanted = new WeakMap();
  /// `act` hears whether it is near, and at last `null`.
  function near(root, it, act) {
    if (!watches.has(root)) {
      const its = new Set(), watch = new IntersectionObserver(all => {
        for (const { target, isIntersecting } of all) if (target.isConnected) wanted.get(target)?.(isIntersecting);
        // The browser says nothing of one that goes from the page while it is out of sight.
        for (const it of its) if (!it.isConnected) { its.delete(it); watch.unobserve(it); wanted.get(it)?.(null); }
      }, { root, rootMargin: "400px 0px" });
      watches.set(root, { its, watch });
    }
    const { its, watch } = watches.get(root);
    wanted.set(it, act);
    its.add(it);
    watch.observe(it);
  }

  // ---- Which names are files. They look like the words around them until the Mac says that a press would open something. The letters stay
  // the same, so nothing moves.

  const files = new Map();
  let queue = [], asking = false;
  function check(all, id) {
    for (const it of all.querySelectorAll("a[data-name], [data-picture]")) { if (it.dataset.name) it.classList.add("maybe"); queue.push([id, it]); }
    if (!asking) names();
    return all;
  }
  async function names() {
    asking = true;
    // What is drawn in one go is asked in one.
    await null;
    while (queue.length) {
      const session = queue[0][0], some = queue.filter(it => it[0] === session), id = it => session + " " + it, now = Date.now(), its = it => it.dataset.name || it.dataset.picture;
      queue = queue.filter(it => it[0] !== session);
      // One that wasn't there may have been made since.
      const isKnown = name => { const it = files.get(id(name)); return it && now - it.at < (it.is ? 300000 : 5000); };
      const all = [...new Set(some.map(it => its(it[1])))].filter(it => !isKnown(it));
      try {
        for (let n = 0; n < all.length; n += 64) {
          const part = all.slice(n, n + 64), said = await hooks.files(session, part);
          part.forEach((name, k) => files.set(id(name), { at: now, is: said[k] }));
        }
      } catch { /* a press says what is the matter */ }
      if (files.size > 2000) files.clear();
      for (const [, it] of some) {
        const known = files.get(id(its(it)));
        if (it.dataset.picture) { if (known && known.is) it.found(session, known.is); }
        else if (known && known.is === null) it.replaceWith(...it.childNodes);
        else if (known && known.is) it.replaceWith(hooks.file(known.is, it.textContent));
        else it.classList.toggle("maybe", !/^[~\/]/.test(it.dataset.name));
      }
    }
    asking = false;
  }

  // ---- The marks.

  const INLINE = /`([^`\n]+)`|\*\*(.+?)\*\*|(!?)\[([^\]\n]*)\]\((?:<([^>\n]+)>|((?:[^()\s]|\([^()\s]*\))+))(?:\s+"[^"\n]*")?\)|~~(?=\S)([^~\n]+)~~|(?<![\w*\/])\*(?=[^\s*])([^*\n]*[^\s*])\*(?![\w*\/])|(?<![\w\/.])_(?=[^\s_])([^_\n]*[^\s_])_(?![\w\/.])/g;
  /// In code nearly anything may be the name of a file, as the Mac is asked whether there is one.
  const NAME = /^(?=.*[.\/])[\p{L}\p{N}_.@+~\/ -]{2,200}(:\d+(-\d+)?)?$/u;
  const slug = text => text.toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, "").trim().replace(/\s/g, "-");
  /// A path as it is written in a file of this folder.
  function within(folder, path) {
    if (!folder || /^[~\/]/.test(path)) return path;
    const all = [];
    for (const it of (folder + "/" + path).split("/")) if (it === "..") all.pop(); else if (it && it !== ".") all.push(it);
    return "/" + all.join("/");
  }
  /// Where a link goes that has no scheme is a file on the Mac, by the rules of whoever wrote it: with `%20`, and the line as `#L12`.
  function link(to, said, how) {
    const text = said.replace(/`/g, "");
    if (/^[a-z][a-z0-9+.-]+:/i.test(to) && !/^[\w.-]+\.\w+:\d+(:\d+)?$/.test(to)) return hooks.link(to, text || to);
    let path = to;
    try { path = decodeURIComponent(to); } catch { /* it is meant as it is */ }
    if (path.startsWith("#")) {
      if (!how.isFile) return text;
      const it = element("a", "", text);
      it.href = "#";
      it.addEventListener("click", event => {
        event.preventDefault();
        const place = [...how.root.querySelectorAll(".head")].find(it => slug(it.textContent) === path.slice(1).toLowerCase());
        if (place) how.root.scrollTop += place.getBoundingClientRect().top - how.root.getBoundingClientRect().top - 16;
      });
      return it;
    }
    path = path.replace(/#L?(\d+)(?:[-:]?[LC]?\d+)*$/, ":$1").replace(/(:\d+){2,}$/, it => it.match(/:\d+/)[0]);
    if (how.isFile) path = path.replace(/[#?].*$/, "");
    return hooks.file(within(how.folder, path), text || path);
  }
  /// One in a file. Until it is there, and if it never is, its words stand for it. Nothing is loaded from elsewhere.
  function picture(to, text, how) {
    if (/^[a-z][a-z0-9+.-]+:/i.test(to)) return link(to, text || to, how);
    const it = element("span", "shown", text || to);
    let path = to;
    try { path = decodeURIComponent(to); } catch { /* it is meant as it is */ }
    it.dataset.picture = within(how.folder, path.replace(/[#?].*$/, ""));
    it.found = (id, path) => near(how.root, it, async is => {
      if (is === null) { if (it.url) URL.revokeObjectURL(it.url); it.url = ""; }
      if (!is || it.asked) return;
      it.asked = true;
      try {
        it.goes = (next, isTurn) => hooks.open(path, text || path.split("/").pop(), next, isTurn);
        const bytes = await hooks.picture(id, path), img = element("img"), button = element("button");
        if (!it.isConnected) return;
        img.src = it.url = URL.createObjectURL(bytes);
        img.alt = text;
        await img.decode();
        button.type = "button";
        button.append(img);
        button.addEventListener("click", () => hooks.press(it, [...how.root.querySelectorAll(".shown")]));
        it.replaceChildren(button);
      } catch { /* its words are still there */ }
    });
    return it;
  }
  function inline(text, how) {
    const all = [], inner = (tag, text) => { const it = element(tag); it.append(...inline(text, how)); all.push(it); };
    let from = 0;
    for (const it of text.matchAll(INLINE)) {
      all.push(...plain(text.slice(from, it.index), how));
      if (it[1]) { const code = element("code"); code.append(...(NAME.test(it[1]) ? [hooks.file(it[1].replace(/(:\d+)-\d+$/, "$1"), it[1])] : hooks.linked(it[1]))); all.push(code); }
      else if (it[2]) inner("b", it[2]);
      else if (it[7]) inner("s", it[7]);
      else if (it[8] || it[9]) inner("i", it[8] || it[9]);
      else if (it[3] && how.isFile) all.push(picture(it[5] || it[6], it[4], how));
      else all.push(link(it[5] || it[6], it[4], how));
      from = it.index + it[0].length;
    }
    all.push(...plain(text.slice(from), how));
    return all;
  }
  const plain = (text, how) => hooks.linked(how.isFile ? text.replace(/\\([\\`*_{}[\]()#+.!|<>~-])/g, "$1") : text);
  const cells = line => line.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/).map(it => it.trim());

  /// The HTML that people put into such files is left out, but for what it says.
  function bare(line) {
    return line.split(/(`[^`\n]+`)/).map((it, n) => n % 2 ? it : it
      .replace(/<img\b[^>]*>/gi, it => { const of = name => (new RegExp(`\\b${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)')`, "i").exec(it) || []).slice(1).find(Boolean) || ""; return of("src") ? `![${of("alt")}](<${of("src")}>)` : ""; })
      .replace(/<a\b[^>]*\bhref\s*=\s*"([^"]+)"[^>]*>([^<[\]]*)<\/a>/gi, "[$2](<$1>)").replace(/<(https?:\/\/[^\s>]+)>/g, "$1")
      .replace(/<summary>(.*?)<\/summary>/gi, "**$1**").replace(/<\/?(?:p|div|center|details|summary|picture|source|sub|sup|kbd|br|hr|a|b|i|em|strong|span|h[1-6]|ul|ol|li|table|thead|tbody|tr|td|th|video)\b[^>]*>/gi, " ")
      // A picture that is a link: what it says goes there.
      .replace(/\[!\[([^\]\n]*)\]\([^()\s]*\)\]\(([^()\s]+)\)/g, "[$1]($2)")).join("");
  }

  function code(said, name, how) {
    const box = element("div", "code"), copy = element("button", "", t("Copy", "복사")), pre = element("pre", "", said);
    copy.type = "button";
    copy.addEventListener("click", async () => {
      let good = true;
      try { await navigator.clipboard.writeText(said); } catch { good = false; }
      copy.textContent = good ? t("Copied", "복사함") : t("Not allowed", "막혔습니다");
      setTimeout(() => { copy.textContent = t("Copy", "복사"); }, 1500);
    });
    box.append(pre, copy);
    // A long line with colours in it is what Safari on an iPhone never comes back from.
    if (said && /^[a-z0-9+#]+$/.test(name) && !/^(te?xt|plain|plaintext|output|log|md|markdown|mermaid)$/.test(name) && !said.split("\n").some(it => it.length > 2000)) {
      let painted = null;
      near(how.root, box, is => { if (is && !painted) painted = paint(pre.firstChild, grammar(name)); else if (!is) { unpaint(painted); painted = null; } });
    }
    return box;
  }

  /// `how` has the session `id`, the `root` that scrolls, and of a file `isFile` and its `folder`.
  function make(text, how) {
    const out = document.createDocumentFragment(), lines = text.replace(/\r\n?/g, "\n").split("\n");
    let block = null, first = 0, isHidden = false;
    const add = (tag, name, words) => { const it = element(tag, name); it.append(...inline(words, how)); out.append(it); return it; };
    if (how.isFile && lines[0] === "---") {
      const end = lines.indexOf("---", 1);
      if (end > 0) { out.append(code(lines.slice(1, end).join("\n"), "yaml", how)); first = end + 1; }
    }
    for (let n = first; n < lines.length; n++) {
      const fence = /^(\s*)(```+|~~~+)\s*([^\s`{]*)/.exec(lines[n]);
      if (fence && !isHidden) {
        const all = [], isEnd = line => { const it = line.trim(); return it.startsWith(fence[2]) && !it.replace(/[`~]/g, ""); };
        while (++n < lines.length && !isEnd(lines[n])) all.push(lines[n].startsWith(fence[1]) ? lines[n].slice(fence[1].length) : lines[n].trimStart());
        const said = all.join("\n"), name = fence[3].toLowerCase(), box = code(said, name, how);
        out.append(name === "mermaid" && said.trim() ? battleDrawing.wrap(box, said, how.root) : box);
        block = null;
        continue;
      }
      let line = lines[n];
      if (how.isFile) {
        if (isHidden) { const end = line.indexOf("-->"); if (end < 0) continue; line = line.slice(end + 3); isHidden = false; }
        line = line.replace(/<!--.*?-->/g, "");
        const begin = line.indexOf("<!--");
        if (begin >= 0 && !line.slice(0, begin).includes("`")) { line = line.slice(0, begin); isHidden = true; }
        const was = line;
        line = bare(line);
        if (was.trim() && !line.trim()) { block = null; continue; }
      }
      if (!line.trim()) { block = null; continue; }
      if (line.trim().startsWith("|") && /^[\s|:-]+$/.test(lines[n + 1] || "") && lines[n + 1].includes("-")) {
        const wide = element("div", "wide"), table = element("table"), head = element("tr");
        for (const it of cells(line)) { const cell = element("th"); cell.append(...inline(it, how)); head.append(cell); }
        table.append(head);
        for (n += 2; n < lines.length && lines[n].trim().startsWith("|"); n++) {
          const row = element("tr");
          for (const it of cells(how.isFile ? bare(lines[n]) : lines[n])) { const cell = element("td"); cell.append(...inline(it.replace(/\\\|/g, "|"), how)); row.append(cell); }
          table.append(row);
        }
        n--;
        wide.append(table);
        out.append(wide);
        block = null;
        continue;
      }
      const head = /^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$/.exec(line), item = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(line);
      // A line below that underlines it makes a heading too, but only in a file: agents write a line there to part things.
      const under = how.isFile && !block && !item && /^(=+|-{3,})\s*$/.exec(lines[n + 1] || "");
      const title = (words, level) => { const it = add("p", "head h" + level, words); it.setAttribute("role", "heading"); it.setAttribute("aria-level", level); block = null; };
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) { out.append(element("hr")); block = null; }
      else if (head) title(head[2], head[1].length);
      else if (under) { title(line.trim(), under[1][0] === "=" ? 1 : 2); n++; }
      else if (item) {
        const task = /^\[([ xX])\]\s+(.*)$/.exec(item[3]), it = add("p", "item", task ? task[2] : item[3]), deep = Math.min(3, Math.floor(item[1].replace(/\t/g, "    ").length / 2));
        it.prepend(element("span", "mark", task ? (task[1] === " " ? "☐" : "☑") : /\d/.test(item[2]) ? item[2] : "•"));
        if (deep) it.classList.add("in");
        if (deep > 1) it.classList.add("in" + deep);
        block = it;
      }
      else if (block) block.append(" ", ...inline(line.trim().replace(/^>\s?/, ""), how));
      else block = add("p", /^\s*>/.test(line) ? "quiet" : "", line.trim().replace(/^>\s?/, ""));
    }
    return check(out, how.id);
  }

  return { begin(all) { hooks = all; }, make, near, grammar, paint, unpaint, show: (...it) => hooks.show(...it) };
})();
