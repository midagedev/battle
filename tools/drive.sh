#!/bin/bash
# drive.sh NAME [ARGUMENT]...: builds examples/NAME.rt and runs it with sessions and settings of its own, for a minute at
# most (SECONDS_MAX). Whatever it started is ended afterwards. The user's sessions, clipboard and focus are not touched.
# Without an ARGUMENT, which is where most of them put their pictures, those go to out/pictures/NAME.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
name=$1
shift
# Short, as the path of a socket has to stay under 104 bytes, and different for each checkout and program.
TARAE_HOME=/tmp/ba-$(printf %s "$here/$name" | shasum | cut -c1-6)
# Run from a session of battle, it would be taken for a command of that one.
unset TARAE_SESSION
export TARAE_HOME BATTLE_HOME=$TARAE_HOME/settings BATTLE_DRIVEN=1
MAIN=$here/examples/$name.rt WORK=$here/out/build-$name bash "$here/tools/build.sh" "$here/out/$name"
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
