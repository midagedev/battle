"use strict";
// Notifications on this phone. The page draws the button; this knows what state it is in and what a press does.
//
// `ask(method, path, body)` is the page's own: it sends the token and gives `{ body }`, or throws. States:
//   "unsupported"  this browser has no web push
//   "not-home"     an iPhone's Safari has it only in an app on the home screen
//   "denied"       the person said no; only the Settings app can change that
//   "off" "on"
//   "lost"         it was on, and the phone has dropped it: one more press brings it back
//   "failed"       the Mac can't be reached, or it refused

const battlePush = (() => {
  const WANTED = "battle.push";
  let ask = null, key = null, worker = null, state = "off", tell = () => {}, turn = Promise.resolve();

  const wanted = {
    get: () => { try { return localStorage.getItem(WANTED) === "on"; } catch { return false; } },
    set: on => { try { on ? localStorage.setItem(WANTED, "on") : localStorage.removeItem(WANTED); } catch { /* this visit only */ } },
  };

  function become(now) { state = now; tell(state); return state; }

  /// What needs no question to anyone. `null` if it could work.
  function hindered() {
    // The Mac sends to Apple and to nobody else, and only WebKit takes it from there. Others aren't even asked for an address,
    // as that alone would tell Google or Mozilla.
    if (!/^Apple/.test(navigator.vendor)) return "unsupported";
    // Only an iPhone or iPad has both.
    if (navigator.standalone === false && navigator.maxTouchPoints > 0) return "not-home";
    if (!("serviceWorker" in navigator && "PushManager" in window && "Notification" in window)) return "unsupported";
    return Notification.permission === "denied" ? "denied" : null;
  }

  const bytes = text => Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));

  function isOurs(subscription) {
    const used = subscription.options && subscription.options.applicationServerKey;
    if (!used) return true;
    const a = new Uint8Array(used), b = bytes(key);
    return a.length === b.length && a.every((n, at) => n === b[at]);
  }

  /// The key and the worker, ahead of the press: a phone only allows the question right after one.
  async function prepare() {
    if (!key) key = (await ask("GET", "/api/push")).body.key;
    if (!worker) {
      await navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" });
      worker = await navigator.serviceWorker.ready;
    }
  }

  /// Subscribes unless it is already, and tells the Mac each time: it may have forgotten this phone.
  async function subscribe() {
    let it = await worker.pushManager.getSubscription();
    if (it && !isOurs(it)) { await it.unsubscribe(); it = null; }
    if (!it) it = await worker.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(key) });
    // Nothing but the address: what the Mac sends is empty, so it needs no key of the phone.
    await ask("POST", "/api/push", { endpoint: it.endpoint });
  }

  /// One after the other, or a press and a return to the page would undo each other.
  function inTurn(f) { return turn = turn.then(f, f); }

  /// On every opening of the page and every return to it. Asks the person nothing.
  function sync() {
    return inTurn(async () => {
      const why = hindered();
      if (why) return become(why);
      try {
        key = null;
        await prepare();
        for (const old of await worker.getNotifications()) old.close();
      } catch { return become("failed"); }
      if (!wanted.get()) return become("off");
      if (Notification.permission !== "granted") return become("lost");
      try { await subscribe(); return become("on"); }
      catch (error) { return become(error instanceof DOMException ? "lost" : "failed"); }
    });
  }

  /// Only from within a press. Nothing may be waited for before the question.
  function enable() {
    const why = hindered();
    if (why) return Promise.resolve(become(why));
    const answer = Notification.requestPermission();
    return inTurn(async () => {
      const said = await answer;
      if (said !== "granted") return become(said === "denied" ? "denied" : "off");
      try {
        await prepare();
        await subscribe();
        wanted.set(true);
        return become("on");
      } catch { return become("failed"); }
    });
  }

  async function drop() {
    wanted.set(false);
    const here = worker || ("serviceWorker" in navigator && await navigator.serviceWorker.getRegistration("/"));
    const it = here && here.pushManager && await here.pushManager.getSubscription();
    if (it) await it.unsubscribe();
  }

  /// Off on the phone also if the Mac doesn't hear of it: the address is dead then, and the Mac learns that from Apple.
  function disable() {
    return inTurn(async () => {
      try { await drop(); } catch { return become("failed"); }
      try { await ask("DELETE", "/api/push"); } catch { /* see above */ }
      return become("off");
    });
  }

  /// The Mac doesn't know this phone any more.
  function forget() { return inTurn(async () => { key = null; try { await drop(); } catch { /* nothing to drop */ } return become("off"); }); }

  /// `changed` is called with each new state.
  function start(asks, changed) { ask = asks; tell = changed; return sync(); }

  return { start, sync, enable, disable, forget, state: () => state };
})();
