#!/bin/bash
# drive.sh NAME [ARGUMENT]...: builds examples/NAME.rt and runs it with sessions and settings of its own, for a minute at
# most (SECONDS_MAX). Whatever it started is ended afterwards. The user's sessions, clipboard and focus are not touched.
# Without an ARGUMENT, which is where most of them put their pictures, those go to out/pictures/NAME.
# drive.sh --affected [--list] [BASE]: those that are near to what differs from main (or BASE), one after the other, a line for each. What
# they said is in out/drives. --list only names them. ALL=1 takes all that check something, for after a merge: half an hour.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
affected() {
  local list= name said status seconds bad=0 every=
  if [ "${1:-}" = --list ]; then list=1; shift; fi
  [ -z "${ALL:-}" ] || every=--every
  if [ -n "$list" ] && [ -z "$every" ]; then exec python3 -I "$here/tools/affected.py" "$@"; fi
  local names
  names=$(python3 -I "$here/tools/affected.py" --drives $every "$@")
  if [ -n "$list" ]; then echo "$names"; return; fi
  if [ -z "$names" ]; then
    [ -z "$every" ] || { echo "drive.sh: ALL=1, and no drive was found" >&2; return 1; }
    echo "no drive is near to what differs"; return
  fi
  mkdir -p "$here/out/drives"
  while read -r name; do
    if [ "$name" = all ]; then
      [ -n "$every" ] || echo "NOT ALL: this change can touch any of them, and only the near ones run here. ALL=1 runs all"
      continue
    fi
    said=$here/out/drives/${name// /-}.txt status=0
    seconds=${SECONDS_MAX:-$(sed -n 's/^\/\/!.*SECONDS_MAX=\([0-9]*\).*/\1/p' "$here/examples/${name%% *}.rt" | head -1)}
    # Without quotes, as `phone_page term` is a name and an argument.
    SECONDS_MAX=${seconds:-120} bash "$here/tools/drive.sh" $name > "$said" 2>&1 < /dev/null || status=$?
    printf '%-18s %3s ok' "$name" "$(grep -cE '^ *ok\b' "$said" || true)"
    if [ $status = 0 ]; then echo; else
      bad=$((bad + 1))
      echo ", FAILED (status $status), $said"
      grep -E '^ *(WRONG|FAILED|FAIL|wrong|failed)\b' "$said" | head -5 | sed 's/^ */    /' || true
    fi
  done <<< "$names"
  [ $bad = 0 ]
}
if [ "${1:-}" = --affected ]; then
  shift
  # One such run at a time on this Mac: two drives at once make each other wait too long.
  if [ "${1:-}" != --list ] && [ -z "${BATTLE_TURN:-}" ] && [ -x /usr/bin/lockf ]; then
    lock=/tmp/battle-drives.$(id -u)
    /usr/bin/lockf -k -s -t 0 "$lock" true || echo "drive.sh: another run of drives is on; this one begins when it is through" >&2
    BATTLE_TURN=1 exec /usr/bin/lockf -k "$lock" bash "$here/tools/drive.sh" --affected "$@"
  fi
  affected "$@"
  exit
fi
# The same drive more than once at a time needs a program and a home for each: AS=2 tools/drive.sh phone_page new
source=$1
name=$1${AS:+-$AS}
shift
# Short, as the path of a socket has to stay under 104 bytes, and different for each checkout and program.
TARAE_HOME=/tmp/ba-$(printf %s "$here/$name" | shasum | cut -c1-6)
# Run from a session of battle, it would be taken for a command of that one.
unset TARAE_SESSION
export TARAE_HOME BATTLE_HOME=$TARAE_HOME/settings BATTLE_DRIVEN=1
# Of a whole run only one goes on at a time, so there they share what was compiled, and the library is compiled once and not 70 times.
# Who runs several one after the other in lanes beside each other gives each lane a word: BATTLE_TURN=1 BATTLE_LANE=2.
together=${BATTLE_TURN:+drives${BATTLE_LANE:-}}
MAIN=$here/examples/$source.rt WORK=$here/out/build-${together:-$name} bash "$here/tools/build.sh" "$here/out/$name"
finish() {
  for it in "$TARAE_HOME"/sessions/*/; do
    [ -d "$it" ] && "$here/out/$name" kill "$(basename "$it")" > /dev/null 2>&1
  done
  "$here/out/$name" daemon stop > /dev/null 2>&1
  rm -rf "$TARAE_HOME"
}
trap 'finish || true' EXIT
if [ $# = 0 ]; then
  mkdir -p "$here/out/pictures/$name"
  cd "$here/out/pictures/$name"
fi
perl -e 'alarm shift; exec @ARGV or die' "${SECONDS_MAX:-60}" "$here/out/$name" "$@"
