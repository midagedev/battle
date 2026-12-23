#!/bin/bash
# test.sh [WORD]: runs the library's tests, each in a process of its own; only those with WORD in the name, if given.
# JOBS (4) of them run at a time, each lot with a folder of its own.
set -euo pipefail
# After what the person does on this Mac, however many of these run.
renice -n 10 -p $$ > /dev/null 2>&1 || true
here=$(cd "$(dirname "$0")/.." && pwd)
TEST=1 bash "$here/tools/build.sh" "$here/out/tests"
top=$(mktemp -d /tmp/ba-test.XXXXXX)
trap 'rm -rf "$top"' EXIT
jobs=${JOBS:-4}
lot() {
  # Not the person's own, which a session of battle has in its environment.
  export TARAE_HOME=$top/$1 BATTLE_HOME=$top/$1/settings
  mkdir "$TARAE_HOME"
  local passed=0 failed=0 at=0 id name expected status said
  while read -r id name expected _; do
    case $name in *"$2"*) ;; *) continue ;; esac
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
for ((n = 0; n < jobs; n++)); do lot "$n" "${1:-}" > "$top/$n.out" & done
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
