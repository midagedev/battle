#!/bin/bash
# test.sh [WORD...]: runs the library's tests, each in a process of its own; only those with one of the words in the name, if given.
# Without a word, on a branch other than main: those of the files that differ from main. ALL=1 runs all, for merging and releases.
# JOBS (4) of them run at a time, each lot with a folder of its own.
set -euo pipefail
# After what the person does on this Mac, however many of these run.
renice -n 10 -p $$ > /dev/null 2>&1 || true
here=$(cd "$(dirname "$0")/.." && pwd)
words=("$@")
branch=$(git -C "$here" branch --show-current 2> /dev/null || true)
if [ $# = 0 ] && [ -z "${ALL:-}" ] && [ -n "$branch" ] && [ "$branch" != main ] && base=$(git -C "$here" merge-base main HEAD 2> /dev/null); then
  while read -r file; do
    case $file in src/main.rt | src/lib.rt) ;; src/*.rt) file=${file#src/} file=${file%.rt} file=${file%/tests}; words+=("::${file//\//::}::") ;; esac
  done < <(cd "$here"; { git diff --name-only "$base"; git ls-files --others --exclude-standard; } | sort -u)
  # What is said in one language only shows up here, whichever file it is in.
  words+=("::words::")
  echo "test.sh: the tests of what differs from main: ${words[*]}. ALL=1 runs all" >&2
fi
# All of them at once, from several checkouts, take longer than one after the other, and tests that wait for something fail.
if [ ${#words[@]} = 0 ] && [ -z "${BATTLE_TURN:-}" ] && [ -x /usr/bin/lockf ]; then
  echo "test.sh: one full run at a time; this one begins when the others are through" >&2
  ALL=1 BATTLE_TURN=1 exec /usr/bin/lockf -k "/tmp/battle-tests.$(id -u)" bash "$here/tools/test.sh"
fi
TEST=1 bash "$here/tools/build.sh" "$here/out/tests"
top=$(mktemp -d /tmp/ba-test.XXXXXX)
trap 'rm -rf "$top"' EXIT
jobs=${JOBS:-4}
wanted() { # wanted NAME
  [ ${#words[@]} != 0 ] || return 0
  local word
  for word in "${words[@]}"; do case $1 in *"$word"*) return 0 ;; esac; done
  return 1
}
lot() {
  # Not the person's own, which a session of battle has in its environment.
  export TARAE_HOME=$top/$1 BATTLE_HOME=$top/$1/settings
  mkdir "$TARAE_HOME"
  local passed=0 failed=0 at=0 id name expected status said
  while read -r id name expected _; do
    wanted "$name" || continue
    at=$((at + 1))
    [ $((at % jobs)) = "$1" ] || continue
    status=0
    { said=$("$here/out/tests" "$id" 2>&1 < /dev/null); } 2> /dev/null || status=$?
    # The program exits with 50 after a test that returned.
    case $expected:$status in
      ignored:*) echo "ignored $name" ;;
      :50 | panics:132) passed=$((passed + 1)) ;;
      *) failed=$((failed + 1)); echo "FAILED  $name (status $status)"; echo "$said" ;;
    esac
  done < "$here/out/build-test/tests.txt"
  echo "$passed $failed" > "$top/$1.sum"
}
for ((n = 0; n < jobs; n++)); do lot "$n" > "$top/$n.out" & done
wait
passed=0 failed=0
for ((n = 0; n < jobs; n++)); do
  cat "$top/$n.out"
  # A lot that broke off has no sum, and that ends this with an error.
  read -r p f < "$top/$n.sum"
  passed=$((passed + p)) failed=$((failed + f))
done
echo "$passed passed, $failed failed"
[ $failed = 0 ] && [ $passed -gt 0 ]
