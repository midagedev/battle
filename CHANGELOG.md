# Changes

## 0.1.2 · 2026-12-24

- **An introduction, to be tried and not read.** The first time battle opens, a practice session has a question for you, the lead takes a
  request, you pick a theme, and your first session starts. Esc skips it. *Introduction…* in the battle menu shows it at any time, and your
  own sessions go on behind it.
- **The tiles are gone.** battle shows the list and one session. Six terminals that move side by side ask for more attention than it
  wants to take. ⌘\, the shortcuts for tiles, their settings and `battle tiles` went with them. The shortcut that moves a session in the
  list stays, ⇧⌥⌘ with an arrow, and is called `key.move` now, no longer `key.tiles.move`.
- **Roll a theme.** The last of the themes, in the settings and in the menu View → Theme, is a die: each press makes one that nobody has
  made, and words are easy to read on all of them. `battle theme roll` does it too, and says the number that gives the same one again.
- **The lead** knows what to do when you ask it to tidy up, to go on with what was left, or to have some work done with another account.
- **Output that comes in large pieces**, as from `cat` with a large file, is on the screen in half the time, with less work for
  the Mac. What a program writes line by line comes as fast as before: there the program and macOS are the limit.
- **The app is smaller**: 8.6 MB on the disk, from 9.3. The phone's page is a third of what it was to load.
- Fixed: a program that wrote a hundred megabytes or more with many colours could get so far ahead that a part was missing above the
  screen. It now waits for the screen a little instead. This holds for sessions that are started from now on.

## 0.1.1 · 2026-12-24

- **The phone opens a session where you left off reading**, if more has come since than fits on the screen: the first line you haven't
  seen is at the top, below a thin line. Otherwise, and when a question waits, it opens at the end as before.
- **A picture from the phone**: a button among the keys takes a photo or a screenshot to the Mac and puts its path into what you are
  writing. Nothing is sent until you send it. HEIC becomes JPEG, large ones become smaller, and where a photo was taken is left out.
- **Paste on the phone** is a button beside the field, and behind the dots: text, or a picture that you copied.
- **On the phone the lines above are scrolled by the browser itself**, with its own momentum and its give at either end, also in
  programs with the whole screen, such as Claude Code's.
- Pictures that you pasted stay for as long as a conversation that can be resumed names them, and not only for a week.
- **Settings** open with ⌘, in the place of the terminal, and the list stays beside them. The few that people change come first, the
  others are folded in groups, and one field finds any of them, in English, in Korean or by its name. What you change is there at once.
  What an agent changed says so, and can be taken back. *Claude Accounts…* is a button there and stays in the menu; ⌘, no longer opens it.
- **Focus** (⇧⌘F, or the menu View): nothing calls until you end it. No notices, no number on the Dock and no
  yellow; beside the window's buttons it says how many wait. Once you leave the Mac, a phone tells you again. When you end it, all of them are where they were.
- **Put off a question** (the menu of its row, or the menu Session): until the session you are at is done, or for 30 minutes. Until then
  it doesn't call, and its row says when it will. Going there yourself ends that. The agent isn't told.
- **Loose ends** (the menu Session): the sessions that ended or have rested for a day, one at a time, with what you asked for, what came
  of it and whether the worktree has anything to lose. Close it, continue, or leave it as it is. It only opens when you open it.
- **VoiceOver** finds the terminal, as text by line, word and character, and the tiles. A row of the list also says for how long a session has
  been so, and when one begins to wait for you that is said once. Nobody has worked with it yet: `docs/ACCESS.md` has what is known.
- **Whose limits these are**: with sessions of more than one Claude account, the bottom of the list has a line for each of these accounts,
  with one bar for the five hours and one for the week. The account of the session in view stands out. The same on the phone. With one
  account it is as before, and has its name if there are others.
- **Usage** (a click on those lines, or *Usage…* in the menu View): for each account how its five hours or its week were used up so far,
  when that was seen and when it resets, and below it the sessions that ran as the account with the tokens they wrote. It has what Claude
  Code said by itself and what is on this Mac. battle asks Anthropic nothing, and keeps eight days of these numbers in a file of its own.
- Fixed: where the phone shows the words of a terminal, reading further up could throw one to the end, if the agent had said the same few
  lines before.
- Fixed: after a while in another app the page on the phone could stand too low, with a gap at the top.
- Fixed: the keyboard of an iPhone could cover the field that one writes in, when iOS told its height late or wrong.
- Fixed: on the phone the name of a picture that its program broke over two indented lines was looked for by its second half alone.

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
