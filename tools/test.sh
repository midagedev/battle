#!/bin/bash
# test.sh [WORD...]: runs the library's tests, each in a process of its own; only those with one of the words in the name, if given.
# Without a word, on a branch other than main: those that what differs from main can touch, as tools/affected.py finds them.
# ALL=1 runs all, for merging and releases, and so do main and CI.
# OPT=1 runs them in the optimized build, as tools/build.sh makes it for the app.
# EACH=1 says each one that passes, at once.
# JOBS (8) of them run at a time, each with a folder of its own: what one leaves there, the next would take for its own.
set -euo pipefail
# After what the person does on this Mac, however many of these run.
renice -n 10 -p $$ > /dev/null 2>&1 || true
here=$(cd "$(dirname "$0")/.." && pwd)
words=("$@")
texts() {
  # The texts and their translations: a second, and it says more than a test would.
  /usr/bin/python3 -I "$here/tools/words.py" check
  # Whether Windows and Linux have the names that the files they share ask for, as nothing here compiles those: another second.
  /usr/bin/python3 -I "$here/tools/names.py"
}
branch=$(git -C "$here" branch --show-current 2> /dev/null || true)
picked=
if [ $# = 0 ] && [ -z "${ALL:-}${CI:-}" ] && [ -n "$branch" ] && [ "$branch" != main ]; then
  # Without an answer it is all.
  picked=$(python3 -I "$here/tools/affected.py" --unit) || picked=all
  case $picked in
    all) picked= ;;
    "") echo "test.sh: nothing that a test could notice differs from main. ALL=1 runs all" >&2; texts; exit ;;
    *) echo "test.sh: the $(($(wc -l <<< "$picked"))) tests that what differs from main can touch (tools/affected.py says why). ALL=1 runs all" >&2 ;;
  esac
fi
# All of them at once, from several checkouts, take longer than one after the other, and tests that wait for something fail.
if [ ${#words[@]} = 0 ] && [ -z "$picked" ] && [ -z "${BATTLE_TURN:-}" ] && [ -x /usr/bin/lockf ]; then
  echo "test.sh: one full run at a time; this one begins when the others are through" >&2
  ALL=1 BATTLE_TURN=1 exec /usr/bin/lockf -k "/tmp/battle-tests.$(id -u)" bash "$here/tools/test.sh"
fi
texts
# The files of the phone's page without what nobody reads there.
/usr/bin/python3 -I "$here/tools/test_pack.py"
opt=${OPT:-}
[ "$opt" != 0 ] || opt=
work=$here/out/build-test${opt:+-opt}
TEST=1 WORK=$work bash "$here/tools/build.sh" "$here/out/tests"
# Whether what the pass made smaller is still the same program. With a compiler that the pass doesn't know, it did nothing.
if [ -n "$opt" ] && [ "${SHRINK:-}" != 0 ] && [ ${#words[@]} = 0 ] &&
  /usr/bin/python3 -I "$here/tools/shrink.py" knows "$work/battle_main.rto" 2> /dev/null; then
  /usr/bin/python3 -I "$here/tools/test_shrink.py"
  /usr/bin/python3 -I "$here/tools/test_shrink.py" "$work"
fi
top=$(mktemp -d /tmp/ba-test.XXXXXX)
trap 'rm -rf "$top"' EXIT
jobs=${JOBS:-8}
picked=${picked:+ ${picked//$'\n'/ } }
wanted() { # wanted NAME
  if [ -n "$picked" ]; then case $picked in *" $1 "*) return 0 ;; esac; return 1; fi
  [ ${#words[@]} != 0 ] || return 0
  local word
  for word in "${words[@]}"; do case $1 in *"$word"*) return 0 ;; esac; done
  return 1
}
lot() {
  local passed=0 failed=0 at=0 id name expected status said began
  while read -r id name expected _; do
    # Whoever is free takes the next one: the file can be made only once.
    { set -C; : > "$top/took.$id"; } 2> /dev/null || { set +C; continue; }
    set +C
    status=0 began=$SECONDS
    # Not the person's own, which a session of battle has in its environment. Short, as a socket's path has to be.
    at=$((at + 1))
    export TARAE_HOME=$top/$1.$at BATTLE_HOME=$top/$1.$at/settings
    mkdir -p "$TARAE_HOME"
    { said=$("$here/out/tests" "$id" 2>&1 < /dev/null); } 2> /dev/null || status=$?
    # The program exits with 50 after a test that returned.
    case $expected:$status in
      ignored:*) echo "ignored $name" ;;
      :50 | panics:132) passed=$((passed + 1)); [ -z "${EACH:-}" ] || echo "ok      $name" >&2 ;;
      *) failed=$((failed + 1)); echo "FAILED  $name (status $status)"; echo "$said" ;;
    esac
    [ $((SECONDS - began)) -lt 2 ] || echo "$name" >> "$top/slow"
  done < "$top/tests.txt"
  echo "$passed $failed" > "$top/$1.sum"
}
# Those that took long the last time go first, or the end waits for one of them.
slow=$work/slow.txt
touch "$slow"
while read -r id name expected; do ! wanted "$name" || echo "$id $name $expected"; done < "$work/tests.txt" > "$top/all.txt"
for first in 1 0; do awk -v first=$first -v file="$slow" 'BEGIN { while ((getline name < file) > 0) slow[name] } ($2 in slow) == first' "$top/all.txt"; done > "$top/tests.txt"
for ((n = 0; n < jobs; n++)); do lot "$n" > "$top/$n.out" & done
wait
passed=0 failed=0
for ((n = 0; n < jobs; n++)); do
  cat "$top/$n.out"
  # A lot that broke off has no sum, and that ends this with an error.
  read -r p f < "$top/$n.sum"
  passed=$((passed + p)) failed=$((failed + f))
done
if [ -s "$top/slow" ]; then sort -u "$top/slow" "$slow" -o "$slow"; fi
echo "$passed passed, $failed failed"
# A run for some words says it too, but only the others fail by it, as one is in the middle of a change then.
bash "$here/tools/prove.sh" fresh || [ ${#words[@]} != 0 ]
[ $failed = 0 ] && [ $passed -gt 0 ]
