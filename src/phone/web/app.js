"use strict";
// The sessions of battle on a phone, and wherever else there is a browser: one Mac has them all, and this is a window to it. What
// the server says is only ever put on the page as text.

const $ = id => document.getElementById(id);

function make(tag, name, text) {
  const it = document.createElement(tag);
  if (name) it.className = name;
  if (text !== undefined) it.textContent = text;
  return it;
}

function say(it, text, bad, isKept) {
  if (!isKept || it.textContent !== (text || "")) it.textContent = text || "";
  it.hidden = !text;
  it.classList.toggle("bad", !!bad);
}

/// Which Mac this is: the first part of its name at Tailscale, which no other one there has.
const MAC = location.hostname.split(".")[0];
/// Room for the list beside the session, as in app.css.
const both = matchMedia("(min-width: 700px)");
/// A mouse, and so most likely a keyboard. A tablet with a keyboard says nothing of it.
const hasMouse = matchMedia("(hover: hover) and (pointer: fine)");
/// On a phone the field for the next request is folded away until one writes. Elsewhere there is room for it below the keys.
const roomy = matchMedia("(min-width: 700px) and (min-height: 481px)");
const folds = () => !roomy.matches && !hasMouse.matches;
const fold = () => document.body.classList.toggle("folds", folds());
fold();
for (const it of [roomy, hasMouse]) it.addEventListener("change", () => { fold(); drawFoot(); });

// ---- What stays on the phone: the token, drafts, and what was sent without word of what became of it.

const memory = new Map();
const store = {
  get(key) {
    try { return localStorage.getItem("battle." + key); } catch { return memory.get(key) ?? null; }
  },
  set(key, value) {
    memory.set(key, value);
    try { localStorage.setItem("battle." + key, value); } catch { /* full, or not allowed: this visit only */ }
  },
  drop(key) {
    memory.delete(key);
    try { localStorage.removeItem("battle." + key); } catch { /* the same */ }
  },
  /// What begins like this, without that beginning.
  keys(begins) {
    let all = [...memory.keys()];
    try { all = Object.keys(localStorage).filter(key => key.startsWith("battle.")).map(key => key.slice(7)); } catch { /* the same */ }
    return all.filter(key => key.startsWith(begins)).map(key => key.slice(begins.length));
  },
  /// For a device that is somebody else's.
  clear() {
    memory.clear();
    try { for (const key of Object.keys(localStorage)) if (key.startsWith("battle.")) localStorage.removeItem(key); } catch { /* the same */ }
  },
};

/// What each session has here that hasn't gone to it: `draft`, what is being written; `pics`, the pictures for it; `first`, the text that it
/// was started with; `sent`, what was sent and had no answer. With them stands `mark`, which session it is: a number is given again once the
/// last session with it is gone, and what was written to one must not go to another. Nothing else reads or writes them.
const drafts = {
  of(id) { try { return JSON.parse(store.get("kept." + id)) || {}; } catch { return {}; } },
  /// `null` takes one away. `mark` is for a session that the list doesn't have yet.
  put(id, what, mark) {
    const all = { ...this.of(id), ...what }, s = sessions && sessions.find(s => s.id === id);
    mark = mark || s && s.mark || all.mark;
    delete all.mark;
    for (const key of Object.keys(all)) if (!all[key]) delete all[key];
    if (Object.keys(all).length) store.set("kept." + id, JSON.stringify({ ...all, ...mark && { mark } })); else store.drop("kept." + id);
  },
  /// Below what is there already.
  add(id, text) { const { draft } = this.of(id); return draft ? draft + "\n" + text : text; },
  /// The conversation goes on in another session.
  move(from, to, mark) {
    const { draft, pics } = this.of(from);
    if (draft || pics) this.put(to, { draft, pics }, mark);
    this.drop(from);
  },
  drop(id) { store.drop("kept." + id); },
  /// The list says which sessions there are. Gives those numbers that are other ones than what was written here was for.
  meet(now) {
    const gone = [];
    for (const id of store.keys("kept.")) {
      const { mark } = this.of(id), s = now.find(s => s.id === id);
      if (s && s.mark && !mark) this.put(id, {}, s.mark);
      // Without a mark it is from before there were any. Of another machine the list may come later.
      else if (s ? s.mark && s.mark !== mark : !mark && !id.includes("/")) { this.drop(id); gone.push(id); }
    }
    return gone;
  },
  /// What an earlier page has kept, each by itself. What is written to a new task isn't one's of a session.
  begin() {
    for (const name of ["draft", "first", "sent", "pics"]) for (const id of store.keys(name + ".")) {
      if (id === "new") continue;
      let it = store.get(name + "." + id);
      try { if (name === "sent" || name === "pics") it = JSON.parse(it); } catch { it = null; }
      if (!this.of(id)[name]) this.put(id, { [name]: it });
      store.drop(name + "." + id);
    }
  },
};

// ---- The server

/// `status` 0: no answer came, and nobody knows whether the request arrived.
class Failure extends Error {
  constructor(status, body) { super(body.message || "status " + status); this.status = status; this.body = body; }
}

/// The name of one press of a button. The server does what comes under one name only once.
const newName = () => [...crypto.getRandomValues(new Uint8Array(16))].map(n => n.toString(16).padStart(2, "0")).join("");
/// Nobody knows whether it was done: no answer came, or the Mac itself can't tell.
const unsure = error => error.status === 0 || error.body.error === "unknown";

/// Every question to the Mac goes by here, with the token, and leaves nothing on the phone. A 401 means that this phone isn't known any more.
async function fetched(path, body, { signal = AbortSignal.timeout(30000), ...more } = {}) {
  const token = store.get("token"), headers = {};
  link.asked = Date.now();
  if (token) headers.Authorization = "Bearer " + token;
  // A picture goes as it is.
  const isFile = body instanceof Blob;
  if (body) headers["Content-Type"] = isFile ? "application/octet-stream" : "application/json";
  const answer = await fetch(path, { method: body ? "POST" : "GET", ...more, headers, signal, cache: "no-store", credentials: "omit", redirect: "error", body: isFile ? body : body && JSON.stringify(body) });
  if (answer.status === 401 && path !== "/api/pair") forgotten(token);
  return answer;
}
/// The same for bytes, which are there or not.
async function askBytes(path, body) {
  const answer = await fetched(path, body);
  if (!answer.ok) throw new Error("status " + answer.status);
  return answer;
}

/// One request, never repeated from here.
async function ask(method, path, body, wait = 10000) {
  const stop = new AbortController();
  const timer = setTimeout(() => stop.abort(), wait);
  try {
    const answer = await fetched(path, body, { method, signal: stop.signal });
    const said = await answer.json().catch(error => {
      if (answer.ok) throw error;
      return {};
    });
    if (answer.ok) return { status: answer.status, body: said };
    throw new Failure(answer.status, said);
  } catch (error) {
    if (error instanceof Failure) throw error;
    throw new Failure(0, {});
  } finally { clearTimeout(timer); }
}

/// Why the Mac didn't do it, by its word for that.
const WHY = {
  no_daemon: () => t("No sessions run on the Mac right now."),
  no_such_device: () => t("This request is over already."),
  no_such_question: () => t("This was answered already"),
  no_such_session: () => t("That session is gone."),
  session_ended: () => t("The program has ended."),
  not_taken: () => t("This program can't be started with a request."),
  blocked: () => t("It is waiting for an answer. Answer that first."),
  not_ready: () => t("The program doesn't take text yet."),
  not_seen: () => t("It didn't show up on the screen, so Enter wasn't pressed."),
  not_a_picture: () => t("The Mac can't read it as a picture."),
  not_paired: () => t("Check the code, and allow it on the Mac or on a phone that is connected."),
  refused: () => t("The Mac doesn't let this device in."),
};
const ONE_MORE = () => t("Open one more");
function why(error) {
  const { open, most } = error.body.sessions || {};
  if (error.body.error === "too_many") return many("{n} session is open, at most {most} as set on the Mac. Close one you are done with, or open one more.", "{n} sessions are open, at most {most} as set on the Mac. Close one you are done with, or open one more.", { n: open, most });
  const known = WHY[error.body.error];
  if (known) return known();
  // This one has the reason in it, as the Mac gives it.
  if (["not_started", "not_made", "bad_name", "not_closed", "offline", "not_there", "not_given"].includes(error.body.error) && error.body.message) return error.body.message;
  return t("The Mac answered {status}.", { status: error.status });
}

// ---- What a session is, in words

const over = s => s.exited || s.state === "exited" || s.state === "lost";
const waits = s => s.need === "answer";
const news = s => s.need === "look";
/// The person has seen how its turn ended, and has said nothing to it since.
const stays = s => s.need === "turn";
/// Its turn is over, seen or not.
const mine = s => stays(s) || news(s) && s.turn;
/// What each has done lately, for the list: bars, and since how many minutes nothing moves. The Mac says it only to who has the list.
let work = new Map();
const works = s => s.need === "working" && !over(s);
/// Its program has not written anything yet. This page knows it sooner of the one that it has open. One that rests like that for longer is open,
/// and has nothing to say.
const opens = s => !s.offline && ["working", "resting"].includes(s.need) && !over(s) && s.state !== "error" && (begun && begun.v.id === s.id
  || !!s.opens && (works(s) || Date.now() - s.since < 60000) && !(open && open.id === s.id && glass.isWritten()));
/// Only the lead's row has this.
const leads = s => typeof s.lead === "string";
/// The lead of another machine is a session like any other in all but its place and its name, as on the Mac.
const isLead = s => leads(s) || !!s.far_lead;
const byMachine = (a, b) => hostOf(a).toLowerCase() < hostOf(b).toLowerCase() ? -1 : 1;
const farLeads = () => sessions.filter(s => s.far_lead).sort(byMachine);
/// The one that is always at the thumb: that of the Mac, or while it has none, one of another machine.
const pinnedLead = () => sessions && (sessions.find(s => leads(s) && !over(s)) || farLeads().find(s => !over(s) && !s.offline));
/// The other machine that a session is on, by what the Mac calls it, or "". Its files and its record aren't on the Mac.
const hostOf = s => s && s.machine || "";
const hostIn = id => id && id.includes("/") ? id.split("/")[0] : "";
const nameOf = s => leads(s) ? t("Lead") : s.far_lead ? `${t("Lead")} · ${hostOf(s)}` : s.label || s.program || t("No name");
const failed = s => news(s) && (s.state === "error" || s.state === "lost");

/// Numbers as the language writes them. What stands between parts of a sentence is for who hears it.
const percentOf = n => t("{n}%", { n });
const decimal = n => n.toLocaleString(battleLocale, { minimumFractionDigits: 1, maximumFractionDigits: 1, useGrouping: false });
const COMMA = battleLanguage === "ja" ? "、" : battleLanguage.startsWith("zh") ? "，" : ", ";

/// Coarse: nobody has to count seconds.
function age(at) {
  if (!at) return "";
  const m = Math.floor((Date.now() - at) / 60000), h = Math.floor(m / 60);
  if (m < 1) return t("now");
  if (h < 1) return t("{n}m", { n: m });
  if (h < 24) return t("{n}h", { n: h });
  return t("{n}d", { n: Math.floor(h / 24) });
}

/// The same as a sentence has it, as src/words.rt does.
function ago(at, now = Date.now()) {
  const m = Math.floor((now - at) / 60000), h = Math.floor(m / 60);
  if (m < 1) return t("now", { as: "in a sentence, as in: seen now" });
  if (h < 1) return t("{n} min ago", { n: m });
  if (h < 24) return t("{n} h ago", { n: h });
  return t("{n} d ago", { n: Math.floor(h / 24) });
}

/// What it says at the right of its name. `isBrief`: another session stands beside it, and there is room for one of the two: how it is where
/// that is said in a word, and since when it works.
function howOf(s, isBrief) {
  if (endings.has(s.id)) return t("Closing");
  if (stayed.has(s.id)) return t("Not closed");
  const kinds = { permission: () => t("Permission"), question: () => t("Question"), auth: () => t("Login") };
  // Put off at the Mac: when it will ask again.
  if (s.need === "later" && s.later) {
    if (s.later.at) return t("at {time}", { time: clock(s.later.at) });
    return s.later.after ? t("after {name}", { name: s.later.after }) : t("Put off");
  }
  let word = "";
  // Nothing has ended there, as far as anybody knows, and it goes on by itself.
  if (s.offline && !over(s)) return t("Offline");
  if (waits(s)) word = been(s) ? t("Seen") : (kinds[s.blocked_kind] || (() => t("Waiting")))();
  else if (s.state === "lost") word = t("Lost");
  else if (s.is_cut) word = t("Cut off");
  else if (over(s)) word = t("Ended", { as: "at the right of a session's name, on the phone" });
  else if (mine(s)) word = s.state === "error" ? t("Failed") : t("Your turn");
  else if (news(s)) word = s.state === "error" ? t("Failed") : s.state === "quiet" ? t("No output") : t("Done", { as: "at the right of a session's name, on the phone" });
  else if (opens(s)) return t("Opening");
  else if (works(s) && s.behind) word = t("Background");
  else if (works(s) && work.get(s.id)?.still) { const m = work.get(s.id).still, h = Math.floor(m / 60); return m < 100 ? t("nothing for {n}m", { n: m }) : t("nothing for {n}h", { n: h }); }
  else if (works(s)) {
    const since = Date.now() - s.since >= 60000 && s.since ? age(s.since) : "";
    return isBrief && since || [t("Working", { as: "on the phone" }), since].filter(Boolean).join(" ");
  }
  // With "ago" it can't be read as the time that something has gone on for.
  else return Date.now() - s.since < 24 * 3600000 && Date.now() - s.since >= 60000 ? ago(s.since) : age(s.since);
  return [word, isBrief ? "" : age(s.since)].filter(Boolean).join(" ");
}

/// The Mac says it in English, as it doesn't know the language of the phone.
const accountOf = name => name === "Usual login" ? t("Usual login") : name;
const one = text => text.replace(/\s+/g, " ").trim();
/// What the lead gave to others, counted by how those are now.
function givenOf(s) {
  const all = (s.given || []).map(id => sessions.find(it => it.id === id)).filter(Boolean);
  if (!all.length) return t("No work given");
  const n = f => all.filter(f).length, done = n(s => s.state === "done"), waiting = n(s => s.state === "blocked"), bad = n(s => s.state === "error");
  return [t("{n} given", { n: all.length }), done && t("{n} done", { n: done }), waiting && t("{n} waiting", { n: waiting }),
    bad && t("{n} failed", { n: bad })].filter(Boolean).join(" · ");
}
/// The second line, as on the Mac: what it asks, why it failed, or else the last words in it, also once they were seen. Where it works
/// only as long as nothing was said.
/// What it is at says that it works; its last words would read as if it had ended.
function stepOf(s) {
  const at = works(s) && work.get(s.id);
  return at && (at.does || at.edits && t("Editing {file}", { file: at.edits })) || "";
}
function underOf(s) {
  if (stayed.has(s.id)) return stayed.get(s.id).why;
  if (endings.get(s.id)?.last) return endings.get(s.id).last;
  if ((waits(s) || s.need === "later") && s.message) return one(s.message);
  if (s.state === "error" && s.message && one(s.message)) return one(s.message);
  if (leads(s)) return givenOf(s);
  if (stepOf(s) || s.last) return stepOf(s) || s.last;
  if (s.far_lead) return [s.account && accountOf(s.account), s.program].filter(Boolean).join(" · ");
  return [s.branch || s.folder, hostOf(s) && both.matches && sleeps(s) && hostOf(s), s.account && accountOf(s.account), s.program !== "claude" && s.program].filter(Boolean).join(" · ");
}

const clock = at => new Date(at).toLocaleTimeString(battleLocale, { hour: "numeric", minute: "2-digit" });

// ---- Which one calls. The person has been to a question once they had it on screen; it waits on, and never calls again.

let seen = {};
try { seen = JSON.parse(store.get("been")) || {}; } catch { /* none yet */ }
const askOf = s => `${s.since} ${s.message || ""}`;
const been = s => seen[s.id] === askOf(s);
function visit(s) {
  if (!waits(s) || been(s)) return;
  seen[s.id] = askOf(s);
  for (const id of Object.keys(seen)) if (!sessions.some(it => it.id === id && waits(it))) delete seen[id];
  store.set("been", JSON.stringify(seen));
}
/// The Mac has them in the order in which they began to wait. The lead has a place of its own and so comes after.
const inTurn = () => sessions ? [...sessions.filter(s => !isLead(s)), ...sessions.filter(isLead)] : [];
/// The Mac says from when on one calls because nobody has told it what is next, and no longer says it once somebody has been there.
const isDue = s => news(s) && !!s.calls_at && Date.now() >= s.calls_at;
/// The one yellow: the oldest question that the person hasn't been to, or if there is none and nothing has failed, the one that has waited
/// longest for what is next.
const calling = () => inTurn().find(s => waits(s) && !been(s)) || (inTurn().some(s => mine(s) && failed(s)) ? undefined : inTurn().filter(isDue).sort(longest)[0]);
/// The turns that the person has gone through since they left the list. From one of those it goes on to the next, also if that was seen.
let through = new Set();
const longest = (a, b) => (a.since || 0) - (b.since || 0);
const turnOf = s => `${s.id} ${s.since}`;
/// Where to go from here: to what calls, to what has ended, and last to what was left for later.
function following() {
  const others = inTurn().filter(s => !open || s.id !== open.id);
  return others.find(s => waits(s) && !been(s)) || others.find(failed) || others.filter(isDue).sort(longest)[0] || others.find(news)
    || (through.size ? others.filter(s => stays(s) && !isLead(s) && !through.has(turnOf(s))).sort(longest)[0] : undefined) || others.find(waits);
}

// ---- Being connected

const link = { live: false, seen: 0, bytes: 0, asked: 0, round: 0, stop: null, timer: 0, wait: 1000, why: "" };
let sessions = null;

function heard() {
  link.seen = Date.now();
  if (!link.live || link.why) { link.live = true; link.why = ""; drawLink(); setTimeout(() => { if (open) clearUp(open); }); }
}
/// `why` is the Mac's word for it when something did answer, and said that it can't.
function lost(why) { link.live = false; link.why = why || ""; drawLink(); }

/// What is on the page may be old. It says so where it always says how things are, so nothing moves.
function drawLink() {
  document.body.classList.toggle("away", !link.live && link.seen > 0);
  drawHead();
  drawAbout();
}
function wayOff() {
  if (link.why && WHY[link.why]) return WHY[link.why]();
  return link.seen ? t("Not connected. As it was at {time}", { time: clock(link.seen) })
    : link.wait > 1000 ? t("Can't be reached. Is it awake, and Tailscale on here?") : t("Connecting");
}

function take(now) {
  heard();
  now = keepClosings(now);
  if (JSON.stringify(now) === JSON.stringify(sessions)) return;
  const before = current(), lead = now.find(leads);
  if (before && leads(before) && lead && !now.some(s => s.id === before.id)) leadIs(before.id, lead.id, lead.mark);
  const others = drafts.meet(now);
  sessions = now;
  if (open && others.includes(open.id)) { note(open, null); setDraft(open, ""); }
  for (const id of views.keys()) if (!(open && open.id === id) && !now.some(s => s.id === id)) views.delete(id);
  for (const [id, { state }] of stayed) if (now.find(s => s.id === id)?.state !== state) stayed.delete(id);
  const s = current();
  if (s && !document.hidden) visit(s);
  if (location.hash === "#/next") return route();
  drawList();
  drawAbout();
  if (s && before && (s.state !== before.state || s.message !== before.message)) look();
}

/// Listens to the Mac, which first tells of all sessions. Whatever ends this begins it again, so nothing else has to.
async function connect() {
  clearTimeout(link.timer);
  if (link.stop) link.stop.abort();
  if (!store.get("token") || document.hidden) return;
  const round = ++link.round, stop = link.stop = new AbortController(), began = Date.now();
  const first = setTimeout(() => stop.abort(), 8000);
  link.bytes = began;
  try {
    const asked = [open && "session=" + encodeURIComponent(open.id), hasList() && "list=1"].filter(Boolean).join("&");
    const answer = await fetched("/api/events" + (asked && "?" + asked), null, { signal: stop.signal });
    if (round !== link.round) return;
    if (!answer.ok) throw new Failure(answer.status, {});
    const reader = answer.body.getReader(), decoder = new TextDecoder();
    for (let rest = ""; ;) {
      const { done, value } = await reader.read();
      if (round !== link.round || done) break;
      clearTimeout(first);
      link.bytes = Date.now();
      const lines = (rest + decoder.decode(value, { stream: true })).split("\n");
      rest = lines.pop();
      // An empty line only says that the other side is there.
      for (const line of lines) if (line.trim()) told(JSON.parse(line));
      if (link.live) link.seen = Date.now();
      // Whoever says nothing for long has lost the network, as far as the Mac knows, and gets a notice.
      if (Date.now() - link.asked >= 10000) ask("POST", "/api/here", {}).catch(() => {});
    }
  } catch { /* the question below finds out what it means */ }
  clearTimeout(first);
  if (round !== link.round) return;
  // The end of a stream says nothing about the Mac. This does, and it also keeps the page going if streams don't work.
  try {
    const now = (await ask("GET", "/api/sessions" + (hasList() ? "?list=1" : ""), null, 6000)).body;
    if (round !== link.round) return;
    if (now.gauges) { gauges = now.gauges; drawGauges(); drawHead(); }
    take(now.sessions);
    look();
  } catch (error) {
    if (round !== link.round) return;
    link.wait = Math.max(link.wait, 1001);
    // What went wrong in the page itself is no answer of the Mac's. It is told, and must not end this.
    if (error instanceof Failure) lost(error.body.error); else reportError(error);
  }
  link.wait = Date.now() - began > 20000 ? 1000 : Math.min(link.wait * 1.6, 8000);
  link.timer = setTimeout(connect, link.wait);
}

function told(it) {
  if (it.type === "sessions") {
    const away = !link.live;
    take(it.sessions);
    if (away) look();
  }
  else if (it.type === "work") { work = new Map(it.work.map(one => [one.id, one])); drawList(); }
  else if (it.type === "gauges") { gauges = it.gauges; drawGauges(); drawHead(); }
  else if (it.type === "wants") knocks(it.wants);
  else if (it.type === "machines") adds(it.asked);
  else if (it.type === "down") lost(it.error);
  else if (it.type === "screen" && open && it.session === open.id) {
    heard();
    if (drawsTerm()) {
      const s = current(), turn = it.turn;
      if (waits(s) || turn !== open.told) { open.told = turn; look(); }
      return;
    }
    if (drawsChat()) battleChat.soon();
    // While the person reads further up, what is new waits behind a button.
    if (stuck || !open.lines.length) look(); else $("newer").hidden = false;
  }
}

// The other side writes at least every 15 seconds; a stream that stays silent has died without saying so.
setInterval(() => {
  if (!document.hidden && store.get("token") && link.live && Date.now() - link.bytes > 30000) connect();
}, 5000);
// Ages, by the minute.
setInterval(() => { if (!document.hidden && sessions) { drawList(); drawGauges(); drawAbout(); carry(); } }, 30000);

function back() {
  if (document.hidden) return;
  link.wait = 1000;
  // Nobody can say yet what happened meanwhile.
  if (link.live && Date.now() - link.seen > 5000) lost();
  arrange();
  connect();
  look();
  carry();
  takeOver();
  if (store.get("token")) battlePush.sync();
}
document.addEventListener("visibilitychange", () => {
  // The Mac sends no notice to a phone whose stream is open, so it must not stay open unseen.
  if (document.hidden) { clearTimeout(looking); clearTimeout(link.timer); if (link.stop) link.stop.abort(); } else back();
});
addEventListener("pageshow", event => { if (event.persisted) back(); });
addEventListener("online", back);
addEventListener("offline", () => { if (store.get("token")) { lost(); connect(); } });

// ---- The list

/// What stands where, from top to bottom. It is made when the list comes on screen, those that need the person first. While it is
/// there nothing changes its place, or a finger would meet another row than the eye chose: who begins to wait stands out where it
/// is, and what is new comes in at the end.
let places = null, unfolded = false, starts = { busy: false, note: "" };
const rowOf = new Map();
const rests = s => !waits(s) && !news(s) && !stays(s) && (s.need !== "working" || over(s));
/// Only what rests for a day is folded away, or what has ended: a turn that ended a moment ago is what one most likely goes on with.
const sleeps = s => rests(s) && s.need !== "later" && (s.old || over(s));

function arrange() {
  places = null;
  // It may stay open for days.
  if (sessions) for (const id of rowOf.keys()) if (isId(id) && !sessions.some(s => s.id === id)) rowOf.delete(id);
  drawList();
}
/// Beside a session the list is as on the Mac: each one has the place that it has there, and keeps it. Who comes and goes
/// does so while nobody has a pointer or a finger on it.
let touched = 0;
$("list").addEventListener("pointerdown", () => { touched = Date.now(); }, { passive: true });
const isHeld = () => $("list").matches(":hover") && hasMouse.matches || Date.now() - touched < 5000;
const isStale = () => places.some(p => p.id && !p.lead && !sessions.some(s => s.id === p.id)) || sessions.some(s => !leads(s) && !places.some(p => p.id === s.id || p.fold && p.fold.includes(s.id)))
  // The Mac has a lead by now, which is above those of other machines.
  || places.findIndex(p => p.lead) > 0 && sessions.some(leads);

function place() {
  if (!both.matches) return placeOnPhone();
  const calm = sessions.filter(s => !isLead(s)).sort((a, b) => a.place - b.place), lead = sessions.find(leads);
  const resting = calm.filter(sleeps);
  const far = farLeads().map(s => ({ id: s.id })), all = lead ? [{ lead: true, id: lead.id }, ...far] : [...far, { lead: true }];
  const roots = new Map();
  for (const s of calm) if (!sleeps(s)) roots.set(s.root, [...roots.get(s.root) || [], s]);
  const titled = s => [s.repo, hostOf(s)].filter(Boolean).join(" · "), names = [...roots.values()].map(([s]) => titled(s));
  for (const [root, inside] of roots) {
    const name = titled(inside[0]) || root;
    all.push({ title: names.filter(n => n === name).length > 1 ? root : name, root }, ...inside.map(s => ({ id: s.id })));
  }
  if (resting.length) all.push({ fold: resting.map(s => s.id) });
  return all;
}

/// When it was last spoken with, there or here.
const usedAt = s => Math.max(s.used || 0, s.since || 0);
/// On a phone one comes to answer, to read what is new, or to go on with what one was at, and not to watch over projects. So those are
/// its parts, and the last one goes by time.
function placeOnPhone() {
  // The lead has a place of its own below, and comes up here only with a question.
  // One that is being closed stands where it did.
  const pin = pinnedLead(), all = [], rest = inTurn().map(s => endings.get(s.id)?.s || s).filter(s => !leads(s) && s.id !== (pin && pin.id) || waits(s));
  const take = f => { const some = rest.filter(f); for (const s of some) rest.splice(rest.indexOf(s), 1); return some; };
  const first = calling() || rest.find(s => waits(s) && !endings.has(s.id));
  if (first) all.push({ id: first.id, card: true });
  all.push(...take(waits).filter(s => s !== first).map(s => ({ id: s.id })));
  all.push(...take(s => s.far_lead && !over(s)).sort(byMachine).map(s => ({ id: s.id })));
  const fresh = take(news).filter(s => s !== first), seen_ = take(stays).sort(longest), old = take(sleeps);
  if (fresh.length) all.push({ title: t("New answers") }, ...fresh.map(s => ({ id: s.id })));
  // To have read it is no answer.
  if (seen_.length) all.push({ title: t("Your turn") }, ...seen_.map(s => ({ id: s.id })));
  const busy = take(works).sort((a, b) => usedAt(b) - usedAt(a));
  if (busy.length) all.push({ title: t("Working", { as: "on the phone" }) }, ...busy.map(s => ({ id: s.id })));
  if (rest.length) all.push({ title: t("Go on with") }, ...rest.sort((a, b) => usedAt(b) - usedAt(a) || b.on_mac - a.on_mac).map(s => ({ id: s.id })));
  if (old.length) all.push({ fold: old.map(s => s.id) });
  // The way to one, for who has none.
  if (!sessions.some(s => leads(s) && !over(s))) all.push({ lead: true });
  return all;
}

/// `3`, or `machine/3`.
const isId = key => /^\d|\//.test(key);
function row(key, go) {
  let it = rowOf.get(key);
  if (it) return it;
  it = make("button", "row");
  const top = make("span");
  top.append(make("span", "name"), make("span", "of"), make("span", "how"));
  it.append(make("i"), top, make("span", "under"));
  it.type = "button";
  if (go) it.addEventListener("click", event => { if (it.classList.contains("is-lead") && event.target.classList.contains("of")) battleLead.open(); else go(); });
  if (go) rowOf.set(key, it);
  if (!isId(key)) it.dataset.alone = "";
  return it;
}
function fill(it, look, name, how, under, of = "") {
  it.className = "row " + look + (it.bars ? " moves" : "");
  const [top, below] = it.querySelectorAll(":scope > span"), [a, o, b] = top.children;
  for (const [place, text] of [[a, name], [o, of], [b, how], [below, under]]) if (place.textContent !== text) place.textContent = text;
  return it;
}
function lookOf(s, call) {
  const kind = waits(s) ? "ask" + (call && call.id === s.id ? " call" : "") : failed(s) ? "look fail" : news(s) ? "look" + (call && call.id === s.id ? " call" : "") : stays(s) ? "stays" : rests(s) ? "resting" : "working";
  return kind + (open && open.id === s.id && both.matches ? " here" : "");
}

/// Without the projects as parts of the list, each says beside its name whose it is.
const projectOf = s => both.matches || isLead(s) ? "" : [s.repo, hostOf(s)].filter(Boolean).join(" · ");

function drawRow(id, call) {
  const s = sessions.find(s => s.id === id), it = row(id, () => go("#/s/" + encodeURIComponent(id)));
  it.disabled = !s || endings.has(id);
  if (!s) { it.classList.add("gone"); return it; }
  // Beside the open session the lead's row has it, as on the Mac.
  const runs = both.matches ? runsOf(s) : "";
  fill(it, lookOf(s, call), nameOf(s), howOf(s), underOf(s), runs || projectOf(s));
  it.classList.toggle("is-lead", !!runs);
  it.classList.toggle("stayed", stayed.has(id));
  it.classList.toggle("ends", !!endings.get(id)?.last);
  drawBars(it, s);
  return it;
}
/// As on the Mac: the last sixteen minutes, two in each, high as it is within this session. They stand at the same place in all rows. What
/// was before its first work stays empty. While it works the part that runs now is brighter and goes up and down a little, unless nothing
/// has moved for so long that the row says so. It is an element of its own, as nothing is painted then, only moved.
function drawBars(it, s) {
  const has = (works(s) || rests(s) || stays(s)) && !over(s) && work.get(s.id)?.bars, first = has ? has.findIndex(high => high > 0) : -1;
  const now = works(s), beats = now && !work.get(s.id)?.still, is = first < 0 ? "" : has.join() + now + beats;
  if ((it.bars || "") === is) return;
  it.bars = is;
  it.querySelector(".bars")?.remove();
  it.classList.toggle("moves", !!is);
  if (!is) return;
  const highs = has.map(high => Math.max(1, high * 14 / 8)), svg = drawn("svg", { viewBox: "0 0 31 14" }), bars = make("em", "bars");
  svg.append(drawn("path", { d: highs.slice(0, now ? 7 : 8).map((high, n) => n < first ? "" : `M${n * 4} 14v-${high}h3V14z`).join("") }));
  bars.setAttribute("aria-hidden", "true");
  bars.append(svg);
  if (now) {
    const it = make("b", beats ? "now beats" : "now"), high = highs[7];
    it.style.height = high + "px";
    // Three up, or down where there is no room. All of them go together, also one that was just drawn anew.
    it.style.setProperty("--to", (high > 11 ? high - 3 : high + 3) / high);
    it.style.animationDelay = -(Date.now() % 1800) + "ms";
    bars.append(it);
  }
  it.append(bars);
}

function drawList() {
  drawHead();
  if (!sessions) return;
  drawLead();
  if (!places || both.matches && isStale() && !isHeld()) places = place();
  const lead = sessions.find(leads), known = new Set(places.flatMap(p => p.fold || (p.id ? [p.id] : []))), call = calling();
  const pin = both.matches ? null : pinnedLead(), own = places.find(p => p.lead);
  if (lead && both.matches && own) own.id = lead.id;
  for (const s of sessions) if (!known.has(s.id) && (!leads(s) && s !== pin || !both.matches && waits(s))) places.push({ id: s.id });
  const all = [];
  for (const p of places) {
    if (p.title) all.push(headOf(p));
    else if (p.fold) {
      // Who isn't at rest any more comes out of it, and to its place at the next arranging.
      const inside = p.fold.map(id => sessions.find(s => s.id === id)).filter(Boolean), shows = s => !sleeps(s) || both.matches && open && open.id === s.id;
      const stay = inside.filter(s => !shows(s)), out = inside.filter(shows);
      all.push(...out.map(s => drawRow(s.id, call)));
      if (!stay.length) continue;
      const it = fill(row("fold", () => { unfolded = !unfolded; drawList(); }), "resting", t("Resting {n}", { n: stay.length }),
        unfolded ? t("Hide") : t("Show", { as: "opens what is folded" }), stay.map(nameOf).join(COMMA));
      it.setAttribute("aria-expanded", unfolded);
      all.push(it);
      if (unfolded) all.push(...stay.map(s => drawRow(s.id, call)));
    } else if (p.card && isOnCard(sessions.find(s => s.id === p.id), call)) all.push(drawCard(sessions.find(s => s.id === p.id), call));
    else if (p.lead && (!lead || over(lead))) all.push(startRow());

    else all.push(drawRow(p.id, call));
  }
  if (sessions.every(isLead)) all.push(make("p", "quiet nothing", t("No sessions yet. Start one here, or on the Mac.")));
  const rows = $("rows"), old = [...rows.children];
  // Rows that stay are the same ones, so that a strip moves out from where it was.
  if (old.length !== all.length || old.some((it, n) => it !== all[n] && !(it.tagName === "H2" && all[n].tagName === "H2" && it.textContent === all[n].textContent && it.dataset.root === all[n].dataset.root))) rows.replaceChildren(...all);
}

// ---- On a phone, the question that calls, answered where it stands

/// Buttons are only there if all that is asked is on the card: a command or a change that is cut short would be allowed unread. The
/// mark is that of the screen which these words came from, so an answer to another one is not pressed.
let card = null;
/// So many lines of a program fit well above the answers.
const CARD = 10;

/// What calls because it waits for the next word has a card too, until somebody has been there.
const isOnCard = (s, call) => !!s && (waits(s) || !!call && call.id === s.id);
function drawCard(s, call) {
  if (!waits(s)) return drawTurn(s);
  const asks = askOf(s);
  if (!card || card.id !== s.id) card = { id: s.id, box: make("div", "card"), asks: "", mark: null, since: 0, busy: false, note: "" };
  const it = card;
  if (it.asks !== asks && !it.busy) { Object.assign(it, { asks, mark: null, all: null, words: [], chosen: null, note: "" }); readCard(it); }
  it.box.classList.toggle("call", !!call && call.id === s.id);
  const is = JSON.stringify([nameOf(s), projectOf(s), howOf(s), s.message, it.words, it.all, it.busy, it.chosen, it.note, link.live, !it.mark]);
  if (it.is === is) return it.box;
  it.is = is;
  const top = make("div", "top"), go_ = make("button", "open", it.all ? t("See the session") : t("Open and answer"));
  top.append(make("strong", "name", nameOf(s)), make("span", "of", projectOf(s)), make("span", "how", howOf(s)));
  go_.type = "button";
  go_.addEventListener("click", () => go("#/s/" + encodeURIComponent(s.id)));
  const all = [top, make("p", "asked", s.message ? one(s.message) : t("It waits for an answer."))];
  if (it.words.length) all.push(make("pre", "", it.words.join("\n")));
  for (const o of it.all || []) {
    const b = make("button", "option" + (o.at ? " at" : "") + (it.chosen === o.key ? " chosen" : ""), o.free ? t("Answer in your own words") : o.text);
    b.type = "button";
    b.disabled = it.busy || !it.mark || !link.live;
    if (o.more) b.append(make("small", "", o.more));
    b.addEventListener("click", () => o.free ? go("#/s/" + encodeURIComponent(s.id)) : answerCard(it, o.key));
    all.push(b);
  }
  if (it.note) { const p = make("p", "said", it.note); p.setAttribute("role", "status"); all.push(p); }
  it.box.replaceChildren(...all, go_);
  return it.box;
}

/// What it said last, and the way there: to answer or to close it.
function drawTurn(s) {
  if (!card || card.id !== s.id) card = { id: s.id, box: make("div", "card"), asks: "", mark: null, since: 0, busy: false, note: "" };
  const it = card, is = JSON.stringify(["turn", nameOf(s), projectOf(s), howOf(s), underOf(s)]);
  it.box.classList.add("call");
  if (it.is === is) return it.box;
  Object.assign(it, { is, asks: "" });
  const top = make("div", "top"), go_ = make("button", "open", t("Open and go on"));
  top.append(make("strong", "name", nameOf(s)), make("span", "of", projectOf(s)), make("span", "how", howOf(s)));
  go_.type = "button";
  go_.addEventListener("click", () => go("#/s/" + encodeURIComponent(s.id)));
  it.box.replaceChildren(top, make("p", "asked", underOf(s)), go_);
  return it.box;
}

/// What stands between the line above a question and its answers, without what the card says already. None if that is too much for a
/// card, or if nobody can say where it begins.
function askedAbove(lines, from, message, own) {
  let top = own ?? from - 1;
  while (own === undefined && top >= 0 && !/^\s*[╭┌]?[─━═]{8,}/u.test(lines[top])) top--;
  if (top < 0) return null;
  const plain = text => text.replace(/[\s│┃]+/gu, " ").trim(), said = plain(message || "");
  // The names of the parts of a question, and lines of it that are in the message.
  const all = lines.slice(top + 1, from).map(text => text.replace(/^\s*[│┃]/u, "").replace(/[│┃]\s*$/u, "").trimEnd()).filter(text => text.trim() && !/^\s*[☐☒✔←]/u.test(text) && !(said && said.includes(plain(text))));
  if (all.length > CARD) return null;
  const from_ = Math.min(...all.map(text => text.search(/\S/)));
  return all.map(text => text.slice(from_));
}

function showCard(it, said) {
  const lines = linesOf(said), s = sessions && sessions.find(s => s.id === it.id), found = optionsOf(lines, s);
  const words = found && askedAbove(lines, found.from, s && s.message, found.top), whole = words && !found.all.some(o => o.is !== null);
  const key = JSON.stringify([words, found && found.all]);
  if (key !== it.key) { it.key = key; it.since = Date.now(); }
  Object.assign(it, { mark: whole ? said.mark : null, all: whole ? found.all : null, words: whole ? words : [] });
}
async function readCard(it) {
  try {
    const { body } = await ask("GET", `/api/read?session=${encodeURIComponent(it.id)}&history=0&glance=1`);
    if (it === card && !it.busy) { showCard(it, body); drawList(); }
  } catch { /* the way to the session is there */ }
}

async function answerCard(it, key) {
  // As in a session: nobody reads and answers that fast.
  if (it.busy || !it.mark || Date.now() - it.since < 400) return;
  Object.assign(it, { busy: true, chosen: key, note: "" });
  drawList();
  let after = null, good = false;
  try {
    const said = (await ask("POST", "/api/answer", { request: newName(), session: it.id, key, mark: it.mark }, 20000)).body;
    after = said.screen;
    good = true;
    if (!said.changed) it.note = t("Pressed, but the screen is the same.");
  } catch (error) {
    after = error.body.screen;
    it.note = error.body.error === "changed" ? CHANGED
      : unsure(error) ? t("No answer from the Mac. Open the session to see whether it was pressed.") : sentences(t("Not pressed."), why(error));
  }
  // A mark is good for one answer, and the program needs a moment to go on: until then the answer stands there as chosen.
  it.mark = null;
  drawList();
  if (good) await new Promise(done => setTimeout(done, 1200));
  it.busy = false;
  it.chosen = null;
  if (it !== card) return;
  const s = sessions && sessions.find(s => s.id === it.id);
  if (s && waits(s)) {
    it.asks = askOf(s);
    if (after && !good) showCard(it, after); else await readCard(it);
    drawList();
  // The next one comes up only now, and after that nothing moves again.
  } else if (document.body.dataset.at === "list" && !both.matches) arrange();
}

/// The name of a project, and as on the Mac a plus for a new session in its folder.
function headOf({ title, root }) {
  const it = make("h2");
  it.append(make("span", "", title));
  if (!root) return it;
  it.dataset.root = root;
  const plus = make("button", "plus");
  plus.type = "button";
  plus.disabled = !link.live;
  plus.setAttribute("aria-label", t("New session in {title}", { title }));
  // Whose folder it is, for the Mac. Any of its sessions will do.
  plus.addEventListener("click", () => { const s = sessions.find(s => s.root === root); if (s) toNew({ of: s, project: true }); });
  it.append(plus);
  return it;
}

// ---- At its end, how much room there is to go on: the Mac's, and the limits of the account of the session that was opened last

let gauges = null;
/// The Mac says it only to who can see it.
const hasList = () => document.body.dataset.at === "list" || both.matches;

/// Until a window of a limit begins anew. Of a week only the largest unit.
function until(at, isWeek) {
  const m = Math.max(1, Math.ceil((at * 1000 - Date.now()) / 60000)), d = Math.floor(m / 1440), h = Math.floor(m / 60), rest = m % 60;
  if (isWeek && d) return t("in {n} d", { n: d });
  if (h && (isWeek || !rest)) return t("in {n} h", { n: h });
  return h ? t("in {h} h {m} min", { h, m: rest }) : t("in {n} min", { n: rest });
}

/// A window of an account's limits: what it is, the part in use, the number, and when it begins anew. It can have ended since the Mac said this.
function windowOf(it) {
  const isWeek = it.name === "seven_day", what = isWeek ? t("This week") : t("5 hours");
  if (it.state === "reset" || it.resets_at && it.resets_at * 1000 <= Date.now()) return { isWeek, what, part: null, much: "", then: t("has reset") };
  return { isWeek, what, part: Math.min(1, it.used_percentage / 100), much: percentOf(Math.floor(it.used_percentage)), then: it.resets_at ? until(it.resets_at, isWeek) : "", isShort: it.used_percentage >= 90 };
}
/// How old it is, if it isn't new. One answer brings both windows.
function heardOf(it) {
  if (it.limits.some(one => one.state === "now")) return "";
  const seen = Math.max(0, ...it.limits.map(one => one.seen_at || 0));
  return seen ? ago(seen * 1000) : "";
}
function windowsOf(it) {
  const lines = make("div", "lines");
  for (const { what, part, much, then, isShort } of it.limits.map(windowOf)) {
    const words = make("span", "", then), bar = make("i", isShort ? "short" : "");
    if (much) words.prepend(make("b", "", much), then && " · ");
    bar.style.setProperty("--part", part || 0);
    lines.append(make("span", "", what), bar, words);
  }
  return lines;
}

/// The ring is the week and the pie in it the five hours, as on the Mac.
function donutOf(it) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), all = it.limits.map(windowOf), week = all.find(one => one.isWeek), five = all.find(one => !one.isWeek);
  const draw = (r, wide, name, part) => {
    const c = document.createElementNS(svg.namespaceURI, "circle"), values = { cx: 9, cy: 9, r, "stroke-width": wide, class: name, pathLength: 100 };
    if (part < 1) values["stroke-dasharray"] = `${part * 100} 100`;
    for (const key in values) c.setAttribute(key, values[key]);
    svg.append(c);
  };
  svg.setAttribute("viewBox", "0 0 18 18");
  svg.setAttribute("aria-hidden", "true");
  for (const [one, r, wide] of [[week || {}, 7.9, 2.2], five && [five, 2.2, 4.4]].filter(Boolean)) {
    draw(r, wide, "", 1);
    if (one.part) draw(r, wide, one.isShort ? "short" : "used", one.part);
  }
  return svg;
}
const spokenOf = it => [accountOf(it.name), it.program, ...it.limits.map(windowOf).map(one => `${one.what} ${[one.much, one.then].filter(Boolean).join(COMMA)}`),
  it.limits.length ? heardOf(it) : t("not known yet")].filter(Boolean).join(COMMA);

/// The account whose card is open, and whether all are shown where they don't fit into three rows.
let opened = "", isAll = false;
const keyOf = it => `${it.program} ${it.name}`;

function cardOf(it) {
  const card = make("div", "card"), top = make("div", "top"), own = it.sessions.map(id => sessions && sessions.find(s => s.id === id)).filter(Boolean), ago = heardOf(it);
  top.append(make("strong", "", accountOf(it.name)), make("span", "", it.program));
  card.append(top, it.limits.length ? windowsOf(it) : make("p", "", t("Not known yet. It is after the next answer")));
  if (ago) card.append(make("p", "", t("seen {ago}", { ago })));
  const list = make("div", "uses");
  for (const s of own.slice(0, 8)) list.append(make("span", "", nameOf(s)), make("span", "", howOf(s)));
  if (own.length > 8) list.append(make("span", "", t("and {n} more", { n: own.length - 8, as: "sessions of an account, on the phone" })));
  if (!own.length) list.append(make("span", "", t("No session uses it")));
  card.append(list);
  return card;
}

const percent = (some, all) => all ? Math.round(some / all * 100) : 0;
const freeOf = m => m.disk < 1000 || m.disk_free < 1000 ? t("{n} GB", { n: m.disk_free }) : t("{n} TB", { n: decimal(Math.floor(m.disk_free / 100) / 10) });
/// How a machine does, by the names of its numbers and whether each is short. `brief`: with a name before it, where the disk goes without its own.
const loadOf = (m, brief) => [
  [m.cpu === null ? "CPU –" : t("CPU {cpu}%", { cpu: percent(m.cpu, m.cores) }), m.short_cpu],
  [t("Memory {n}%", { n: percent(m.memory_used, m.memory) }), m.short_memory],
  [!m.disk ? t("Disk –") : brief ? t("{free} free", { free: freeOf(m) }) : t("Disk {free} GB free", { free: m.disk_free }), m.short_disk],
];
const loadWords = (m, brief) => loadOf(m, brief).map(it => it[0]).join(" · ");
/// All that there are, the Mac first, where there is another one; and whether each has its line.
let isMachines = false;
const machinesOf = g => g.machines && g.machines.length ? [{ name: "", away: false, load: g }, ...g.machines] : [];
const machineName = it => it.name || t("The Mac");
/// Who has too little and isn't the one that is on screen says it first. The CPU is no reason: that passes.
function shortOf(all, here) {
  return all.filter(it => it !== here && it.load && (it.load.short_memory || it.load.short_disk)).slice(0, 2)
    .map(it => make("span", "short", `${machineName(it)} · ${[it.load.short_memory && loadOf(it.load)[1][0], it.load.short_disk && loadOf(it.load)[2][0]].filter(Boolean).join(" · ")}`));
}
/// The line of the machine that the session opened last is on, or a line for each. It is one button, and stays the same one while its numbers change.
function machinesIn(box, g) {
  const all = machinesOf(g), here = all.find(it => it.name === (g.host || "")) || all[0];
  box.classList.toggle("all", isMachines);
  box.setAttribute("aria-expanded", isMachines);
  if (!isMachines) {
    const line = make("span", "one");
    line.append(...here.name ? [make("b", "", here.name)] : [], ...!here.load ? [make("span", "", here.away ? t("Offline") : t("not known yet"))]
      : loadOf(here.load, !!here.name).map(([words, isShort]) => make("span", isShort ? "short" : "", words)));
    return box.replaceChildren(...shortOf(all, here), line);
  }
  const table = make("span", "table"), cell = (words, name) => make("span", name || "", words);
  table.append(cell(t("Machines")), cell("CPU"), cell(t("RAM")), cell(t("Disk free")));
  for (const it of all) {
    const m = it.load, own = it === here ? "here" : "";
    table.append(cell(machineName(it), "name " + own));
    if (!m) table.append(cell(it.away ? t("Offline") : t("not known yet"), "wide"));
    else for (const [words, isShort] of [[m.cpu === null ? "–" : percentOf(percent(m.cpu, m.cores)), m.short_cpu], [percentOf(percent(m.memory_used, m.memory)), m.short_memory], [m.disk ? freeOf(m) : "–", m.short_disk]]) table.append(cell(words, isShort ? "short" : own));
  }
  box.replaceChildren(table);
}

/// The account of the session that was opened last, the others, and the Mac.
function drawGauges() {
  const box = $("gauges"), g = gauges;
  box.hidden = !g;
  if (!g) { box.dataset.is = ""; return box.replaceChildren(); }
  const others = g.others, isMany = machinesOf(g).length > 0;
  const fillLast = box => isMany ? machinesIn(box, g) : box.replaceChildren(...loadOf(g).map(([words, isShort]) => make("span", isShort ? "short" : "", words)));
  // How many fit into three rows of 44 each. Where another program begins there is a gap of 8, which can cost a row its last one.
  const wide = box.clientWidth - 34, turns = others.filter((it, n) => n && others[n - 1].program !== it.program).length;
  const most = Math.max(2, Math.floor(wide / 44) * 3 - (wide % 44 < 8 ? turns : 0)), one = others.find(it => keyOf(it) === opened);
  // What is there stays as it is until it says something else. The Mac's line does every few seconds.
  const is = JSON.stringify([isMany, g.own, others, most, opened, isAll, g.own && spokenOf(g.own), others.map(spokenOf), one && one.sessions.map(id => { const s = sessions && sessions.find(s => s.id === id); return s && [nameOf(s), howOf(s)]; })]);
  if (box.dataset.is === is && box.lastChild) return fillLast(box.lastChild);
  box.dataset.is = is;
  const held = document.activeElement && document.activeElement.dataset.account, all = [];
  if (g.own) {
    const own = make("div", "own"), top = make("div", "top");
    top.append(make("strong", "", accountOf(g.own.name)), make("span", "", g.own.limits.length ? heardOf(g.own) : t("not known yet")));
    own.append(top, windowsOf(g.own));
    all.push(own);
  }
  if (others.length) {
    const rings = make("div", "rings"), fits = others.length <= most || isAll;
    const first = fits ? others : [...others.filter(it => it.sessions.length), ...others.filter(it => !it.sessions.length)].slice(0, most - 1);
    first.forEach((it, n) => {
      const button = make("button", n && first[n - 1].program !== it.program ? "other" : "");
      button.type = "button";
      button.dataset.account = keyOf(it);
      button.setAttribute("aria-label", spokenOf(it));
      button.setAttribute("aria-expanded", keyOf(it) === opened);
      button.append(donutOf(it));
      button.addEventListener("click", () => { opened = opened === keyOf(it) ? "" : keyOf(it); drawGauges(); });
      rings.append(button);
    });
    if (!fits) {
      const more = make("button", "", `+${others.length - first.length}`);
      more.type = "button";
      more.setAttribute("aria-label", t("{n} more accounts", { n: others.length - first.length }));
      more.addEventListener("click", () => { isAll = true; drawGauges(); });
      rings.append(more);
    }
    all.push(rings);
    if (one) all.push(cardOf(one));
  }
  const last = make(isMany ? "button" : "div", isMany ? "mac machines" : "mac");
  if (isMany) {
    last.type = "button";
    last.addEventListener("click", () => { isMachines = !isMachines; fillLast(last); last.scrollIntoView({ block: "nearest" }); });
  }
  fillLast(last);
  box.replaceChildren(...all, last);
  if (held) { const it = [...box.querySelectorAll("button")].find(it => it.dataset.account === held); if (it) it.focus(); }
}

function drawHead() {
  const running = sessions ? sessions.filter(s => !isLead(s) && !over(s)) : [], n = running.length, waiting = sessions ? sessions.filter(waits).length : 0;
  if (both.matches || !n) {
    $("count").textContent = sessions ? many("{n} session", "{n} sessions", { n }) : "battle";
    $("waiting").textContent = waiting ? t("{n} waiting", { n: waiting }) : "";
  } else {
    // On a phone one comes to see whether there is something to do, and that is the first thing it says.
    // No number for the turns: they are no debt.
    $("count").textContent = waiting ? "" : calling() ? t("Your turn") : t("Nothing to answer");
    $("waiting").textContent = waiting ? t("{n} to answer", { n: waiting }) : "";
  }
  const works = running.filter(s => s.need === "working").length, own = gauges && gauges.own;
  const more = both.matches || !link.live ? [] : [works && t("{n} working", { n: works }), ...(own ? own.limits.map(windowOf).filter(it => it.much).map(it => `${it.what} ${it.much}`) : [])];
  say($("line"), [MAC, ...more, !link.live && wayOff()].filter(Boolean).join(" · "));
  const s = open && current();
  document.title = (waiting && link.live ? `(${waiting}) ` : "") + (s ? nameOf(s) + " · " : "") + MAC;
  const to = !link.live ? null : following(), act = $("go");
  // On a phone the list begins with these, unless it came while somebody looked.
  act.hidden = link.live && (!to || !both.matches && (!waits(to) || !!card && card.id === to.id && !!card.box.isConnected));
  act.textContent = !link.live ? t("Try again", { as: "connect to the Mac again" }) : !to ? "" : waits(to) ? t("Answer {name}", { name: nameOf(to) }) : t("Read {name}", { name: nameOf(to) });
  for (const it of [$("list-new"), $("list-shell"), ...document.querySelectorAll("#rows .plus")]) it.disabled = !link.live;
  drawHere();
}
$("go").addEventListener("click", () => { if (link.live) goNext(); else back(); });
function goNext() { const to = following(); if (to) go("#/s/" + encodeURIComponent(to.id)); }

/// On a phone the lead is the one to talk to, as it hands the work on to the others: so it is always at the thumb, with how what it gave
/// is, and its last words.
function drawLead() {
  const box = $("lead"), s = pinnedLead();
  $("lead-box").hidden = box.hidden = both.matches || !s;
  if (box.hidden) return;
  drawRuns($("lead-runs"), s);
  const [top, under] = box.children;
  box.disabled = endings.has(s.id);
  box.className = (waits(s) ? "asks_" : news(s) ? "news" : "") + (box.bars ? " moves" : "");
  const words = [nameOf(s), (s.given || []).length ? givenOf(s) : "", howOf(s), s.message && (waits(s) || s.state === "error") ? one(s.message) : stepOf(s) || s.last || t("Tell it what is to be done, and it hands it on")];
  [...top.children, under].forEach((it, n) => { if (it.textContent !== words[n]) it.textContent = words[n]; });
  box.bars = box.querySelector(".bars") ? box.bars : "";
  drawBars(box, s);
}
$("lead").addEventListener("click", () => { const s = pinnedLead(); if (s) go("#/s/" + encodeURIComponent(s.id)); });

/// What it runs on, as quiet words that can be pressed.
const runsOf = s => leads(s) && s.runs && !over(s) ? s.runs.split(" · ").map(accountOf).join(" · ") : "";
function drawRuns(it, s) {
  const words = s ? runsOf(s) : "";
  it.hidden = !words;
  it.disabled = !link.live;
  if (it.textContent !== words) { it.textContent = words; it.setAttribute("aria-label", t("{words}. Change the lead's agent, model or account", { words })); }
}
battleLead.begin({
  ask, t, say, why, unsure, newName, accountOf,
  state: () => { const s = sessions && sessions.find(it => leads(it) && !over(it)); return s ? s.state : ""; },
  became: leadIs,
});
/// Another session is the lead now: whoever was at the one before is at this one.
function leadIs(from, to, mark) {
  if (!to || from === to) return;
  if (Object.keys(drafts.of(from)).length) drafts.move(from, to, mark);
  if (open && open.id === from) go("#/s/" + encodeURIComponent(to));
}
for (const it of ["lead-runs", "here-runs"]) $(it).addEventListener("click", () => battleLead.open());

/// The way to the lead while none runs. Pressed twice it is still one: the Mac starts no second.
function startRow() {
  const it = fill(row("lead", startLead), "resting", starts.busy ? t("Starting the lead") : t("Start the lead"), "",
    starts.note || t("Runs sessions, or just talks"));
  it.disabled = starts.busy;
  return it;
}

async function startLead() {
  if (starts.busy) return;
  starts = { busy: true, note: "" };
  drawList();
  try {
    const { id, ran } = (await ask("POST", "/api/lead", { request: newName() }, 40000)).body;
    starts = { busy: false, note: "" };
    if (document.body.dataset.at === "list") { born = { id, ran: ranOf(ran) }; go("#/s/" + encodeURIComponent(id)); }
  } catch (error) {
    starts = { busy: false, note: unsure(error) ? t("No answer. Pressing again starts no second one.") : why(error) };
  }
  drawList();
}

// ---- One session

/// Lines above the screen: while following, and with every step further up.
const TAIL = 100, PAGE = 500, MOST = 2000;
/// What is known of each session on this visit: the screen as it was shown last, and what became of the last thing sent.
const views = new Map();
let open = null, looking = 0;

function view(id) {
  if (!views.has(id)) views.set(id, { id, lines: [], kept: [], mark: null, since: 0, history: TAIL, turn: 0, note: null, sending: false, answering: false, queue: [], pumping: false });
  return views.get(id);
}
const current = () => open && sessions && sessions.find(s => s.id === open.id);

/// Its machine can't be reached. What happened, and what becomes of it.
const adrift = s => !!s && !!s.offline && !over(s);
const adriftIs = s => t("The Mac can't reach {host}", { host: hostOf(s) });
/// One that has something for the person to do doesn't come back by itself, and says what.
const adriftThen = s => s.refused || t("The session goes on there, and comes back here by itself");
/// Whether what is pressed can get to the session that is open.
const reaches = () => link.live && !adrift(current());
/// Asks the Mac to try the line now. For a while the button says so, as nobody knows sooner that it was in vain.
function tryLine() {
  const v = open, s = current();
  if (!v || !s || v.tries || !link.live) return;
  v.tries = true;
  drawFoot();
  ask("POST", "/api/again", { request: newName(), host: hostOf(s) }).catch(() => {});
  setTimeout(() => { v.tries = false; if (v === open) drawFoot(); }, 6000);
}
$("adrift-go").addEventListener("click", tryLine);
/// Over an empty screen it stands in the middle. What was seen last stays, only paler, and then it stands above the keys.
function drawAdrift(v, s) {
  const is = adrift(s), kept = is && (drawsTerm() || drawsPane() ? glass.isShown() : v.lines.some(it => it.trim()));
  if (!is && v.wasAdrift) glass.wake();
  v.wasAdrift = is;
  document.body.classList.toggle("adrift", is);
  const button = v.tries ? t("Trying…") : t("Try again");
  $("adrift").hidden = !is || kept;
  if (is && !kept) {
    $("adrift-is").textContent = adriftIs(s);
    $("adrift-then").textContent = adriftThen(s);
    $("adrift-go").textContent = button;
    $("adrift-go").disabled = !!v.tries || !link.live;
  }
  if (!kept) return null;
  if (!v.adrift || v.adrift.act !== button || v.adrift.then !== adriftThen(s)) v.adrift = { text: `${adriftIs(s)}. ${adriftThen(s)}.`, then: adriftThen(s), act: button, run: tryLine };
  return v.adrift;
}
function drawAbout() {
  if (!open) return;
  const s = current(), strip = $("strip");
  strip.className = !s ? "" : waits(s) ? "ask" : failed(s) ? "fail" : "";
  $("name").textContent = s ? nameOf(s) : sessions ? t("No such session") : "";
  $("how").textContent = s ? howOf(s) : "";
  $("under").textContent = !link.live && link.seen ? wayOff() : !s ? sessions ? t("It has been removed.") : wayOff()
    : waits(s) || isLead(s) ? underOf(s) : [s.repo, hostOf(s), s.branch, s.account && accountOf(s.account), s.program !== "claude" && s.program].filter(Boolean).join(" · ");
  $("where").textContent = $("under").textContent;
  drawHere();
  drawFoot();
  drawBegins();
}
/// What is behind the name of a session: a terminal in its folder, a new session in its project, and closing it.
function drawHere() {
  const s = current(), it = $("here-shell");
  $("here-new").disabled = !s || !link.live;
  it.hidden = !s || isLead(s);
  drawRuns($("here-runs"), s);
  it.disabled = !s || !link.live || opening || !!s.offline;
  it.textContent = !s ? "" : opening ? t("Opening") : [t("Terminal"), s.folder, hostOf(s)].filter(Boolean).join(" · ");
  drawClose(s);
}

const screen = $("screen");
let stuck = true;
const atEnd = () => screen.scrollHeight - screen.scrollTop - screen.clientHeight < 32;
const toEnd = () => { screen.scrollTop = screen.scrollHeight; stuck = true; };

/// Only a person lets go of the end, by moving up. A keyboard or a note that takes room moves things too.
let seenTop = 0, seenSize = "";
screen.addEventListener("scroll", () => {
  const size = screen.scrollHeight + "/" + screen.clientHeight, same = size === seenSize, up = screen.scrollTop < seenTop;
  seenTop = screen.scrollTop;
  seenSize = size;
  if (atEnd()) stuck = true; else if (same && up) stuck = false; else if (stuck) toEnd();
  if (stuck && !$("newer").hidden) { $("newer").hidden = true; look(); }
  if (!stuck && up && screen.scrollTop < 200 && !$("more").hidden) earlier();
}, { passive: true });
new ResizeObserver(() => { fits(); if (stuck) toEnd(); }).observe(screen);

/// Lines stay as they are on the Mac if the person wants them so, or if there is room for all of its columns. How wide the terminal
/// is there never changes for a page that looks at it.
let cols = 0, wants = store.get("wide") === "1", isWide = false, letter = 0;
function fits() {
  if (!screen.clientWidth) return;
  if (!letter) {
    const it = make("span", "", "0".repeat(100));
    $("text").append(it);
    letter = it.getBoundingClientRect().width / 100;
    it.remove();
  }
  const room = cols > 0 && cols * letter <= screen.clientWidth - 32, now = wants || room;
  $("wide").classList.toggle("needless", room);
  if (now === isWide) return;
  isWide = now;
  screen.classList.toggle("wide", now);
  if (!open) return;
  const lines = open.lines;
  $("text").replaceChildren();
  open.lines = [];
  draw(open, lines);
  screen.scrollLeft = 0;
}

const RULE = /^[\s│┃|╭╮╰╯┌┐└┘├┤]*[─━═╌┄\-_]{8,}[^\p{L}\p{N}]*$/u;
const BOXED = /^(\s*[│┃]) ?(.*?)\s*[│┃]\s*$/u;
const MARKS = /[\u2139\u2194-\u21aa\u231a\u231b\u23cf-\u23fa\u25aa-\u25fe\u2600-\u27bf](?!\ufe0f)/gu;
const HANGING = /^\s*(?:[❯›>*•●⏺⎿└│┃-]\s+)?(?:\d+[.):]?\s+(?:[-+]\s*)?)?/u;
const SIGNED = /^(\s*)([❯›●⏺⎿└])(?=\s)/u;

/// A line for the width of a phone: a rule is cut instead of folded, and a box loses its right side. The sign in front of it is all
/// that makes it bold or quiet: the Mac sends no colours.
function line(text) {
  const it = make("div");
  const sign = SIGNED.exec(text);
  if (sign && "❯›".includes(sign[2])) it.className = "said"; else if (sign && "⎿└".includes(sign[2])) it.className = "came";
  if (RULE.test(text)) it.className = "rule";
  if (!isWide) {
    const box = BOXED.exec(text);
    if (box) text = box[1] + " " + box[2];
    // What is folded goes on under its own beginning, so that numbered answers stay apart.
    const under = Math.min(HANGING.exec(text)[0].length, 14);
    it.style.paddingLeft = under + "ch";
    it.style.textIndent = -under + "ch";
  }
  // iOS draws these marks of terminal programs as pictures unless told that they are text.
  const drawn = text => text.replace(MARKS, "$&\ufe0e");
  // An address at the end of a full line may go on in the next, and its first half would be another one.
  const full = [...text].reduce((n, c) => n + (c >= "\u1100" ? 2 : 1), 0) >= cols - 3, words = text => full ? [text] : linked(text);
  if (sign) it.append(sign[1], make("b", "", drawn(sign[2])), ...words(drawn(text.slice(sign[0].length)))); else it.append(...words(drawn(text)));
  return it;
}

/// Replaces only the lines that differ, so that a selection and the place in the text survive.
function draw(v, lines) {
  const old = v.lines, box = $("text");
  let head = 0, tail = 0;
  while (head < old.length && head < lines.length && old[head] === lines[head]) head++;
  while (tail < old.length - head && tail < lines.length - head && old[old.length - 1 - tail] === lines[lines.length - 1 - tail]) tail++;
  for (let n = old.length - head - tail; n > 0; n--) box.children[head].remove();
  const fresh = document.createDocumentFragment();
  for (const text of lines.slice(head, lines.length - tail)) fresh.append(line(text));
  box.insertBefore(fresh, box.children[head] || null);
  v.lines = lines;
}

const linesOf = said => (said.text || "").replace(/\s+$/, "").split("\n").map(l => l.replace(/\s+$/, ""));

const OPTION = /^(\s*(?:[│┃|]\s*)?)(?:([❯›▶>*])\s*)?([1-9])[.)]\s+(\S.*)$/u;
const UNSPACED = /[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]/;
const HELP = /\b(enter|esc|tab|ctrl)\b/i;

const LETTERS = /^\s*╰─ y allow once( {3}a always)? {3}n reject(?:\s|$)/u;
/// The same for tongs, whose card has letters in place of figures and says them in its last line, above its field.
function lettersOf(lines) {
  const from = lines.findLastIndex(text => LETTERS.test(text)), top = lines.findLastIndex((text, n) => n < from && /^\s*╭─ /u.test(text));
  const rest = lines.slice(from + 1).filter(l => l.trim() && !RULE.test(l));
  if (top < 0 || rest.length > 4) return null;
  const all = [["y", "allow once"], ["a", "always"], ["n", "reject"]].filter(([key]) => key !== "a" || LETTERS.exec(lines[from])[1]).map(([key, text]) => ({ n: from, at: false, key, text, more: "", is: null, free: false }));
  return { all, from, top, lines: [...lines.slice(0, from), ...rest.filter(l => !HELP.test(l))] };
}

/// The numbered answers at the end of a question, for buttons that say what the figure means. They are the program's own lines, and
/// a press sends the figure only if the screen is still this one. Anything that doesn't look like it beyond doubt gives none, and
/// then there are the bare figures: they have to count up from 1, one of them has to be pointed at, and little may follow.
function optionsOf(lines, s) {
  if (s && s.program.split("/").pop() === "tongs") return lettersOf(lines);
  const found = [];
  lines.forEach((text, n) => { const it = OPTION.exec(text.replace(/\s*[│┃]\s*$/u, "")); if (it) found.push({ n, at: !!it[2], key: it[3], text: it[4], in: it[0].length - it[4].length }); });
  let first = found.length - 1;
  while (first > 0 && +found[first].key > 1 && +found[first - 1].key === +found[first].key - 1) first--;
  const all = found.slice(first);
  if (all.length < 2 || all[0].key !== "1" || all.filter(o => o.at).length !== 1) return null;
  let end = all[0].n;
  for (const [i, o] of all.entries()) {
    const until = i + 1 < all.length ? all[i + 1].n : lines.length, more = [];
    for (end = o.n + 1; end < until; end++) {
      const text = lines[end].replace(/^(\s*)[│┃]/u, "$1 ").replace(/[│┃]\s*$/u, "").trimEnd();
      if (text.trim() && !RULE.test(text) && text.search(/\S/) < o.in) break;
      if (!text.trim() && i + 1 === all.length) break;
      if (text.trim() && !RULE.test(text)) more.push(text.trim());
    }
    if (i + 1 < all.length && end < until) return null;
    // Japanese and Chinese have no space where a line ended.
    o.more = more.reduce((had, it) => had + (had && !UNSPACED.test(had.slice(-1) + it[0]) ? " " : "") + it, "");
    const box = /^\[(.?)\]\s*/u.exec(o.text);
    o.is = box ? !!box[1].trim() : null;
    if (box) o.text = o.text.slice(box[0].length);
    o.free = /^type something/i.test(o.text);
  }
  const rest = lines.slice(end).filter(l => l.trim() && !RULE.test(l));
  if (rest.length > 4) return null;
  // The buttons say these lines.
  return { all, from: all[0].n, lines: [...lines.slice(0, all[0].n), ...rest.filter(l => !HELP.test(l))] };
}

const unclocked = text => text.replace(/(^|[^\p{L}\p{N}.\/\-_:])(?:\d{1,3}(?::[0-5]\d){1,2}|(?:\d{1,3}m)?\d{1,3}s)(?![\p{L}\p{N}:])/gmu, "$1\0");
/// Puts a screen on the page. The mark always belongs to what the person sees.
function show(v, said) {
  if (v !== open) return;
  let lines = linesOf(said);
  if (said.cols) { cols = said.cols; fits(); }
  const id = lines.join("\n");
  // A clock on it goes on with each second, and is no other question. The Mac looks at how far it went.
  if (unclocked(id) !== unclocked(v.whole || "") || v.whole === null) {
    v.before = v.since;
    v.since = Date.now();
  }
  v.whole = v.last = id;
  const s = current(), found = (s ? waits(s) : said.state === "blocked") ? optionsOf(lines, s) : null;
  v.options = found && found.all;
  const isTerm = drawsTerm() || drawsChat();
  if (drawsChat()) { battleChat.show(v.id); battleChat.screen(lines); }
  // Its rows are those of the screen, as nothing above it was asked for.
  glass.edge(isTerm && found && !said.history ? found.from : null);
  if (isTerm) lines = [];
  else if (found && !wants) { lines = found.lines; while (lines.length && !lines[lines.length - 1].trim()) lines.pop(); }
  draw(v, lines);
  if (!isTerm) v.kept = lines.slice(-200);
  v.mark = said.mark;
  $("session").classList.remove("old");
  // What was half-written there is gone, and so is what stood against sending.
  if (v.note && v.note.draft && "draft" in said && !said.draft) v.note = null;
  if (stuck) toEnd();
  drawAbout();
}

// ---- The terminal, or the words of it: for who wants them larger or read aloud, for a program that is over, and for a browser that
// can't draw it.

let asText = store.get("text") === "1";
/// Should this browser not even take the file with the terminal in it, everything else still has to work.
/// While one reads further up in the terminal, what is around it slides away. It comes back at the end, and for all that has to be seen.
let reading = false;
const drawBare = () => document.body.classList.toggle("bare", reading && folds() && !drawsChat() && !open.note && !question() && !pad.panel && !writing && !straight && !battleVoice.isOn);
const glass = (() => {
  try { return battleTerm; } catch { return { begin() {}, show() {}, used() {}, edge() {}, toEnd() {}, compose() {}, cursorAt: () => 0, marksPastes: () => false, isWritten: () => false, isShown: () => false, shows: () => false, wake() {}, toggle() {}, letterSize() {}, agrees: () => true, can: () => false, isOver: () => false, lends: () => false, isOwn: () => false }; }
})();
const links = (() => {
  try { return battleLink; } catch { return { find: () => [], judge: () => ({ is: "no" }), go() {}, isPlain: () => false, isFile: () => false, isPicture: () => false, pictures: () => [], files: () => [] }; }
})();
/// A session is a conversation if its agent keeps a record. At a question it is the terminal, where the question is.
let asChat = store.get("chat") !== "0";
/// Those whose record `chat.rt` can read.
const TALKS = ["claude", "codex", "agy", "pi", "opencode", "tongs"];
const canChat = () => { const s = current(); return !!open && !!s && !open.noChat && TALKS.includes(s.program.split("/").pop()); };
const drawsChat = () => asChat && canChat() && !waits(current());
/// The lower half of a conversation is its terminal, with all its keys: it is the terminal as ever, only that what is further up is the
/// conversation and not the lines that ran out of it.
function drawsPane() {
  const s = current();
  return drawsChat() && !over(s) && !asText && !open.asText && glass.can() && !glass.isOver(open.id);
}
function drawsTerm() {
  const s = current();
  return !drawsChat() && !!open && !!s && !over(s) && !asText && !open.asText && glass.can() && !glass.isOver(open.id) && (!adrift(s) || glass.shows(open.id));
}
/// The last picture that the session speaks of, if there is no room beside its name.
let newest = null;
/// The person writes or presses a key here.
function uses() { glass.used(); battleChat.used(); }
glass.begin({
  newest: it => { newest = it; if (open) drawFoot(); },
  token: () => store.get("token"), ask: fetched, change: () => { if (open) { drawFoot(); if (!drawsTerm() && !open.lines.length) look(); } },
  painted: drawBegins, glides: () => battleChat.glides(), link: follow, picture, live: () => reaches(), asks: () => { const s = current(); return !!s && waits(s); }, write: goType, tint, reading: is => { reading = is; if (open) drawBare(); },
  failed(id) {
    const v = open;
    if (!v || v.id !== id) return;
    v.asText = true;
    v.lines = [];
    note(v, { text: t("The terminal couldn't be drawn, so these are its words."), act: t("Try the terminal again"), run: () => { note(v, null); v.asText = false; drawFoot(); } });
    look();
  },
  copied(good) { if (open) { const it = { text: good ? t("Copied.") : t("This browser doesn't let it be copied."), bad: !good }, v = open; note(v, it); setTimeout(() => { if (v.note === it) note(v, null); }, 2500); } },
});
const shutNote = id => () => { setTimeout(goOn); drawNote(null, $(id)); if (open && open.note && open.note.acts) note(open, null); };
battleFile.begin({ session: () => open && open.id, shut: shutNote("file-note"), speak: path => speakOf(path) });
battlePicture.begin({ shut: shutNote("picture-note"), turned: () => battleFile.leave(), say: text => { if (open) note(open, text && { text, bad: true }); } });
/// What was looked at goes into what one writes, where it is: into the terminal, or the field.
function speakOf(path, isPicture) {
  const v = open;
  if (!v) return;
  goType();
  if (isPicture) return put(v, path, straight);
  typeIn(v, (/[\s'"]/.test(path) ? JSON.stringify(path) : path) + " ");
}
/// Files that were named together, each as what opens it: `(next, isTurn) => …`. This opens one of them, and it knows its way to the others.
function among(all, n) {
  const next = n => all.length < 2 ? null : { n, of: all.length, go: by => { if (all[n + by]) all[n + by](next(n + by), true); } };
  all[n](next(n), false);
}
/// A name was pressed. With it are the others in the same words, or in the same list, each once.
function openNamed(it, its) {
  const name = it => (it.dataset.name || it.dataset.picture).replace(/(:\d+)+$/, ""), all = [];
  for (const one of its) if (one === it || one.goes && !one.classList.contains("maybe") && ![it, ...all].some(had => name(had) === name(one))) all.push(one);
  among(all.map(it => it.goes), all.indexOf(it));
}
/// A picture on the Mac by its path.
async function pictureOf(id, path) {
  return (await askBytes("/api/picture", { session: id, lines: [{ before: '"', after: path + '"' }] })).blob();
}
battleWords.begin({
  linked, link: linkTo, file: (path, text) => links.isPicture(path) ? pictureLink(path, text) : fileLink(path, text), picture: pictureOf, show: (bytes, name) => picture({ file: bytes, name }), press: openNamed,
  open: (path, name, next, isTurn) => picture({ lines: [{ before: '"', after: path + '"' }], name, next, isTurn }),
  // The names there are those of files that can't be opened from here.
  files: async (id, names) => hostIn(id) ? names.map(() => null) : (await ask("POST", "/api/files", { session: id, names }, 20000)).body.files,
});
/// Machines whose battle is too old to say what was said there, of which the person was told.
const saidOld = new Set();
battleChat.begin({
  pane: drawsPane,
  works: () => { const s = current(); return !!s && s.need === "working" && !over(s); },
  // Numbers are given again, so it is the same session only with the same name.
  hasSession: (id, who) => !!sessions && sessions.some(s => s.id === id && (!who || nameOf(s) === who || s.label === who)),
  session: id => go("#/s/" + encodeURIComponent(id)),
  host: hostIn,
  ask: async (id, from) => (await ask("GET", "/api/chat?" + new URLSearchParams({ session: id, ...from }), null, 20000)).body,
  agents: async (id, calls) => (await ask("GET", "/api/chat/agents?" + new URLSearchParams({ session: id, calls: calls.join() }), null, 20000)).body.agents,
  file: (path, text) => links.isPicture(path) ? pictureLink(path, text) : fileLink(path, text),
  picture: async (id, from) => pictureIn(await askBytes("/api/chat/picture?" + new URLSearchParams({ session: id, ...from }))),
  /// How a document looks, and its pages and seconds. An artifact is asked for by the calls that published it.
  link: linkTo,
  cover: async (id, path, dark, shown, agent) => {
    const answer = await askBytes("/api/picture", { session: id, cover: path, dark, ...shown && { shown }, ...shown && agent && { agent } });
    return [await answer.blob(), (answer.headers.get("Cover-Length") || "0 0").split(" ").map(Number)];
  },
  among,
  find: async (id, from) => (await ask("GET", "/api/chat/find?" + new URLSearchParams({ session: id, ...from }), null, 30000)).body,
  /// Without what every path here begins with.
  short: path => { const bare = it => it.replace(/^\/private(?=\/(tmp|var)\/)/, ""), s = current(), its = s ? [s.cwd, s.root].filter(Boolean).map(placeIn).map(bare).find(it => bare(path).startsWith(it + "/")) : ""; path = bare(path); return its ? path.slice(its.length + 1) : path.replace(/^\/Users\/[^/]+/, "~"); },
  show: picture,
  none(id, isOld) { if (open && open.id === id) { if (isOld && !saidOld.has(hostIn(id))) { saidOld.add(hostIn(id)); note(open, { text: t("The battle on {name} is too old for this. Update it there", { name: hostIn(id) }), acts: [[CLOSE, () => note(open, null)]] }); } open.noChat = true; open.lines = []; drawFoot(); look(); } },
});
$("swap").addEventListener("click", () => {
  asChat = !asChat;
  store.set("chat", asChat ? "1" : "0");
  closePad();
  writing = false;
  open.lines = [];
  $("text").replaceChildren();
  drawFoot();
  look();
});
/// Where it works and with which account is one press away.
$("about").addEventListener("click", () => { $("about").setAttribute("aria-expanded", $("about").getAttribute("aria-expanded") !== "true"); closes = 0; drawHere(); });
$("as-mac").addEventListener("click", () => { glass.toggle(); closePad(); drawFoot(); });
for (const [id, step] of [["smaller", -1], ["larger", 1]]) $(id).addEventListener("click", () => glass.letterSize(step));
// Safari on an iPhone zooms the page with two fingers whatever the page says, but for this.
for (const kind of ["gesturestart", "gesturechange"]) document.addEventListener(kind, event => event.preventDefault(), { passive: false });
$("as-dock").addEventListener("click", () => { battleChat.dock(!battleChat.docks); closePad(); drawFoot(); });
$("as-text").addEventListener("click", () => {
  const was = drawsTerm();
  asText = was;
  open.asText = false;
  store.set("text", asText ? "1" : "0");
  closePad();
  open.lines = [];
  $("text").replaceChildren();
  drawFoot();
  look();
});

/// What was pressed in the terminal or in the words of it. A page or a mail opens here. What is only on the Mac is said to be so: no
/// press on a phone opens anything there.
function follow({ uri, text, file, lines, more, next, isTurn }) {
  const v = open, to = file ? { is: "mac" } : links.judge(uri), short = it => it.length > 200 ? it.slice(0, 160) + "…" + it.slice(-30) : it;
  if (!v) return;
  const copy = [t("Copy"), async () => { let good = true; try { await navigator.clipboard.writeText(uri); } catch { good = false; } note(v, { text: good ? t("Copied.") : t("This browser doesn't let it be copied."), bad: !good }); }];
  const close = [CLOSE, () => note(v, null)], go = (href, words) => [words, () => { links.go(href); note(v, null); }];
  if (to.is === "mac" && links.isPicture(uri)) return picture({ url: uri, name: text, next, isTurn });
  if (file || /^file:/i.test(uri)) return openFile(file ? { lines: lines || [{ before: '"', after: uri + '"' }] } : { url: uri }, uri, () => note(v, { text: t("This is on the Mac: {address}", { address: short(uri) }), acts: [copy, close] }), next, isTurn);
  if (to.is === "mac") note(v, { text: t("This is on the Mac: {address}", { address: short(uri) }), acts: [copy, close] });
  else if (to.is !== "open") note(v, { text: t("Not an address that opens here: {address}", { address: short(uri) }), acts: [copy, close] });
  else if (more && links.judge(more).is === "open") note(v, { text: t("The address may go on in the next line: {address}", { address: short(more) }), acts: [go(more, t("Open it all")), go(to.href, t("Only the first line")), close] });
  else if (links.isPlain(text, to)) links.go(to.href);
  else note(v, { text: t("It goes to {address}", { address: short(to.href) }), acts: [go(to.href, t("Open")), copy, close] });
}
/// Its bytes, and whether the Mac has more of them.
async function pictureIn(answer) { const it = await answer.blob(); it.isLess = answer.headers.get("Picture-Is-Less") === "1"; it.path = decodeURIComponent(answer.headers.get("Picture-Path") || ""); return it; }
/// A picture that the session shows or speaks of. `file` is a promise of its bytes; `lines` and `url` are for the Mac to find it by.
/// `whole` gets a `file` as it is, `all` are those in view of which it is one, and the rest is as in picture.js.
async function picture({ file, whole, lines, url, name, all, next, isTurn }) {
  const n = all ? all.findIndex(it => it.name === name) : -1;
  if (n >= 0) return among(all.map(it => (next, isTurn) => picture({ ...it, next, isTurn })), n);
  const v = open;
  if (!v || !file && isElsewhere(v)) return;
  const wait = setTimeout(() => { if (v === open) note(v, { text: t("Getting the picture…") }); }, 400);
  const say = (text, acts) => note(v, { text, bad: true, acts: [...acts, [t("Close"), () => note(v, null)]] });
  try {
    const get = whole => fetched("/api/picture", { session: v.id, ...url ? { url } : { lines }, ...whole });
    let bytes;
    if (file) bytes = await file;
    else {
      const answer = await get();
      if (answer.status === 401) return;
      if (answer.status === 404) {
        const copy = [t("Copy the name"), async () => { try { await navigator.clipboard.writeText(name); note(v, null); } catch { /* it stays there to be read */ } }];
        return say(t("No picture by this name on the Mac: {name}", { name: name }), [copy]);
      }
      if (!answer.ok) throw new Error("status " + answer.status);
      bytes = await pictureIn(answer);
      whole = async () => { const answer = await get({ whole: true }); if (!answer.ok) throw new Error("status " + answer.status); return answer.blob(); };
    }
    // Whoever has closed the one before wants no other.
    if (v !== open || isTurn && !battlePicture.state && !battleFile.state) return;
    note(v, null);
    await battlePicture.show(bytes, name || t("A picture in the terminal"), { next, whole: bytes.isLess ? whole : null, isTurn, speak: hostIn(v.id) ? null : spoken(v, bytes, bytes.isLess ? whole : null) });
  } catch { say(t("The picture didn't come. Press it again."), []); }
  finally { clearTimeout(wait); }
}
/// One that is in a conversation has no file of its own on the Mac. It gets one when it is wanted, as a pasted one does.
function spoken(v, bytes, whole) {
  let made = null;
  const get = async () => whole ? await whole() : bytes;
  const path = () => bytes.path || (made ||= get().then(it => ask("POST", "/api/upload", it, 200000)).then(it => it.body.path).catch(error => { made = null; throw error; }));
  return { path, speak() {
    battlePicture.hide();
    if (history.state && history.state.picture) history.back();
    if (v !== open) return;
    if (bytes.path) return speakOf(bytes.path, true);
    goType();
    get().then(it => addPhoto(v, it)).catch(() => note(v, { text: t("The picture didn't come. Press it again."), bad: true }));
  } };
}
/// The Mac reads only files of its own, and one there may have the same name.
function isElsewhere(v) {
  const host = hostIn(v.id);
  if (host) note(v, { text: t("Files on {host} can't be opened from here yet.", { host }), acts: [[CLOSE, () => note(v, null)]] });
  return !!host;
}
/// Any other file. `where` is for the Mac to find it by, and `only` says of one that can't be shown what was always said.
async function openFile(where, name, only, next, isTurn) {
  const v = open;
  if (!v || isElsewhere(v)) return;
  const post = async (body, keepalive) => {
    const answer = await fetched("/api/file", body, { keepalive: !!keepalive });
    if (!answer.ok) throw new Error((await answer.json().catch(() => ({}))).error || "status " + answer.status);
    return answer;
  };
  const ask = async () => (await post({ session: v.id, ...where })).json();
  const wait = setTimeout(() => { if (v === open) note(v, { text: t("Getting the file…") }); }, 400);
  const say = (text, bad = true) => note(v, { text, bad, acts: [[CLOSE, () => note(v, null)]] });
  try {
    const about = await ask();
    if (v !== open || isTurn && !battlePicture.state && !battleFile.state) { if (about.ticket) post({ ticket: about.ticket, close: true }).catch(() => {}); return; }
    note(v, null);
    if (about.is === "picture") return picture({ ...where, name, next, isTurn });
    if (isTurn) battlePicture.hide();
    battleFile.show(about, post, ask, next, isTurn);
  } catch (error) {
    if (v !== open) return;
    if (error.message === "not_shown") only();
    else if (error.message === "no_file") say(t("No file by this name on the Mac: {name}", { name: name }));
    else if (error.message === "secret") say(t("Files like this often hold keys or passwords, so battle doesn't open them here."), false);
    else say(t("The file didn't come. Press it again."));
  } finally { clearTimeout(wait); }
}
function fileLink(name, text) {
  const it = pictureLink(name, text, (next, isTurn) => follow({ uri: name, text, file: true, next, isTurn }));
  it.className = "file";
  it.dataset.name = name;
  return it;
}
/// A name of a picture in the words of the terminal. In quotes, as it may have spaces.
function pictureLink(name, text, go = (next, isTurn) => picture({ lines: [{ before: '"', after: name + '"' }], name, next, isTurn })) {
  const it = make("a", "", text);
  it.dataset.name = name;
  it.tabIndex = 0;
  it.setAttribute("role", "button");
  it.goes = go;
  const act = event => { event.preventDefault(); const its = it.closest(".words, .panel, .cards, #text"); openNamed(it, its ? [...its.querySelectorAll("a[data-name]")] : [it]); };
  it.addEventListener("click", act);
  it.addEventListener("keydown", event => { if (event.key === "Enter") act(event); });
  return it;
}
function linkTo(uri, text) {
  const to = links.judge(uri), it = make("a", "", text);
  // The address is on it only if it may be opened, so that holding it down shows nothing else.
  if (to.is === "open") it.href = to.href; else it.tabIndex = 0;
  Object.assign(it, { target: "_blank", rel: "noopener noreferrer" });
  const act = event => { event.preventDefault(); follow({ uri, text }); };
  it.addEventListener("click", act);
  it.addEventListener("keydown", event => { if (event.key === "Enter" && !it.href) act(event); });
  return it;
}
/// The addresses in a text that has no other marks.
function linked(text) {
  const all = [];
  let from = 0;
  const found = [...links.find(text).map(it => ({ ...it, to: linkTo })), ...links.pictures(text).map(it => ({ ...it, to: pictureLink })), ...links.files(text).map(it => ({ ...it, to: fileLink }))].sort((a, b) => a.start - b.start);
  for (const { start, end, to } of found) { all.push(text.slice(from, start), to(text.slice(start, end), text.slice(start, end))); from = end; }
  return [...all, text.slice(from)].filter(Boolean);
}

const read = v => ask("GET", `/api/read?session=${encodeURIComponent(v.id)}&history=${v.history}`);
const noMore = said => said.history < said.asked || said.asked >= MOST;

/// Reads the screen again, one reading at a time.
async function look() {
  clearTimeout(looking);
  const v = open;
  if (!v || document.hidden || !store.get("token")) return;
  if (v.reading) { v.once = true; return; }
  // Of what the terminal shows only a question has to be read, for its answers and its mark.
  const isTerm = drawsTerm() || drawsChat();
  if (drawsChat()) battleChat.soon();
  if (isTerm) v.history = 0; else if (stuck || !v.history) v.history = TAIL;
  const turn = ++v.turn;
  v.reading = true;
  let said = null;
  try {
    said = (await read(v)).body;
    heard();
  } catch (error) {
    if (error.status === 0 && link.live && v === open) connect();
  }
  v.reading = false;
  if (v !== open) return;
  // Something newer was put on the page meanwhile, or the person began to read further up.
  if (said && turn === v.turn) {
    if (isTerm || stuck || !v.lines.length) {
      said.asked = v.history;
      show(v, said);
      $("more").hidden = noMore(said);
    } else $("newer").hidden = false;
    giveFirst(v, said.first);
  }
  if (v.once) { v.once = false; look(); }
}

$("newer").addEventListener("click", () => { $("newer").hidden = true; toEnd(); look(); });

/// Where the longer text goes on as the shorter one begins. An agent says the same few lines again and again, so it is where most of them
/// follow each other as before; the last ones may have changed meanwhile.
function whereItGoesOn(old, lines) {
  let at = Math.max(0, lines.length - old.length), most = 3;
  for (let n = lines.length - 1; n >= 0; n--) {
    let same = 0;
    while (same < old.length && lines[n + same] === old[same]) same++;
    if (same > most) { most = same; at = n; }
  }
  return at;
}

async function earlier() {
  const v = open, button = $("more");
  if (!v || button.disabled) return;
  button.disabled = true;
  v.history = Math.min(MOST, v.history + PAGE);
  ++v.turn;
  try {
    const said = (await read(v)).body;
    if (v !== open) return;
    said.asked = v.history;
    // The line that was at the top stays where it was.
    const old = v.lines, lines = linesOf(said), at = whereItGoesOn(old, lines);
    const top = screen.scrollTop, first = $("text").firstElementChild, was = first ? first.offsetTop : 0;
    stuck = false;
    show(v, said);
    const now = $("text").children[at];
    if (now) screen.scrollTop = top + now.offsetTop - was;
    button.hidden = noMore(said);
  } catch { /* the button is still there */ }
  finally { button.disabled = false; }
}
$("more").addEventListener("click", earlier);

$("wide").addEventListener("click", () => {
  wants = !wants;
  $("wide").setAttribute("aria-pressed", wants);
  store.set("wide", wants ? "1" : "0");
  const end = stuck;
  fits();
  if (end) toEnd();
  look();
});

// ---- Answers and other keys

/// These stop a program that works, whose screen never holds still. The Mac refuses them if a question came up.
const STOPS = ["esc", "ctrl-c"];
/// These only move within a question.
const MOVES = ["up", "down", "left", "right"];

const CHANGED = t("The screen changed meanwhile, so nothing was pressed. Look again, and choose.");

/// `text` is an answer in the person's own words, for the field that this key opens.
async function press(key, text) {
  const v = open, s = current(), bare = STOPS.includes(key) && !(s && waits(s));
  if (!v || v.answering || v.sending || !reaches() || !(v.mark || bare)) return false;
  // Nobody reads and answers that fast: a finger that was on its way when this came up.
  // What a move of the person's own has changed needs no second look.
  if (!bare && !(MOVES.includes(key) && v.own === v.since) && Date.now() - v.since < 400) { if (v.before && v.since - v.before > 1500) note(v, { text: CHANGED }); return false; }
  // The mark is that of the words that were read, and the person sees the terminal. If the two never agree, the words are shown.
  if (!bare && drawsTerm() && !glass.agrees(v.whole || "")) {
    v.answering = true;
    await look();
    await new Promise(done => setTimeout(done, 350));
    v.answering = false;
    if (v !== open) return false;
    if (!glass.agrees(v.whole || "")) { v.asText = true; look(); }
    note(v, { text: CHANGED });
    return false;
  }
  const body = { request: newName(), session: v.id, key };
  if (!bare) body.mark = v.mark;
  if (text) body.text = text;
  v.answering = true;
  v.chosen = key;
  note(v, null);
  let after = null, good = false;
  try {
    const said = (await ask("POST", "/api/answer", body, 20000)).body;
    heard();
    after = said.screen;
    good = true;
    if (!said.changed) note(v, { text: t("Pressed, but the screen is the same.") });
  } catch (error) {
    after = error.body.screen;
    if (error.body.error === "changed") note(v, { text: CHANGED });
    else if (error.body.error === "not_written") note(v, { text: t("Your answer didn't show up on the screen, so Enter wasn't pressed. It is still here."), bad: true });
    else if (unsure(error)) note(v, { text: t("No answer from the Mac. Look at the screen to see whether it was pressed."), bad: true });
    else note(v, { text: sentences(t("Not pressed."), why(error)), bad: true });
  }
  v.answering = false;
  v.turn++;
  // A mark is good for one answer.
  v.mark = null;
  // The program needs a moment to say that it goes on. Until then its last answers stay, and can't be pressed.
  if (good) { v.settles = Date.now() + 1500; setTimeout(drawFoot, 1550); } else v.chosen = null;
  stuck = true;
  if (v === open) $("newer").hidden = true;
  if (after) show(v, after);
  if (good && MOVES.includes(key)) v.own = v.since;
  drawFoot();
  if (v === open) look();
  return good;
}

/// The answers as strips to press. Made anew only if they are others, or one would vanish under a finger.
function drawOptions(v, options, still) {
  const box = $("options"), id = JSON.stringify(options.map(o => [o.key, o.text, o.more]));
  if (box.shown !== id) {
    box.shown = id;
    box.replaceChildren(...options.map(o => {
      const it = make("button"), words = make("span", "", o.free ? t("Answer in your own words") : o.text);
      it.type = "button";
      if (o.more) words.append(make("small", "", o.more));
      it.append(make("b", "", o.key), words);
      it.addEventListener("click", () => { if (o.free) write(o.key); else press(o.key); });
      return it;
    }));
    box.scrollTop = 0;
  }
  options.forEach((o, n) => {
    const it = box.children[n];
    it.disabled = still;
    it.classList.toggle("at", o.at);
    it.classList.toggle("chosen", still && v.chosen === o.key);
    if (o.is !== null) it.setAttribute("aria-pressed", o.is);
    it.firstChild.textContent = o.is === null ? o.key : o.is ? "✓" : o.key;
  });
}

/// Nothing goes to the Mac before the answer is written: only then the key that opens its field there, the words, and Enter.
function write(key) { open.free = key; drawFoot(); draft.focus(); }

/// Whether the field for the next request is open, above the keys. It is so for as long as somebody writes or something is sent.
let writing = false;
/// To write is to type into the terminal, where one sees what the program makes of it. The field is for a request of several lines, for
/// one that was begun there, and for where there is no terminal to type into.
const shows = () => (folds() || hasMouse.matches) && (drawsTerm() || drawsPane());
const direct = () => shows() && !question() && reaches();
/// Whether the field is there only while somebody writes in it. With a mouse it always is for who would rather write there.
const tucked = () => folds() || shows() && !inField;
/// With a mouse one types into the session that is open, with no press before, as in the app. This is the one, and it is so again after
/// a question, or a picture that was looked at. A session that was reached by keys isn't it: there the keys go on to the next.
let eager = null, byKeys = false;
addEventListener("pointerdown", () => { byKeys = false; }, { capture: true, passive: true });
function isFree() {
  const at = document.activeElement;
  return !straight && !writing && !pad.panel && !battlePicture.state && !battleFile.state && (!at || at === document.body || !at.closest("input, textarea, select, [role=dialog]"))
    && getSelection().isCollapsed && !document.querySelector("dialog[open]");
}
function goOn() { if (open && eager === open.id && hasMouse.matches && !inField && direct() && link.live && isFree()) goStraight(true); }
/// The person would rather write in the field also there: on a slow connection one sees a letter in the terminal late.
let inField = store.get("in-field") === "1";
function goType() { if (straight && direct()) recall(); else if (inField || !direct()) goWrite(); else goStraight(); }
/// Some phones put the keyboard away and leave the field as it is.
function recall() {
  resumes = null;
  clearing = true;
  hold.blur();
  isTold = false;
  hold.focus();
  clearing = false;
  room();
  drawFoot();
}
/// A phone brings its keyboard only in the click itself.
function goWrite() {
  if (!open || question() || $("row").hidden && $("write").hidden) return;
  if (straight) endStraight();
  eager = null;
  battleVoice.cut();
  closePad();
  battleChat.used();
  writing = true;
  drawFoot();
  draft.focus();
  draft.setSelectionRange(draft.value.length, draft.value.length);
}

// ---- The keys: a row that is always the same, and what is behind Ctrl and the three dots.

const LABEL = { esc: "Esc", tab: "Tab", enter: "Enter", up: "↑", down: "↓", left: "←", right: "→", home: "Home", end: "End", pgup: "PgUp", pgdn: "PgDn", backspace: "⌫", ctrl: "Ctrl", alt: "Alt", shift: "Shift" };
const SPOKEN = { up: t("Up", { as: "the name of a key" }), down: t("Down", { as: "the name of a key" }), left: t("Left"), right: t("Right"), backspace: t("Delete", { as: "the name of a key" }), pgup: "Page Up", pgdn: "Page Down" };
/// Those that go on while a finger stays on them. The Mac takes no others many at a time.
const REPEATS = [...MOVES, "pgup", "pgdn", "backspace"];
/// By name, what each program has on its keys. Its own words for them, from its documents.
const NAMES = {
  claude: [
    [t("Switch mode"), "⇧Tab", "shift-tab"], [t("To background"), "^B", "ctrl-b"], [t("Show details"), "^O", "ctrl-o"],
    [t("Send now"), "^X ^S", "ctrl-x", "ctrl-s"], [t("To-dos"), "^T", "ctrl-t"], [t("Clear · rewind"), "Esc Esc", "esc", "esc"]],
  codex: [
    [t("Switch mode"), "⇧Tab", "shift-tab"], [t("Queue it"), "Tab", "tab"], [t("Transcript"), "^T", "ctrl-t"],
    [t("Find earlier"), "^R", "ctrl-r"], [t("Edit queued"), "⇧←", "shift-left"], [t("Edit earlier"), "Esc Esc", "esc", "esc"]],
  pi: [
    [t("Thinking level"), "⇧Tab", "shift-tab"], [t("Pick a model"), "^L", "ctrl-l"], [t("Show details"), "^O", "ctrl-o"],
    [t("Queue it"), "⌥Enter", "alt-enter"], [t("Edit queued"), "⌥↑", "alt-up"], [t("Show thinking"), "^T", "ctrl-t"]],
  tongs: [
    [t("Switch mode"), "⇧Tab", "shift-tab"], [t("Tree · go back"), "^T", "ctrl-t"], [t("Sessions", { as: "what a key of the program shows" }), "^O", "ctrl-o"],
    [t("Show details"), "^X", "ctrl-x"], [t("Find earlier"), "^R", "ctrl-r"], [t("New line"), "^J", "ctrl-j"]],
};
const LINE = {
  a: t("to the start of the line"), e: t("to the end of the line"), u: t("delete to the start"), k: t("delete to the end"),
  w: t("delete a word"), y: t("put back what was deleted"), p: t("earlier text"), n: t("later text"), r: t("find earlier text"),
};
const MEANS = {
  claude: { ...LINE, c: t("stop; twice ends it"), b: t("to the background"), o: t("show details"), t: t("to-dos"), s: t("put the text aside"),
    j: t("new line"), g: t("to the editor"), l: t("draw again"), d: t("end it"), x: t("one more key follows"), z: t("suspend") },
  codex: { ...LINE, c: t("stop; at rest it ends"), t: t("transcript"), o: t("copy the last answer"), j: t("new line"), g: t("to the editor"),
    l: t("clear the screen"), d: t("delete a letter"), b: t("left"), f: t("right"), z: t("suspend") },
  pi: { ...LINE, c: t("clear; twice ends it"), d: t("end it, if nothing is written"), l: t("pick a model"), p: t("next model"), n: "", r: "", t: t("show thinking"),
    o: t("show details"), x: t("copy the last answer"), j: t("new line"), g: t("to the editor"), b: t("left"), f: t("right"), z: t("suspend") },
  tongs: { ...LINE, c: t("stop; twice ends it"), t: t("the tree of the talk"), o: t("earlier sessions"), x: t("show details"),
    y: t("copy the last answer"), j: t("new line"), g: t("to the editor"), d: t("end it"), p: "", n: "" },
  other: { ...LINE, c: t("stop"), d: t("end"), l: t("clear the screen"), b: t("left"), f: t("right"), z: t("suspend") },
};
const ALT = { b: t("a word back"), f: t("a word on"), d: t("delete a word") };
const ALT_CLAUDE = { ...ALT, p: t("model"), t: t("thinking"), o: t("fast mode") };

/// `panel`: "" or "names" or "letters". A modifier is 0, 1 for the next key only, or 2 until it is pressed again.
const pad = { panel: "", ctrl: 0, alt: 0, shift: 0, at: 0 };
const MODIFIERS = ["ctrl", "alt", "shift"];
function closePad() { Object.assign(pad, { panel: "", ctrl: 0, alt: 0, shift: 0 }); }
/// Which question is there, or "".
const question = () => { const s = current(); return s && waits(s) ? askOf(s) : ""; };
const program = () => { const s = current(), name = s ? s.program.split("/").pop() : ""; return NAMES[name] ? name : "other"; };

/// What a press does can put something else under the finger, and the click that the browser makes of the same press would land
/// there. So nothing gets it.
let pressed = 0;
addEventListener("pointerdown", () => { pressed = 0; }, { capture: true, passive: true });
for (const after of ["mousedown", "mouseup", "click"]) addEventListener(after, event => {
  if (after === "click" && !event.detail || Date.now() - pressed > 700) return;
  event.preventDefault();
  event.stopPropagation();
}, { capture: true });

/// A press counts where the finger leaves, and one that slid away is none. The field that is being written in keeps the keyboard.
function onPress(it, run, repeat) {
  let at = null, timer = 0, ran = false, asked = "";
  const stop = () => {
    clearTimeout(timer);
    // What a finger has asked for beyond what has gone, it doesn't want any more.
    if (ran && open) open.queue = open.queue.filter(step => !step.held);
    at = null;
    ran = false;
    it.classList.remove("down");
  };
  it.addEventListener("pointerdown", event => {
    if (event.button || !event.isPrimary) return;
    stop();
    at = [event.clientX, event.clientY];
    asked = question();
    it.classList.add("down");
    it.setPointerCapture(event.pointerId);
    const again = () => {
      if (!open || document.hidden || question() !== asked) return stop();
      ran = true;
      run(true);
      timer = setTimeout(again, 80);
    };
    if (repeat) timer = setTimeout(again, 400);
  });
  it.addEventListener("pointermove", event => { if (at && Math.hypot(event.clientX - at[0], event.clientY - at[1]) > (ran ? 40 : 12)) stop(); });
  it.addEventListener("pointerup", () => {
    const counts = at && !ran;
    pressed = Date.now();
    stop();
    if (!counts || !open) return;
    // A question came up under the finger: the key was meant for what was there before.
    if (question() !== asked) note(open, { text: CHANGED }); else run(false);
  });
  for (const end of ["pointercancel", "lostpointercapture"]) it.addEventListener(end, stop);
  // From a keyboard, or from somebody who doesn't see the screen.
  it.addEventListener("click", () => run(false));
  it.addEventListener("contextmenu", event => event.preventDefault());
  return it;
}

function button(name, text, label) {
  const it = make("button", name, text);
  it.type = "button";
  if (label) it.setAttribute("aria-label", label);
  return it;
}
const keyButton = key => { const it = onPress(button("key" + (/^.$/u.test(LABEL[key]) ? " sign" : ""), LABEL[key], SPOKEN[key]), held => strike(named(key), held), REPEATS.includes(key)); it.dataset.key = key; return it; };
const modifiers = [];
function modifierButton(key) {
  const it = onPress(button("key", LABEL[key]), () => modify(key));
  it.dataset.key = key;
  modifiers.push(it);
  return it;
}

/// Pressed twice in a row it stays.
function modify(key) {
  const now = Date.now();
  pad[key] = pad[key] === 0 ? 1 : pad[key] === 1 && now - pad.at < 450 ? 2 : 0;
  pad.at = now;
  if (pad.ctrl || pad.alt) pad.panel = "letters"; else if (pad.panel === "letters") pad.panel = "";
  if (pad.panel && !straight) draft.blur();
  drawFoot();
}
/// The name of a key with the modifiers that are on, or that of its nearest that programs know. Those for one key are off then.
function named(key) {
  let { ctrl, alt, shift } = pad;
  if (key.length === 1) { if (ctrl) shift = 0; }
  else if (key === "enter") { alt = ctrl || alt || shift; ctrl = shift = 0; }
  else if (key === "backspace") ctrl = shift = 0;
  else if (key === "tab") ctrl = alt = 0;
  else if (key === "esc") ctrl = alt = shift = 0;
  for (const it of MODIFIERS) if (pad[it] === 1) pad[it] = 0;
  if (pad.panel === "letters" && !pad.ctrl && !pad.alt) pad.panel = "";
  return (ctrl ? "ctrl-" : "") + (alt ? "alt-" : "") + (shift ? "shift-" : "") + key;
}

/// A key for the session. At a question it goes as an answer does: only to the screen that the person sees.
function strike(key, held) {
  const v = open;
  if (!v) return;
  if (question()) press(key);
  else {
    stuck = true;
    flush();
    push(v, [{ key }], held);
    uses();
  }
  drawFoot();
}

for (const key of ["1", "2", "3", "4", "5"]) {
  const it = button("key", key);
  it.addEventListener("click", () => press(key));
  $("figures").append(it);
}
const dots = onPress(button("key sign", "⋯"), () => {
  const was = pad.panel;
  closePad();
  if (was !== "names") pad.panel = "names";
  if (!straight) draft.blur();
  drawFoot();
});
/// The way to the field. What was begun there stands on it.
const pen = button("key pen", "");
pen.append(make("b", "", "✎\ufe0e"), make("span"));
pen.addEventListener("click", () => { if (open && (draft.value.trim() || picsOf(open).length)) goWrite(); else if (reaches()) goType(); });
/// It has a part of the pen's place, so that no other key moves when it comes.
const glimpse = button("thumb", "");
glimpse.append(make("img"));
glimpse.firstChild.alt = "";
glimpse.addEventListener("click", () => { if (newest) newest.open(); });
function pictureButton(key, from, label) {
  const it = button("key photo", "", label);
  it.dataset.key = key;
  it.append($(from).firstElementChild.cloneNode(true));
  return it;
}
const photo = pictureButton("photo", "write-photo", t("Add a picture")), paster = pictureButton("paste", "write-paste", t("Paste"));
// Eight places. First what battle does, in the order that it has beside the field, and then the keys of a keyboard: never one among
// the others. The dots, the picture, up and down don't move. The rest is what one can't do otherwise just then:
//   the keyboard is up       ⋯ photo paste | Esc  ←   ↑ ↓  →       it has an Enter of its own, and no arrows
//   it isn't                 ⋯ photo mic ✎ | Esc      ↑ ↓ Enter    where there is no microphone the pen has both places
//   there is a question      ⋯ | Tab  ←  →   Esc      ↑ ↓ Enter
//   one writes in the field  ⋯ photo paste | Tab  Esc ↑ ↓ Enter    the keyboard is the field's, and these are the program's
//   a wide screen            ⋯ photo mic | Tab Ctrl Esc ↑ ↓ Enter  nine; the field is there too
const ROW = { typing: [paster, keyButton("left"), keyButton("right")], asking: ["tab", "left", "right"].map(keyButton), wide: [keyButton("tab"), modifierButton("ctrl")] };
ROW.field = [paster, ROW.wide[0]];
const enterKey = keyButton("enter");
dots.classList.add("more");
const mic = $("mic");
mic.dataset.key = "mic";
mic.addEventListener("click", () => { if (open && reaches() && !open.sending && !question()) speak(open); });
$("row").append(dots, photo, mic, paster, pen, glimpse, ...ROW.asking, ...ROW.wide, keyButton("esc"), ROW.typing[1], keyButton("up"), keyButton("down"), ROW.typing[2], enterKey);
// It opens a keyboard, which a phone allows only in the click itself.
const directly = button("key long", "");
directly.addEventListener("click", () => { if (direct() && (straight || !inField)) goWrite(); else if (straight) endStraight(); else goStraight(); });
$("in-field").addEventListener("click", () => {
  inField = !inField;
  if (inField) store.set("in-field", "1"); else store.drop("in-field");
  drawFoot();
});
$("rest").append(...["left", "right", "home", "end", "pgup", "pgdn", "backspace"].map(keyButton), ...MODIFIERS.map(modifierButton), keyButton("tab"), directly);

const letterButtons = [];
for (const row of ["qwertyuiop", "asdfghjkl", "zxcvbnm"]) {
  const line = make("div", "letters");
  for (const letter of row) {
    const it = onPress(button("", letter.toUpperCase()), () => { if (pad.ctrl || pad.alt) strike(named(letter)); });
    it.dataset.key = letter;
    // What it does can be read while the finger is still on it.
    it.addEventListener("pointerdown", () => { $("hint").lastChild.textContent = letter.toUpperCase() + (it.means ? " · " + it.means : ""); });
    letterButtons.push(it);
    line.append(it);
  }
  $("letters").append(line);
}
{
  const below = make("div", "keys"), close = onPress(button("key sign", "✕", t("Close")), () => { closePad(); drawFoot(); });
  below.append(...MODIFIERS.map(modifierButton), ...["home", "end", "backspace"].map(keyButton), close);
  $("letters").append(below);
}

function drawPad(asked, off) {
  const letters = pad.panel === "letters", names = pad.panel === "names", which = program();
  pen.hidden = asked || straight && !resumes || !tucked() || writing;
  const now = asked ? "asking" : !pen.hidden ? "" : writing && folds() ? "field" : straight ? "typing" : "wide";
  for (const key of new Set(Object.values(ROW).flat())) key.hidden = !(ROW[now] || []).includes(key);
  mic.hidden = asked || now === "typing" || now === "field" || !battleVoice.can;
  mic.disabled = off || adding || !!open && !!open.sending;
  $("row").classList.toggle("voiced", !mic.hidden);
  $("row").classList.toggle("wide", !folds());
  $("row").classList.toggle("nine", battleVoice.can && (asked || now === "wide"));
  $("row").classList.toggle("asks", asked && battleVoice.can);
  enterKey.hidden = now === "typing";
  paster.disabled = off || adding || pasting;
  // One that a session shows is a file of its machine.
  const elsewhere = !!open && !!hostIn(open.id);
  glimpse.hidden = pen.hidden || !newest || elsewhere;
  $("row").classList.toggle("glimpse", !glimpse.hidden);
  photo.hidden = asked || !glimpse.hidden && !mic.hidden;
  $("photos").hidden = asked || !photo.hidden;
  $("photos").disabled = off || adding;
  if (!glimpse.hidden && glimpse.firstChild.src !== newest.url) {
    glimpse.firstChild.src = newest.url;
    glimpse.setAttribute("aria-label", t("Picture {name}", { name: newest.name }));
  }
  const has = open ? picsOf(open).length : 0, begun = [has ? many("A picture", "{n} pictures", { n: has }) : "", one(draft.value)].filter(Boolean).join(" · ");
  pen.lastChild.textContent = begun.slice(0, 40) || (pen.classList.contains("arrived") ? t("Sent") : t("Write"));
  pen.classList.toggle("has", !!begun);
  pen.setAttribute("aria-label", begun ? t("Go on writing: {words}", { words: begun.slice(0, 80) }) : t("Write", { as: "open the field to write in" }));
  photo.disabled = off || adding;
  for (const it of $("row").children) it.setAttribute("aria-disabled", off);
  dots.textContent = names ? "✕" : "⋯";
  dots.classList.toggle("lit", names);
  dots.setAttribute("aria-label", names ? t("Close") : t("More keys"));
  dots.setAttribute("aria-expanded", names);
  for (const it of modifiers) {
    const on = pad[it.dataset.key];
    it.classList.toggle("once", on === 1);
    it.classList.toggle("lock", on === 2);
    it.setAttribute("aria-pressed", on > 0);
  }
  $("panel").hidden = !pad.panel;
  $("by-name").hidden = !names;
  $("letters").hidden = !letters;
  document.body.classList.toggle("panel", !!pad.panel);
  if (names) {
    const box = $("names"), id = which + asked;
    if (box.shown !== id) {
      box.shown = id;
      box.replaceChildren(...(NAMES[which] || []).map(([name, keys, ...all]) => {
        const it = onPress(button("", name), () => { for (const key of all) strike(key); });
        it.append(make("small", "", keys));
        // An answer is one key to one screen.
        it.disabled = asked && all.length > 1;
        return it;
      }));
    }
    directly.textContent = direct() && (straight || !inField) ? t("Write several lines") : straight ? t("End typing") : t("Type directly");
    directly.disabled = asked || off;
    $("in-field").hidden = !shows();
    $("in-field").textContent = inField ? t("Always type directly") : t("Always write several lines");
  }
  if (letters) {
    const [on, rest] = $("hint").children, id = which + MODIFIERS.map(it => pad[it]);
    if ($("hint").shown === id) return;
    $("hint").shown = id;
    const means = !pad.ctrl ? which === "claude" ? ALT_CLAUDE : ALT : pad.alt ? {} : MEANS[which];
    on.textContent = MODIFIERS.filter(it => pad[it]).map(it => LABEL[it]).join(" + ") + " +";
    rest.textContent = MODIFIERS.some(it => pad[it] === 2) ? t("Stays on. Press it again to let go") : t("One letter. Hold it to see what it does");
    for (const it of letterButtons) {
      it.means = means[it.dataset.key] || "";
      it.classList.toggle("has", !!it.means);
      it.setAttribute("aria-label", it.textContent + (it.means ? ", " + it.means : ""));
    }
  } else $("hint").shown = null;
}

// ---- On their way: one request at a time, so that nothing overtakes. What gathers meanwhile goes together in the next.

function push(v, steps, held, isPicture) {
  if (!steps.length) return;
  // Enter waits for a picture that is still on its way to the Mac, and so does what is typed after it.
  if (v.brings && !isPicture) {
    const n = v.after ? 0 : steps.findIndex(step => step.key === "enter");
    if (n >= 0) {
      (v.after ||= []).push(...steps.slice(n));
      note(v, { text: t("It is sent as soon as the picture is there.") });
      steps = steps.slice(0, n);
      if (!steps.length) return;
    }
  }
  if (!link.live || v === open && !reaches()) return halt(v, t("Not connected, so it didn't go."), steps);
  if (steps.some(step => step.text || step.paste)) uses();
  const queue = v.queue;
  for (const { text, key, paste, marked } of steps) {
    const last = queue[queue.length - 1];
    if (paste) queue.push({ paste, marked });
    else if (text) for (const piece of text.match(/[^]{1,1000}/gu)) {
      const last = queue[queue.length - 1];
      if (last && last.text && last.text.length + piece.length <= 1000) last.text += piece; else queue.push({ text: piece });
    } else if (last && last.key === key && REPEATS.includes(key) && last.held === !!held && last.times < 50) last.times++;
    else if (!held || queue.length < 32) queue.push({ key, times: 1, held: !!held });
  }
  pump(v);
}

async function pump(v) {
  if (v.pumping) return;
  v.pumping = true;
  // All that one press asks for is there first.
  await null;
  while (v.queue.length) {
    const some = v.queue.splice(0, 16);
    try {
      const steps = some.map(step => step.paste ? { paste: step.paste, marked: step.marked } : step.text ? { text: step.text } : { key: step.key, times: step.times });
      const { done, stopped, left } = (await ask("POST", "/api/keys", { request: newName(), session: v.id, do: steps }, 15000)).body;
      heard();
      // The line to its machine is slow, and what is left goes in the next one. What was typed meanwhile comes after it.
      if (stopped === "slow") v.queue.unshift(...some.slice(done).map((step, n) => !n && step.key ? { ...step, times: left } : step));
      else if (stopped) halt(v, stopped === "blocked" ? ASKS : why({ status: 409, body: { error: stopped } }), some.slice(done));
    } catch (error) {
      if (unsure(error)) halt(v, t("No answer from the Mac. Look at the screen to see what has arrived."), []);
      else halt(v, error.body.error === "blocked" ? ASKS : sentences(t("Not pressed."), why(error)), some);
    }
    if (v === open && !drawsTerm()) setTimeout(look, 40);
  }
  v.pumping = false;
}
const ASKS = t("It asks something, so what you typed stopped there.");

/// Nothing more goes by itself. What was written and hasn't gone is not lost: it is in the field for the next request.
function halt(v, text, unsent) {
  let rest = [...unsent, ...v.queue, ...v.after || []].map(step => step.paste || step.text || (step.key === "enter" ? "\n" : "")).join("");
  v.queue = [];
  v.after = null;
  if (v === open && straight) { rest += fresh(went, hold.value); leaveStraight(); }
  if (v === open) closePad();
  if (!rest.trim() && v.note && v.note.halted) { if (v === open) drawFoot(); return; }
  if (rest.trim()) {
    setDraft(v, drafts.add(v.id, rest.trim()));
    text = sentences(text, t("What hadn't gone is kept as a draft."));
  }
  note(v, { text, halted: true });
  // The list may not know of the question yet.
  ask("GET", "/api/sessions").then(it => take(it.body.sessions)).catch(() => {});
}

// ---- Typing directly. In Korean the last syllable can still turn into another, also into two, and a program that is told to
// delete and write again may lose letters. So that one stays here, with a line under it, and only what is before it goes.

const hold = $("hold");
/// `went`: of what is in the field, what the program has.
let straight = false, went = "", making = false, clearing = false;
/// The dots are vowels in the making, on keyboards with ten keys; they join what is before them.
const UNSURE = /(?:[\uac00-\ud7a3\u3131-\u314e]?[\u318d\u119e\u11a2\u00b7\u2025]+|[\u1100-\u11ff\u3131-\u318e\uac00-\ud7a3])$/u;

function shared(a, b) {
  const [x, y] = [[...a], [...b]];
  let n = 0;
  while (n < x.length && n < y.length && x[n] === y[n]) n++;
  return x.slice(0, n).join("");
}
const fresh = (went, value) => value.slice(shared(went, value).length);

/// What the program has to get when the field, of which it has `went`, now says `value`. It asks nothing of how the text came to
/// be: keyboards tell of that in different orders, and some not at all.
function typed(went, value, all) {
  const same = shared(went, value), rest = value.slice(same.length), tail = all ? null : UNSURE.exec(rest), held = tail ? tail[0] : "";
  const sure = rest.slice(0, rest.length - held.length), steps = [];
  for (const _ of went.slice(same.length)) steps.push({ key: "backspace" });
  sure.split("\n").forEach((text, n) => {
    if (n) steps.push({ key: "enter" });
    const plain = text.replace(/\p{Cc}/gu, "");
    if (plain) steps.push({ text: plain });
  });
  return { steps, went: same + sure, held };
}

function settle(isMaking) {
  if (!straight || clearing || !open) return;
  const now = typed(went, hold.value, false);
  went = now.went;
  const echo = held && !now.held.startsWith(held) ? now.steps.map(step => step.text || "").join("") : "";
  // While a syllable is in the making the field is the keyboard's. Also when none is held it may be about to write again what it
  // has just deleted. After a space or a Latin letter it has nothing to look back at.
  if (!isMaking && !UNSURE.test(hold.value)) hold.value = went = "";
  drawHeld(echo);
  push(open, now.steps);
}
/// All of it goes, as a key comes next.
function flush() {
  if (!straight || !open) return;
  const { steps } = typed(went, hold.value, true), v = open;
  emptyHold(held);
  push(v, steps);
}
/// Leaving the field is the only way to make a keyboard let go of a syllable. It is back at once, so the keyboard stays.
function emptyHold(sent) {
  clearing = true;
  const has = making && document.activeElement === hold;
  if (has) hold.blur();
  hold.value = went = "";
  if (has) hold.focus();
  clearing = making = false;
  drawHeld(sent);
}
/// The syllable that isn't sent yet, at the cursor of the terminal. `sent` was there and has gone, and stays until the program shows it.
let held = "";
function drawHeld(sent = "") {
  held = fresh(went, hold.value);
  glass.compose(held, sent);
  $("held").hidden = !held || drawsTerm() || drawsPane();
  $("held").textContent = held;
}
/// A keyboard that is put away has ended it, as there is nothing else to be seen of it. While a picture is chosen it only waits.
hold.addEventListener("blur", () => setTimeout(() => {
  if (straight && !clearing && document.activeElement !== hold && !choosing) { if (!battlePicture.state && !battleFile.state) eager = null; endStraight(); }
}));

/// `stays`: nobody pressed for it, so what is on screen stays as it is until something is typed.
function goStraight(stays) {
  if (!open || question() || !reaches()) return;
  battleVoice.cut();
  straight = true;
  writing = false;
  closePad();
  open.side = "text";
  if (!stays) stuck = true;
  if (hasMouse.matches) eager = open.id;
  emptyHold();
  if (stays) { drawFoot(); hold.focus({ preventScroll: true }); return; }
  note(open, null);
  isTold = false;
  hold.focus();
  glass.toEnd();
  room();
  look();
}
function leaveStraight() {
  resumes = null;
  straight = false;
  closePad();
  emptyHold();
  hold.blur();
}
function endStraight() { flush(); leaveStraight(); drawFoot(); }

hold.addEventListener("compositionstart", () => { making = true; });
// Some say that it is over before the last of it is in the field, so the field isn't touched yet.
hold.addEventListener("compositionend", () => { if (clearing) return; making = false; settle(true); });
hold.addEventListener("input", event => settle(event.isComposing));
/// More than a line goes in one piece: between marks, or from the other field.
hold.addEventListener("paste", event => {
  if (pastes(event)) return;
  const text = event.clipboardData ? event.clipboardData.getData("text/plain").replace(/\r\n?/g, "\n") : "";
  if (text.length <= 500 && !text.includes("\n")) return;
  event.preventDefault();
  typeIn(open, text);
});
function asOnePiece(v, text) {
  endStraight();
  setDraft(v, (draft.value ? draft.value + "\n" : "") + text);
  note(v, { text: t("What you pasted is below, to be sent as one piece.") });
}
/// A keyboard with real keys. Which one it is says `code`, as a Korean layout has other letters there, and `keyCode` is Enter for
/// Ctrl+C on an iPad. A bare Enter isn't here: it comes as a new line in the field, whoever makes it.
const isMacs = /Mac|iPhone|iPad/.test(navigator.userAgent);
const HARD = { Escape: "esc", Tab: "tab", ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", Home: "home", End: "end", PageUp: "pgup", PageDown: "pgdn" };
hold.addEventListener("keydown", event => {
  if (event.metaKey || event.getModifierState("AltGraph")) return;
  const letter = /^Key[A-Z]$/.test(event.code) ? event.code[3].toLowerCase() : /^[a-z]$/i.test(event.key) ? event.key.toLowerCase() : "";
  const is = letter && (event.ctrlKey || event.altKey) ? letter : event.isComposing ? "" : HARD[event.key] || (event.key === "Backspace" && !hold.value ? "backspace" : "")
    || (event.key === "Enter" && (event.shiftKey || event.ctrlKey || event.altKey) ? "enter" : "");
  // Where these are Ctrl, they are the browser's: it pastes, and copies what is selected in the terminal.
  if (!isMacs && event.ctrlKey && !event.altKey && (letter === "v" || letter === "c" && glass.isSelected())) return;
  if (!is) { if (event.key === "Enter" && event.repeat) event.preventDefault(); return; }
  event.preventDefault();
  closePad();
  Object.assign(pad, { ctrl: +event.ctrlKey, alt: +event.altKey, shift: +event.shiftKey });
  if (!event.repeat || REPEATS.includes(is)) strike(named(is), event.repeat); else closePad();
});
hold.addEventListener("keyup", () => { if (open) open.queue = open.queue.filter(step => !step.held); });

// A button takes no focus from a field, and with a finger nothing here does: the keyboard would go down.
let byFinger = false;
addEventListener("pointerdown", event => { byFinger = event.pointerType === "touch"; }, { capture: true, passive: true });
$("session").addEventListener("mousedown", event => {
  if (event.target.closest("#foot button") || straight && (byFinger || event.target.closest("#term")) && !event.target.closest("textarea")) event.preventDefault();
});

/// With a mouse any press on the session that does nothing else is one to type there.
let noted = null;
$("session").addEventListener("pointerdown", () => { noted = open && open.note; }, { capture: true, passive: true });
$("session").addEventListener("click", event => {
  if (!open || !hasMouse.matches || inField || !direct() || open.note !== noted || glass.isSelected() || !event.target.closest("#term, #talk") || event.target.closest("a, button, input, textarea, select, summary, video, audio, [role=button], [role=separator]")) return;
  eager = open.id;
  setTimeout(goOn);
});


// ---- Sending

const draft = $("draft");
let composing = false, wanted = null;

function fit(it) { it.style.height = "auto"; it.style.height = it.scrollHeight + "px"; }

const CLOSE = t("Close");
/// `keep`: it is still there when one comes back to the session, as nobody knows yet whether a text arrived.
/// Over a file it stands below that.
function note(v, it) { v.note = it; if (v !== open) return; if (battlePicture.state) drawNote(it, $("picture-note")); else if (battleFile.state) drawNote(it, $("file-note")); drawFoot(); }

function drawNote(it, box = $("note")) {
  if (box.shown === it) return;
  box.shown = it;
  say(box, it && it.text, it && it.bad);
  const acts = !it ? [] : it.acts || (it.act ? [[it.act, it.run]] : []);
  if (!it) return;
  // What ran, whose words are why it came to nothing.
  if (it.ran && it.ran.all.length) { const all = make("div", "ran"); drawRan(all, it.ran); box.append(all); }
  if (acts.length) {
    const all = make("div", "acts");
    for (const [words, run] of acts) {
      const button = make("button", "", words);
      button.type = "button";
      button.addEventListener("click", run);
      all.append(button);
    }
    box.append(all);
  }
  // The word that a session has ended goes with the session, and one that has its own way to close needs no second.
  if (open && open.note === it && !acts.some(([words]) => words === CLOSE)) {
    const shut = make("button", "shut", "✕");
    shut.type = "button";
    shut.setAttribute("aria-label", CLOSE);
    shut.addEventListener("click", () => { if (open && open.note === it) note(open, null); });
    box.append(shut);
  }
}

function drawFoot() {
  if (!open) return;
  const s = current(), v = open, busy = v.sending || v.answering || v.waits, gone = sessions && (!s || over(s));
  const settles = Date.now() < (v.settles || 0), asked = !!s && waits(s), live = reaches();
  if (v.options && asked) v.asked = v.options;
  const options = !asked ? null : v.options || (settles || v.answering ? v.asked : null);
  const still = busy || !live || !v.mark || !v.options;
  if (!asked || options && !options.some(o => o.free && o.key === v.free)) v.free = null;
  const free = !!v.free;
  // Letters that were on their way to the program must not become an answer.
  if (asked && straight) { halt(v, ASKS, []); return; }
  if ((gone || !live && link.live) && straight) leaveStraight();
  if (battleVoice.isOn && adrift(s)) { battleVoice.cut(adriftIs(s) + "."); return; }
  if (battleVoice.isOn && (asked || gone)) { battleVoice.cut(asked ? t("It asks something, so it stopped listening. Answer with the buttons.") : t("The session has ended, so it stopped listening.")); return; }
  const speaks = battleVoice.isOn;
  // It has to be seen, also from behind a panel.
  const which = question();
  if (gone || which && which !== v.asks) closePad();
  v.asks = which;
  const typesHere = !gone && !free;
  document.body.classList.toggle("straight", straight);
  document.body.classList.toggle("free", free);

  const isTerm = drawsTerm(), isChat = drawsChat();
  screen.hidden = isTerm || isChat;
  $("talk").hidden = !isChat;
  document.body.classList.toggle("chats", isChat);
  battleChat.show(isChat ? v.id : null);
  if (isChat) battleChat.tail();
  $("swap").hidden = !canChat() || asked;
  $("swap").textContent = isChat ? t("Terminal") : t("Chat");
  const isPane = drawsPane(), term = $("term"), inside = $("chat-now").contains(term);
  if (isPane && !inside) { $("chat-now").append(term); glass.toEnd(); } else if (!isPane && inside) { $("talk").before(term); glass.toEnd(); }
  term.hidden = !isTerm && !isPane;
  $("chat-lines").hidden = isPane;
  glass.show(isTerm || isPane ? v.id : null);

  const to = asked ? null : following(), next = $("next");
  const hides = !to || !link.live;
  if (next.hidden && !hides) nextSince = Date.now();
  next.hidden = hides;
  if (current()) $("how").textContent = howOf(current(), !hides && !both.matches);
  if (to) {
    next.className = lookOf(to, calling()).replace(" here", "");
    next.firstChild.textContent = nameOf(to);
    next.setAttribute("aria-label", t("Next: {name}", { name: nameOf(to) + ", " + howOf(to) }));
  }

  $("options").hidden = !options || free || !!pad.panel;
  if (options) drawOptions(v, options, still);
  $("figures").hidden = !asked || !!options || free;
  for (const it of $("figures").children) it.disabled = busy || !live || !v.mark;
  if (asked || gone || !tucked()) writing = false;
  document.body.classList.toggle("writes", writing);
  $("row").hidden = !typesHere || speaks;
  $("voice").hidden = !speaks;
  $("straight").hidden = !straight;
  drawPad(asked, !live);
  // The keyboard makes room for the panel, and the field keeps what is written in it.
  hold.inputMode = pad.panel ? "none" : "text";
  $("letters-size").hidden = !isTerm;
  $("as-mac").hidden = !isTerm || !glass.lends();
  $("as-mac").textContent = glass.isOwn() ? t("Show at the Mac's size") : t("Fit to this screen");
  $("as-text").hidden = gone || !glass.can() || isChat;
  $("as-text").textContent = isTerm ? t("Show as text") : t("Show the terminal");
  $("as-dock").hidden = !drawsPane();
  $("as-dock").textContent = battleChat.docks ? t("Let the terminal go down with it") : t("Keep the terminal below");
  $("wide").hidden = isTerm || isChat || $("wide").classList.contains("needless") && !wants;

  if (eager === v.id && !straight) setTimeout(goOn);
  const wasHidden = $("write").hidden;
  $("write").hidden = !!gone || asked && !free || straight || speaks || !!pad.panel || tucked() && !writing && !free;
  if (wasHidden && !$("write").hidden) fit(draft);
  $("keys").textContent = free ? "✕" : "⋯";
  $("keys").setAttribute("aria-label", free ? t("Back to the answers") : t("More keys"));
  draft.placeholder = free ? t("Your answer") : t("Write to it");
  $("send").disabled = busy || !live || !(draft.value.trim() || picsOf(v).length || adding === v.id) || free && !v.mark;
  drawPics(v, !gone && (!asked || !!free) && !straight && !pad.panel);
  $("send").lastChild.textContent = v.sending ? t("Sending") : t("Send");
  draft.readOnly = v.sending || adrift(s);
  $("write-photo").disabled = v.sending || !live || adding;
  $("write-paste").disabled = v.sending || adrift(s) || adding || pasting;
  $("paste").hidden = gone || asked && !free;
  $("paste").disabled = !live || adding || pasting;
  $("note").classList.toggle("stays", !!gone);
  const ended = !v.note && gone && s ? endedNote(v) : null;
  $("note").classList.toggle("ended", !!ended);
  const cut = drawAdrift(v, s);
  drawNote(v.note || ended || cut);
  drawBare();
  if (stuck) toEnd();
}
/// It comes where an answer was just pressed, and a second tap there wasn't meant for it.
let nextSince = 0;
$("next").addEventListener("click", () => { if (Date.now() - nextSince > 400) goNext(); });
$("keys").addEventListener("click", () => {
  if (!open) return;
  if (open.free) open.free = null;
  else { draft.blur(); pad.panel = "names"; }
  drawFoot();
});

/// With the keyboard gone the keys are back. What was written is on the pen.
draft.addEventListener("blur", () => setTimeout(foldAway, 0));
function foldAway() {
  if (!writing || !open || wanted || pasting || choosing || open.sending || document.activeElement === draft) return;
  writing = false;
  drawFoot();
}
draft.addEventListener("compositionstart", () => { composing = true; });
draft.addEventListener("compositionend", () => {
  composing = false;
  // The last syllable is in the value only after the event that follows this one.
  if (wanted) setTimeout(send, 0);
});
draft.addEventListener("input", () => {
  if (!open) return;
  drafts.put(open.id, { draft: draft.value });
  fit(draft);
  drawFoot();
});
/// With a mouse there is a keyboard with a Shift key, and Enter sends as it does in the terminal. A keyboard on the glass has no
/// Shift+Enter, and its Enter is easily met by a thumb: there it is a new line, and only the button sends.
draft.addEventListener("keydown", event => {
  if (event.isComposing || event.keyCode === 229) return;
  if (event.key === "Escape") { event.preventDefault(); if (open.free) $("keys").click(); draft.blur(); }
  if (event.key !== "Enter" || event.shiftKey || event.altKey || !(event.metaKey || event.ctrlKey || hasMouse.matches)) return;
  event.preventDefault();
  if (!event.repeat && !$("send").disabled) want();
});
$("write").addEventListener("submit", event => { event.preventDefault(); want(); });

/// Leaving the field is what makes a keyboard finish the syllable it is on. Only then is the text read.
function want() {
  if (!open || open.sending || wanted) return;
  wanted = open;
  const held = composing;
  draft.blur();
  // Some keyboards tell nothing of composing, or of its end.
  setTimeout(send, held ? 300 : 60);
}

async function send() {
  const v = wanted;
  wanted = null;
  composing = false;
  if (!v || v !== open) return;
  // A picture that was put in goes along. If it doesn't arrive, nothing goes, and why is said.
  if (adding === v.id) {
    const had = failures;
    v.waits = true;
    drawFoot();
    while (adding === v.id) await new Promise(done => setTimeout(done, 60));
    v.waits = false;
    drawFoot();
    if (failures !== had) return;
    if (v !== open) return deliver(v, withPics(v, drafts.of(v.id).draft || ""), false);
  }
  if (v.free) {
    const text = withPics(v, draft.value);
    if (text.trim() && await press(v.free, text)) { v.free = null; setDraft(v, ""); }
    drawFoot();
  } else await deliver(v, withPics(v, draft.value), false);
  // Whoever types goes on typing.
  if (v === open && hasMouse.matches && !$("write").hidden) draft.focus(); else foldAway();
}

// ---- Speaking. `voice.js` has all of it; what is said is the draft of the session, and goes the way that a draft goes.

function speak(v) {
  if (straight) endStraight();
  closePad();
  draft.blur();
  writing = false;
  note(v, null);
  stuck = true;
  glass.toEnd();
  uses();
  battleVoice.start(v, draft.value);
}
if (battleVoice.can) battleVoice.begin({
  ask, t, note, write: goWrite,
  /// With nothing in it the pictures stay, unlike in `setDraft`.
  keep(v, text) {
    drafts.put(v.id, { draft: text });
    if (v === open) { draft.value = text; fit(draft); }
  },
  hasMore: v => picsOf(v).length > 0,
  language: () => store.get("speaks") || battleLanguage,
  setLanguage: to => store.set("speaks", to),
  send(v) { if (v === open) deliver(v, withPics(v, draft.value), false); },
  aloud(text) { $("aloud").textContent = text; },
  draw: drawFoot,
  /// Where there is no field to be seen one has to read where it is.
  stopped(v, why, hasText, bad) {
    const kept = hasText && (tucked() || why) ? t("What you said is kept. Nothing was sent yet.") : "";
    if (!why && !kept) return;
    const acts = kept && tucked() && !question() ? [[t("Send"), () => { note(v, null); if (v === open) deliver(v, withPics(v, draft.value), false); }], [t("Go on writing"), () => { note(v, null); goWrite(); }]] : null;
    note(v, { text: sentences(why, kept), bad, keep: !!kept, ...(acts ? { acts } : {}) });
  },
});

const drawn = (name, all) => {
  const it = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(all)) it.setAttribute(key, value);
  return it;
};
const tick = drawn("svg", { class: "tick", viewBox: "0 0 24 24", "aria-hidden": "true" });
tick.append(drawn("path", { pathLength: 1, d: "M5 12.5 10 17.5 19.5 7" }));
let ticks = 0;

/// The button that one writes with is a tick for a moment, so nothing covers the lines that one waits for now. Only for what was
/// seen to arrive: all else has words to read.
function arrived() {
  const on = folds() || tucked() && !writing ? pen : $("send");
  on.prepend(tick);
  on.classList.add("arrived");
  $("aloud").textContent = t("Sent.");
  clearTimeout(ticks);
  ticks = setTimeout(() => {
    for (const it of [pen, $("send")]) it.classList.remove("arrived");
    tick.remove();
    $("aloud").textContent = "";
    drawFoot();
  }, 1400);
}

/// Sends once. Whatever comes of it, a second time is for the person to decide. The draft stays until it was seen to arrive.
async function deliver(v, text, force) {
  if (v.sending || !text.trim()) return;
  // By a word that was said one may not be looking.
  if (!link.live || v === open && !reaches()) {
    const words = t("There is no connection, so it wasn't sent. The text is kept.");
    $("aloud").textContent = words;
    return note(v, { text: words, bad: true, keep: true, act: t("Send"), run: () => { if (link.live && reaches()) deliver(v, withPics(v, drafts.of(v.id).draft || ""), force); } });
  }
  // The same text after silence goes under the same name, so that it can't arrive twice.
  let { sent } = drafts.of(v.id);
  if (!sent || sent.text !== text || sent.force !== force) sent = { request: newName(), text, force };
  v.sending = true;
  uses();
  // Kept first, in case the page is gone before the answer comes.
  drafts.put(v.id, { sent, doubt: null });
  note(v, null);
  const clear = { keep: true, act: t("Clear the text"), run: () => { setDraft(v, ""); drafts.put(v.id, { doubt: null }); note(v, null); } };
  try {
    const { submitted } = (await ask("POST", "/api/send", { ...sent, session: v.id }, 40000)).body;
    heard();
    drafts.put(v.id, { sent: null });
    if (submitted === "observed") {
      if (v === open) arrived();
      setDraft(v, "");
    } else drafts.put(v.id, { doubt: { request: sent.request, text } });
    if (submitted === "observed") { /* nothing to say */ } else if (submitted === "unconfirmed") {
      note(v, { text: t("It may not have arrived: the screen changed, but the text may still be in the field on the Mac."), ...clear });
    } else note(v, { text: t("It may not have arrived: nothing happened on the screen."), ...clear });
  } catch (error) {
    if (error.status === 0) silent(v);
    else {
      drafts.put(v.id, { sent: null });
      if (error.body.error === "unknown") note(v, { text: t("Nobody knows whether it arrived. Look at the screen; it is not sent again by itself."), bad: true, ...clear });
      else if (error.body.error === "draft_present") {
        note(v, { text: t("Not sent: something half-written seems to be in the session's own field."), draft: true, act: t("Send anyway"), run: () => deliver(v, withPics(v, draft.value), true) });
      } else note(v, { text: sentences(t("Not sent."), why(error)), bad: true });
    }
  }
  v.sending = false;
  if (v === open) { drawFoot(); look(); }
  clearUp(v);
}

/// A text may arrive after nobody saw it do so: the program was busy, or this page was put away before the answer came. So the Mac is asked
/// again for a while, and whenever one comes back, and what has arrived doesn't stay in the field as if it hadn't. Nothing is sent by this.
async function clearUp(v) {
  if (v.clears) return;
  v.clears = true;
  for (let n = 0; n < 12; n++) {
    const { doubt, sent } = drafts.of(v.id), it = doubt || sent;
    if (!it || v.sending || !link.live || document.hidden) break;
    let state = "";
    try { state = (await ask("GET", "/api/sent?request=" + encodeURIComponent(it.request), null, 15000)).body.submitted; } catch { break; }
    const now = drafts.of(v.id);
    if (v.sending || (now.doubt || now.sent || {}).request !== it.request) break;
    if (state === "observed") {
      const text = now.draft || "", had = withPics(v, text);
      drafts.put(v.id, { doubt: null, sent: null });
      if (v.note && v.note.keep) note(v, null);
      if (had === it.text) { setDraft(v, ""); if (v === open) arrived(); }
      // Something was written below it meanwhile.
      else if (had.startsWith(it.text)) { const rest = had.slice(it.text.length).trimStart(); setPics(v, []); setDraft(v, rest); }
      break;
    }
    if (state !== "unconfirmed" || v !== open) break;
    await new Promise(done => setTimeout(done, Math.min(1000 * (n + 1), 5000)));
  }
  v.clears = false;
}

function silent(v) {
  note(v, {
    text: t("No answer, so it may or may not have arrived. Look at the screen. Sent again as it is, it won't go in twice."), bad: true, keep: true,
    act: t("Clear the text"), run: () => { setDraft(v, ""); drafts.put(v.id, { sent: null, doubt: null }); note(v, null); },
  });
}

/// What became of the text that a new task was given. It is kept here until it was seen to arrive.
function giveFirst(v, said) {
  const { first: text } = drafts.of(v.id);
  if (!text) return;
  // The program has it, and hasn't said yet that it is at it: it may ask first whether it can trust the folder.
  if (said && said.state === "given") return;
  if (said && said.state === "sent") return drafts.put(v.id, { first: null });
  // What is being said is the draft all the while, so that has to be over.
  battleVoice.cut();
  drafts.put(v.id, { first: null, draft: drafts.add(v.id, text) });
  setDraft(v, drafts.of(v.id).draft);
  note(v, { text: said && said.state === "not_sent" ? sentences(t("Your text wasn't sent."), why({ status: 409, body: said }), t("Look at the screen, and send it below."))
    : t("Your text may not have arrived. Look at the screen, and send it below if so.") });
}

function setDraft(v, text) {
  drafts.put(v.id, text ? { draft: text } : { draft: null, pics: null });
  if (v === open) { draft.value = text; fit(draft); drawFoot(); }
}

// ---- A picture from this device. It goes to the Mac, and stands above the field. The session gets its path before the words, once they
// are sent, as when a file is dropped on the terminal there.

/// Pictures that this page has sent to another machine, by their paths there.
const brought = new Map();
/// The paths, as they are typed.
function picsOf(v) { return drafts.of(v.id).pics || []; }
function setPics(v, all) {
  drafts.put(v.id, { pics: all.length ? all : null });
  if (v === open) drawFoot();
}
const withPics = (v, text) => [...picsOf(v), text].filter(it => it.trim()).join(" ");
function drawPics(v, isShown) {
  const box = $("pics"), all = isShown ? picsOf(v) : [], id = v.id + "\n" + all.join("\n");
  box.hidden = !all.length;
  for (const it of box.querySelectorAll(".out")) it.disabled = v.sending;
  if (box.shown === id) return;
  box.shown = id;
  // One that is there already isn't fetched again.
  const had = new Map([...box.children].map(it => [it.path, it]));
  box.replaceChildren(...all.map((path, n) => {
    if (had.has(path)) return had.get(path);
    const it = make("div"), look = make("button", "see"), img = make("img"), out = make("button", "out"), name = path.replace(/\\(.)/g, "$1");
    it.path = path;
    look.type = out.type = "button";
    look.setAttribute("aria-label", t("See the picture {n}", { n: (n + 1) }));
    out.setAttribute("aria-label", t("Take the picture out {n}", { n: (n + 1) }));
    out.append(make("span", "", "✕"));
    img.alt = "";
    look.append(img);
    const get = brought.has(path) ? Promise.resolve(brought.get(path)) : pictureOf(v.id, name);
    get.then(async bytes => { img.src = URL.createObjectURL(bytes); await img.decode(); URL.revokeObjectURL(img.src); }).catch(() => look.append(t("Picture", { as: "one that the person sends" })));
    look.addEventListener("click", () => picture({ file: get, name: t("Picture", { as: "one that the person sends" }) }));
    out.addEventListener("click", () => { if (!v.sending) setPics(v, picsOf(v).filter(it => it !== path)); });
    it.append(look, out);
    return it;
  }));
  box.scrollLeft = box.scrollWidth;
}

const file = $("photo-file");
const MOST_FILE = 32 << 20;
/// For which session one is being chosen, and whether one is on its way.
/// `adding`: the session for which a picture is on its way to the Mac. `failures`: how many never arrived.
let failures = 0;
const bringing = [];
let photoFor = null, adding = null, choosing = false, wroteIn = null;
/// The field in which somebody goes on writing, but without a keyboard: iOS puts it away to ask for a picture, and brings none back
/// unless a finger asks for it. So any press in the session does.
let resumes = null;
$("session").addEventListener("click", event => {
  if (!resumes || event.target.closest("button, a, input")) return;
  const to = resumes;
  resumes = null;
  if (to === hold) { if (straight) recall(); } else if (!$("write").hidden) { clearing = true; to.blur(); to.focus(); clearing = false; }
}, true);
/// The phone asks where from: its camera, its pictures or its files. It does so only in the click itself.
function choosePhoto(event) {
  if (!open || !reaches() || adding) return;
  photoFor = open;
  // From the row of keys it goes to the program, as what one types there does; from the field it is a part of what is written in it.
  open.takes = event.currentTarget === photo && !writing && direct() && (straight || !inField) && !draft.value.trim() && !picsOf(open).length;
  choosing = true;
  wroteIn = [hold, draft].find(it => it === document.activeElement) || null;
  file.value = "";
  file.click();
}
for (const it of [photo, $("photos"), $("write-photo")]) it.addEventListener("click", choosePhoto);
/// The phone doesn't say that nothing was chosen everywhere: the next press on the page does.
for (const it of ["change", "cancel"]) file.addEventListener(it, () => {
  // Who was writing goes on.
  if (choosing && wroteIn && open === photoFor) {
    wroteIn.focus();
    if (!document.body.classList.contains("typing")) resumes = wroteIn;
  }
  choosing = false;
  foldAway();
  drawFoot();
});
addEventListener("pointerdown", () => { choosing = false; }, { capture: true, passive: true });
file.addEventListener("change", () => { if (file.files[0] && photoFor) addPhoto(photoFor, file.files[0]); });
/// Whether a picture was pasted. Text that comes with one is what was meant.
function pastes(event) {
  const from = event.clipboardData, all = from ? [...from.files].filter(it => it.type.startsWith("image/")) : [];
  // A file that was copied in a folder comes with its name.
  const text = from ? from.getData("text/plain").trim() : "", named = text.split(/[\r\n]+/).every(it => all.some(one => it.split(/[/\\]/).pop() === one.name));
  if (!all.length || !open || text && !named) return false;
  event.preventDefault();
  addAll(all);
  return true;
}
/// Into the program if that is where one would type, and else above the field.
function addAll(all) {
  for (const it of all) { open.takes = !straight && !writing && direct() && !inField && !draft.value.trim() && !picsOf(open).length; addPhoto(open, it); }
}
/// With no field to paste into, the session that is open gets it.
document.addEventListener("paste", event => {
  if (event.defaultPrevented || !open || battlePicture.state || battleFile.state || event.target.closest && event.target.closest("input, textarea, select, dialog, [role=dialog]")) return;
  if (pastes(event) || question()) return;
  const text = event.clipboardData ? event.clipboardData.getData("text/plain").replace(/\r\n?/g, "\n") : "";
  if (!text) return;
  event.preventDefault();
  if (hasMouse.matches && !inField && !writing && direct()) goStraight();
  typeIn(open, text);
});
// A picture may also be dropped. A browser would leave the page for whatever is dropped on it.
const drops = event => event.dataTransfer && [...event.dataTransfer.types].includes("Files");
addEventListener("dragover", event => { if (drops(event)) { event.preventDefault(); event.dataTransfer.dropEffect = open ? "copy" : "none"; } });
addEventListener("drop", event => {
  if (!drops(event)) return;
  event.preventDefault();
  if (!open || !event.target.closest("#session")) return;
  const all = [...event.dataTransfer.files].filter(it => it.type.startsWith("image/"));
  if (all.length) addAll(all); else note(open, { text: t("Only pictures can be put in here."), bad: true });
});
$("draft").addEventListener("paste", pastes);

/// What was copied on this device, by a button: to hold a finger on the field is hard to hit, and iOS offers no picture there. The
/// phone asks for itself whether the page may have it, and only in the click.
let pasting = false;
async function paste() {
  const v = open;
  if (!v || pasting) return;
  const none = text => { if (v === open) note(v, { text, bad: true }); };
  if (!navigator.clipboard || !navigator.clipboard.read) return none(t("This browser has no button for that. Hold a finger on the field to paste."));
  pasting = true;
  let text = "", picture = null, refused = null;
  try {
    for (const it of await navigator.clipboard.read()) {
      const kind = it.types.find(it => it.startsWith("image/"));
      // Text that comes with a picture is what was meant.
      if (it.types.includes("text/plain")) text ||= await (await it.getType("text/plain")).text();
      if (kind) picture ||= await it.getType(kind);
    }
  } catch (error) { refused = error; }
  pasting = false;
  if (!refused && v === open) closePad();
  drawFoot();
  if (text.trim()) typeIn(v, text.replace(/\r\n?/g, "\n"));
  else if (picture) await addPhoto(v, await lighter(picture));
  // Who presses beside the phone's own question has only changed their mind.
  else if (!refused) none(t("Nothing to paste: neither text nor a picture was copied."));
  else if (refused.name !== "NotAllowedError") none(t("It couldn't be read. Hold a finger on the field to paste."));
  foldAway();
}
for (const it of [paster, $("paste"), $("write-paste")]) it.addEventListener("click", paste);
/// A copied photo comes as a PNG, many times as large as the photo was. The Mac would make it smaller too, but only once it is there.
async function lighter(it) {
  if (it.size < 6 << 20) return it;
  try {
    const all = await createImageBitmap(it), by = Math.min(1, 3072 / Math.max(all.width, all.height)), on = make("canvas");
    on.width = Math.round(all.width * by);
    on.height = Math.round(all.height * by);
    on.getContext("2d").drawImage(all, 0, 0, on.width, on.height);
    all.close();
    return await new Promise(done => on.toBlob(small => done(small && small.size < it.size ? small : it), "image/jpeg", .88));
  } catch { return it; }
}
function typeIn(v, text) {
  if (v !== open) return setDraft(v, (drafts.of(v.id).draft || "") + text);
  if (straight && !question()) {
    // Between marks a program takes it as one text, whatever is in it, and sends nothing. Elsewhere each new line would be Enter.
    const all = text.replace(/[^\P{Cc}\n\t]/gu, ""), marked = glass.marksPastes() && new Blob([all]).size <= 60000;
    if (!all) return;
    if (!marked && (all.length > 500 || /[\n\t]/.test(all))) return asOnePiece(v, all);
    flush();
    return push(v, [marked ? { paste: all, marked } : { text: all }]);
  }
  const [from, to] = [draft.selectionStart, draft.selectionEnd], at = from + text.length;
  setDraft(v, draft.value.slice(0, from) + text + draft.value.slice(to));
  draft.setSelectionRange(at, at);
  if (!$("write").hidden) return;
  note(v, { text: t("What you pasted is in your text. Nothing was sent yet."), act: t("Go on writing"), run: () => { note(v, null); goWrite(); } });
}

/// One after the other, in the order in which they were put in.
async function addPhoto(from, it) {
  const into = from === open && (straight || !!from.takes);
  from.takes = false;
  if (into && it.size <= MOST_FILE) from.brings = true;
  bringing.push([from, it, into]);
  if (adding) return;
  while (bringing.length) await bring(...bringing.shift());
}
async function bring(from, it, into) {
  // One may have left the session meanwhile and come back.
  const here = () => open && open.id === from.id ? open : from;
  const large = { text: t("The picture is too large: 32 MB at most."), bad: true };
  if (it.size > MOST_FILE) return note(here(), large);
  adding = from.id;
  drawFoot();
  // The Mac hands it on to the machine of the session.
  const host = hostIn(from.id);
  const coming = { text: host ? t("The picture is on its way to {host}.", { host }) : t("The picture is on its way to the Mac.") };
  const slow = setTimeout(() => note(here(), coming), 600);
  let path = "", failed = null;
  try { path = (await ask("POST", host ? "/api/upload?" + new URLSearchParams({ session: from.id }) : "/api/upload", it, 200000)).body.path; } catch (error) { failed = error; }
  // One that lies there can't be asked for, so what was sent is what is shown.
  if (path && host) brought.set(path, it);
  clearTimeout(slow);
  if (failed) failures++;
  const isLast = !bringing.some(([of]) => of.id === from.id);
  // What is being sent is cleared when it has arrived, and this isn't a part of it.
  while (!failed && here().sending) await new Promise(done => setTimeout(done, 100));
  if (!failed) put(here(), path, into);
  adding = null;
  if (here().note === coming) here().note = null;
  if (isLast) {
    const v = here(), after = v.after;
    from.brings = v.brings = false;
    if (after && !failed) { v.after = null; if (v.note && !v.note.acts) v.note = null; push(v, after); }
    else if (after) halt(v, "", []);
  }
  drawFoot();
  if (failed) {
    // It changed nothing that one could see, so once more does no harm.
    const again = failed.body.error === "not_a_picture" ? {} : { act: t("Try again", { as: "a small button, on the phone" }), run: () => { note(here(), null); addPhoto(here(), it); } };
    const said = failed.status ? why(failed) : t("No answer from the Mac.");
    return note(here(), failed.status === 413 ? large : { text: sentences(t("The picture wasn't added."), said), bad: true, ...again });
  }
}

/// Puts it above what one writes, or directly into the program if one types there.
function put(v, path, into) {
  // As a paste, which an agent takes for the picture itself. The space is outside of it, or it would be a part of the name.
  const enter = { text: t("The picture is added."), acts: [[t("Send"), () => { note(v, null); if (v === open) strike(named("enter")); }], [CLOSE, () => note(v, null)]] };
  if ((v === open && (straight || into) || v.after) && !(v === open && question())) {
    if (v === open) flush();
    push(v, [{ paste: path, marked: v !== open || glass.marksPastes() }, { text: " " }], false, true);
    // Whoever types has Enter under the hand.
    if (v === open && !v.after && document.activeElement !== hold) passes(v, enter);
    return;
  }
  setPics(v, [...picsOf(v), path]);
  if (v === open && !$("write").hidden) {
    $("aloud").textContent = t("The picture is added.");
    return setTimeout(() => { $("aloud").textContent = ""; }, 1400);
  }
  const done = { text: t("The picture is added. Nothing was sent yet."), acts: [[t("Send"), () => { note(v, null); if (v === open) deliver(v, withPics(v, draft.value), false); }], [t("Go on writing"), () => { note(v, null); goWrite(); }]] };
  passes(v, done);
}
/// A note that nobody has to press away.
function passes(v, it) { note(v, it); setTimeout(() => { if (v.note === it) note(v, null); }, 8000); }

// ---- A new session

let choices = null, starting = false, unsureRun = null;
/// What the new one is to be: in whose folder (`of`, or with `project` in that of its repository), and whether a terminal.
let wish = {};
/// Which machine it is to be on, "" for the Mac, and those that there are. What each has to choose from is asked anew with each page.
let where = "", machines = [], whereTurn = 0;
/// What was chosen last is kept for each of them.
const whereKey = key => where ? `${key}@${where}` : key;
const placeIn = path => path.replace(/^[^/:]+:(?=.)/, "");
const SHELL = "shell";
const chosen = (id, all) => all[$(id).selectedIndex] || null;
/// The folders to choose from. The one that was wished for may be none that the Mac offers, and then it goes by the session.
function foldersNow() {
  const all = choices ? choices.folders : [], { of, path } = wish;
  if (!choices || !of || all.some(f => f.path === path)) return all;
  return [{ name: path.split(/[/\\]/).pop() || path, path, session: of.id, project: !!wish.project }, ...all];
}
/// The one that it is to be in: what was chosen here, or else the last time, or else what was used last.
function folderNow() {
  const all = foldersNow(), at = path => path && all.find(f => f.path === path);
  return at(wish.pick) || at(store.get(whereKey("last.folder"))) || all[0] || null;
}
const programNow = () => { const it = choices && chosen("new-program", choices.programs); return it ? it.name : ""; };
/// An account belongs to one program.
const accountsNow = () => (choices && choices.accounts || []).filter(it => it.program === programNow());
/// Whose models a program can use. The first of [`providersNow`] is none of them: as the program is set on the Mac.
const providersNow = () => [null, ...(choices && choices.providers || []).filter(it => it.program === programNow())];
const providerNow = () => providersNow()[$("new-provider").selectedIndex] || null;
/// What the person chose here for this program, by its id, as the numbers may change; or else what it had the last time in this folder.
function modelsWished() {
  const of = programNow(), folder = folderNow();
  if (wish.models && wish.models[of]) return wish.models[of];
  const last = folder && !folder.session && (choices.recent || []).find(it => it.program === of && it.folder === folder.n), it = last && choices.providers[last.provider];
  return it ? { provider: it.id, model: it.models[last.model] } : {};
}
const isShell = () => { const it = choices && chosen("new-program", choices.programs); return it ? it.name === SHELL : !!wish.shell; };

function toNew(it) {
  wish = it;
  if (it.of) { wish.path = wish.pick = hostOf(it.of) ? placeIn(it.project ? it.of.root : it.of.cwd) : it.project ? it.of.root : it.of.cwd; }
  if (location.hash === "#/new") openNew(); else go("#/new");
}
/// A terminal goes where the person was last: here, or else on the Mac.
function lastSeen() {
  const last = store.get("last.session"), all = (sessions || []).filter(s => !isLead(s));
  return all.find(s => s.id === last) || all.find(s => s.on_mac);
}

async function openNew() {
  wish.over = false;
  $("new-text").value = store.get("draft.new") || "";
  say($("new-note"), "");
  $("new-ran").hidden = true;
  $("new-folder").shown = null;
  // What is on top stays there: another one under the finger would be another project.
  $("new-lately").of = null;
  drawNew();
  if (hasMouse.matches) $(isShell() ? "new-go" : "new-text").focus();
  // Beside a session it is on the same machine.
  const wanted = wish.of ? hostOf(wish.of) : wish.shell ? hostOf(lastSeen()) : store.get("last.where") || "";
  await chooseWhere("");
  if (wanted && machines.some(it => it.name === wanted)) await chooseWhere(wanted);
}
/// There, or choosing the project for it.
const inNew = () => /^#\/new\b/.test(location.hash);
const isAway = () => machines.some(it => it.name === where && it.away);
/// Asks the machine what there is to choose from. The others stay to be chosen meanwhile, and also if this one doesn't answer.
async function chooseWhere(name, isAgain) {
  const turn = ++whereTurn;
  if (name !== where) choices = null;
  where = name;
  $("new-ran").hidden = true;
  if (!isAgain) say($("new-note"), name ? t("Asking {name}…", { name }) : "");
  drawNew();
  let all = null, failed = null;
  try { all = (await ask("GET", "/api/choices" + (name ? "?host=" + encodeURIComponent(name) : ""), null, name ? 40000 : undefined)).body; heard(); } catch (error) { failed = error; }
  if (turn !== whereTurn) return;
  // The same again leaves alone what the person has chosen meanwhile.
  if (all && !isAgain) learnProjects(name);
  if (all) { machines = all.machines || []; if (isAgain && choices && !wish.pick) wish.pick = (folderNow() || {}).path; if (!isAgain || !choices || choices.list !== all.list) choices = all; }
  // Its numbers come a moment after the first question.
  if (all && !isAgain && machines.some(it => it.name === name && !it.away && !it.load)) setTimeout(() => { if (turn === whereTurn && inNew() && !starting) chooseWhere(name, true); }, 1500);
  // It comes back by itself, and then there is something to start here.
  if (name && (failed || isAway())) setTimeout(() => { if (turn === whereTurn && inNew() && !starting) chooseWhere(name, true); }, 4000);
  say($("new-note"), !failed ? "" : name ? failed.status ? why(failed) : t("{name} didn't answer.", { name })
    : choices ? "" : t("The Mac didn't say which projects there are. Go back, and open this again."), !!failed);
  drawNew();
}
/// What each project is, and its last conversations. The Mac or the other machine reads for it, so the page shows first which there are.
let learned = { list: "", projects: [] };
async function learnProjects(name) {
  learn();
  try { learned = (await ask("GET", "/api/projects" + (name ? "?host=" + encodeURIComponent(name) : ""), null, 40000)).body; }
  // Of another machine it is said why its conversations are missing. All else there works.
  catch (error) { if (name && where === name && error.status && !starting) say($("new-note"), why(error)); return; }
  if (where !== name) return;
  learn();
  drawNew();
}
function learn() {
  if (!choices || learned.list !== choices.list) return;
  for (const it of learned.projects) { const f = choices.folders.find(f => f.n === it.n); if (f) Object.assign(f, it); }
}
$("new-where").addEventListener("change", () => { delete wish.of; delete wish.pick; delete wish.make; store.set("last.where", $("new-where").value); chooseWhere($("new-where").value); });

function drawNew() {
  const at = $("new-where"), names = ["", ...machines.map(it => it.name)], known = machines.map(it => it.name + it.away).join("\n");
  at.parentNode.hidden = !machines.length;
  if (at.known !== known) {
    at.known = known;
    at.replaceChildren(...names.map((name, n) => { const o = make("option", "", !n ? t("The Mac") : machines[n - 1].away ? t("{name} (offline)", { name }) : name); o.value = name; return o; }));
  }
  at.value = where;
  learn();
  const { programs = [], full_access } = choices || {}, folders = foldersNow(), box = $("new-folder");
  if (box.shown !== choices) {
    box.shown = choices;
    $("new-program").replaceChildren(...programs.map(it => { const o = make("option", "", it.name === SHELL ? t("Terminal") : it.title || it.name); o.value = it.n; return o; }));
    $("new-program").selectedIndex = programs.length ? Math.max(0, programs.findIndex(p => p.name === (wish.shell ? SHELL : store.get(whereKey("last.program"))))) : -1;
    $("new-program").parentNode.hidden = !programs.length;
    // With nothing to choose there is only a new one.
    if (choices && !folders.length && !where && !wish.make && placesNow().length) makeOne("");
  }
  drawFolder(folders);
  // A terminal is only opened: nothing is asked of it, and it has no account.
  const shell = isShell(), own = accountsNow(), of = programNow();
  if (box.whose !== choices || box.of !== of) {
    Object.assign(box, { whose: choices, of });
    $("new-account").replaceChildren(...own.map(it => { const o = make("option", "", accountOf(it.name)); o.value = it.n; return o; }));
    const last = own.findIndex(it => it.name === store.get(whereKey("last.account." + of)));
    $("new-account").selectedIndex = own.length ? Math.max(0, last >= 0 ? last : own.findIndex(it => it.first)) : -1;
  }
  const whose = providersNow(), wished = modelsWished(), fill = (id, all, at) => { $(id).replaceChildren(...all.map(name => make("option", "", name))); $(id).selectedIndex = Math.max(0, at); };
  fill("new-provider", whose.map(it => it ? it.name : where ? t("As set on {where}", { where }) : t("As set on the Mac")), whose.findIndex(it => it && it.id === wished.provider));
  const models = (providerNow() || { models: [] }).models, lacks = (providerNow() || {}).lacks;
  fill("new-model", models, models.indexOf(wished.model));
  $("new-provider").parentNode.hidden = whose.length < 2;
  $("new-model").parentNode.hidden = !models.length;
  $("new-title").textContent = shell ? t("New terminal") : t("New session");
  $("new-text").hidden = shell;
  $("new-account").parentNode.hidden = !own.length;
  // Set on that machine, and only there.
  const asks = where && !shell && own.some(it => it.no_login && it === own[$("new-account").selectedIndex]) && !providerNow();
  const itself = chosen("new-program", programs);
  const all = !choices || shell ? "" : itself && itself.never_asks ? t("{name} always acts without asking.", { name: itself.title }) : full_access ? where ? t("Runs without asking for permission, as set on {where}.", { where }) : t("Runs without asking for permission, as set on the Mac.") : "";
  say($("new-mode"), lacks ? lacks : choices && isAway() ? t("{where} can't be reached now. As soon as it is back, this can start.", { where })
    : sentences(asks && t("Not signed in on {where}. It asks you to when it starts.", { where }), all));
  // How the machine does that was chosen, as it says itself. There is no word on which would be better.
  const m = machines.find(it => it.name === where), load = m ? m.load : gauges;
  say($("new-load"), machines.length && load && !(m && m.away) ? loadWords(load) : "");
  $("new-go").disabled = starting || (wish.make ? !wish.make.name.trim() : !folders.length) || !!lacks || isAway();
  // Why it can't be pressed is in sight on a small phone too.
  if (lacks) $("new-mode").scrollIntoView({ block: "nearest" });
  $("new-go").textContent = starting ? where ? t("Starting on {where}", { where }) : t("Starting") : wish.over ? ONE_MORE() : shell ? t("Open") : t("Start");
}
$("new-program").addEventListener("change", drawNew);

/// The project, and those that were used last, so that these are one press away.
const LATELY = 4;
function drawFolder(folders) {
  const it = folderNow(), box = $("new-folder"), row = $("new-lately"), [, name, way] = box.children;
  drawMade(folders);
  box.hidden = !it || !!wish.make;
  name.textContent = it ? it.name : "";
  way.textContent = it ? it.short || it.path : "";
  // The same ones for as long as this is open, also when another one was chosen.
  if (row.of !== where || !row.childElementCount) {
    row.of = choices ? where : null;
    row.replaceChildren(...folders.filter(f => !f.near).slice(0, LATELY).map(f => { const one = make("button", "", f.name); one.type = "button"; one.path = f.path; one.addEventListener("click", () => { wish.pick = f.path; drawNew(); }); return one; }));
  }
  row.hidden = row.childElementCount < 2 || !!wish.make;
  // What is checked out there, and beside it.
  const stands = !it || wish.make ? "" : it.plain ? t("Not a git repository") : [it.branch && t("Branch {branch}", { branch: it.branch }), it.trees && many("{n} worktree: {names}", "{n} worktrees: {names}", { n: it.trees.length, names: it.trees.join(", ") })].filter(Boolean).join(" · ");
  $("new-stands").hidden = !stands;
  $("new-stands").textContent = stands;
  drawTalks(it);
  for (const one of row.children) one.setAttribute("aria-pressed", String(!!it && one.path === it.path));
  if (document.body.dataset.at === "folders") battleFolders.draw();
}
/// The conversations that were had there last. A press goes on with one, or to it if it is open.
function drawTalks(f) {
  const box = $("new-talks"), all = f && !wish.make && !isShell() && f.talks || [], live = it => (sessions || []).find(s => s.id === it.id), how = it => it.id ? live(it) ? howOf(live(it), true) : t("open", { as: "a session" }) : ago(it.at), known = JSON.stringify(all.map(it => [it, how(it)]));
  box.hidden = !all.length;
  if (box.known === known) return;
  box.known = known;
  box.replaceChildren(...all.length ? [make("h2", "", t("Or go on with"))] : [], ...all.map(it => {
    const one = make("button", it.id ? "folder live" : "folder", ""), first = make("span", "", "");
    one.type = "button";
    first.append(make("span", "name", it.name), make("span", "how", how(it)));
    one.append(first, make("span", "line", [it.branch, it.last].filter(Boolean).join(" · ")));
    one.addEventListener("click", () => goOnWith(it));
    return one;
  }));
}
async function goOnWith(it) {
  if (starting) return;
  if (it.id) return go("#/s/" + encodeURIComponent(it.id));
  starting = true;
  drawNew();
  say($("new-note"), t("Opening the conversation again…"));
  try {
    const { id } = (await ask("POST", "/api/again", { request: newName(), mark: it.mark }, 40000)).body;
    say($("new-note"), "");
    if (location.hash === "#/new") location.replace("#/s/" + encodeURIComponent(id));
  } catch (error) { say($("new-note"), unsure(error) ? t("No answer. Look at the list to see whether it started.") : why(error), true); }
  starting = false;
  drawNew();
}

// ---- A new project: its name, and in which of the folders that others are in. The Mac makes it as it starts.
const placesNow = () => !where && choices && choices.places || [];
function makeOne(name) {
  const last = store.get("last.place"), at = placesNow().find(it => it.path === last) || placesNow()[0];
  if (!at) return;
  wish.make = { name, place: at.path };
  $("made-name").value = name;
  drawNew();
}
function drawMade(folders) {
  const it = wish.make, all = placesNow(), at = $("made-place"), known = all.map(it => it.path).join("\n");
  $("new-made").hidden = !it;
  if (!it) return;
  if (at.known !== known) { at.known = known; at.replaceChildren(...all.map(it => make("option", "", it.short))); }
  if (!all.some(own => own.path === it.place) && all.length) it.place = all[0].path;
  at.selectedIndex = all.findIndex(own => own.path === it.place);
  const name = it.name.trim(), place = (all[at.selectedIndex] || {}).short, path = `${place}/${name}`;
  const isThere = it.asIs || folders.some(f => f.path === `${it.place}/${name}`);
  say($("made-note"), !name ? "" : isThere ? t("{path} is there already. It opens as it is.", { path }) : choices.no_git ? t("Makes {path}. git isn't installed, so it is only a folder.", { path }) : t("Makes {path}, with an empty git repository", { path }));
  $("made-not").hidden = !folders.length;
}
$("made-name").addEventListener("input", () => { Object.assign(wish.make, { name: $("made-name").value, asIs: false }); drawNew(); });
$("made-name").addEventListener("keydown", event => { if (event.key === "Enter") { event.preventDefault(); if (!event.isComposing && event.keyCode !== 229) $("made-name").blur(); } });
$("made-place").addEventListener("change", () => { Object.assign(wish.make, { place: placesNow()[$("made-place").selectedIndex].path, asIs: false }); store.set("last.place", wish.make.place); drawNew(); });
$("made-not").addEventListener("click", () => { delete wish.make; drawNew(); go(FOLDERS); });

/// Back to where one was, as the browser goes back by itself.
function leaveFolders() { if (location.hash !== FOLDERS) return; comes("out"); history.back(); }
const FOLDERS = "#/new/project";
battleFolders.begin({
  t, many, ago, all: foldersNow, now: folderNow, choose: f => { wish.pick = f.path; delete wish.make; leaveFolders(); drawNew(); },
  place: () => (placesNow()[0] || {}).short || "", make: name => { leaveFolders(); makeOne(name); if (!name) $("made-name").focus(); },
  count: f => (sessions || []).filter(s => !over(s) && !isLead(s) && hostOf(s) === where && [s.root, s.cwd].some(it => it && placeIn(it) === f.path)).length,
});
$("new-folder").addEventListener("click", () => go(FOLDERS));
$("folders-back").addEventListener("click", leaveFolders);
$("folders-words").addEventListener("keydown", event => { if (event.key === "Escape" && !event.isComposing) { event.preventDefault(); leaveFolders(); } });
for (const id of ["new-provider", "new-model"]) $(id).addEventListener("change", () => {
  const it = providerNow();
  wish.models = { ...wish.models, [programNow()]: it ? { provider: it.id, model: id === "new-model" ? it.models[$(id).selectedIndex] : it.models[0] } : {} };
  drawNew();
});

$("new-text").addEventListener("input", () => {
  const text = $("new-text").value;
  if (text) store.set("draft.new", text); else store.drop("draft.new");
});
$("new-text").addEventListener("keydown", event => {
  if (event.key === "Enter" && (event.metaKey || event.ctrlKey) && !event.isComposing && event.keyCode !== 229) { event.preventDefault(); $("new-form").requestSubmit(); }
});
$("new-form").addEventListener("submit", event => {
  event.preventDefault();
  if (starting || !choices || !wish.make && !folderNow()) return;
  starting = true;
  if (document.activeElement) document.activeElement.blur();
  drawNew();
  say($("new-note"), "");
  $("new-ran").hidden = true;
  setTimeout(start, 60);
});

async function start() {
  const shell = isShell(), made = wish.make, folder = made ? null : folderNow(), account = chosen("new-account", accountsNow()), program = chosen("new-program", choices.programs);
  const text = shell ? "" : $("new-text").value, body = { list: choices.list, ...where && { host: where }, ...made ? { new: made.name.trim(), place: (placesNow().find(it => it.path === made.place) || {}).n, as_is: !!made.asIs || foldersNow().some(f => f.path === `${made.place}/${made.name.trim()}`) } : placeOf(folder), text };
  if (account) body.account = account.n;
  if (program) body.program = program.n;
  const provider = providerNow();
  if (provider) { body.provider = provider.n; if (provider.models.length) body.model = $("new-model").selectedIndex; }
  if (wish.over) body.over = true;
  store.set(whereKey("last.folder"), made ? `${made.place}/${made.name.trim()}` : folder.path);
  // The default is not remembered, so that another one can take its place.
  if (account) { const key = whereKey("last.account." + programNow()); if (account.first) store.drop(key); else store.set(key, account.name); }
  // The next one is most likely an agent again. A terminal has its own button.
  if (program && !shell) store.set(whereKey("last.program"), program.name);
  // Should the list on the Mac have changed, the same is chosen again.
  Object.assign(wish, { pick: made ? null : folder.path, shell });
  // As with sending: the same again after silence is the same task, not a second one.
  const what = JSON.stringify(body);
  const request = unsureRun && unsureRun.what === what ? unsureRun.request : newName();
  unsureRun = null;
  try {
    const { id, mark, ran } = (await ask("POST", "/api/run", { request, ...body }, 40000)).body;
    if (text) drafts.put(id, { first: text }, mark);
    if (!shell) store.drop("draft.new");
    born = { id, ran: ranOf(ran) };
    if (location.hash === "#/new") location.replace("#/s/" + encodeURIComponent(id));
  } catch (error) {
    const said = error.body.error;
    if (error.status === 0) unsureRun = { what, request };
    if (said === "choices_changed" && error.body.choices) choices = error.body.choices;
    // Only what the person has read about, and only for this one.
    wish.over = said === "too_many" || !!body.over && error.status === 0;
    if (said === "is_there" && made) made.asIs = true;
    say($("new-note"), said === "is_there" ? t("There is a folder of this name. Press again to open it as it is.") : error.status === 0 ? t("No answer. Look at the list to see whether it started. Pressed again as it is, it won't start twice.")
      : said === "unknown" ? t("Nobody knows whether it started. Look at the list first.")
      : said === "choices_changed" ? where ? t("The projects on {where} have changed. Choose again.", { where }) : t("The projects on the Mac have changed. Choose again.")
      : said === "too_many" ? why(error)
      : sentences(t("Not started."), why(error)), said !== "too_many");
    failedRun = said === "not_started" && error.body.ran && error.body.ran.length ? ranOf(error.body.ran) : null;
    if (failedRun) drawRan($("new-ran"), failedRun);
    $("new-ran").hidden = !failedRun;
  }
  starting = false;
  drawNew();
}

const placeOf = folder => folder.session ? { session: folder.session, project: folder.project } : { folder: folder.n };

/// A terminal in the folder of the session on screen, at one press. Which program that is, the Mac says.
let opening = false, unsureShell = null;
async function openShell(over) {
  const v = open, s = current();
  if (opening || !s) return;
  opening = true;
  note(v, null);
  drawHere();
  try {
    const host = hostOf(s), { list, programs } = (await ask("GET", "/api/choices" + (host ? "?host=" + encodeURIComponent(host) : ""), null, host ? 40000 : undefined)).body, program = programs.find(p => p.name === SHELL);
    const body = { list, ...host && { host }, session: v.id, program: program.n, ...over && { over } }, what = JSON.stringify(body);
    const request = unsureShell && unsureShell.what === what ? unsureShell.request : newName();
    // Until the Mac has said what became of it, the same again is the same terminal.
    unsureShell = { what, request };
    const { id, ran } = (await ask("POST", "/api/run", { request, ...body }, 40000)).body;
    unsureShell = null;
    if (v === open) { born = { id, ran: ranOf(ran) }; go("#/s/" + encodeURIComponent(id)); }
  } catch (error) {
    if (error.status) unsureShell = null;
    if (error.body.error === "too_many") note(v, { text: why(error), acts: [[ONE_MORE(), () => openShell(true)]] });
    else note(v, { text: unsure(error) ? t("No answer. Look at the list to see whether it opened.") : sentences(t("Not opened."), why(error)), bad: true });
  }
  opening = false;
  drawHere();
}
$("here-shell").addEventListener("click", () => openShell());
$("here-new").addEventListener("click", () => { const s = current(); if (s) toNew(isLead(s) ? {} : { of: s, project: true }); });

// ---- Closing

/// When the question came up, or 0.
let closes = 0;
/// Those that are being closed: how the Mac last had them, their place in its list, and whether they are still there. And of those that
/// could not be closed, why, until somebody goes there or it goes on.
const endings = new Map(), stayed = new Map();
/// The last that its terminal had to say, if this page has it: above the field that an agent keeps at its end, with two lines around it.
function lastOf(v) {
  const all = (glass.shows(v.id) ? glass.lines() : v.lines).map(it => it.trimEnd());
  while (all.length && !all.at(-1)) all.pop();
  const rules = all.flatMap((it, n) => RULE.test(it) ? [n] : []).slice(-2);
  const has = it => /[\p{L}\p{N}]/u.test(it) && !RULE.test(it), isField = rules.length === 2 && rules[1] - rules[0] < 12 && all.length - rules[1] < 8;
  return ((isField && all.slice(0, rules[0]).findLast(has)) || all.findLast(has) || "").trim();
}
/// `draw` takes a row away. Those below it come up to their new place, which they have at once.
function closesUp(draw) {
  const all = () => [...$("rows").children, $("own"), $("gauges")].map(it => [it.tagName === "H2" ? it.textContent : it, it]);
  const before = new Map(all().map(([key, it]) => [key, it.getBoundingClientRect().top]));
  draw();
  if (!hasList() || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  for (const [key, it] of all()) {
    const by = before.get(key) - it.getBoundingClientRect().top;
    if (by > 0) it.animate([{ translate: `0 ${by}px` }, { translate: "0 0" }], { duration: 240, easing: "cubic-bezier(.2, .7, .3, 1)" });
  }
}
/// The Mac has one that is being closed in no list any more. Here it keeps its place until it is known to be over, and calls nobody.
function keepClosings(now) {
  if (!endings.size) return now;
  const all = now.map(s => {
    const it = endings.get(s.id);
    return it ? { ...it.s = s, need: "closing" } : s;
  });
  for (const [id, it] of endings) if (!(it.isThere = now.some(s => s.id === id))) all.splice(it.at, 0, { ...it.s, need: "closing" });
  return all;
}
/// One leaves the list, and all others stay where they are.
function unplace(id) {
  if (!places) return;
  places = places.map(p => p.lead && p.id === id ? { lead: true } : p).filter(p => p.id !== id);
  places = places.filter((p, n) => !p.title || places[n + 1] && places[n + 1].id);
}
function drawClose(s) {
  const v = open, busy = !!v && !!v.closing, off = !s || !link.live || adrift(s) || busy;
  // A line that is gone for a moment takes nothing away that one reads: only the answer has to wait for it.
  if (!s || busy || over(s)) closes = 0;
  say($("close-ask"), closes ? closing(s) : "", false, true);
  $("close-yes").disabled = off;
  $("close-no").hidden = $("close-yes").hidden = !closes;
  $("close").hidden = !!closes || !s && !busy;
  $("close").disabled = off;
  $("close").textContent = busy ? t("Closing") : s && over(s) ? t("Remove from the list") : CLOSE;
}
/// What it is in the middle of comes first, as tarae has it.
function closing(s) {
  return sentences(s.state === "working" ? t("It is working.") : s.state === "blocked" ? t("It waits for an answer.", { as: "before a session is closed" }) : "",
    t("Closing ends the program in it."),
    !["working", "blocked"].includes(s.state) ? t("It can't be opened again as it is.") : s.program === "claude" ? hostOf(s) ? t("The conversation stays on {host}, under Past Sessions.", { host: hostOf(s) }) : t("The conversation stays on the Mac, under Past Sessions.") : "");
}
/// The same one as long as nothing about it changes, or its button would be another one under the finger.
function endedNote(v) {
  const s = current(), how = `${!!v.closing} ${!!v.returns} ${link.live} ${s && s.by_mac} ${s && s.is_cut} ${s && s.comes_back}`;
  if (!v.ended || v.ended.how !== how) {
    const text = v.closing ? t("Closing") : v.returns ? t("Opening again")
      : s && s.by_mac ? t("An app that ran in this session ended, and macOS ended the session with it.")
      : s && s.is_cut && hostOf(s) ? t("Something else on {host} ended this session.", { host: hostOf(s) })
      : s && s.is_cut ? t("Something else on the Mac ended this session.")
      : t("This session has ended");
    const acts = s && s.comes_back ? [[t("Open again"), () => openAgain(v)]] : [];
    v.ended = { how, text, acts: !v.closing && !v.returns && link.live ? [...acts, [t("Remove from the list"), () => closeIt(v)]] : [] };
  }
  return v.ended;
}
/// The conversation goes on in a new session, and what was being written goes along.
async function openAgain(v) {
  if (v.returns || v.closing || !link.live) return;
  v.returns = true;
  if (v === open) drawFoot();
  let id = null, mark = null, ran = null, failed = null;
  try { ({ id, mark, ran } = (await ask("POST", "/api/again", { request: newName(), session: v.id }, 40000)).body); } catch (error) { failed = error; }
  v.returns = false;
  if (failed) {
    note(v, { text: unsure(failed) ? t("No answer. Look at the list to see whether it is open.") : sentences(t("Not opened."), why(failed)), bad: true, keep: true, ran: failed.body.ran && ranOf(failed.body.ran) });
    return;
  }
  drafts.move(v.id, id, mark);
  if (v === open) { born = { id, isAgain: true, ran: ranOf(ran) }; go("#/s/" + encodeURIComponent(id)); }
}
$("close").addEventListener("click", () => {
  const s = current();
  if (!s) return;
  if (!s.asks) return closeIt(open);
  closes = Date.now();
  drawHere();
  $("close-no").focus({ preventScroll: true });
});
$("close-no").addEventListener("click", () => { closes = 0; drawHere(); });
$("close-yes").addEventListener("click", () => { if (closes && Date.now() - closes > 400) closeIt(open, true); });

/// Whoever closes one is done with it, and in the list at once. There its row says that it is closing until the Mac has said that it is over,
/// which can take 15 seconds. It is asked once: after silence the list says what became of it.
async function closeIt(v, wasAsked) {
  const s = sessions && v && sessions.find(it => it.id === v.id);
  if (!s || endings.has(v.id) || !link.live) return;
  const it = { s, at: sessions.indexOf(s), isThere: true, last: lastOf(v) }, wrote = drafts.of(v.id);
  v.closing = true;
  closes = 0;
  stayed.delete(v.id);
  endings.set(v.id, it);
  sessions = keepClosings(sessions);
  if (v.note) note(v, null);
  // What was typed last and hasn't gone yet is no answer to anything any more.
  if (v === open) { if (straight) leaveStraight(); go("#/"); }
  if (both.matches || v !== open) drawList();
  let said = {}, failed = null;
  try { said = (await ask("POST", "/api/close", { request: newName(), session: v.id, rested: !wasAsked && !over(s) }, 30000)).body; }
  // Gone already is what was wanted.
  catch (error) { if (error.body.error !== "no_such_session") failed = error; }
  v.closing = false;
  endings.delete(v.id);
  // After silence the list of the Mac knows best.
  const stays = failed && (it.isThere || !unsure(failed));
  sessions = stays ? sessions.map(s => s.id === v.id ? it.s : s) : sessions.filter(s => s.id !== v.id);
  if (failed) {
    const isBusy = failed.body.error === "at_work", text = isBusy ? t("It has begun to work, so it is still open") : unsure(failed) ? t("No answer. Look at the list to see whether it closed.") : sentences(t("Not closed."), why(failed));
    if (stays) stayed.set(v.id, { state: it.s.state, why: isBusy ? text : unsure(failed) ? t("No answer. It may still close.") : why(failed) });
    note(v, { text, bad: !isBusy, keep: true });
  } else {
    drafts.drop(v.id);
    const has = said.worktree && it.s.folder;
    left = { at: Date.now(), id: v.id, mark: it.s.mark, wrote, isAgain: !!said.again && !!it.s.mark, stays: byReader, nods: true,
      text: [t("“{name}” is closed.", { name: nameOf(it.s) }), has && t("Its worktree {folder} stays.", { folder: it.s.folder })].filter(Boolean).join("\n") };
    if (v === open) go("#/");
  }
  if (!stays) {
    unplace(v.id);
    // The way to one, for who has none any more.
    if (leads(it.s) && places && !places.some(p => p.lead)) places.push({ lead: true });
  }
  if (stays) drawList(); else closesUp(drawList);
  drawAbout();
  drawLeft();
}

/// What the list says once after one was closed, at its end and over nothing, and the way back. It goes by itself, but not under a finger, and
/// not for who has the screen read: whose presses come without a finger or a pointer.
let left = null, leaves = 0, isHolding = false, byReader = false;
const LEAVES = 8000, NODS = 1700;
function drawLeft() {
  // Who comes to the list much later has no use for it.
  if (left && !left.isBusy && $("left").hidden && Date.now() - left.at > 60000) left = null;
  const is = !!left && hasList();
  $("left").hidden = !is;
  clearTimeout(leaves);
  if (!is) return;
  // They nod once for each, and only on its way in.
  $("nods").hidden = !left.nods;
  if (left.nods === true) { left.nods = 1; for (const it of $("nods").getAnimations({ subtree: true })) { it.cancel(); it.play(); } setTimeout(it => { it.nods = 0; if (it === left) $("nods").hidden = true; }, NODS, left); }
  if ($("left-is").textContent !== left.text) $("left-is").textContent = left.text;
  $("left-again").hidden = !left.isAgain;
  $("left-again").disabled = !!left.isBusy || !link.live;
  $("left-again").textContent = left.isBusy ? t("Opening again") : t("Open again");
  if (!left.stays && !left.isBusy) leaves = setTimeout(() => { if (isHolding || hasMouse.matches && $("left").matches(":hover")) return drawLeft(); left = null; drawLeft(); }, LEAVES);
}
addEventListener("pointerdown", event => { isHolding = $("left").contains(event.target); byReader = !event.width && !event.height; }, { capture: true, passive: true });
for (const name of ["pointerup", "pointercancel"]) addEventListener(name, () => { if (isHolding) { isHolding = false; drawLeft(); } }, { passive: true });
addEventListener("click", event => {
  if (!event.detail) byReader = true;
  if (left && !left.isBusy && !$("left").hidden && !$("left").contains(event.target)) { left = null; drawLeft(); }
}, { capture: true });
$("left-again").addEventListener("click", async () => {
  const it = left;
  if (!it || it.isBusy || !link.live) return;
  it.isBusy = true;
  drawLeft();
  try {
    const { id, mark, ran } = (await ask("POST", "/api/again", { request: newName(), session: it.id, mark: it.mark }, 40000)).body;
    if (Object.keys(it.wrote).length) drafts.put(id, it.wrote, mark);
    if (left === it) left = null;
    if (document.body.dataset.at === "list" || both.matches && !open) { born = { id, isAgain: true, ran: ranOf(ran) }; go("#/s/" + encodeURIComponent(id)); }
  } catch (error) {
    Object.assign(it, { isBusy: false, isAgain: !unsure(error), text: unsure(error) ? t("No answer. Look at the list to see whether it is open.") : sentences(t("Not opened."), why(error)) });
  }
  drawLeft();
});

// ---- Opening

/// One that this page has just opened: what is known of it, over its empty terminal, until its program has written anything, asks, or something
/// else has to be read. Most have by the time one could see it. It takes no press and no key.
let born = null, begun = null, counts = 0, peeks = 0;
const BEGINS = 150, LATE = 8000;
function saysBegins(v, { isAgain, ran }) {
  begun = { v, isAgain, ran, since: Date.now() };
  // What is said of the first words of it would come and go within a blink.
  $("session").classList.add("begins");
  drawAbout();
  drawList();
  setTimeout(drawBegins, BEGINS + 5);
}
function drawBegins() {
  const box = $("begins");
  // Asked at each picture of a terminal.
  if (!begun) { if (!box.hidden) box.hidden = true; return $("session").classList.remove("begins"); }
  const { v, isAgain, ran, since } = begun, s = current(), waited = Date.now() - since;
  const isWritten = v === open && glass.isWritten() || !drawsTerm() && !drawsPane() && v.lines.some(it => it.trim());
  clearTimeout(counts);
  if (v !== open || s && over(s) || isWritten) {
    begun = null;
    box.hidden = true;
    $("session").classList.remove("begins");
    peek(false, isWritten && v === open);
    // It is called something else from now on.
    drawAbout();
    return drawList();
  }
  const saysElse = !s || !link.live || adrift(s) || question() || !!v.note && !v.note.first;
  $("session").classList.toggle("begins", !saysElse);
  box.hidden = waited < BEGINS || saysElse;
  // What runs is counted.
  counts = setTimeout(drawBegins, waited < 10000 ? 100 : 1000);
  if (box.hidden) return peek(false);
  for (const it of [box, $("peek")]) it.classList.toggle("on-term", drawsTerm());
  const [title, first, place, log, late] = box.children, has = !!ran && ran.all.length > 0;
  say(title, isAgain ? t("Opening {program} again", { program: s.title }) : t("Starting {program}", { program: s.title }), false, true);
  title.classList.toggle("heard", has);
  say(first, drafts.of(v.id).first || "", false, true);
  say(place, [isLead(s) ? "" : s.repo || s.folder, s.repo && s.folder !== s.repo && !isLead(s) && s.folder, hostOf(s), s.account && accountOf(s.account)].filter(Boolean).join(" · "), false, true);
  if (has) drawRan(log, ran);
  log.hidden = !has;
  say(late, waited < LATE ? "" : t("It is open, and has not shown anything yet"), false, true);
  // The words come first where there is no room for both.
  peek($("foot").getBoundingClientRect().top - PEEK > box.getBoundingClientRect().bottom);
}

/// The three look out from behind the keys as long as there is something to wait for, and slip back there when the program has drawn: by then
/// the terminal below them is seen and can be used, as they take no press. Elsewhere they are gone at once.
const PEEK = 76, SLIPS = 340;
function peek(is, slips) {
  const it = $("peek");
  if (is) {
    clearTimeout(peeks);
    peeks = 0;
    if (it.hidden) { it.hidden = false; it.offsetWidth; }
    it.classList.add("up");
  } else if (!it.hidden && !peeks) {
    const wasUp = it.classList.contains("up");
    it.classList.remove("up");
    if (slips && wasUp) peeks = setTimeout(() => { peeks = 0; it.hidden = true; }, SLIPS); else it.hidden = true;
  }
}

/// What the Mac ran for it, and what that said, as of now.
const ranOf = all => ({ at: Date.now(), all: all || [] });
let failedRun = null;
function drawRan(box, ran) {
  if (box.ran !== ran) {
    box.ran = ran;
    box.replaceChildren(...ran.all.flatMap(({ host, words, said }) => {
      const it = make("p", "line"), line = make("span", "", words);
      line.dataset.front = (host ? host + " " : "") + "$ ";
      it.append(line, make("i"));
      return [it, ...said.map(text => make("p", "said", text))];
    }));
  }
  const now = Date.now() - ran.at;
  [...box.querySelectorAll("i")].forEach((it, n) => { const { ms, runs } = ran.all[n], text = tookOf(ms + (runs ? now : 0)); if (it.textContent !== text) it.textContent = text; });
}
function tookOf(ms) {
  if (ms >= 60000) return t("{n} min", { n: Math.floor(ms / 60000), as: "how long something took" });
  const n = ms < 10000 ? (Math.floor(ms / 100) / 10).toLocaleString(battleLocale, { minimumFractionDigits: 1 }) : Math.floor(ms / 1000);
  return t("{n} s", { n, as: "seconds that something took" });
}

// ---- Another device that wants in. Who has this phone in hand may say yes, as at the Mac.

let door = null;
function knocks(all) {
  const box = $("wants");
  // One that was over when it was pressed stays until it was read.
  if (door && (all.some(it => it.id === door.id) || door.isOver && box.open)) return;
  door = all[0] || null;
  if (!door) { if (box.open) box.close(); return; }
  door.since = Date.now();
  say($("wants-who"), t("Connect “{name}” to your Mac?", { name: door.name }));
  say($("wants-note"), "");
  $("wants-yes").disabled = $("wants-no").disabled = false;
  $("wants-yes").hidden = false;
  $("wants-no").textContent = t("Don’t Allow");
  if (!box.open) box.showModal();
}
async function answerDoor(yes) {
  const it = door;
  // It came up under a finger that was on its way to something else.
  if (!it || yes && Date.now() - it.since < 700) return;
  if (it.isOver) { door = null; $("wants").close(); return; }
  $("wants-yes").disabled = $("wants-no").disabled = true;
  try { await ask("POST", "/api/allow", { request: newName(), device: it.id, yes }); }
  catch (error) {
    if (door !== it) return;
    it.isOver = error.body.error === "no_such_device";
    if (yes || !it.isOver) {
      say($("wants-note"), sentences(it.isOver ? "" : t("That didn’t arrive."), why(error)), true);
      $("wants-yes").disabled = $("wants-no").disabled = false;
      if (it.isOver) { $("wants-yes").hidden = true; $("wants-no").textContent = CLOSE; }
      return;
    }
  }
  if (door === it) $("wants").close();
}
$("wants-yes").addEventListener("click", () => answerDoor(true));
$("wants-no").addEventListener("click", () => answerDoor(false));
// Escape and the like are no answer: it waits at the Mac, and for two minutes at most.

// ---- Machines that a session asks to add: the card that is at the Mac, too. Whoever answers first has answered.

let machinesAsked = null;
/// What is in the way of one that can't be added. The Mac has the same words for each.
const BLOCKED = {
  no_answer: name => t("No answer from “{name}”", { name }),
  no_name: (name, it) => t("No machine is called “{to}”", { to: it.shown }),
  no_ssh: name => t("“{name}” is there, but takes no ssh", { name }),
  key: name => t("“{name}” doesn't know this Mac's key", { name }),
  new_host: name => t("This Mac meets “{name}” for the first time", { name }),
  changed_host: name => t("“{name}” isn't the machine it was", { name }),
  no_battle: name => t("There is no battle on “{name}”", { name }),
  old_battle: name => t("The battle on “{name}” is too old", { name }),
  newer_battle: name => t("The battle on “{name}” is newer than this one", { name }),
  odd_name: name => t("“{name}” has a name that a shell reads as something else", { name }),
  already: (name, it) => t("“{name}” is in the list already, as “{own}”", { name, own: it.more }),
  no_room: name => t("“{name}” has no room left", { name }),
  no_build: name => t("There is no battle for “{name}”", { name }),
  needs_file: name => t("“{name}” needs battle for Linux", { name }),
  old_cpu: name => t("The processor of “{name}” is too old for battle", { name }),
};
const LEFT = {
  root: () => t("You are root there, and Claude Code refuses full access then"),
  logout: () => t("Sessions there end when the line is cut, until you allow them to go on"),
  no_agent: () => t("No agent there yet"),
  no_login: () => t("You still have to sign in to an agent there"),
};
function aboutMachine(it) {
  if (it.trouble) return [it.shown, (BLOCKED[it.trouble] || (name => t("Couldn't connect to “{name}”", { name })))(it.name, it)];
  // The address alone on its line: what the machine says of itself comes after it.
  const first = [it.system, it.user && !it.shown.includes("@") && t("as {user}", { user: it.user })].filter(Boolean).join(" · ");
  return [it.shown, first, ...(it.print ? [t("New to this Mac. Tailscale says it is yours. Its key:"), it.print] : []),
    it.path && (it.print ? t("If battle isn't there, it goes to {path}", { path: it.path }) : t("battle goes to {path}", { path: it.path })),
    it.loaded && t("It is downloaded there from GitHub"), it.unchecked && t("It is the file on this Mac, which this battle can't check"), it.step && LEFT[it.step] && LEFT[it.step]()].filter(Boolean);
}
const leftIn = () => [...$("adds-all").querySelectorAll("input:checked")].map(it => it.value);
function countAdds() {
  const n = leftIn().length;
  $("adds-yes").textContent = t("Add {n}", { n });
  $("adds-yes").disabled = !n;
}
function adds(asked) {
  const box = $("adds");
  if (machinesAsked && (asked && asked.number === machinesAsked.number || machinesAsked.isOver && box.open)) return;
  machinesAsked = asked;
  if (!asked) { if (box.open) box.close(); return; }
  asked.since = Date.now();
  const good = asked.machines.filter(it => !it.trouble).length;
  say($("adds-title"), many("Add {n} machine?", "Add {n} machines?", { n: good }));
  say($("adds-who"), !asked.by ? t("Asked for in a terminal") : asked.by_lead ? t("The lead asks for this")
    : asked.by_name ? t("“{name}” asks for this", { name: asked.by_name }) : t("Session {id} asks for this", { id: asked.by }));
  $("adds-all").replaceChildren(...asked.machines.map(it => {
    const row = document.createElement(it.trouble ? "div" : "label"), words = document.createElement("span");
    row.className = it.trouble ? "adds not" : "adds";
    words.append(it.name, ...aboutMachine(it).map(line => Object.assign(document.createElement("small"), { textContent: line })));
    row.append(words);
    if (!it.trouble) {
      const on = Object.assign(document.createElement("input"), { type: "checkbox", value: it.to, checked: true });
      on.setAttribute("switch", "");
      row.append(on);
    }
    return row;
  }));
  $("adds-lead-title").textContent = good === 1 ? t("Agents may give work to it") : t("Agents may give work to them");
  $("adds-lead").checked = false;
  say($("adds-note"), "");
  $("adds-yes").hidden = $("adds-no").disabled = false;
  $("adds-no").textContent = t("Don't Add");
  countAdds();
  if (!box.open) box.showModal();
}
async function answerAdds(yes) {
  const it = machinesAsked, box = $("adds");
  // As with a device: it came up under a finger that was on its way to something else.
  if (!it || Date.now() - it.since < 700) return;
  if (it.isOver) { machinesAsked = null; box.close(); return; }
  $("adds-yes").disabled = $("adds-no").disabled = true;
  try { await ask("POST", "/api/machines", { request: newName(), number: it.number, yes: yes ? leftIn() : [], lead: yes && $("adds-lead").checked }); }
  catch (error) {
    if (machinesAsked !== it) return;
    it.isOver = error.body.error === "no_such_question";
    say($("adds-note"), sentences(it.isOver ? "" : t("That didn’t arrive."), why(error)), true);
    $("adds-no").disabled = false;
    if (it.isOver) { $("adds-yes").hidden = true; $("adds-no").textContent = CLOSE; } else countAdds();
    return;
  }
  if (machinesAsked === it) box.close();
}
$("adds-all").addEventListener("change", countAdds);
$("adds-yes").addEventListener("click", () => answerAdds(true));
$("adds-no").addEventListener("click", () => answerAdds(false));

// ---- Pairing, and leaving

let pairing = false;

/// The Mac doesn't know this device any more. Drafts stay: they belong to the person, not to the token.
function forgotten(token) {
  if (!token || token !== store.get("token")) return;
  store.drop("token");
  out(t("This device was removed on the Mac, or wasn't used for a month. Connect it again."));
}
function out(why) {
  battlePush.forget();
  try { battleThumbs.forget(); } catch { /* it never came */ }
  Object.assign(home, { secret: null, settled: false, shows: false });
  link.round++;
  if (link.stop) link.stop.abort();
  clearTimeout(link.timer);
  clearTimeout(looking);
  Object.assign(link, { live: false, seen: 0, wait: 1000, why: "" });
  straight = false;
  sessions = choices = unsureRun = unsureShell = places = open = gauges = card = null;
  wish = {};
  seen = {};
  views.clear();
  rowOf.clear();
  for (const id of ["rows", "text", "options", "next"]) { $(id).replaceChildren(); $(id).shown = null; }
  draft.value = $("new-text").value = "";
  say($("pair-why"), why);
  drawGauges();
  drawLink();
  go("#/");
  route();
}

/// Asked once more in its own place. The Mac forgets the device at once, and nothing of it stays here.
let leaving = false;
function drawLeave(note) {
  say($("leave-note"), note || (leaving ? t("The Mac will ask for a code again. What you were writing here is deleted.") : ""), !!note);
  $("leave").textContent = leaving ? t("Sign out") : t("Sign out of this device");
  $("leave").classList.toggle("plain", !leaving);
  $("leave-no").hidden = !leaving;
}
$("leave").addEventListener("click", async () => {
  if (!leaving) { leaving = true; return drawLeave(); }
  try { await ask("POST", "/api/leave", {}); }
  catch (error) {
    if (error.status !== 401) return drawLeave(t("The Mac didn't answer, so it still knows this device. Try again, or remove it on the Mac."));
  }
  leaving = false;
  drawLeave();
  store.clear();
  out(t("Signed out. Nothing of it is left here."));
});
$("leave-no").addEventListener("click", () => { leaving = false; drawLeave(); });

// A phone set to Korean types a code on the Korean layout: the same keys, other letters. This gives the keys back.
const INITIALS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ", FINALS = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ";
const LATIN = ("r r rt s sw sg e e f fr fa fq ft fx fv fg a q q qt t t d w w c z x v g " +
  "k o i o j p u p h hk ho hl y n nj np nl b m ml l").split(" ");
const jamoKey = jamo => LATIN[jamo.charCodeAt(0) - 0x3131] || "";

function codeOf(text) {
  return [...text.normalize("NFC")].map(c => {
    const at = c.charCodeAt(0) - 0xac00;
    if (at < 0 || at > 11171) return jamoKey(c) || c;
    return jamoKey(INITIALS[Math.floor(at / 588)]) + LATIN[30 + Math.floor(at / 28) % 21] + jamoKey(FINALS[at % 28]);
  }).join("").toUpperCase().replace(/[^A-Z0-9]/g, "");
}
$("pair-code").addEventListener("blur", () => { $("pair-code").value = codeOf($("pair-code").value); });

const pageName = () => [...crypto.getRandomValues(new Uint8Array(16))].map(it => it.toString(16).padStart(2, "0")).join("");
/// The code that this page was waiting with a moment ago. The Mac waits for two minutes.
function waited() {
  try {
    const it = JSON.parse(store.get("pairing"));
    return it && Date.now() - it.at < 110000 && it.at <= Date.now() ? it : null;
  } catch { return null; }
}
$("pair-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (pairing) return;
  const code = codeOf($("pair-code").value), name = $("pair-name").value.trim();
  if (!code || !name) return;
  pairing = true;
  // Loaded again while it waits, the page goes on where it was: the Mac knows it by this name.
  const before = waited(), page = before && before.code === code ? before.page : pageName();
  store.set("pairing", JSON.stringify({ code, page, at: before && before.code === code ? before.at : Date.now() }));
  handed = null;
  if (document.activeElement) document.activeElement.blur();
  $("pair-go").disabled = true;
  say($("pair-note"), t("Now allow it, on the Mac or on a phone that is connected already."));
  store.set("name", name);
  try {
    // No answer comes until somebody at the Mac says yes or no, for up to two minutes.
    const said = await ask("POST", "/api/pair", { code, name, page }, 150000);
    store.drop("pairing");
    $("pair-code").value = "";
    enter(said.body.token);
  } catch (error) {
    if (error.status) store.drop("pairing");
    say($("pair-note"), error.status === 0 ? t("The Mac can't be reached. See that Tailscale is on here, and press again.")
      : sentences(t("Not connected."), why(error)), true);
  }
  pairing = false;
  $("pair-go").disabled = false;
});

function enter(token) {
  store.set("token", token);
  say($("pair-note"), "");
  say($("pair-why"), "");
  // The manifest that this page has read is the one for a phone that isn't in: see below.
  if (inTab) return location.reload();
  route();
  connect();
  battlePush.start(ask, drawPush);
}

// ---- The home screen. An iPhone gives an app there a storage of its own, so the token doesn't come with it. While the list is on
// screen in the browser, its address has a secret of the Mac's in it, good for one use within a few minutes; the app opens at that
// address and gets a token for it. It stands behind the #, so no server is told of it.
//
// WebKit reads a manifest once for each page, as soon as there is a link to one, and later changes mean nothing to it. One that
// says no `start_url` starts at the address that the page has at that moment, with what is behind the #. So the link comes after
// the secret, and a newer secret needs the page anew. Without a manifest it is the address at the time of adding: the same one.

/// The browser of an iPhone or iPad, whichever: all of them are WebKit, and only there is `standalone`.
const inTab = navigator.standalone === false && navigator.maxTouchPoints > 0;
const isAdded = navigator.standalone === true || matchMedia("(display-mode: standalone)").matches;
/// `until`: when the secret is too old to be offered. `settled`: there won't be one. `prompt`: Android's own way.
const home = { secret: null, until: 0, busy: false, settled: false, shows: false, prompt: null };

function linkManifest(path) {
  if (document.querySelector("link[rel=manifest]")) return;
  const it = make("link");
  it.rel = "manifest";
  it.href = path;
  document.head.append(it);
}

/// `battle.home` is "closed" once the person has closed the hint, and "again" when they ask for it after that.
async function carry() {
  if (!inTab) return linkManifest("/manifest.webmanifest");
  const said = store.get("home");
  if (!store.get("token") || said === "closed" || home.settled) return linkManifest("/manifest.webmanifest");
  if (home.busy || document.hidden || document.body.dataset.at !== "list") return;
  if (home.secret) {
    if (Date.now() > home.until) { if (!leaving) location.reload(); return; }
    history.replaceState(null, "", "#/home/" + home.secret);
    return linkManifest("/home.webmanifest");
  }
  home.busy = true;
  try {
    const { secret, seconds } = (await ask("POST", "/api/handover", { again: said === "again" })).body;
    if (said === "again") store.drop("home");
    Object.assign(home, secret ? { secret, until: Date.now() + (seconds - 60) * 1000, shows: true } : { settled: true });
  } catch (error) {
    // The Mac may be there later, and this is asked again then.
    if (error.body.error === "not_paired") Object.assign(home, { settled: true, shows: true });
  }
  home.busy = false;
  drawAdd();
  if (home.secret || home.settled) carry();
}

function drawAdd() {
  const it = $("add"), isPair = document.body.dataset.at === "pair", isShown = inTab ? isPair || home.shows : !!home.prompt;
  if (isPair) $("pair-form").append(it); else $("list").insertBefore(it, $("list").querySelector("footer"));
  it.hidden = !isShown || !isPair && store.get("home") === "closed";
  $("add-steps").hidden = !inTab;
  $("add-go").hidden = inTab;
  $("add-no").hidden = isPair;
  say($("add-why"), !inTab ? t("It opens there without the browser around it.")
    : isPair ? t("Connect here first and add it then, or add it first and type the code there.")
    : home.secret ? t("Notices come there, and it needs no new code.")
    : t("Notices come there."));
  if (battlePush.state() === "not-home") drawPush("not-home");
}
function closeAdd() { store.set("home", "closed"); home.shows = false; drawAdd(); }
$("add-no").addEventListener("click", closeAdd);
$("add-go").addEventListener("click", async () => {
  const it = home.prompt;
  if (!it) return;
  // It can be shown once.
  home.prompt = null;
  it.prompt();
  if ((await it.userChoice).outcome === "accepted") closeAdd(); else drawAdd();
});
// A computer has its own place for this in the browser.
if (/Android/.test(navigator.userAgent) && !isAdded) {
  addEventListener("beforeinstallprompt", event => { event.preventDefault(); home.prompt = event; drawAdd(); });
  addEventListener("appinstalled", closeAdd);
}

/// The secret that this page was opened with, if it is needed. The app on the home screen opens with the same one each time.
let handed = (/^#\/home\/([0-9a-f]{64})$/.exec(location.hash) || [])[1] || null, retaking = 0;
if (handed) history.replaceState(null, "", "#/");
if (store.get("token")) handed = null;

/// The code of the picture on the Mac, which a camera has opened. It is typed for the person, who only says yes at the Mac.
function readCode() {
  const code = (/^#\/pair\/([0-9A-Za-z]{8})$/.exec(location.hash) || [])[1];
  if (!code) return;
  // It is good once, so neither a new start nor a bookmark should have it.
  history.replaceState(null, "", "#/");
  if (store.get("token") || pairing) return;
  $("pair-code").value = codeOf(code);
  $("pair-form").requestSubmit();
}

const APART = t("An app on the Home Screen connects apart from the browser, so it needs a code of its own.");
const SPENT = t("The browser's connection could not be taken over. That works once, within 10 minutes, so this needs a new code.");

async function takeOver() {
  clearTimeout(retaking);
  if (!handed || pairing || document.hidden) return;
  const secret = handed;
  // Asked once: whatever is wrong with it stays wrong.
  if (store.get("taken") === secret) { handed = null; return say($("pair-why"), SPENT); }
  pairing = true;
  $("pair-go").disabled = true;
  if (!$("pair-note").textContent) say($("pair-note"), t("Connecting."));
  let token = null;
  try {
    token = (await ask("POST", "/api/home", { secret })).body.token;
    store.set("taken", secret);
    handed = null;
  } catch (error) {
    if (error.body.error === "not_paired") {
      store.set("taken", secret);
      handed = null;
      say($("pair-note"), "");
      say($("pair-why"), SPENT);
    } else if (error.body.error === "refused") say($("pair-note"), why(error), true);
    else {
      say($("pair-note"), t("The Mac can't be reached. See that Tailscale is on here. This goes on trying."), true);
      retaking = setTimeout(takeOver, 3000);
    }
  }
  pairing = false;
  $("pair-go").disabled = false;
  if (token) enter(token);
}

// ---- Which screen

let goes = 0;
function go(hash, how) {
  if (location.hash === hash) return;
  comes(how || (hash === "#/" ? "out" : "in"));
  location.hash = hash;
}
/// From which side the next screen comes.
function comes(how) {
  if (both.matches) return;
  document.body.dataset.goes = how;
  clearTimeout(goes);
  goes = setTimeout(() => { delete document.body.dataset.goes; }, 240);
}

function route() {
  // A notice was pressed: it says nothing of what waits, so that is found out here.
  if (location.hash === "#/next" && sessions) {
    const to = following();
    return location.replace(to ? "#/s/" + encodeURIComponent(to.id) : "#/");
  }
  // Without what there is to choose from, as after the page was loaded again, it begins with the form.
  if (location.hash === FOLDERS && !choices) return location.replace("#/new");
  const at = location.hash, id = at.startsWith("#/s/") ? decodeURIComponent(at.slice(4)) : null;
  const which = !store.get("token") ? "pair" : id ? "session" : at === "#/new" ? "new" : at === FOLDERS ? "folders" : "list", before = document.body.dataset.at;
  document.body.dataset.at = which;
  clearTimeout(looking);
  wanted = null;
  if (straight) { flush(); leaveStraight(); }
  battleVoice.cut();
  closePad();
  writing = false;
  $("about").setAttribute("aria-expanded", "false");
  closes = 0;
  begun = null;
  if (open && open.note && !open.note.keep && open.id !== id) open.note = null;
  open = null;
  if (which !== "session") { glass.show(null); battleChat.show(null); }
  if (which === "session") {
    const v = open = view(id), s = current();
    eager = byKeys ? null : id;
    // What was there last is shown at once, and can't be answered before the Mac has said that it still is so.
    Object.assign(v, { lines: [], mark: null, history: TAIL, since: 0, before: 0, whole: null, options: null, free: null, settles: 0, asText: false, told: undefined });
    $("text").replaceChildren();
    // From one that can't be reached nothing else will come, so the last words of its terminal are there too.
    const words = v.kept.length || !adrift(current()) ? v.kept : (v.last || "").split("\n").slice(-200);
    draw(v, words);
    v.lines = words.some(it => it.trim()) ? v.lines : [];
    if (!v.lines.length) $("text").replaceChildren();
    $("session").classList.toggle("old", !!v.lines.length);
    $("newer").hidden = true;
    $("more").hidden = true;
    stuck = true;
    toEnd();
    draft.value = drafts.of(id).draft || "";
    if (!v.sending && !v.note && drafts.of(id).sent) silent(v);
    clearUp(v);
    if (s) visit(s);
    if (s && mine(s) && !isLead(s)) through.add(turnOf(s));
    store.set("last.session", id);
    drawAbout();
    drawFoot();
    fit(draft);
    if (born && born.id === id) saysBegins(v, born);
    born = null;
    stayed.delete(id);
    look();
  } else draft.blur();
  if (which === "list") through.clear();
  tint();
  // Back from the projects it is as it was left.
  if (which === "new") { if (before === "folders") drawNew(); else openNew(); }
  if (which === "folders") { battleFolders.open(); if (hasMouse.matches) $("folders-words").focus(); }
  if (which === "pair") {
    const agent = navigator.userAgent, kind = /iPhone|iPad|Android|Macintosh|Windows|Linux/.exec(agent);
    // An iPad says that it is a Mac.
    $("pair-name").value = store.get("name") || (kind ? kind[0] === "Macintosh" ? navigator.maxTouchPoints > 1 ? "iPad" : "Mac" : kind[0] : "Browser");
    if (navigator.standalone === true && !handed && !$("pair-why").textContent) say($("pair-why"), APART);
  }
  // Where the list is beside the session it stays as it is. Where it comes back on screen, it is put in order.
  if (both.matches && before !== "pair") drawList(); else arrange();
  drawBegins();
  drawLeft();
  drawAdd();
  carry();
}
addEventListener("hashchange", () => { readCode(); if (location.hash === "#/next" && !sessions) return; route(); connect(); });
both.addEventListener("change", () => { arrange(); fits(); connect(); });
$("list-new").addEventListener("click", () => toNew({}));
$("list-shell").addEventListener("click", () => toNew({ of: lastSeen(), shell: true }));
for (const id of ["back", "new-back"]) $(id).addEventListener("click", () => go("#/"));

// ---- Without a mouse. Only bare keys, and only while nothing is being written: those with a command key are the browser's.

addEventListener("keydown", event => {
  if (event.metaKey || event.ctrlKey || event.altKey || event.isComposing || event.keyCode === 229 || event.defaultPrevented) return;
  if (!store.get("token") || !sessions || event.target.closest("input, textarea, select")) return;
  const at = document.body.dataset.at, step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  const done = act => { event.preventDefault(); byKeys = true; if (!event.repeat || step) act(); };
  if (step) {
    const ids = [...$("rows").querySelectorAll(".row")].map(it => [...rowOf].find(([, el]) => el === it)[0]).filter(id => sessions.some(s => s.id === id));
    const here = open ? ids.indexOf(open.id) : step > 0 ? -1 : ids.length, to = ids[here + step];
    if (to) done(() => { go("#/s/" + encodeURIComponent(to)); rowOf.get(to).scrollIntoView({ block: "nearest" }); });
  // By its place, as a Korean layout has another letter there.
  } else if (event.code === "KeyJ") done(goNext);
  else if (event.code === "KeyN") done(() => toNew({}));
  else if (at === "session" && /^[1-9]$/.test(event.key)) {
    const o = open.options && open.options.find(o => o.key === event.key), s = current();
    if (s && waits(s)) done(() => { if (o && o.free) write(o.key); else if (o || !open.options) press(event.key); });
  } else if (at === "session" && event.key === "Enter" && !event.target.closest("button")) done(goType);
});
if (hasMouse.matches) {
  $("go").title = "J";
  $("list-new").title = "N";
  $("next").title = "J";
}

// ---- Notices. `push.js` knows how; here is the button.

const PUSH = {
  unsupported: [t("No notices here: they come through Apple, so only in Safari and in apps from it."), ""],
  "not-home": [t("Notices come only to the app on the Home Screen."), t("How to add it")],
  denied: [t("Notices are blocked. Allow them for battle in Settings."), ""],
  off: [t("Nothing tells you here when a session needs you."), t("Turn on notices")],
  on: [t("You get a notice when a session needs you."), t("Turn off notices")],
  lost: [t("This device has dropped the notices."), t("Turn on again")],
  failed: [t("Can't tell whether notices are on."), t("Try again")],
};
function drawPush(state) {
  // Not twice on one screen.
  const [text, act] = !(state === "not-home" && !$("add").hidden) && PUSH[state] || ["", ""];
  say($("push-note"), text);
  $("push-act").textContent = act;
  $("push-act").hidden = !act;
}
// Nothing may be waited for before `enable`: a phone only allows the question right after a press.
$("push-act").addEventListener("click", () => {
  if (battlePush.state() === "not-home") { store.set("home", "again"); location.reload(); }
  else if (battlePush.state() === "on") battlePush.disable(); else battlePush.enable();
});
// A notice was pressed while the page was there.
if (navigator.serviceWorker) navigator.serviceWorker.addEventListener("message", event => { if (event.data === "next") go("#/next"); });

// ---- The keyboard: iOS lays it over the page, and moves the page up until the field that has the caret is above it.
//
// Two things can fail: iOS doesn't move the page, or its figures come late or never (WebKit 254861, 218983, 265578). So the field is
// lifted by whichever is more, what iOS moved or what the figures say is covered, and is hidden only if both are wrong at once. For
// that, nothing here takes back what iOS moved while somebody writes. `examples/keyboard.js` runs all of `lift`, and every order of
// what iOS may do. The figures also say how much is out of sight above, for what is read.

/// `all` is the page's height and `high` what is seen of it, `top` how far the page has been moved up. `under` is what is covered still.
function lift(all, high, top, scale, writes) {
  // Magnified, less of the page is seen, but no more of it is covered. Without a field there is no keyboard, whatever is said.
  const covered = all - high * scale, up = Math.max(0, top), is = writes && covered > 120;
  return { is, over: is && scale === 1 ? Math.min(covered, up) : 0, under: writes ? Math.max(0, covered - up) : 0, strays: !writes && covered <= 120 && scale === 1 };
}
// iOS takes up to 0.4 s to move the page, and its figures may change without a word. So once it has been quiet for this long they are
// read again, once, and what is covered then the end of the page makes room for.
const QUIET = 600;
let roomWas = "", fingers = 0, stands = 0, quiet = 0;
// Typing directly is another matter: iOS moves nothing for a field that isn't seen, so nobody is waited for. The end of the page goes up
// with the keyboard, by the height that it had the last time, until iOS says how high it is now. If it says nothing for `QUIET`, there is
// none on the screen, as with one of its own, and the height is forgotten.
let isTold = false, sliding = 0;
const lastHeight = () => "keyboard." + document.documentElement.clientWidth;
/// Lets what `change` moves slide there, in the time and the way of the keyboard of iOS. It is laid out once, and only drawn elsewhere
/// until then. Animations of a script show the end of it for a frame first in WebKit, so this is a transition.
function slide(change) {
  const term = $("term"), all = [$("foot"), term], at = () => [all[0].getBoundingClientRect().top, glass.cursorAt()], was = at();
  const rest = () => {
    clearTimeout(sliding);
    document.body.classList.remove("slides");
    for (const it of all) it.style.transition = it.style.transform = "";
    for (const name of ["--up", "--down"]) term.style.removeProperty(name);
  };
  rest();
  for (const it of all) it.style.transition = "none";
  change();
  const now = at(), [foot, rows] = was.map((from, n) => Math.round(from - now[n]));
  document.body.classList.add("slides");
  // The rows that are in sight only on the way.
  term.style.setProperty("--up", Math.max(0, rows) + "px");
  term.style.setProperty("--down", Math.max(0, foot - rows) + "px");
  all[0].style.transform = `translateY(${foot}px)`;
  all[1].style.transform = `translateY(${rows}px)`;
  at();
  for (const it of all) { it.style.transition = "transform .25s cubic-bezier(.38, .7, .125, 1)"; it.style.transform = ""; }
  sliding = setTimeout(rest, 300);
}
const writesNow = () => !!document.activeElement && document.activeElement.matches("input, textarea");
function room(last) {
  const seen = window.visualViewport;
  if (!seen) return;
  let { is, over, under, strays } = lift(document.documentElement.clientHeight, seen.height, seen.offsetTop, seen.scale > 1.01 ? seen.scale : 1, writesNow());
  const types = straight && document.activeElement === hold;
  if (types) {
    const up = Math.max(0, seen.offsetTop), high = +store.get(lastHeight()) || 0, said = Math.round(under + up);
    if (is) { isTold = true; if (resumes) { resumes = null; drawFoot(); } if (said !== high) store.set(lastHeight(), said); }
    else if (last === true && !isTold) { isTold = true; store.drop(lastHeight()); }
    else if (!isTold && !pad.panel) { under = Math.max(under, high - up); is = under > 120; }
  }
  // iOS may leave the page moved up when its keyboard went while another app was in front (WebKit 297779). It is put right, but not
  // under a finger: iOS takes back a press or a drag when the page moves by itself.
  if (strays && !fingers && (scrollY || seen.offsetTop)) scrollTo(0, 0);
  const above = Math.round(over), below = Math.ceil(under), it = above + " " + below + " " + is;
  const to = types || last === true || below < stands ? below : stands;
  if (it !== roomWas || to !== stands) {
    const change = () => {
      for (const [name, high] of [["--over", above], ["--under", below], ["--stands", to]]) document.documentElement.style.setProperty(name, high + "px");
      document.body.classList.toggle("typing", is);
      if (open && stuck) toEnd();
    };
    const slides = to !== stands && open && !$("term").hidden && (types || !writesNow());
    roomWas = it;
    stands = to;
    if (slides) slide(change); else change();
  }
  if (last === true) return;
  clearTimeout(quiet);
  if (writesNow()) quiet = setTimeout(room, QUIET, true);
}
if (window.visualViewport) {
  for (const event of ["resize", "scroll"]) visualViewport.addEventListener(event, () => room());
  // The next field has the focus only after the one before has lost it. A letter is a chance to see what iOS didn't tell.
  for (const event of ["focusin", "focusout", "visibilitychange", "input"]) document.addEventListener(event, () => setTimeout(room, 0));
  addEventListener("pageshow", () => room());
  for (const event of ["touchstart", "touchend", "touchcancel"]) addEventListener(event, ({ touches }) => { fingers = touches.length; if (!fingers) setTimeout(room, 50); }, { passive: true, capture: true });
}

/// The bar of the phone above the page is as what is below it.
function tint() {
  const it = getComputedStyle($("session")), at = document.body.dataset.at === "session" && !both.matches;
  const color = at && it.getPropertyValue("--back").trim() || it.getPropertyValue(at ? "--page" : "--ground").trim();
  document.querySelector("meta[name=theme-color]").content = document.documentElement.style.background = $("edge").style.backgroundColor = color;
}
tint();
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", tint);

$("wide").setAttribute("aria-pressed", wants);
room();
drawLink();
drafts.begin();
route();
connect();
takeOver();
readCode();
{
  const it = !store.get("token") && !handed && !$("pair-code").value && waited();
  if (it) { $("pair-code").value = it.code; $("pair-form").requestSubmit(); }
}
if (store.get("token")) battlePush.start(ask, drawPush); else drawPush("");
