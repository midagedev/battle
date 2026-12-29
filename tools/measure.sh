#!/bin/bash
# measure.sh            what battle costs: size, memory, time, and what it does while nothing happens. Takes two minutes
#                       after the build. Ends with 1 if something is above its limit; docs/SIZE.md says what each one is
# measure.sh parts      which modules and crates the executable is made of
# measure.sh others     the size and memory of other terminals that are here and running. It only looks at them
#   DETAIL=FOLDER       leaves there what footprint, heap and vmmap say about the processes
#   IDLE=SECONDS        how long to watch while nothing happens (default: 60)
#
# Always the optimized build. The sessions and settings are its own, and the window takes no focus.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)

# name, limit, unit. What is measured has to stay at or below the limit.
limits='
size.app              10.0 MB
size.executable       9.7  MB
memory.app.empty      36   MB
memory.app.1          70   MB
memory.app.10         95   MB
memory.app.closed     75   MB
memory.app.drawing    125  MB
memory.app.flood      150  MB
memory.flood.app      12   MB
memory.daemon.0       2.8  MB
memory.daemon.1       9    MB
memory.daemon.10      55   MB
memory.daemon.closed  8    MB
memory.flood.daemon   12   MB
memory.keeper         2.8  MB
memory.keeper.full    4.5  MB
memory.keepers.10     26   MB
memory.all.10         170  MB
memory.phone          3.5  MB
memory.cli            2    MB
time.start            900  ms
time.switch           8    ms
time.key              4    ms
time.flood            6    s
time.cli              12   ms
idle.cpu.app          150  ms/min
idle.wakes.app        200  /min
idle.cpu.daemon       300  ms/min
idle.wakes.daemon     200  /min
idle.cpu.keepers      5    ms/min
idle.wakes.keepers    30   /min
'

case ${1:-} in
  '') ;;
  parts | others) ;;
  *) echo "measure.sh: what is $1?" >&2; exit 64 ;;
esac

if [ "${1:-}" = others ]; then
  exec /usr/bin/python3 -I - <<'PY'
import ctypes, os, subprocess
libc = ctypes.CDLL(None)
def footprint(pid):  # as Activity Monitor has it
    info = (ctypes.c_uint64 * 64)()
    return info[9] / 2**20 if libc.proc_pid_rusage(pid, 4, info) == 0 else 0
running = [line.split(None, 1) for line in subprocess.run(["ps", "axo", "pid=,comm="], capture_output=True, text=True).stdout.splitlines()]
for name, mark in ("Orca", "Orca"), ("iTerm", "iTerm"), ("Ghostty", "Ghostty"):
    app = f"/Applications/{name}.app"
    if not os.path.isdir(app): continue
    size = int(subprocess.run(["du", "-sk", app], capture_output=True, text=True).stdout.split()[0]) / 1024
    # Orca's helpers and the programs that keep its sessions, but not what runs in them.
    own = [int(pid) for pid, path in running if f"/{mark}.app/" in path or (name == "Orca" and "/orca/daemon-host/" in path)]
    memory = f"{sum(map(footprint, own)):.0f} MB in {len(own)} processes" if own else "not running"
    print(f"{name}: {size:.0f} MB, {memory}")
PY
fi

work=$here/out/build-measure-opt
OPT=1 bash "$here/tools/bundle.sh" > /dev/null 2>&1 || { OPT=1 bash "$here/tools/bundle.sh"; exit 1; }
app=$here/out/battle.app
battle=$app/Contents/MacOS/battle

if [ "${1:-}" = parts ]; then
  # bundle.sh takes the names out, so from a file of its own. Everything below battle's main is cached.
  OPT=1 WORK=$here/out/build-battle-opt bash "$here/tools/build.sh" "$here/out/battle-names"
  size -m "$battle" | grep -v zerofill | grep Section | sort -k3 -rn | awk '{ printf "%8.1f KB  %s\n", $3 / 1024, $2 }' | head -8
  # To the next name is how large it is.
  nm -n "$here/out/battle-names" | grep -v ' U ' | /usr/bin/python3 -I -c '
import collections, re, sys
rows = [(int(l[:16], 16), l[17], l[19:].strip()) for l in sys.stdin if re.match(r"[0-9a-f]{16} ", l)]
parts, crates = collections.Counter(), collections.Counter()
for (at, kind, name), (after, _, _) in zip(rows, rows[1:]):
    if kind in "bBdD" or after - at > 1 << 20: continue
    path = name.split("::")
    crate = path[0] if len(path) > 1 else "(runtime and tables)"
    parts["::".join(path[:2]) if len(path) > 2 else crate] += after - at
    crates[crate] += after - at
for title, all, most in ("crates", crates, 12), ("modules", parts, 20):
    print(title)
    for name, size in all.most_common(most): print(f"{size / 1024:8.1f} KB  {name}")'
  exit 0
fi

OPT=1 MAIN=$here/examples/measure.rt WORK=$work bash "$here/tools/build.sh" "$here/out/measure"
# Short, as the path of a socket has to stay under 104 bytes.
TARAE_HOME=/tmp/bm-$(printf %s "$here" | shasum | cut -c1-6)
export TARAE_HOME BATTLE_HOME=$TARAE_HOME/settings BATTLE_DRIVEN=1
mkdir -p "$BATTLE_HOME"
got=$TARAE_HOME/got
finish() {
  [ -z "${awake:-}" ] || kill "${awake[@]}" 2> /dev/null || true
  [ -z "${phone:-}" ] || { kill "$phone"; wait "$phone"; } 2> /dev/null
  for it in "$TARAE_HOME"/sessions/*/; do
    [ -d "$it" ] && "$battle" kill "$(basename "$it")" > /dev/null 2>&1
  done
  "$battle" daemon stop > /dev/null 2>&1
  rm -rf "$TARAE_HOME"
}
trap 'finish || true' EXIT
middle() { sort -n | awk '{ all[NR] = $1 } END { print all[int((NR + 1) / 2)] }'; }
say() { printf '%s %s\n' "$1" "$2" >> "$got"; }

say size.app "$(du -sk "$app" | awk '{ printf "%.2f", $1 / 1024 }')"
say size.executable "$(stat -f %z "$battle" | awk '{ printf "%.2f", $1 / 1048576 }')"
good=1
# On a Mac with nothing else to do the processor runs slowly, and then all of it takes three times as long. Two that count keep it awake.
awake=()
for _ in 1 2; do perl -e 'alarm 200; 1 while 1' & awake+=($!); done
perl -e 'alarm 180; exec @ARGV or die' "$here/out/measure" >> "$got" || good=
kill "${awake[@]}"; wait "${awake[@]}" 2> /dev/null || true
"$here/out/measure" daemon stop > /dev/null 2>&1 || true

# With one session and a daemon that is there, as when the app is opened again.
"$battle" run -- /bin/sh -c 'echo hello; sleep 1000' > /dev/null
say time.start "$(for _ in 1 2 3 4 5; do "$here/out/measure" start | awk '{ print $2 }'; done | middle)"
say memory.cli "$(for _ in 1 2 3; do /usr/bin/time -l "$battle" ls 2>&1 > /dev/null | awk '/peak memory/ { printf "%.2f\n", $1 / 1048576 }'; done | middle)"
say time.cli "$(/usr/bin/python3 -I -c '
import subprocess, sys, time
all = []
for _ in range(40):
    began = time.perf_counter()
    subprocess.run([sys.argv[1], "ls"], stdout=subprocess.DEVNULL)
    all.append((time.perf_counter() - began) * 1000)
print(round(sorted(all)[20], 1))' "$battle")"
"$battle" phone --port 17317 --host localhost > /dev/null 2>&1 &
phone=$!
sleep 2
say memory.phone "$(footprint "$phone" | awk '/phys_footprint:/ { printf "%.2f", ($3 == "MB") ? $2 : $2 / 1024 }')"

echo "$limits" | awk -v got="$got" '
  BEGIN { while ((getline line < got) > 0) { split(line, it, " "); has[it[1]] = it[2] } }
  NF == 3 {
    bad = !($1 in has) || has[$1] !~ /^-?[0-9.]+$/ || has[$1] > $2
    printf "%s %-22s %9s  of %6s %s\n", bad ? "OVER" : "    ", $1, ($1 in has) ? has[$1] : "none", $2, $3
    failed += bad
  }
  END { exit failed > 0 }' || good=
[ -n "$good" ] || { echo "measure.sh: above a limit, or something did not work" >&2; exit 1; }
