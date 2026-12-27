"use strict";
// To speak instead of typing. One press begins; what is said stands there as text, and a word that was said alone sends it, takes the last
// of it back, or ends it. The phone only takes the sound: the Mac makes the text of it, by itself (`src/phone/voice.rt`), and says which of
// it was an order. docs/WHY.md 178.
//
// This file is loaded twice: by the page, and by the browser's audio thread, which knows no page and makes 16,000 samples a second of
// whatever the microphone has.

const battleVoice = typeof AudioWorkletProcessor === "function" ? null : (() => {
  const $ = id => document.getElementById(id);
  const RATE = 16000;
  /// Milliseconds: between two requests; without any sound from the microphone; without a word; without a finger on the
  /// screen, as others who talk nearby make words too; until it is said that nothing is heard.
  const STEP = 200, DEAF = 3000, IDLE = 60000, LEFT = 600000, UNHEARD = 7000;
  /// So much sound waits for a connection that is gone for a moment.
  const MOST = 20 * RATE;
  const can = !!(window.isSecureContext && navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.AudioWorkletNode);

  let on = null, t = english => english;
  /// This time: `v` is the session, `base` what was written before, `said` each piece, `now` what is not sure yet. `phase`: "opens", "hears", "ends".
  /// `goesOn`: for the Mac it is another one, which may begin in the middle of a sentence.
  let it = null, cues = { send: [], again: [], stop: [] }, touchedAt = 0;

  const rest = ms => new Promise(done => setTimeout(done, ms));
  const newName = () => [...crypto.getRandomValues(new Uint8Array(16))].map(n => n.toString(16).padStart(2, "0")).join("");

  // ---- The text. It is the session's draft all the while, so nothing is lost whatever happens.

  const joined = (...all) => all.map(one => one.trim()).filter(Boolean).join(" ");
  const textOf = its => { const said = joined(...its.said); return its.base && said ? its.base.replace(/[^\S\n]+$/, "") + (/\n\s*$/.test(its.base) ? "" : " ") + said : its.base || said; };
  function keep(its) { on.keep(its.v, textOf(its)); }

  // ---- What one sees

  const bars = [];
  let shown = [0, 0, 0];
  function drawBars(loud) {
    // From a quiet room to a voice nearby.
    const high = Math.min(1, Math.max(0, (20 * Math.log10(Math.max(loud, 1)) - 42) / 30));
    [.62, 1, .78].forEach((share, n) => {
      const to = Math.round((.3 + .7 * high * share) * 25) / 25;
      if (to !== shown[n]) bars[n].style.transform = `translateY(${100 * (1 - (shown[n] = to))}%)`;
    });
  }

  let lit = 0;
  /// The order that was heard stands out for a moment.
  function light(cue) {
    for (const one of $("voice-cues").querySelectorAll("[data-cue]")) one.classList.toggle("lit", one.dataset.cue === cue);
    clearTimeout(lit);
    if (cue) lit = setTimeout(light, 900, "");
  }

  function drawCues() {
    const box = $("voice-cues"), all = [["send", t("send", "보내기")], ["again", t("take back", "지우기")], ["stop", t("stop", "멈추기")]];
    // Of the words for it, one in the language that is spoken.
    const pick = words => words.find(word => /[가-힣]/.test(word) === (on.language() === "ko")) || words[0];
    box.replaceChildren(...all.filter(([cue]) => cues[cue].length).map(([cue, does]) => {
      const one = document.createElement("span"), word = document.createElement("b");
      one.dataset.cue = cue;
      word.textContent = t("“", "‘") + pick(cues[cue]) + t("”", "’");
      one.append(word, " " + does);
      return one;
    }));
  }

  function draw() {
    if (!it) return;
    const base = it.base.trim(), said = joined(...it.said), waits = it.phase === "opens" ? t("Getting ready", "준비하는 중") : it.phase === "ends" ? t("One moment", "마무리하는 중") : t("Listening", "듣는 중");
    $("voice-was").textContent = base ? base + " " : "";
    $("voice-said").textContent = said ? said + " " : "";
    $("voice-now").textContent = it.now;
    $("voice-text").classList.toggle("empty", !base && !said && !it.now);
    $("voice-none").textContent = it.phase === "opens" ? "" : it.unheard ? t("Nothing is heard. Speak closer to the phone", "소리가 들리지 않습니다. 폰에 더 가까이 말해 보세요") : t("Speak now", "말씀하세요");
    $("voice-how").textContent = waits;
    $("voice").dataset.phase = it.phase;
    $("voice-send").disabled = it.phase !== "hears" || !(base || said || it.now || on.hasMore(it.v));
    $("voice-again").disabled = it.phase !== "hears" || !it.said.length && !it.now;
    $("voice-stop").disabled = it.phase === "ends";
    $("voice-lang").textContent = on.language() === "ko" ? "한국어" : "English";
    $("voice-lang").disabled = it.phase !== "hears";
    const text = $("voice-text");
    text.scrollTop = text.scrollHeight;
  }

  // ---- The microphone. It is on only while the page listens.

  function quiet(its) {
    if (its.node) its.node.port.onmessage = null;
    if (its.stream) for (const track of its.stream.getTracks()) track.stop();
    if (its.context) its.context.close().catch(() => {});
    if (its.lock) its.lock.release().catch(() => {});
    its.node = its.stream = its.context = its.lock = null;
  }

  async function open(its) {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    its.stream = stream;
    if (its !== it) return quiet(its);
    // After the microphone, as an iPhone changes the rate with it. If the press is too long ago for this one, the one of the press does it.
    const later = new AudioContext(), first = its.context;
    await Promise.race([later.resume().catch(() => {}), rest(400)]);
    if (its !== it) { later.close().catch(() => {}); return quiet(its); }
    const context = its.context = later.state === "running" ? later : first;
    (context === later ? first : later).close().catch(() => {});
    await context.audioWorklet.addModule("/voice.js");
    if (its !== it) return quiet(its);
    const node = its.node = new AudioWorkletNode(context, "battle-voice", { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1] });
    // Whichever listens with it now: see `renew`.
    node.port.onmessage = ({ data }) => {
      if (!it || it.node !== node) return;
      it.heardAt = Date.now();
      it.waiting.push(data.sound);
      it.waits += data.sound.byteLength / 2;
      if (data.loud > 200) { it.loudAt = Date.now(); if (it.unheard) { it.unheard = false; draw(); } }
      drawBars(data.loud);
    };
    context.createMediaStreamSource(stream).connect(node);
    // It is silent. Without a way to the end some browsers don't run it.
    node.connect(context.destination);
    // Nobody touches the phone meanwhile, and it would go dark.
    if (navigator.wakeLock) navigator.wakeLock.request("screen").then(lock => { if (it && it.stream === stream) it.lock = lock; else lock.release(); }).catch(() => {});
  }

  // ---- To the Mac: one request at a time, each with the sound since the last one. Its answer has the text.

  async function tell(its, end) {
    const sound = new Blob(its.waiting);
    let n = ++its.n;
    its.waiting = [];
    its.waits = 0;
    for (let tries = 0; ; tries++) {
      const path = `/api/voice/hear?of=${its.name}&n=${n}&got=${its.got}&lang=${its.lang}${its.goesOn ? "&on=1" : ""}${end ? "&end=1" : ""}`;
      // The same sound under the same number is heard once.
      try { return (await on.ask("POST", path, sound, 6000)).body; }
      catch (error) {
        // The Mac has given it up, as after a while without a connection. It goes on under another name, with the sound that waited.
        if (error.status === 404 && n > 1 && its === it) { sure(its); Object.assign(its, { name: newName(), goesOn: true, n: 1, got: 0 }); n = 1; continue; }
        if (error.status || tries >= 3 || its.dropped) throw error;
        await rest(300 * (tries + 1));
      }
    }
  }

  /// Puts in what has come. Gives the order that ends it, if there was one.
  function take(its, answer) {
    let ends = "";
    for (const { n, text, cue } of answer.said) {
      its.got = n;
      its.spokeAt = Date.now();
      if (!cue) its.said.push(text);
      else {
        light(cue);
        if (cue === "again") { if (its.said.pop() === undefined) on.aloud(t("Nothing to take back.", "지울 말이 없습니다.")); else on.aloud(t("Taken back.", "지웠습니다.")); }
        else if (cue === "send" && !textOf(its).trim() && !on.hasMore(its.v)) on.aloud(t("Nothing to send yet.", "아직 보낼 글이 없습니다."));
        else { ends = cue; break; }
      }
    }
    const now = ends ? "" : answer.now;
    // Not for a noise that only sounds like speech, or the microphone would stay on beside a television.
    if (now && now !== its.now) its.spokeAt = Date.now();
    its.now = now;
    keep(its);
    return ends;
  }

  const SAID = {
    not_allowed: () => t("The Mac may not recognize speech. In its System Settings, Privacy & Security, Speech Recognition, turn on battle.", "Mac이 말을 받아쓸 수 없습니다. Mac의 시스템 설정 → 개인정보 보호 및 보안 → 음성 인식에서 battle을 켜 주세요."),
    off: () => t("Dictation is off on the Mac. Turn it on in its System Settings, Keyboard.", "Mac의 받아쓰기가 꺼져 있습니다. Mac의 시스템 설정 → 키보드에서 받아쓰기를 켜 주세요."),
    failed: () => t("The Mac could not make text of it. Try once more.", "Mac이 받아쓰지 못했습니다. 다시 해 보세요."),
  };

  async function pump(its) {
    while (its === it && its.phase === "hears") {
      const began = Date.now();
      let answer;
      try { its.flight = tell(its, false); answer = await its.flight; }
      catch (error) {
        if (its !== it || its.phase !== "hears") return;
        return cut(error.status ? SAID.failed() : t("The connection is gone, so it stopped listening.", "연결이 끊겨 듣기를 멈췄습니다."), true);
      }
      if (its !== it || its.phase !== "hears") { its.missed = answer; return; }
      const order = take(its, answer);
      draw();
      if (order === "send") return send(its);
      if (order === "stop") return stop(its);
      if (answer.trouble) return cut((SAID[answer.trouble] || SAID.failed)(), true);
      const now = Date.now();
      if (now - touchedAt > LEFT) return cut(t("Nobody touched the phone for 10 minutes, so it stopped listening.", "10분 동안 화면을 건드리지 않아 듣기를 멈췄습니다."));
      if (now - its.heardAt > DEAF || its.waits > MOST) return cut(t("The microphone went away. Press it to go on.", "마이크가 끊겼습니다. 다시 누르면 이어집니다."), true);
      if (now - its.spokeAt > IDLE) return cut(t("Nobody spoke for a minute, so it stopped listening.", "1분 동안 말이 없어 듣기를 멈췄습니다."));
      if (now - its.loudAt > UNHEARD && !its.unheard && !textOf(its)) { its.unheard = true; draw(); }
      await rest(Math.max(0, STEP - (Date.now() - began)));
    }
  }

  // ---- Its end

  /// The microphone is off at once, and the last words are waited for.
  async function finish(its) {
    its.phase = "ends";
    quiet(its);
    draw();
    try {
      if (its.flight) await its.flight.catch(() => {});
      if (its.missed && its === it) take(its, its.missed);
      const answer = await tell(its, true);
      if (its === it) take(its, answer);
    } catch { if (its === it) sure(its); }
    return its === it;
  }
  /// What isn't sure yet is taken as it is.
  function sure(its) { if (its.now) { its.said.push(its.now); its.now = ""; } keep(its); }
  function close(its) {
    its.dropped = true;
    quiet(its);
    if (it === its) it = null;
    on.draw();
  }
  /// The Mac need not wait for more. It would also find out by itself.
  function free(its) { tell(its, true).catch(() => {}); }

  /// By a word, when all is there, or by the button, in the middle of one perhaps.
  async function send(its, byHand) {
    if (byHand) { if (!await finish(its)) return; } else { quiet(its); free(its); }
    const v = its.v;
    close(its);
    on.send(v);
  }
  async function stop(its, byHand) {
    if (byHand) { if (!await finish(its)) return; } else { quiet(its); free(its); }
    close(its);
    on.stopped(its.v, "", textOf(its) !== its.base);
  }
  /// Something else ended it. `why` is for the person, if they can't see it anyway.
  function cut(why, bad) {
    const its = it;
    if (!its) return;
    sure(its);
    close(its);
    if (its.n) free(its);
    if (why) on.stopped(its.v, why, textOf(its) !== its.base, bad);
  }

  // ---- Its beginning

  const NOT = {
    denied: () => SAID.not_allowed(),
    restricted: () => t("This Mac is set up not to recognize speech.", "이 Mac에서는 음성 인식이 제한되어 있습니다."),
    no_language: () => t("This Mac can't recognize that language by itself. Add it in its System Settings, Keyboard, Dictation. battle sends no sound to Apple.", "이 Mac은 이 언어를 스스로 받아쓰지 못합니다. Mac의 시스템 설정 → 키보드 → 받아쓰기에서 언어를 추가해 주세요. battle은 소리를 Apple로 보내지 않습니다."),
    unsupported: () => t("This battle on the Mac can't recognize speech.", "Mac에 있는 이 battle로는 말을 받아쓸 수 없습니다."),
  };
  const stateNow = async (method = "GET", language = on.language()) => { const { state, cues: all } = (await on.ask(method, "/api/voice?lang=" + language, method === "POST" ? {} : undefined)).body; cues = all; return state; };

  /// The question comes up on the Mac, and only the person there can answer it.
  async function askMac(v) {
    on.note(v, { text: t("The Mac asks now whether battle may recognize speech. Say yes there.", "지금 Mac 화면에 battle이 말을 받아써도 되는지 묻는 창이 있습니다. 거기서 허용해 주세요.") });
    try {
      let state = await stateNow("POST");
      for (let n = 0; state === "ask" && n < 80; n++) { await rest(1500); if (document.hidden) continue; state = await stateNow(); }
      on.note(v, state === "ready" ? { text: t("The Mac is ready. Press the microphone and speak.", "준비됐습니다. 마이크를 누르고 말씀하세요.") }
        : { text: (NOT[state] || (() => t("The Mac has no answer yet. Press the microphone again once it has.", "Mac에서 아직 답하지 않았습니다. 답한 뒤에 마이크를 다시 눌러 주세요.")))(), bad: true });
    } catch { on.note(v, { text: t("No answer from the Mac.", "Mac에서 답이 없습니다."), bad: true }); }
  }

  async function start(v, base) {
    if (it || !can) return;
    const its = it = { v, base, said: [], now: "", phase: "opens", name: newName(), goesOn: false, lang: on.language(), n: 0, got: 0, waiting: [], waits: 0, heardAt: 0, loudAt: 0, spokeAt: 0, unheard: false, flight: null, missed: null, dropped: false, context: null };
    // Browsers let a page have sound only from a press on.
    its.context = new AudioContext();
    its.context.resume().catch(() => {});
    drawBars(0);
    drawCues();
    draw();
    on.draw();
    const fail = said => { if (its !== it) return; close(its); on.note(v, said); };
    let state;
    try { state = await stateNow(); } catch { return fail({ text: t("No answer from the Mac.", "Mac에서 답이 없습니다."), bad: true }); }
    if (its !== it) return;
    if (state === "ask") return fail({ text: t("The Mac makes the text, by itself, and has to be allowed to once. The question comes up on its screen.", "말은 Mac이 스스로 받아씁니다. 처음 한 번 Mac에서 허락해야 하고, 묻는 창은 Mac 화면에 뜹니다."), act: t("Ask on the Mac", "Mac에 묻는 창 띄우기"), run: () => askMac(v) });
    if (state !== "ready") return fail({ text: (NOT[state] || NOT.unsupported)(), bad: true });
    drawCues();
    try { await open(its); }
    catch (error) {
      return fail({ bad: true, text: error.name === "NotAllowedError" ? t("The microphone is blocked here. Allow it for this page in the settings of the browser or the phone, and press again.", "마이크가 막혀 있습니다. 브라우저나 폰의 설정에서 이 페이지의 마이크를 허용하고 다시 눌러 주세요.")
        : error.name === "NotFoundError" ? t("No microphone was found.", "마이크를 찾지 못했습니다.") : t("The microphone didn't start. Another app may have it.", "마이크를 켜지 못했습니다. 다른 앱이 쓰고 있을 수 있습니다.") });
    }
    if (its !== it) return;
    its.phase = "hears";
    its.heardAt = its.loudAt = its.spokeAt = touchedAt = Date.now();
    on.aloud(t("Listening.", "듣고 있습니다."));
    draw();
    pump(its);
  }

  function begin(all) {
    on = all;
    t = on.t;
    if (!can) return;
    bars.push(...$("voice-bars").querySelectorAll("b"));
    $("voice-stop").addEventListener("click", () => { if (it && it.phase === "hears") stop(it, true); else cut(); });
    $("voice-send").addEventListener("click", () => { if (it && it.phase === "hears") send(it, true); });
    $("voice-again").addEventListener("click", () => {
      if (!it) return;
      // What is being said just now is the last of it. The Mac begins anew, so that it doesn't come back.
      if (it.now) { free(it); renew(it); } else it.said.pop();
      keep(it);
      light("again");
      draw();
    });
    $("voice-lang").addEventListener("click", async () => {
      const v = it && it.v, to = on.language() === "ko" ? "en" : "ko";
      if (!it || it.phase !== "hears") return;
      let state = "";
      try { state = await stateNow("GET", to); } catch { /* as if it was not pressed */ }
      if (!it || it.v !== v || it.phase !== "hears" || !state || on.language() === to) return;
      // It goes on in the language that the Mac can.
      if (state !== "ready") return on.note(v, { text: (NOT[state] || NOT.unsupported)(), bad: true });
      sure(it);
      free(it);
      on.setLanguage(to);
      renew(it);
      drawCues();
      draw();
    });
    $("voice-text").addEventListener("click", () => { if (it && it.phase === "hears") { cut(); on.write(); } });
    document.addEventListener("visibilitychange", () => { if (document.hidden) cut(t("It stopped listening when the screen went away.", "화면이 꺼지거나 가려져 듣기를 멈췄습니다.")); });
    addEventListener("pagehide", () => cut());
    addEventListener("pointerdown", () => { touchedAt = Date.now(); }, true);
  }
  /// The same time goes on for the person, and for the Mac it is another.
  function renew(its) {
    it = { ...its, name: newName(), goesOn: true, lang: on.language(), n: 0, got: 0, now: "", waiting: [], waits: 0, flight: null, missed: null };
    // The microphone goes with the new one.
    its.node = its.stream = its.context = its.lock = null;
    its.dropped = true;
    pump(it);
  }

  return { can, begin, start, cut, get isOn() { return !!it; }, draw };
})();

if (typeof AudioWorkletProcessor === "function") {
  /// How far to each side a sample is made of others, and between how many places of them it can be: 160 is exact for 44,100 and 48,000.
  const SIDE = 24, PLACES = 160, RATE = 16000, PIECE = 800;
  registerProcessor("battle-voice", class extends AudioWorkletProcessor {
    constructor() {
      super();
      this.step = sampleRate / RATE;
      // What is above half the new rate would come back as noise.
      const cut = Math.min(1, 1 / this.step) * .92;
      this.shares = Array.from({ length: PLACES + 1 }, (_, place) => {
        const all = Float32Array.from({ length: 2 * SIDE }, (_, n) => {
          const x = n - SIDE + 1 - place / PLACES, wave = x ? Math.sin(Math.PI * cut * x) / (Math.PI * x) : cut;
          return wave * (.5 + .5 * Math.cos(Math.PI * Math.max(-1, Math.min(1, x / SIDE))));
        });
        const sum = all.reduce((a, b) => a + b, 0);
        return all.map(one => one / sum);
      });
      this.kept = new Float32Array(2 * SIDE);
      this.at = SIDE;
      this.out = new Int16Array(PIECE);
      this.count = this.sum = 0;
    }
    process([input]) {
      const now = input && input[0];
      if (!now) return true;
      const all = new Float32Array(this.kept.length + now.length);
      all.set(this.kept);
      all.set(now, this.kept.length);
      let { at } = this;
      for (; at + SIDE < all.length; at += this.step) {
        const from = Math.floor(at), shares = this.shares[Math.round((at - from) * PLACES)];
        let sum = 0;
        for (let n = 0; n < 2 * SIDE; n++) sum += shares[n] * all[from - SIDE + 1 + n];
        const one = Math.max(-32768, Math.min(32767, Math.round(sum * 32767)));
        this.out[this.count++] = one;
        this.sum += one * one;
        if (this.count === PIECE) {
          this.port.postMessage({ sound: this.out, loud: Math.sqrt(this.sum / PIECE) }, [this.out.buffer]);
          this.out = new Int16Array(PIECE);
          this.count = this.sum = 0;
        }
      }
      // As much as the next one needs from before it.
      const gone = Math.floor(at) - SIDE;
      this.kept = all.slice(gone);
      this.at = at - gone;
      return true;
    }
  });
}
