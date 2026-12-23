#!/bin/bash
# check.sh TAKES FONTS [draft]: the film's check, and then that it finds what is broken on purpose.
# FACTS, CLAIMS_FILE and PLAYWRIGHT as in check.cjs and render.cjs.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
run() { node "$here/render.cjs" "$1" "$2" "$out" check "${@:3}"; }
run "$@"; good=$?
for it in word small cut count yellow mac number; do
  if run "$1" "$2" draft $it > "$out/said" 2>&1; then echo "NOT FOUND: $it"; good=2; else echo "found: $it ($(grep -v placeholder "$out/said" | head -1))"; fi
done
exit $good
