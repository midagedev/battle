# battle, for coding agents

A native Mac app that runs coding agents in real terminals. The terminal engine is yeoul (`../yeoul`), the sessions are tarae's
(`../tarae`). [CONTRIBUTING.md](CONTRIBUTING.md) says how to build, try and send a change; read it first.

## What doesn't change

- Everything is in Rattle (`.rt`). No Cargo, no `rustc`, no packages. `docs/RATTLE.md` has the traps.
- No web view in the app. AppKit and CoreText are called directly. The page for phones is the one exception: a browser shows it.
- No telemetry and no calls to the network. The one exception is the push to a phone that the person turned on.
- Agents run in their own interface. What a session is doing is what its program reports, never read off its screen.
- `docs/CLAUDE-TERMS.md` comes before any feature: no tokens touched, no limits evaded, no question answered for the person.
- What a person reads is in English and Korean, `tr("English", "한국어")`. A test counts what isn't.
- Composing Korean has to go on working in whatever takes text.
- Small: a feature adds at most 150 KB to the executable. `docs/SIZE.md`.

## Tests

- `tools/test.sh [WORD]` runs the tests in `src`, `tools/drive.sh NAME` an example in `examples/` with the app in the background.
  On a branch both know what your change touches: `tools/test.sh` without a word, and `tools/drive.sh --affected`. `ALL=1` runs all.
- **By hand, always set `TARAE_HOME=/tmp/SHORT` and `BATTLE_HOME=/tmp/SHORT/settings`,** or you touch the sessions that the person
  works in. The path has to be short. End with `out/battle daemon stop`. The scripts do all that.
- Take no focus, and leave the clipboard and the input source of the person alone.
- Don't send prompts to a real agent in a test: it uses up somebody's limits.
- `bash scripts/scan.sh` before a commit.

## The screen

`docs/DESIGN.md` is the rule, `docs/WHY.md` the reasons, both in Korean. Sizes and colors come from `src/theme.rt` only. Look at a
picture of what you changed, light and dark. If you change a rule, change both files in the same commit.
