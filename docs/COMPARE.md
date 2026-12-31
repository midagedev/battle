# How light is battle?

battle, four other apps that run coding agents side by side, and two plain terminals, measured in the same way on the same
Mac on 2026-12-23. The scripts, the addresses of the downloads, and every single run are in [tools/compare](../tools/compare).

**Read this first: these apps don't do the same.** The four other agent apps are built on Electron, which brings a whole browser
along, and they do much that battle doesn't. Emdash works on remote machines over SSH and takes issues from many trackers. Parallel Code shows
what an agent changed, with comments to send back to it. T3 Code is a conversation with the agent, on the desktop, the web, and the phone, and its
terminal is at the side of that. Orca has an app for the phone, a browser, issues and pull requests, bots, and work on other machines over SSH. All four also run on Linux, and three of them on Windows. That weighs something, and it is a fair trade if
you want it. Ghostty and iTerm2 are terminals for everything, not for agents. What was measured of battle is its native app for the Mac: a list of
sessions, and their terminals.

We make battle. We wrote down what speaks against it too; if something here is unfair to another app, please tell us.

## How it was measured

- MacBook Pro with M4 Pro, 14 cores, 48 GB; macOS 27.2.1; a display of 1728×1117 points at 2x.
- **A session** is a program that prints the same 10,000 lines and then waits. No agent ran in any app: an agent
  itself takes hundreds of megabytes, the same everywhere, and isn't counted here. Nor is the program in the session.
- **Memory** is the footprint, which Activity Monitor calls "Memory", of *all* processes of an app added up: helpers, GPU, daemons.
  For battle that is the app, its daemon, and one keeper for each session. It is read after 30 seconds of rest.
- **CPU** is the time used in the 60 seconds after that, while nobody does anything.
- Each number is the middle of three runs, with the lowest and the highest below it. The other five apps took turns, from 18:57 to 20:16.
  battle was measured again after them, from 20:26 to 20:40, as it had changed: these are the numbers of commit `158e61a`. An earlier
  build that took turns with the others had 33, 59 and 132 MB, about 1 MB less.
- Orca came last, from 21:53 to 22:40, and took turns with a newer battle (`6feef79`), which has a line of its own in the tables.
- Every app was a fresh copy with settings as they come, in an empty home and a sandbox without network, with its window
  behind the others but believing that it can be seen. 1 MB is 1,048,576 bytes.

## What limits it

- **The terminals aren't all of one size.** battle, Ghostty, iTerm2, Emdash and Orca had about 110×40 characters. T3 Code shows its terminal
  in a drawer below the conversation (87×15), and Parallel Code in one half of its window (54×33). The windows are of about the same height.
  A smaller terminal costs less, so this favors those two.
- **T3 Code isn't made for this.** Its own work is a conversation, which we didn't measure. All of its sessions were terminals below one
  conversation, as it opens another only after a message to an agent.
- **Orca gets lighter when it is left alone, and our 30 seconds don't show that.** With ten sessions it had 1,068 MB after 30 seconds, and
  681 after five minutes, in both of the two runs that we made with such a rest. battle had 138 and 134 then. By its source Orca puts terminals that are out of sight to sleep after 30
  seconds. Of the others only Emdash was measured after five minutes, once: 1,514 MB, no less than before.
- **Orca had a larger window**, 1576×744 points and not about 1194×792, as it shows files at the right of the terminal. In a window of battle's size it had 981 MB with
  ten sessions, once, with terminals of 63×43. Its sessions were tabs of one workspace; a worktree for each, as its agents get, wasn't measured.
- **Orca ran in a closer sandbox than the others.** It couldn't start its terminals by launchd as it does otherwise, and started them itself. Its
  icon in the menu bar, a small app of its own, didn't run and is missing from the sum. Its first screens were skipped: with them it takes more.
- **What scrolls out is kept differently.** Each app kept as much as it does by default. battle keeps 10,000 lines, and holds them twice, in the
  app and in the daemon; iTerm2 keeps 1,000, and Orca 5,000 by its source, which favors them.
- Ghostty starts a `login` for each session that belongs to root, and couldn't be read. About 1 to 2 MB each are missing from its sum.
- Without a network, an app may try again and again to reach its servers. That may add to the CPU of some.
- Other work was going on on the machine; the load was between 2 and 10, on 14 cores, and up to 16 while Orca was measured. Memory hardly depends on it. CPU does, and so its numbers
  are only good for the order of magnitude.
- This is one Mac on one day, with an app that has just been started. After a day of work all of them will be larger, and we haven't measured
  by how much.
- We didn't measure how long an app takes to start, as other work on the machine would have decided that.

## Memory

In MB, all processes together.

| | Empty | 1 session | 10 sessions |
|---|---:|---:|---:|
| battle | **34**<br>34 | **61**<br>61 | **133**<br>133–134 |
| battle, beside Orca | **34**<br>34 | **60**<br>60–61 | **135**<br>134–136 |
| iTerm2 | – | **249**<br>248–271 | **304**<br>279–305 |
| Ghostty | – | **79**<br>79 | **542**<br>541–546 |
| T3 Code | **424**<br>423–424 | **654**<br>653–658 | **688**<br>686–698 |
| Parallel Code | **236**<br>233–256 | **656**<br>654–671 | **919**<br>906–925 |
| Orca, after 30 seconds | **535**<br>528–538 | **666**<br>651–669 | **1,068**<br>1,040–1,101 |
| Orca, after 5 minutes (two runs) | | | **681**<br>681 |
| Emdash | **1,087**<br>1,085–1,088 | **1,174**<br>1,170–1,176 | **1,457**<br>1,456–1,461 |

An empty Ghostty or iTerm2 has no window, so there is nothing to compare. Processes with 10 sessions: battle 12, iTerm2 3, Ghostty 1, T3 Code 6, Parallel Code 4, Orca 10, Emdash 20.

- With one session, battle (61) and Ghostty (79) aren't far apart. What differs is what each further one adds: about 8 MB in battle,
  51 in Ghostty, 29 in Parallel Code, 31 in Emdash, 45 in Orca before it has put them to sleep. In iTerm2 it is 6, with a tenth of the lines kept, and in T3 Code 4. Those two add
  less than battle does; they start from more.
- With ten sessions, battle's highest run against the lowest of each other app: iTerm2 has 2.0 times as much, Ghostty 3.9, T3 Code 5.0,
  Parallel Code 6.6, Emdash 10.7, and Orca 7.6, or 4.9 after five minutes. (battle's highest is that of the newer build, and for the five minutes the 138 from then. Rounded down. No agents are counted, and what each app does isn't the same.)
- Emdash, T3 Code and Orca have much of their weight before the first session does anything. In Parallel Code it comes with the first one.

## CPU at rest

In seconds of one core, for a minute in which nobody does anything. The three runs differ by up to four times, so read these as rough.

| | Empty | 1 session | 10 sessions |
|---|---:|---:|---:|
| battle | **0.04**<br>0.03–0.04 | **0.10**<br>0.09–0.13 | **0.11**<br>0.10–0.16 |
| battle, beside Orca | **0.03**<br>0.03–0.12 | **0.09**<br>0.09–0.12 | **0.11**<br>0.10–0.14 |
| iTerm2 | – | **0.32**<br>0.23–0.32 | **0.90**<br>0.37–0.98 |
| Ghostty | – | **0.001**<br>0.001–0.002 | **0.001**<br>0.001 |
| T3 Code | **0.21**<br>0.20–0.46 | **1.59**<br>0.84–1.80 | **0.97**<br>0.75–1.74 |
| Parallel Code | **0.64**<br>0.53–0.87 | **2.29**<br>1.98–2.58 | **2.36**<br>2.04–2.39 |
| Orca | **0.13**<br>0.12–0.16 | **0.29**<br>0.26–0.32 | **0.82**<br>0.81–0.93 |
| Emdash | **0.13**<br>0.12–0.23 | **0.30**<br>0.22–0.52 | **0.53**<br>0.37–1.37 |

- **Ghostty does next to nothing at rest, and battle doesn't come near it.** battle looks at the machine every few seconds, for its list and
  to see whether a program that says nothing about itself is still at work.
- After Ghostty, the middle of battle's runs is the lowest here. But they weren't taken at the same time as the others, and the build before
  this one, which was, had one run of 0.30 with one session, above single runs of iTerm2 and Emdash. And all of this is small: a second in a minute is under two percent of one core.
- Parallel Code shows a turning sign for each task that it takes to be at work, and ours look like that to it for a while. With a real
  agent that waits for you it may use less.

## Size

In MB. "On disk" is what `du` says of the app.

| | On disk | Download | Built for |
|---|---:|---:|---|
| battle 0.3.5 | **8.7** | 3.5 (dmg) | Apple silicon |
| Ghostty 1.4.0 | **67** | 33 (dmg) | Apple silicon and Intel |
| iTerm2 3.7.10 | **283** | 77 (zip) | Apple silicon and Intel |
| T3 Code (Beta) 0.1.17 | **591** | 229 (zip) | Apple silicon |
| Emdash 1.2.22 | **627** | 189 (dmg) | Apple silicon |
| Orca 1.4.319 | **805** | 319 (dmg) | Apple silicon |
| Parallel Code 7.0.0 | **823** | 303 (zip) | Apple silicon and Intel |

An app for both kinds of Mac has its programs twice. With the Apple half alone, Ghostty would be about 41 MB, iTerm2 179, and Parallel Code
597. battle's size is that of the release of 2026-12-25; the memory above was measured with a build of 2026-12-23. What it weighs now is in [SIZE.md](SIZE.md).

## The engine alone

What takes the bytes of a program and keeps the screen is [yeoul](https://github.com/midagedev/yeoul). Its README compares it with the engines of
Ghostty (libghostty-vt 1.1.0) and Alacritty (alacritty_terminal 0.26.0), but as `rustc` builds it. In battle it is built by Rattle, and that
is slower. So here is the same comparison with the engine as battle has it, on this Mac, on 2026-12-23. MiB per second, higher is better:
the middle of nine runs that took turns, with the lowest and the highest.

| Input | battle's engine | Alacritty's | Ghostty's | yeoul built by rustc |
|---|---:|---:|---:|---:|
| Plain ASCII | 441<br>435–456 | 178<br>169–180 | **1,251**<br>1,234–1,262 | 987 |
| Colours | 152<br>149–153 | 200<br>190–202 | **277**<br>275–283 | 367 |
| Full-screen redraws | 344<br>338–348 | 239<br>235–242 | **882**<br>874–892 | 1,127 |
| Chinese and Japanese | 394<br>380–400 | 237<br>187–241 | **938**<br>865–946 | 960 |
| Korean | 338<br>309–340 | 182<br>174–184 | **427**<br>416–434 | 669 |
| Emoji | 211<br>204–216 | 156<br>140–157 | **333**<br>316–339 | 495 |
| Scrolling | 39<br>36–40 | 97<br>65–98 | **120**<br>108–120 | 97 |
| Compiler output | 234<br>224–240 | 145<br>122–154 | **447**<br>411–453 | 562 |
| A diff | 297<br>285–299 | 151<br>108–156 | **582**<br>555–588 | 615 |

- **Ghostty's engine is faster than battle's on every one of the nine**, by 1.3 to 3.1 times. Alacritty's is faster on two, colours and scrolling, and slower on
  seven. We don't say that battle's engine is fast.
- Even the slowest of these, 39 MiB in a second, is far more than an agent writes. Of 100 MB written at once, battle has shown the end after 1.6 to
  1.9 seconds, all of the app included (`tools/measure.sh`).
- What battle's engine is good at is memory. For 10,000 rows of typical text it takes **1.2** MiB, Alacritty's 32.0, and Ghostty's 10.2, or 1.7 when its
  host asks it to compress them. For rows filled with full-width characters: 2.6, 32.0, and 10.2 or **1.7**. Built by `rustc` yeoul takes 0.95 and 2.2.
- 120×40 characters, 10,000 rows kept, nothing drawn, 64 KiB at a time. The inputs are those of yeoul's `versus/`, which we wrote and had in
  view while we made yeoul faster. The other two were built for this processor with their fastest settings (`-Dcpu=native`, `target-cpu=native`), battle's
  as in the app (`OPT=1`), with yeoul `aff88db`. Memory is by how much the footprint of the process grew. The load was 6 to 7.

## What we left out, and why

- **Conductor**: its [terms](https://www.conductor.build/terms) (2.3) don't allow use for competitive analysis. Not downloaded.
- **cmux**: its [terms](https://cmux.com/terms-of-service) don't allow access in order to build a similar or competitive product. Not
  downloaded.
- **Rex**: its terms don't allow use for a competing product. Not installed.
- **Superset**: needs an account for nearly everything, and its [terms](https://superset.sh/terms) don't allow automated use. Not
  downloaded.
