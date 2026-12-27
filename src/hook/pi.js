// battle's letters for pi. battle writes this file and gives it to each pi that it starts, by --extension; nothing of yours is changed.
// It tells battle when a turn begins and ends, and puts letters of the other sessions into the conversation. Whatever goes wrong in
// here, pi goes on without it, and battle pastes its letters into the terminal as for any other program.
import { spawn } from "node:child_process";

const BATTLE = "@BATTLE@";
const PATIENCE = 10_000;

export default function (pi) {
  if (!process.env.TARAE_SESSION) return;
  let isOpen = false, waiter, failed = 0, last = "", wentOn = false, held = [], file = "", id = "";

  const isOff = () => !isOpen || failed > 1;
  /// Runs `battle hook EVENT`, and keeps what it has for the conversation until there is a place for it.
  const tell = (event, more) => new Promise(done => {
    let text = "", timer, isOver = false;
    const end = isGood => {
      if (isOver) return;
      isOver = true;
      clearTimeout(timer);
      failed = isGood ? 0 : failed + 1;
      if (failed > 1) stopWaiting();
      try {
        const it = JSON.parse(text).hookSpecificOutput;
        if (it.additionalContext) held.push(it.additionalContext);
        if (it.sessionTitle) pi.setSessionName(it.sessionTitle);
      } catch {}
      done();
    };
    try {
      const child = spawn(BATTLE, ["hook", event], { stdio: ["pipe", "pipe", "ignore"] });
      timer = setTimeout(() => { child.kill(); end(false); }, PATIENCE);
      child.stdout.setEncoding("utf8").on("data", it => { text += it; });
      child.stdin.on("error", () => {});
      child.on("error", () => end(false)).on("close", code => end(code === 0));
      let title;
      try { title = pi.getSessionName(); } catch {}
      child.stdin.end(JSON.stringify({ session_id: id, transcript_path: file, session_title: title, ...more }));
    } catch { end(false); }
  });

  /// While the session is at rest a letter begins a turn. `battle hook wait` ends with 2 and the letter once there is one.
  const wait = () => {
    if (isOff() || waiter) return;
    let text = "";
    const child = waiter = spawn(BATTLE, ["hook", "wait"], { stdio: ["ignore", "ignore", "pipe"] });
    child.stderr.setEncoding("utf8").on("data", it => { text += it; });
    child.on("error", () => { if (waiter === child) waiter = undefined; });
    child.on("close", code => {
      if (waiter !== child) return;
      waiter = undefined;
      if (code !== 2 || !text.trim()) return;
      // A turn may just have begun; then it comes after that.
      try { pi.sendUserMessage(text.trim(), { deliverAs: "followUp" }); } catch {}
      wait();
    });
  };
  const stopWaiting = () => { const child = waiter; waiter = undefined; if (child) child.kill(); };

  const on = (name, act) => pi.on(name, async (event, ctx) => {
    if (isOff()) return;
    try { return await act(event, ctx); } catch {}
  });
  const letter = () => ({ customType: "battle", content: held.splice(0).join("\n\n"), display: true });
  /// What no turn took, as after Escape, counts as delivered. It stays in the conversation, begins nothing, and the next turn has it.
  const leave = () => { try { if (held.length) pi.sendMessage(letter(), { triggerTurn: false }); } catch {} };
  const words = message => (message.content || []).filter(it => it.type === "text").map(it => it.text).join("\n");

  pi.on("session_start", async (event, ctx) => {
    if (ctx.mode ? ctx.mode !== "tui" : !ctx.hasUI) return;
    try {
      isOpen = true;
      file = ctx.sessionManager.getSessionFile() || "";
      id = ctx.sessionManager.getSessionId();
      if (event.reason === "reload") return wait();
      // Another conversation in the same pi has nothing of the one before, but for what it was started with, such as the role of a lead.
      await tell("start", { source: event.previousSessionFile ? "clear" : "startup", has_role: true });
      wait();
    } catch {}
  });
  pi.on("session_shutdown", () => { leave(); isOpen = false; stopWaiting(); });
  on("session_compact", () => tell("start", { source: "compact", has_role: true }));

  // What is written while it works doesn't begin a run.
  on("input", async (event, ctx) => {
    if (!event.streamingBehavior) return;
    await tell("prompt", { prompt: event.text });
    // It was stopped meanwhile.
    if (ctx.isIdle()) leave();
  });
  on("before_agent_start", async event => {
    [last, wentOn] = ["", false];
    await tell("prompt", { prompt: event.prompt || "" });
    if (held.length) return { message: letter() };
  });
  on("turn_end", async event => {
    last = words(event.message);
    if (["aborted", "error"].includes(event.message.stopReason) || !event.toolResults.length) return;
    await tell("tools", {});
    if (!held.length) return;
    if (event.entries) return { entries: [...event.entries, { type: "custom_message", ...letter() }] };
    pi.sendMessage(letter(), { deliverAs: "steer" });
  });
  on("agent_before_settle", async (event, ctx) => {
    if (event.outcome !== "completed" || ctx.hasPendingMessages()) return;
    await tell("stop", { last_assistant_message: last, stop_hook_active: wentOn });
    if (!held.length || wentOn) return;
    wentOn = true;
    return { entries: [...event.entries, { type: "custom_message", ...letter() }], continue: true };
  });
  pi.on("agent_settled", () => { if (isOpen) leave(); wait(); });
}
