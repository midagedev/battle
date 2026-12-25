"use strict";
// Diagrams that are written as Mermaid. What draws them is large, so battle hasn't got it: at the first press the phone loads it, by itself
// and just this version of it, keeps it, and from then on draws without asking anybody. It runs in a frame that has an origin of its own,
// no network and nothing of battle's: `drawing.html`. Out of there comes a picture, and here it is shown as one, where no script runs.

const battleDrawing = (() => {
  /// `HEADERS` in api.rt lets this page load just that. Another version has another hash, and asks for another press.
  const FROM = "https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js", HASH = "sha384-EOXBFmc3gx5mb+vn0vPvvGqACToJD24hhacX5Yx+8NUUQrHIle/Qi5Bg9o3zKwW2", KEPT = "drawing";
  const element = (tag, name, text) => { const it = document.createElement(tag); if (name) it.className = name; if (text !== undefined) it.textContent = text; return it; };
  const plain = (text, act) => { const it = element("button", "", text); it.type = "button"; it.addEventListener("click", act); return it; };

  const quiet = (text, act) => { const it = plain(text, act); it.className = "plain"; return it; };

  // ---- What draws.

  let code = null;
  const isIt = async bytes => btoa(String.fromCharCode(...new Uint8Array(await crypto.subtle.digest("SHA-384", bytes)))) === HASH.slice(7);
  /// Where the phone keeps it. Not in the `caches` of the browser: Safari's engine forgets those with the page if it keeps nothing on disk.
  const kept = (how, act) => new Promise((done, fail) => {
    const it = indexedDB.open(KEPT, 1);
    it.onupgradeneeded = () => it.result.createObjectStore("code");
    it.onerror = () => fail(it.error);
    it.onsuccess = () => {
      const all = it.result, step = all.transaction("code", how), said = act(step.objectStore("code"));
      step.oncomplete = () => { all.close(); done(said.result); };
      step.onabort = () => { all.close(); fail(step.error); };
    };
  });
  /// Out of what the phone keeps. It never asks the network.
  const has = () => code ||= (async () => {
    const bytes = await kept("readonly", it => it.get(FROM));
    if (bytes && await isIt(bytes)) return new TextDecoder().decode(bytes);
    // Another version, or something else.
    await kept("readwrite", it => it.clear());
    return null;
  })().catch(() => null).then(it => { if (!it) code = null; return it; });
  /// Only after a press.
  async function get() {
    const answer = await fetch(FROM, { integrity: HASH, mode: "cors", credentials: "omit", referrerPolicy: "no-referrer", redirect: "error", signal: AbortSignal.timeout(120000) });
    if (!answer.ok) throw new Error("status " + answer.status);
    const bytes = await answer.arrayBuffer();
    if (!await isIt(bytes)) throw new Error("another file");
    // A phone without room for it draws all the same, until the page is closed.
    try { await kept("readwrite", it => it.put(bytes, FROM)); } catch { /* as said */ }
    code = Promise.resolve(new TextDecoder().decode(bytes));
  }

  // ---- The frame. It is there while something is drawn, and a minute more.

  let frame = null, rest = 0, last = Promise.resolve(), count = 0;
  const drawn = new Map();
  function away() { clearTimeout(rest); if (frame) frame.remove(); frame = null; }
  /// Its next word that is the one, or an error.
  const hears = (from, isOne) => new Promise((done, fail) => {
    const end = () => { clearTimeout(late); removeEventListener("message", hear); };
    const hear = event => { if (event.source === from.contentWindow && event.data && isOne(event.data)) { end(); done(event.data); } };
    const late = setTimeout(() => { end(); fail(new Error("slow")); }, 15000);
    addEventListener("message", hear);
  });
  async function opened() {
    if (frame) return frame;
    const text = await has(), it = element("iframe", "draws");
    if (!text) throw new Error("none");
    it.setAttribute("sandbox", "allow-scripts");
    it.setAttribute("aria-hidden", "true");
    it.tabIndex = -1;
    it.src = "/drawing";
    frame = it;
    const isUp = hears(it, said => said.is === "up");
    document.body.append(it);
    await isUp;
    const isReady = hears(it, said => said.is === "ready");
    it.contentWindow.postMessage({ code: text }, "*");
    await isReady;
    return it;
  }
  function colours(by) {
    const all = getComputedStyle(by), of = name => all.getPropertyValue("--" + name).trim(), page = of("back") || of("page"), [r, g, b] = [1, 3, 5].map(n => parseInt(page.slice(n, n + 2), 16));
    return { darkMode: r * 3 + g * 6 + b < 1280, background: page, mainBkg: of("strip"), primaryColor: of("strip"), primaryTextColor: of("name"), primaryBorderColor: of("quiet"), lineColor: of("quiet"), textColor: of("name"), titleColor: of("name"),
      secondaryColor: of("ground"), tertiaryColor: of("ground"), clusterBkg: of("ground"), clusterBorder: of("line"), edgeLabelBackground: page, noteBkgColor: of("ground"), noteTextColor: of("name"), noteBorderColor: of("quiet"),
      actorBkg: of("strip"), actorTextColor: of("name"), signalColor: of("name"), signalTextColor: of("name"), labelBoxBkgColor: of("strip"), activationBkgColor: of("strip"), errorTextColor: of("fail"),
      pie1: of("blue"), pie2: of("green"), pie3: of("cyan"), pie4: of("faint"), pieSectionTextColor: page, pieStrokeColor: page, pieOuterStrokeColor: page, fontSize: "14px" };
  }
  /// One after the other.
  function draw(text, vars) {
    const key = JSON.stringify([text, vars]);
    if (drawn.has(key)) return drawn.get(key);
    const it = last.then(async () => {
      clearTimeout(rest);
      try {
        const to = await opened(), n = ++count, said = hears(to, it => it.n === n);
        to.contentWindow.postMessage({ n, text, vars }, "*");
        const { svg, width, height, bad } = await said;
        if (bad) return { bad: true };
        return { bytes: new Blob([svg], { type: "image/svg+xml" }), width, height };
      } catch (error) { away(); drawn.delete(key); throw error; }
      finally { rest = setTimeout(away, 60000); }
    });
    last = it.catch(() => {});
    drawn.set(key, it);
    if (drawn.size > 40) drawn.delete(drawn.keys().next().value);
    return it;
  }

  // ---- On the page: first what is written there, and once it can be drawn, the picture. The other of both is one press away.

  const live = new Set();
  /// `box` shows the text.
  function wrap(box, text, root) {
    const it = element("div", "diagram"), foot = element("div", "acts");
    let isNear = false, url = "", turn = 0, isSource = false, shown = "";
    const words = said => element("small", "", said);
    function source(...more) { it.replaceChildren(box, foot); foot.replaceChildren(...more); foot.hidden = !more.length; }
    const ask = said => source(plain(t("Draw", "그리기"), load), words(said || t("Once, about 1 MB from cdn.jsdelivr.net. Then it stays on this phone.", "처음 한 번만 cdn.jsdelivr.net에서 약 1MB를 받아 이 폰에 둡니다.")));
    async function load() {
      source(words(t("Getting what draws it…", "그리는 도구를 받는 중…")));
      try { await get(); } catch { ask(t("It didn't come. Is the phone on the internet?", "받지 못했습니다. 인터넷 연결을 확인하고 다시 눌러 주세요.")); return; }
      for (const one of live) one();
    }
    async function show() {
      if (!isNear) return;
      const mine = ++turn;
      if (!await has()) { if (mine === turn) ask(); return; }
      const vars = colours(it), key = JSON.stringify(vars);
      if (shown === key || isSource) return;
      try {
        const made = await draw(text, vars);
        if (mine !== turn || !it.isConnected) return;
        if (made.bad) { source(words(t("Mermaid doesn't understand this one.", "Mermaid가 읽지 못하는 글입니다."))); return; }
        const img = element("img"), button = plain("", () => battleWords.show(made.bytes, t("Diagram", "다이어그램"))), old = url;
        url = img.src = URL.createObjectURL(made.bytes);
        img.alt = t("Diagram", "다이어그램");
        // The picture itself is twice as large, to stay sharp when it is made larger.
        img.width = Math.ceil(made.width);
        img.height = Math.ceil(made.height);
        button.className = "drawn";
        button.append(img);
        await img.decode();
        if (old) URL.revokeObjectURL(old);
        if (mine !== turn) return;
        shown = key;
        const picture = () => { isSource = false; it.replaceChildren(button, foot); foot.hidden = false; foot.replaceChildren(quiet(t("Source", "소스"), () => { isSource = true; source(quiet(t("Diagram", "그림"), picture)); })); };
        picture();
      } catch { if (mine === turn) source(plain(t("Draw", "그리기"), () => { shown = ""; show(); }), words(t("It couldn't be drawn.", "그리지 못했습니다."))); }
    }
    source();
    battleWords.near(root, it, is => {
      isNear = !!is;
      if (is === null) { live.delete(show); turn++; if (url) URL.revokeObjectURL(url); url = ""; } else if (is) { live.add(show); show(); }
    });
    return it;
  }
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { for (const one of live) one(); });

  return { wrap, get state() { return { frame: !!frame, drawn: drawn.size, live: live.size }; } };
})();
