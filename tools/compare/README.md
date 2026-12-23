# Comparing battle with other apps

`compare.py` starts one app after the other in the same way, opens the same sessions in each, leaves it alone, and writes
down what it costs. What came out is in [docs/COMPARE.md](../../docs/COMPARE.md), and every single run in
[results.jsonl](results.jsonl).

It needs macOS and its command line tools (`xcode-select --install`). The terminal that it runs in needs the permission for
Accessibility, as the native apps are operated by their menus.

## Do it again

```bash
W=/tmp/compare                        # short: the path of a socket has to stay under 104 bytes
mkdir -p $W/apps/{battle,ghostty,iterm2,emdash,parallel,t3,orca}
OPT=1 tools/bundle.sh && cp -Rc out/battle.app $W/apps/battle/
# download the others from the addresses below, and put each .app into its folder; nothing is installed
python3 -I tools/compare/compare.py prepare emdash     # once for each
python3 -I tools/compare/compare.py run emdash 10      # one run with 10 sessions, about two minutes
python3 -I tools/compare/compare.py table
```

Let the apps take turns: all with 10 sessions, then all with 1, then all with 0, and then again. A machine gets busier and
calmer, and this way that hits everyone. `COMPARE_REST` (30) and `COMPARE_IDLE` (60) are the seconds of rest before the memory is
read, and of the time over which the CPU is counted. `try NAME N` keeps an app open until `$W/stop` exists, to look at it.

If an app has changed since the version below, its steps may no longer fit; they are at the end of `compare.py`, a few lines for
each app. A run that can't open all of its sessions fails, and leaves no line.

## What was measured

| | Version | From | SHA-256 of the download | License |
|---|---|---|---|---|
| battle | 0.1.0, `158e61a`; beside Orca `6feef79` | `OPT=1 tools/bundle.sh` | | |
| Ghostty | 1.4.0 | <https://release.files.ghostty.org/1.4.0/Ghostty.dmg> | `3a02075dbd24318d778426af41dee5507d53ecc4578ede96912ec9ce6d18d3e8` | MIT |
| iTerm2 | 3.7.10 | <https://iterm2.com/downloads/stable/iTerm2-3_7_10.zip> | `c8ae3e6712316bc23f94504bcbef99ee05c77b67badc695a4a5870d9539bbe08` | GPL |
| Emdash | 1.2.22 | <https://github.com/generalaction/emdash/releases/download/v1.2.22/emdash-arm64.dmg> | `e8efa8ced3eb766ff6366ed912eef3b457e665677ff7b6dedc542c7783db075e` | Apache-2.0 |
| Parallel Code | 7.0.0 | <https://github.com/johannesjo/parallel-code/releases/download/v7.0.0/Parallel-Code-7.0.0-universal-mac.zip> | `53993ea2f6adac1998dda25d33416e89c4e371bc9245127b4a440e30d77e593b` | MIT |
| T3 Code (Beta) | 0.1.17 | <https://github.com/pingdotgg/t3code/releases/download/v0.1.17/T3-Code-0.1.17-arm64.zip> | `2cf1599e22c948f8c1a75cb3776fbb6b9f08c648ab62803cba1afc6e503e80b1` | MIT |
| Orca | 1.4.319 | <https://github.com/stablyai/orca/releases/download/v1.4.319/orca-macos-arm64.dmg> | `5c862df589ff2016fb240ac3b2881147f84a827a367b2417387cbb8985a5b9b4` | MIT |

The copy of Orca was made from an installed one of this version, not from the download. The sums of the last four are those that GitHub has for the files. For Ghostty and iTerm2 no published sum was looked up.

Read the terms of an app before you add it. Some don't allow what is done here; docs/COMPARE.md has those that were left out.

## How an app is started

- **A copy with another name.** Its bundle identifier becomes `compare.<name>` and it is signed anew, without an identity.
  So it isn't the app that you may have installed and open, and has none of its settings. It also gets no icon in the Dock.
- **An empty home** in `$W/h/<name>`, and an environment with nothing in it but that. macOS keeps an app's preferences in the
  real home all the same, as `compare.<name>.plist`; they are deleted before and after.
- **`sandbox-exec`**: no reading or writing in the real home, no keychain, no clipboard, no network but this machine, no
  notifications, no opening of other apps, and none of the agents that you have installed.
- **`quiet.dylib`** (from `quiet.c`) in its first process: it can't come to the front, its windows open behind all others with
  the size that `compare.py` asks for, and it believes that they can be seen, as otherwise most apps stop drawing. If it does come
  to the front, it is ended.

### Orca

Its copy must not come near an Orca that is in use on the same Mac. An empty home isn't enough: Orca starts its
terminals as a service of launchd, which runs outside of any sandbox, and opens a port (6768) that others on the network can reach.
Its copy therefore gets more rules (`Orca.rules` in `compare.py`): it writes in its own folder and nowhere else, reaches no socket and no
port but its own, can't signal a process outside of its sandbox, and launchd takes no service from it. Then Orca starts its terminals
itself, which it has as a way out. The apps inside of its bundle get other names too, as one of them has the name of the real Orca.

```bash
python3 -I tools/compare/compare.py check orca         # before it is started for the first time
```

`check` starts nothing of Orca. It tries, with `ls`, `touch`, `nc`, `kill`, and `launchctl`, what the sandbox has to refuse, against things made
for that, and fails if anything is let through. In each run, before and after the minute for the CPU, `lsof` is asked what all of
the copy's processes have open. If that is anything outside of its folder and the system, or a port that isn't only for this machine,
the run ends and leaves no line.

The command is this for all of them; only the Electron apps have the last line:

```bash
sandbox-exec -p PROFILE env -i HOME=$W/h/NAME CFFIXED_USER_HOME=$W/h/NAME ZDOTDIR=$W/h/NAME PATH=… \
  DYLD_INSERT_LIBRARIES=$W/quiet.dylib COMPARE_FRAME=60,60,WIDTH,HEIGHT … $W/run/NAME.app/Contents/MacOS/… \
  --no-sandbox --lang=en-US --remote-debugging-port=PORT
```

`--no-sandbox` turns off Chromium's own sandbox, which can't be started inside of another one. The port is what the steps are
sent through.

## What runs in a session

`job.pl`, the same in every app: 10,000 lines of 20 to 110 characters, one in four with color, and then nothing more. No agent is
started and nothing is sent to one. The job and the shell around it aren't counted.

- battle: `battle run -- /bin/zsh`, whose settings start the job. A press on the session in the list opens it.
- Ghostty, iTerm2: the job is what the profile starts; a new tab for each session.
- Emdash: only starts agents that it knows. The job is in its `PATH` under the name of one, and each session is a new task.
- Parallel Code: the job is an agent of one's own in its settings. Each session is a new task; the view shows one at a time.
- Orca: "Set up later" on its first screen, and its tour of three steps is skipped, as something moves in that all the time. It opens a terminal by itself, and
  that is the first session; for the empty app it is closed. Each further session is a new terminal in a tab of
  the same workspace. With agents Orca is meant to have a worktree for each, which wasn't measured.
- T3 Code: its own work is a conversation, and its terminal is a drawer below that. All sessions are terminals of one drawer.

## What is in results.jsonl and more.jsonl

`more.jsonl` has the single runs that aren't in the tables of docs/COMPARE.md, with two words more: `rest`, the seconds of rest before the memory was read,
and `why`. Those with 300 are the runs after five minutes: two of Orca, two of battle, one of Emdash. The others are the three apps measured
again (below), and Orca once in a window of the size of battle's.

The runs of battle are of a build that was made after the other apps had been measured, an hour or less later on the same evening, so it
didn't take turns with them. The runs that did, of `307a12e`, are in this file's history: 132, 59 and 33 MB.

`mb`: the footprints of all processes after the rest, added up, in units of 2^20 bytes. `mb_later`: the same after the time for the
CPU. `cpu_ms_per_min`, `wakes_per_min`: over that time, with children that ended in it. `kinds`: the footprint of each process.
`not_ours`: processes that couldn't be read, as they belong to root or were ending. `terminals`: columns and rows of each session.
`load`: the load of the machine before and after.

The nine lines of Orca, and the last nine of battle, are from later that evening, when these two took turns. Before that `quiet.c` was corrected: it told an
app that asks macOS whether its window can be seen `2`, where macOS says `8194`. Electron compares the whole number and took the window for a
hidden one, and Orca then didn't send its terminals what the job printed. The other Electron apps were measured with the old answer. So they were measured again with ten sessions,
twice each, and it made no difference: Emdash 1,448 and 1,445 MB, Parallel Code 909 and 904, T3 Code 688 and 678.

In the first third of the runs, hidden tabs of Ghostty were told that they can be seen, which `quiet.c` no longer does. It made no difference:
541 MB with ten sessions then, 542 and 546 after.
