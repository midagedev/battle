# Contributing

## Contributions made with agents are welcome

Most of this repository was written by coding agents, and yours may be too. Say in the pull request that an agent wrote it,
and what you checked yourself. [`CLAUDE.md`](CLAUDE.md) is what an agent has to know here. Most of the
documents are in Korean; issues, code and pull requests may be in English or Korean.

Start with an [issue](https://github.com/midagedev/battle/issues) if it is large or changes how the app looks. Small fixes need
none.

## Build

You need a Mac with Apple silicon, macOS 26 or 27 (nobody has built it on an older one), and Apple's
command line tools (`xcode-select --install`). There is no Cargo and no package manager.

Three checkouts have to be side by side, and the compiler has a folder of its own, 0.3 GB:

```bash
mkdir battle-work && cd battle-work
git clone https://github.com/midagedev/battle
git clone https://github.com/midagedev/tarae
git clone https://github.com/midagedev/yeoul
battle/.github/compiler.sh ~/.cache/battle-rattle   # loads one release, and refuses it if its hash is another
cd battle
tools/build.sh              # out/battle, half a minute the first time; a second or two after a change
tools/test.sh               # all tests, each in a process of its own; a minute or two. On a branch those that your change can touch
                            # (tools/affected.py), with ALL=1 all of them. A word after it takes only those with it
```

The compiler is a release of [rattle-macos](https://github.com/punnerud/rattle-macos). `.github/compiler.sh` names it, and
GitHub's check uses the same script. `RATTLE_HOME`, `TARAE` and `YEOUL` say so if something is elsewhere.

## Try it

```bash
tools/bundle.sh && open out/battle.app    # "battle dev", with sessions and settings of its own
tools/drive.sh start                      # examples/start.rt: the app in the background, keys and pictures; no focus taken
```

Never start `out/battle` by itself without `TARAE_HOME=/tmp/short BATTLE_HOME=/tmp/short/settings`: it would use the
sessions of the battle that you work in. The scripts take care of that.

## Before you send it

- `ALL=1 tools/test.sh`, `tools/drive.sh --affected` and `bash scripts/scan.sh`, which looks for paths, names and addresses of your machine.
- A fix comes with a test that failed before it.
- A change to the screen comes with pictures, light and dark, and follows [docs/DESIGN.md](docs/DESIGN.md).
- No calls to the network, no telemetry, and no new package. The app is small on purpose: say what a feature adds
  (`OPT=1 tools/bundle.sh`, and [docs/SIZE.md](docs/SIZE.md)).
- What touches accounts, limits or permissions of Claude follows [docs/CLAUDE-TERMS.md](docs/CLAUDE-TERMS.md), ahead of any
  feature.
- What a person reads is English in the code, as whole sentences: `tr!("Closed")`, `say!("{n} waiting", n)`. After a change run
  `tools/words.py sync`. Then fill in the empty lines of `words/ko.txt`, or say in the pull request that you can't.
- A translation is as welcome as code, and needs none: the lines of `words/<language>.txt`, and `tools/words.py check`. For a language that
  isn't there yet, open an issue first.
- Don't copy code whose license doesn't allow it. If something new goes into the app, `resources/third-party.py` has to know.

[docs/RATTLE.md](docs/RATTLE.md) has the traps of the language and of AppKit, which will save you a day.
