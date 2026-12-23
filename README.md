# battle

**Not a fight. 베틀 (*beteul*) is Korean for a loom.**

A Mac app for working with several coding agents at once: each in a real terminal, and a list that says which one waits for you.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/pictures/waiting-dark.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/pictures/waiting-light.png">
  <img alt="Demo sessions in the list of battle. The row of “checkout” turns yellow: it asks for permission. A click goes to its terminal, 1 answers, and the agent goes on." src="docs/pictures/film.webp">
</picture>

[한국어](README.ko.md)

Every agent keeps its own interface as it is, and goes on when you close the window. It is for people who have more than two
or three agents at work and keep losing track of who needs them.

- **Native.** AppKit and CoreText, no web view, and no packages. The terminal engine is
  [yeoul](https://github.com/midagedev/yeoul), and [tarae](https://github.com/midagedev/tarae) keeps the sessions.
- **Sessions outlive the app.** Quit it, or replace it with a new version, and the programs run on. After a restart of the
  Mac it offers to resume the conversations of `claude`.
- **It doesn't guess.** What a session is doing is what its program reports, not something read off its screen. `claude`
  reports it by itself. A program that says nothing isn't given a state that it might not have.
- **Agents can work with each other.** `battle` is also a command: a session can ask another one, hand it a task, and hear
  when that is done.
- **No telemetry.** No analytics, no crash reports, no account and no check for updates. battle itself sends one thing, and only if
  you turn it on: [notices to your iPhone](#what-it-sends), without content.
- **A worktree for a task**, made with the session, and removed only if nothing in it would be lost.
- Any program that runs in a terminal runs here. Claude Code is the one that battle knows best and that it is tested with.

## Made for minds that wander

Several agents ask more of one's attention than of one's time. So battle keeps track, and leaves the rest alone:

- **One thing calls at a time.** Only one row is yellow, and it stays that one until you have been there.
- **Nothing moves by itself.** Rows keep their places, and battle never takes you to another session.
- **You can leave in the middle.** Come back, and what you asked for is there, with what was answered or is asked now.
- **What you have seen stays, quietly.** It doesn't call again. Quiet sessions fold into one line.
- **No scores and no streaks**, and nothing that says you are late.

These come from reading research on attention, interruptions and ADHD, and from what people say who live with it:
[what we found, and how sure it is](docs/ref/attention.md) (in Korean). Nobody has studied battle itself, and it is no treatment
for anything. If it works for you, or doesn't, [tell us](https://github.com/midagedev/battle/issues).

## Install

Needs a Mac with Apple silicon and macOS 15 or newer. **It has only been used on macOS 27.** There is no build for Intel.

```sh
brew install --cask midagedev/tap/battle
```

Or download `battle-0.1.0-arm64.dmg` from [Releases](https://github.com/midagedev/battle/releases), open it, and drag battle to
Applications before you open it there. It is signed and notarized. You can also [build it](CONTRIBUTING.md#build).

No agent comes along. For Claude Code, install [`claude`](https://code.claude.com/docs/en/setup) and log in with it
as usual; battle starts the one that you have, unmodified. Worktrees need `git`, which comes with Apple's command line tools
(`xcode-select --install`).

[How to update and to remove it](docs/INSTALL.md), with every file that it leaves.

## The first five minutes

1. Open battle and press **⌘N**. Type a name for the task and press Return. The two lines below say in which folder, with which
   program and with what permissions it starts; **Change…** or **↓** opens all of it.
2. Do it again for another task. Under *Change…* the session can get a branch and a worktree of its own.
3. Look at something else. When an agent asks, its row turns yellow, and the Dock shows how many wait.
4. **⌘J** goes to the next one that waits. Answer it in its terminal. When none waits, it takes you back to where you were.
5. **⌃`** pulls down a shell in the same folder. The same key puts it away.
6. **⌘K** finds a session by its name, its folder or what it asks. Hold **⌘** to see the other keys.
7. Quit with **⌘Q** and open battle again. All of it is still there.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/new-dark.png">
  <img alt="The question before a new session: a field with the name “coupon codes”, below it the folder ~/code/shop and “Claude, asks before it acts”, and the buttons Change…, Cancel and Start." src="docs/pictures/new-light.png" width="520">
</picture>

Rest the pointer on a session, and a card says what you asked for last, what was done since, and what it asks, before you go
there. Sessions and projects stay in their order until you drag them into another one.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/hover-dark.png">
  <img alt="The pointer rests on the session “export”. A card has the person’s last words, two changed files and a test that worked." src="docs/pictures/hover-light.png" width="640">
</picture>

A click on a link in a terminal opens it. **⇧⌘T** has the sessions that ended. **⇧⌘L** opens the *lead*, a session of `claude`
that hands work to the others and keeps the threads; you don't need it to begin with.

Settings are a text file that you, the app and an agent can change: `battle config`, `battle theme`. It reads the themes of
Ghostty too.

## Coming from Orca

Your folders and worktrees stay where they are, and open conversations of Claude Code can go on in battle. Give this to an agent:

```text
I'm moving from Orca to battle. Read https://github.com/midagedev/battle/blob/main/docs/FROM-ORCA.md and follow it.
Show me what is open in Orca first, and ask me before you close anything.
```

## Side by side

**⌘\** changes between the list and tiles, up to six terminals. The others stand in a row above, with those that wait first.
**⌥⌘** and an arrow goes to the next tile, **⇧⌥⌘** and an arrow moves this one, and **⌥⌘Z** takes the last change back.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/tiles-dark.png">
  <img alt="Six terminals side by side. The one with the keys is brighter, and the title of one that has just asked is yellow." src="docs/pictures/tiles-light.png">
</picture>

## Coming back

When you go to a session after more than five minutes, a strip under the terminal says what you asked for last, what was
done since, and what it asks now. It folds by itself. It is read from the conversations that Claude Code and Codex record on
this Mac, without a model; other programs have no strip.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/back-dark.png">
  <img alt="Under the terminal: “You, 42m ago: One client can starve the others…”, then a changed file, a test that failed, one that worked, and the question that is open now." src="docs/pictures/back-light.png">
</picture>

## What the Mac is doing

A click on the numbers at the bottom left says which session made the Mac busy, and when. It also shows how large the worktrees
are, and removes only what loses nothing. battle asks before it removes a folder or build output.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/load-dark.png">
  <img alt="A window with an hour of CPU, memory and disk, and below it seven work folders with their sizes, how much of it is build output, and whether something in them would be lost." src="docs/pictures/load-light.png" width="752">
</picture>

## From a phone or another computer

The sessions, the logins and the files stay on one Mac. Other devices look at it with a browser: what waits, an answer, a new
task, and the terminal itself. **It needs [Tailscale](https://tailscale.com)** on both, with HTTPS turned on. battle has no
server of its own on the internet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/phone-dark.png">
  <img alt="The page on a phone: the list, with those that wait at the top, and a session that asks, with its terminal and buttons for the answers." src="docs/pictures/phone-light.png" width="560">
</picture>

Menu *battle → Connect a Phone…*: turn it on, point the phone's camera at the code, and allow the device on the Mac. You can remove it
there. A device that you allow can type into your terminals, so it can do whatever you can do on that Mac. Added to the home
screen, the page is an app of its own, and takes the connection over without another code.

- While you use a session on the phone, it has the phone's width. Type on the Mac, or put the phone away, and it has the Mac's again.
- When an agent names a picture, such as `out/shot.png`, a small one stands beside the name, and a tap makes it large.
- A tap goes to a program that listens to the mouse, as Claude Code does. A tap on the session's name opens a terminal in its folder.
- At the end of the list are the CPU, memory and disk of the Mac, and how much of its limits the account of your last session has used.
- The keys that a phone lacks are in a row below. The size of the text is behind **⋯**.
- On a wide screen the list stands beside the session.

## Permissions

An agent asks as it does anywhere else. battle never answers a question for you, and unless you say so it adds no flag that
skips one. But a terminal is no sandbox: what a program in it may do is what you may do.

**Full access** is off until you turn it on, for one session under *Change…*, or for all new ones with
`/Applications/battle.app/Contents/MacOS/battle config session.full-access on` in a terminal outside battle (inside, it refuses,
as an agent could have typed it). battle then starts the agent with that agent's own flag for not asking. It runs
commands, changes and deletes files, and uses the network **without asking you first**, with all the rights that you have. A
mistake, or a text that it reads and obeys, takes effect at once.

## What it sends

Nothing. There is no telemetry, no crash report, no account and no check for updates.

**One exception, which you turn on:** if you allow notifications on an iPhone, battle sends a push through Apple's server
when a session waits. It has no content. The agents, `git` and `tailscale` are programs of their own, and talk to whom they
always do.

For new versions, watch this repository's releases on GitHub (*Watch → Custom → Releases*), or let
`brew upgrade --cask battle` find them.

## Size

The app is 8.7 MB on disk and 3.4 MB to download (23 December 2026). With ten idle sessions, the app and everything that keeps them
take 146 MB of memory; what runs in the sessions isn't counted, and an agent takes hundreds of megabytes by itself.
[docs/COMPARE.md](docs/COMPARE.md) has six other apps measured in the same way, and what speaks against battle there.
[docs/SIZE.md](docs/SIZE.md) has the rest.

## What isn't there yet

- It is young. One person has built it and used it, on one Mac with macOS 27.2.
- No picture can be sent from the phone to a session.
- No window for the settings.
- No diff view, no file editor, no browser, and no hosts to add: it runs on the Mac where your agents run.
- Agents other than Claude Code run, but battle knows less of what they are doing.
- The app speaks English and Korean. Most of the documents are in Korean only.
- Not tried with VoiceOver.

## How it is made

In [Rattle](https://github.com/anthropics/rattle), with the [port to the Mac](https://github.com/punnerud/rattle-macos),
mostly by coding agents. A few parts are proved, and [docs/PROOF.md](docs/PROOF.md) says exactly which.
[CONTRIBUTING.md](CONTRIBUTING.md) has the way in, for people and for agents.

battle isn't made or endorsed by Anthropic. Claude and Claude Code are theirs.

[MIT](LICENSE). The notices of what is inside the app are in [resources/THIRD_PARTY.txt](resources/THIRD_PARTY.txt).
