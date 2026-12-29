#!/bin/bash
# find_speed.sh PROGRAM...: runs builds of examples/find_speed.rt in turn, ROUNDS (3) times each, over this Mac's own conversations.
#   export TARAE=../tarae-windows
#   OPT=1 MAIN=$PWD/examples/find_speed.rt WORK=$PWD/out/build-speed tools/build.sh out/speed
#   examples/find_speed.sh out/speed-before out/speed
# WORDS="one|another" looks for those. Each is ended after SECONDS_MAX (300). Records are only read, and the list of them is copied into a home of its own.
set -euo pipefail
home=/tmp/ba-speed
rm -rf "$home"
mkdir -p "$home/restore"
trap 'rm -rf "$home"' EXIT
cp ~/.tarae/restore/sessions.json "$home/restore/"
unset TARAE_SESSION
IFS='|' read -r -a words <<< "${WORDS:-}"
for ((n = 0; n < ${ROUNDS:-3}; n++)); do
  for it in "$@"; do
    echo "== $(basename "$it")"
    TARAE_HOME=$home BATTLE_HOME=$home/settings BATTLE_DRIVEN=1 perl -e 'alarm shift; exec @ARGV or die' "${SECONDS_MAX:-300}" "$it" ${words[@]+"${words[@]}"}
  done
done
