# Changes

## 0.1.0 · 2026-12-23

The first version. For Macs with Apple silicon and macOS 15 or newer; so far it has only been used on macOS 27.

- **Sessions** in real terminals, kept by a process of their own: they run on when the window closes, when the app quits and
  when it is replaced. After a restart of the Mac, battle offers to resume the conversations of `claude`.
- **A list that says who waits.** One row at a time is yellow. ⌘J goes there, and back to where you were when none waits. The rows
  move only when you drag them.
- **Before and after a visit**: a card under the pointer, and a strip under the terminal, with what you asked for last, what was
  done since and what is asked now. For Claude Code and Codex.
- **Tiles**, up to six terminals side by side, and a shell that comes down with ⌃`.
- **Copying** gives text as it was written: without the breaks, bars and margins that a program drew. ⌥⌘C copies what is on the screen.
- **One name** for a session here and its conversation in Claude Code: `/rename` there and a rename here follow each other.
- **Worktrees** made with a session and removed only if nothing would be lost.
- **`battle` as a command**: sessions send each other letters, hand out work and share a list of it. The *lead* is a session for that.
- **A phone or another computer** as a second screen, in the browser and over Tailscale, with notices on an iPhone if you
  allow them. It can open a terminal too, in the folder of a session, and close a session.
- **What the Mac is doing**: which session used the CPU, the memory and the disk, and when. Above that, how much of the limits of
  its Claude account the session in view has used, as far as `claude` said so.
- Themes, fonts and other settings in a text file, by `battle config` and `battle theme`. English and Korean.

What isn't there yet is in the [README](README.md#what-isnt-there-yet).
