// battle writes this for the sessions of OpenCode that it starts, and names it only in their environment. It does there what battle's
// hooks do in Claude Code: letters come between two steps and at rest, and battle hears of a turn's request and last words.
// Whatever goes wrong in here is let be: then letters are pasted.
import { spawn } from "node:child_process"
import { homedir } from "node:os"
import path from "node:path"

const NAME = "battle"
const LATE = "This came only at the end of a turn: this version of OpenCode no longer lets a plugin add to a step (experimental.step)."
// One for the server, which sets a plugin up again for each folder. `last` is the conversation in which the person has spoken last: that is the
// one of battle's session. Another one may still be at work behind it, and what it does is neither told nor are letters for it.
const own = (globalThis.battle ??= { last: "", waits: false, hasSteps: false, turn: Promise.resolve(), notes: new Map(), roots: new Map(), begun: new Set(), goes: new Set() })

export default {
  id: NAME,
  setup(ctx) {
    const { program, conversation } = ctx.options, env = process.env
    // One that an agent has started in a session isn't that session's.
    if (!program || !env.TARAE_SESSION || env.OPENCODE_SESSION_ID || env.CLAUDECODE) return
    const channel = String(ctx.app?.channel ?? "latest")
    const usual = ["latest", "dev", "beta", "next", "prod"].includes(channel) || ["1", "true"].includes(env.OPENCODE_DISABLE_CHANNEL_DB)
    const database = path.resolve(env.XDG_DATA_HOME || path.join(homedir(), ".local", "share"), "opencode",
      env.OPENCODE_DB || (usual ? "opencode.db" : `opencode-${channel.replace(/[^a-zA-Z0-9._-]/g, "-")}.db`))

    const run = (event, input, time) => new Promise(done => {
      try {
        const it = spawn(program, ["hook", event], { stdio: "pipe" }), said = ["", ""]
        const timer = time ? setTimeout(() => it.kill(), time) : undefined
        ;[it.stdout, it.stderr].forEach((from, n) => { from.setEncoding("utf8"); from.on("data", text => { said[n] += text }) })
        it.on("error", () => { clearTimeout(timer); done({}) })
        it.on("close", code => { clearTimeout(timer); done({ code, out: said[0], error: said[1] }) })
        it.stdin.on("error", () => {})
        it.stdin.end(JSON.stringify(input))
      } catch { done({}) }
    })
    // One after the other, as they come. Gives what is to be added to the conversation.
    const hook = (event, sessionID, more) => own.turn = own.turn.then(async () => {
      const { out } = await run(event, { session_id: sessionID, transcript_path: `${database}/${sessionID}.jsonl`, ...more }, 10000)
      try {
        const said = JSON.parse(out).hookSpecificOutput
        if (said.sessionTitle) ctx.session.update({ sessionID, title: said.sessionTitle }).catch(() => {})
        return said.additionalContext
      } catch { return undefined }
    })
    const add = (sessionID, text) => { if (text) own.notes.set(sessionID, [...(own.notes.get(sessionID) ?? []), text]) }
    const taken = sessionID => { const notes = own.notes.get(sessionID) ?? []; own.notes.delete(sessionID); return notes }
    // Not that of an agent to which it has handed work.
    const isRoot = async sessionID => {
      if (!own.roots.has(sessionID)) {
        const it = await ctx.session.get({ sessionID }).catch(() => undefined)
        if (!it) return false
        own.roots.set(sessionID, !it.parentID)
      }
      return own.roots.get(sessionID)
    }
    const enter = async (sessionID, source) => {
      own.last = sessionID
      if (own.begun.has(sessionID)) return
      own.begun.add(sessionID)
      add(sessionID, await hook("start", sessionID, { source }))
    }
    // It ends with 2 when there is a letter for one at rest.
    const wait = async () => {
      if (own.waits) return
      own.waits = true
      while (true) {
        const { code, error } = await run("wait", {}), sessionID = own.last
        if (code !== 2 || !error || !sessionID) break
        try { await ctx.session.synthetic({ sessionID, text: error, description: NAME }) } catch { break }
        add(sessionID, await hook("prompt", sessionID, { prompt: error }))
      }
      own.waits = false
    }
    const on = (name, what) => ctx.session.hook(name, async event => {
      try { if (await isRoot(event.sessionID)) await what(event, event.sessionID) } catch {}
    })

    on("prompt", async ({ prompt }, sessionID) => {
      await enter(sessionID, "startup")
      add(sessionID, await hook("prompt", sessionID, { prompt: prompt.text }))
      wait()
    })
    on("experimental.step", async (event, sessionID) => {
      own.hasSteps = true
      // The person may have gone on elsewhere while it was asked.
      if (!event.first && sessionID === own.last) { const text = await hook("tools", sessionID, {}); add(own.last, text) }
      for (const text of taken(sessionID)) event.messages.push({ text, description: NAME })
    })
    on("experimental.idle", async ({ background }, sessionID) => {
      const all = await ctx.session.context({ sessionID }).catch(() => [])
      const said = (all.findLast(it => it.type === "assistant")?.content ?? []).filter(it => it.type === "text").map(it => it.text)
      const goesOn = own.goes.delete(sessionID)
      if (sessionID === own.last) {
        const text = await hook("stop", sessionID, {
          last_assistant_message: said.join("\n").trim(), stop_hook_active: goesOn,
          background_tasks: (background ?? []).map(it => ({ command: it.command ?? "", description: it.description ?? it.kind ?? "" })),
        })
        add(own.last, text)
      }
      // Also what no step has taken. They count as delivered, so they must not be lost.
      const notes = taken(sessionID)
      if (notes.length) {
        const text = (own.hasSteps ? notes : [LATE, ...notes]).join("\n\n")
        try {
          await ctx.session.synthetic({ sessionID, text, description: own.hasSteps ? NAME : `${NAME}: ${LATE}` })
          own.goes.add(sessionID)
        } catch { own.notes.set(sessionID, [...notes, ...taken(sessionID)]) }
      }
      wait()
    })
    // Not when it is set up again later, for another folder or anew.
    if (conversation && !own.last) isRoot(conversation).then(is => is && !own.last ? enter(conversation, "resume").then(wait) : undefined).catch(() => {})
  },
}
