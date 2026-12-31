# battle

**Keep small delays small.**

For people who find it hard to do things on time: a native Mac app that runs several coding agents, each in a real terminal, and
shows you one thing to answer at a time.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/pictures/waiting-dark.webp">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/pictures/waiting-light.webp">
  <img alt="Demo sessions in the list of battle. The row of “checkout” turns yellow: it asks for permission. A click goes to its terminal, 1 answers, and the agent goes on." src="docs/pictures/film.webp">
</picture>

```sh
brew install --cask midagedev/tap/battle
```

**[Download for Mac](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg)** · Apple silicon, macOS 15 or newer · **[Windows 11 beta](https://apps.microsoft.com/detail/9PHC78HS7F56)**, x64, in the Microsoft Store ([or a zip](https://github.com/midagedev/battle/blob/main/docs/INSTALL.md#on-windows)) · [battle.midagedev.com](https://battle.midagedev.com) · [한국어](README.ko.md)

One person makes battle. If you like it, a ☆ star at the top of this page helps others find it.

### Using Orca? Say this to a session there

```text
I want to move from Orca to battle. Read this and follow it:
https://github.com/midagedev/battle/blob/main/docs/FROM-ORCA.md
Install battle if it isn't here yet. Then show me what is open in Orca,
and ask me before you close anything.
```

Your folders and worktrees stay where they are, and your open Claude Code conversations go on in battle.

<sub>Not a fight: 베틀 (*beteul*) is Korean for a loom. One place, many threads.</sub>

## Why

You start a third agent, then a fourth. One finishes and you don't notice. One has been waiting for a "yes" for twenty minutes.
You find it, and no longer know what you had asked for.

battle keeps track of that for you.

- **One row turns yellow when an agent needs you.** ⌘J takes you there, and back to where you were.
- **A session that has finished stays your turn**, until you tell it what is next or close it. Nothing is left lying because you had looked at it once.
- **Come back to any session and pick it up.** What you asked for, what was done since and what it asks now are right there.
- **Find what was said, in any of them.** ⌘K takes a few words of it, also from conversations that have ended. ⌘Y turns the time back.
- **Close the window, quit the app, update it.** The agents go on.
- **Close a session, and it is gone at once**, with its worktree. Open it again, and it is back, uncommitted work and all.
- **Eight at once, unless you say otherwise.** Before a ninth, battle asks which one you are done with.
- **Answer from your phone**, in the same terminal, over your own Tailscale network.
- **One list for all your machines.** The sessions of your other Macs are in it too, and go on when the line is cut.
- **Your agents, as they are.** Claude Code, Codex, OpenCode, pi, tongs, `agy`, or anything else that runs in a terminal, with its own interface.
- **Small and private.** 10 MB, no web view, no telemetry, no account.

## Made for minds that wander

Several agents ask more of your attention than of your time. So battle remembers, and leaves the rest alone.

- **One thing calls at a time.** Only one row is yellow, and it stays that one until you have been there.
- **Nothing moves by itself.** Rows keep their places, and battle never takes you to another session.
- **You can leave in the middle.** Your last words are there when you come back.
- **What you have seen stays, quietly.** It doesn't call again. Quiet sessions fold into one line.
- **No scores and no streaks**, and nothing that says you are late.

We read research on attention, interruptions and ADHD, and what people say who live with it:
[what we found, and how sure it is](docs/ref/attention.md) (in Korean). Nobody has studied battle itself, and it is no treatment
for anything. If it works for you, or doesn't, [tell us](https://github.com/midagedev/battle/issues).

## Look before you go

Rest the pointer on a session. A card says what you asked for last, what was done since, and what it asks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/hover-dark.png">
  <img alt="The pointer rests on the session “export”. A card has the person’s last words, two changed files and a test that worked." src="docs/pictures/hover-light.png" width="640">
</picture>

## Pick up where you were

Go back to a session after more than five minutes, and a strip under the terminal has what you said last, and what is asked now or how
the agent answered. Then it folds away. It is read from what Claude Code and Codex record on this Mac, without a model; other programs have no strip.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/back-dark.png">
  <img alt="Under the terminal: “You, 42 min ago: One client can starve the others…”, and the question that is open now: “Run load test against staging?”" src="docs/pictures/back-light.png">
</picture>

## Read the conversation, write in the terminal

<kbd>⇧⌘C</kbd> puts the conversation above the terminal: what you said, what was answered, how long it took, and the pictures and files in it. The
terminal below is the agent's own, as ever. Drag the edge between them, choose in the View menu whether the conversation stands above,
at the left or at the right, and whether the terminal stays or goes down while you read back, and <kbd>⌘F</kbd> finds what was said, however long ago. On your phone each session opens like this.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/chat-dark.png">
  <img alt="The upper half of a session is a conversation: a request on the right, below it how long the answer took, then the answer with a table and code. The lower half is the terminal of the agent." src="docs/pictures/chat-light.png">
</picture>

It is read from the record that the agent keeps on this Mac, and works for Claude Code, Codex, `agy`, OpenCode, pi and tongs.

## Find it, or turn back to it

You remember what was said, but not where. Press <kbd>⌘K</kbd> and write a few words of it: battle looks through all sessions, also those that have
ended, and Return goes to that very place. Below are the pictures, links and files that went to and fro.

Or press <kbd>⌘Y</kbd> and turn the bar back with the trackpad. What you and your agents said in all sessions passes by, by its time, as far back as 30 days. Write, and the time folds together:
only the places that have it are left, side by side, with what was said around each.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/back-in-time-dark.png">
  <img alt="Thursday, with a stack of cards for each session that was at work then. Below is a bar with the days of the week, and a line for each piece of work." src="docs/pictures/back-in-time-light.png">
</picture>

Both read the agents' own records on this Mac while you look, and write nothing down.

## Done with it? Close it

Each session in a git repository gets a worktree of its own, so they pile up. In battle they go with the session: <kbd>⌘W</kbd> or the ×, and
the row is gone at once. What wasn't committed is kept, and <kbd>⇧⌘T</kbd> brings the session back with it. battle asks first only if the session is
at work, waits for you or couldn't be opened again. If something can't be kept safely, the folder stays, and battle says why.

With eight sessions open, battle asks before it opens one more, and shows you those at rest, one at a time. The number is yours to change in the
settings, and 0 is no limit.

## Open what they made

Web pages, Markdown, PDFs, recordings and pictures that an agent made or sent are below its answer in the conversation, as they look. So are the artifacts that
Claude published, with their titles.

In the terminal, click the name of one, and it opens in the app that your Mac has for it. Rest the
pointer on the name to see it right there. Text and code open with <kbd>⌘</kbd>-click. Scripts and whatever else could run are only shown in the Finder.

On your phone press the name, and you see it there: pictures, video, sound, text, source code and web pages. Files that often hold keys, such as
`.env`, stay closed. The scripts of a page run, without a way to battle or your sessions; but on an iPhone they could send what is in that page to
the internet.

## On your phone

Answer, start a task, open a terminal or close one. The sessions, the logins and the files stay on your Mac, and battle has no
server on the internet. **It needs [Tailscale](https://tailscale.com)** on both, with HTTPS turned on.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/phone-dark.webp">
  <img alt="The page on a phone: the list, with those that wait at the top, and a session that asks, with its terminal and buttons for the answers." src="docs/pictures/phone-light.webp" width="560">
</picture>

Menu *battle → Connect a Phone…*, point the camera at the code, and allow the device on the Mac. Added to the home screen, the
page is an app of its own. A device that you allow can type into your terminals, so it can do whatever you can do on that Mac;
you can remove it in the same place.

Speak instead of typing: one press on the microphone, and *send it* after a pause sends it. Your Mac does the listening, and no sound leaves the two.

## Your other machines

Do you have a second Mac, at a desk or in a closet? Its sessions stand in the same list. You read them, type into them, answer them, start new ones and open past ones again as if
they were here, on the phone too.

- **One press adds a machine.** *Settings, Machines* lists those that this Mac knows, from your ssh configuration and from Tailscale. If something is in the
  way, it says what, and what to do.
- **The work isn't tied to the line.** The sessions live on that machine. When the line is cut they go on, and come back by themselves with what they did meanwhile.
- **Whose turn it is comes from there, too**, with the last words, the conversation and its pictures. Over a slow line, 80 ms away, it was here after 0.6 seconds.
- **Give it a picture or a file.** Paste or drop it, and it goes to that machine first.
- **You see what you type at once**, also when that machine is far away. A password never shows.
- **It stays clear whose subscription is used.** Each session, account and provider says on which machine it is.
- **One lead for all.** Allow it for a machine, and "do this on desk" starts a session there, with that machine's folders and logins. `battle fetch` brings back its branch.
- **A Linux server, too (beta)**, x86-64 or ARM64 with glibc 2.34: one press puts battle there over your `ssh`, without root. That machine downloads the file from the release, and it is kept only if its hash is the one in your app. It has no window of its own ([more](docs/LINUX.md)).

It goes through your own `ssh`, and needs battle on both. Each machine keeps its own logins and keys: battle copies none of them.

## Your agents, your models

battle knows of Claude Code, Codex, OpenCode 2, pi, tongs and `agy` whether they work, ask or are done, because they say so. For OpenCode, pi and tongs you
choose whose models they use: write down Ollama, [bloomery](https://github.com/midagedev/bloomery), OpenRouter or any other that speaks as they do once, in *Settings, Providers*, and pick it in a new
session. battle keeps the name of the variable that has the key, and never the key.

## What makes the Mac slow?

Click the numbers at the bottom left. battle says which session it was, and when, and which worktrees fill the disk. It asks
before it removes anything.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/load-dark.png">
  <img alt="A window with an hour of CPU, memory and disk, and below it seven work folders with their sizes, how much of it is build output, and whether something in them would be lost." src="docs/pictures/load-light.png" width="752">
</picture>

## Light

Memory with ten sessions open, all processes of the app added up, 30 seconds after the last output:

| | |
|---|---:|
| **battle** | **135 MB** |
| Ghostty | 542 MB |
| T3 Code | 688 MB |
| Orca | 1,068 MB |

What runs in the sessions isn't counted, and an agent takes hundreds of megabytes by itself. Orca goes down to 681 MB when it is left alone for five
minutes. This is one Mac on one day, and the apps don't all do the same: [docs/COMPARE.md](docs/COMPARE.md) says how it was
measured, has more apps, and what speaks against battle. battle was measured there shortly before the release; the released one has
133 MB in [our own test](docs/SIZE.md), which gives it more to hold.

Going to another of ten open sessions takes 3 ms, a key is drawn 0.5 ms after it, and your sessions are there 0.2 seconds after a start. While nothing happens, battle uses about
0.06 seconds of processor time in a minute. These are medians on a MacBook Pro with M4 Pro, 24 December 2026, with 10,000 lines in each session. They are battle's own part, until
the picture is handed to macOS; the display adds its own. On an M1 Pro, going to another session takes about 10 ms. [All numbers](docs/SIZE.md) (in Korean).

The app is 10 MB on disk and 5 MB to download. It is AppKit and CoreText, without a web view or a package. The terminal
engine is [yeoul](https://github.com/midagedev/yeoul), and [tarae](https://github.com/midagedev/tarae) keeps the sessions.

## Install

```sh
brew install --cask midagedev/tap/battle
```

Or [download the disk image](https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg) and drag
battle to Applications before you open it there. It is signed, and notarized by Apple. You can also [build it](CONTRIBUTING.md#build).

Needs a Mac with Apple silicon and macOS 15 or newer. **It has only been used on macOS 27.** For Claude Code, install
[`claude`](https://code.claude.com/docs/en/setup) and log in with it as usual; battle starts the one that you have, unmodified.
Worktrees need `git` (`xcode-select --install`).

[How to update and to remove it](docs/INSTALL.md), with every file that it leaves.

## The first five minutes

The first time, battle opens on a new session and lets you choose whether agents ask first. *Introduction…* in the battle menu brings that back. Then:

1. Press <kbd>⌘N</kbd>, write what you want done, and press Return. Above it stands where that happens, and below it who does it and with what
   permissions. A press on either changes it.
2. Do it again for another task. In a git repository it can have a branch and a worktree of its own. The + beside a project opens the page for a new session with that project chosen, and <kbd>⌥</kbd>-click starts one at once.
3. Look at something else. When an agent asks, its row turns yellow, and the Dock shows how many wait.
4. <kbd>⌘J</kbd> goes to the next one that waits. Answer it in its terminal. When none waits, it takes you back to where you were.
5. <kbd>⌘T</kbd> opens a shell in the same folder, below the session. The same key puts it away. <kbd>⌃&#96;</kbd> does the same.
   When an agent asks you to run `! some command`, click it: it runs there, and the agent hears whether it succeeded.
6. <kbd>⌘K</kbd> finds a session by its name, its folder or anything that was said in it, also one that has ended. Hold <kbd>⌘</kbd> to see the other keys.
7. Quit with <kbd>⌘Q</kbd> and open battle again. All of it is still there.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/new-dark.png">
  <img alt="The page for a new session, beside the list: the projects, a field with what is to be done, where it happens, and which agent does it with what permissions." src="docs/pictures/new-light.png" width="860">
</picture>

Sessions and projects stay in their order until you drag them into another one.

<kbd>⇧⌘F</kbd> is for when you want to stay at one session: nothing calls, here or on a phone, until you press it again.

A click on a link in a terminal opens it. <kbd>⇧⌘T</kbd> has the sessions that ended. <kbd>⇧⌘L</kbd> opens the *lead*, a session of `claude`
that hands work to the others and keeps the threads; you don't need it to begin with.

<kbd>⌘,</kbd> has the settings. They are a text file that an agent can change too, with `battle config` and `battle theme`, and the page
says what it changed. battle reads the themes of Ghostty, and draws with several fonts in your order: one for Latin, then one for Hangul or for
symbols.

`battle://session/62` is the address of session 62, for a note or an issue: opening it brings battle to the front with that session.
`battle://session/desk/3` is one on your machine *desk*. An address only chooses what you see. It can't type, start or end anything.

## More than one account

Claude and Codex can have several accounts, and *Accounts* in the settings shows who each one is. For Claude and `agy` it also has how much of the
limits is used and when they start over; Codex doesn't say. One account is the default, and a project remembers the one that you chose there.

battle never changes the account of a session by itself. You can: right-click a Claude session, and its conversation goes on with the account that
you pick. [How it works](docs/ACCOUNTS.md) (in Korean).

## Agents that work together

`battle` is also a command. A session can ask another one, hand it a task in a worktree of its own, and hear when that is done.

And battle doesn't guess. What a session is doing is what its program reports, not something read off its screen. `claude` reports it by
itself. A program that says nothing isn't given a state that it might not have.

## Permissions

An agent asks as it does anywhere else. battle never answers a question for you, and unless you say so it adds no flag that
skips one. But a terminal is no sandbox: what a program in it may do is what you may do.

**Full access** is off until you turn it on, for one session on the page that <kbd>⌘N</kbd> opens, or for all new ones in the settings (<kbd>⌘,</kbd>).
An agent that tries `battle config session.full-access on` in a session is refused. battle then starts the agent with that agent's own flag for not asking. It runs
commands, changes and deletes files, and uses the network **without asking you first**, with all the rights that you have. A
mistake, or a text that it reads and obeys, takes effect at once.

## What it sends

Nothing. There is no telemetry, no crash report, no account and no check for updates.

**Three exceptions, which you turn on.** To the machines that you add it speaks through your own `ssh`, and to nobody else about them. If you allow notifications on an iPhone, battle sends a push through Apple's server
when a session waits. It has no content. And if you press *Draw* on a diagram on your phone, the
phone loads Mermaid from cdn.jsdelivr.net, once. The diagram stays on the phone. The agents, `git` and `tailscale` are programs of their own, and talk to whom they
always do. That includes `agy usage`: if you have `agy`, battle runs that command to show what you have used, and `agy` asks Google. It
happens when you look at the usage or the accounts, or when a session of `agy` ends a turn, and at most once in five minutes.

For new versions, watch this repository's releases on GitHub (*Watch → Custom → Releases*), or let
`brew upgrade --cask battle` find them.

## What isn't there yet

- It is young. One person has built it and used it, on one Mac with macOS 27.
- No diff view, no file editor and no browser. [Others do that well](#goes-well-with).
- Linux servers are a beta: tried in containers with stand-ins for the agents, not yet by many people on real servers.
- An agent that isn't named above runs too, but battle knows less of what it is doing.
- The app speaks nine languages, and no native speaker has read all of seven of them yet:
  [tell us what sounds wrong](https://github.com/midagedev/battle/issues/new?template=words.yml). Most of the documents are in Korean only.
- Nobody has worked with it in VoiceOver yet. [What is known](docs/ACCESS.md).

## Questions and problems

[Report a problem](https://github.com/midagedev/battle/issues/new?template=bug.yml) or [suggest something](https://github.com/midagedev/battle/issues/new?template=wish.yml) on GitHub, write to [midagedev@gmail.com](mailto:midagedev@gmail.com), or find [@midagedev](https://x.com/midagedev) on X.
The Help menu of the app has all of them.

## Goes well with

battle stays small and leaves these to others. They work from the shell, so an agent in any session can use them:

- **Builds and tests on your other machines:** [pumasi](https://github.com/midagedev/pumasi) runs a command on whichever of them has
  room, in the working tree as it is. By the maker of battle.
- **Using the apps on your Mac:** [Cua Driver](https://github.com/trycua/cua) lets an agent see and press what is in a window.
- **Using the web:** [ego lite](https://github.com/citrolabs/ego-lite) is a browser that an agent shares with you, with the sites you are
  signed in to.

The last two let an agent do what you can do on your screen or in your accounts, so look at what each asks for first. battle
doesn't install any of them, and has no ties to Cua or ego lite.

## How it is made

In [Rattle](https://github.com/anthropics/rattle), with the [port to the Mac](https://github.com/punnerud/rattle-macos),
mostly by coding agents. What decides who may in from the phone is proved, from the code of the app itself: [docs/PROOF.md](docs/PROOF.md) says exactly what, and what it takes for granted.
[CONTRIBUTING.md](CONTRIBUTING.md) has the way in, for people and for agents.

battle isn't made or endorsed by Anthropic. Claude and Claude Code are theirs.

[MIT](LICENSE). The notices of what is inside the app are in [resources/THIRD_PARTY.txt](resources/THIRD_PARTY.txt).
