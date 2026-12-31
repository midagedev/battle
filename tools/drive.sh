#!/bin/bash
# drive.sh NAME [ARGUMENT]...: builds examples/NAME.rt and runs it with sessions and settings of its own, for a minute at
# most (SECONDS_MAX). Whatever it started is ended afterwards. The user's sessions, clipboard and focus are not touched.
# Without an ARGUMENT, which is where most of them put their pictures, those go to out/pictures/NAME. If it is only words, as in `talk names`,
# they are a part of the drive that is done alone, and its pictures go to out/pictures/NAME-names.
# What they try is in English, and the pictures are in en-XA. BATTLE_LANGUAGE=de has the pictures in German instead.
# Whether words have room isn't for a picture: `tools/test.sh have_room` measures it in every language without the app (docs/WHY.md 272). Where only
# words or translations differ no picture is needed, and --affected takes only a drive that looks for those words.
# drive.sh --affected [--list] [BASE]: those that are near to what differs from main (or BASE), one after the other, a line for each. What
# they said is in out/drives. --list only names them. ALL=1 takes all that check something here, for after a merge, and says which it leaves out.
# Which parts a drive has is read from the drive itself, by tools/affected.py: there is no list to keep.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
affected() {
  local list= name said status seconds began built bad=0 untried=0 every=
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
  # The parts of a drive are one after the other, and it is built once for all of them.
  built=$(mktemp)
  while read -r name; do
    if [ "$name" = all ]; then
      [ -n "$every" ] || echo "NOT ALL: this change can touch any of them, and only the near ones run here. ALL=1 runs all"
      continue
    fi
    said=$here/out/drives/${name// /-}.txt status=0
    seconds=${SECONDS_MAX:-$(sed -n 's/^\/\/!.*SECONDS_MAX=\([0-9]*\).*/\1/p' "$here/examples/${name%% *}.rt" | head -1)}
    # Without quotes, as `phone_page term` is a name and an argument.
    began=$SECONDS
    BATTLE_BUILT=$built SECONDS_MAX=${seconds:-120} bash "$here/tools/drive.sh" $name > "$said" 2>&1 < /dev/null || status=$?
    printf '%-22s %3s ok %4s s' "$name" "$(grep -cE '^ *ok\b' "$said" || true)" $((SECONDS - began))
    if [ $status = 0 ]; then echo; elif [ $status = 75 ]; then
      # Neither passed nor failed: this Mac couldn't give what it takes. It says so, and the run as a whole isn't a clean one.
      untried=$((untried + 1))
      echo ", NOT TRIED"
      grep -E '^NOT TRIED' "$said" | head -3 | sed 's/^NOT TRIED */    /' || true
    else
      bad=$((bad + 1))
      echo ", FAILED (status $status), $said"
      grep -E '^ *(WRONG|FAILED|FAIL|wrong|failed)\b' "$said" | head -5 | sed 's/^ */    /' || true
    fi
  done <<< "$names"
  rm -f "$built"
  [ $bad = 0 ] || return 1
  [ $untried = 0 ] || { echo "drive.sh: $untried couldn't be tried here, and nothing failed" >&2; return 75; }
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
# The other machine that some drives make up is beside it, and goes only after the drive has ended: the part after it, which isn't built again,
# would have its folder taken away under it.
for _ in $(seq 100); do [ -e "$TARAE_HOME-f" ] || break; sleep 0.2; done
# Run from a session of battle, it would be taken for a command of that one.
unset TARAE_SESSION
export TARAE_HOME BATTLE_HOME=$TARAE_HOME/settings BATTLE_DRIVEN=1
# Every drive begins in English, whatever the Mac has, and its pictures are in the made-up language, or in the one that is asked for: examples/tongue.rt.
# The spaces are room for the longest code, as a drive that changes the language writes it over this one.
export BATTLE_PICTURES=${BATTLE_LANGUAGE:-} BATTLE_LANGUAGE='en      '
# Of a whole run only one goes on at a time, so there they share what was compiled, and the library is compiled once and not 70 times.
# Who runs several one after the other in lanes beside each other gives each lane a word: BATTLE_TURN=1 BATTLE_LANE=2.
together=${BATTLE_TURN:+drives${BATTLE_LANE:-}}
if [ -z "${BATTLE_BUILT:-}" ] || [ "$(cat "$BATTLE_BUILT")" != "$name" ]; then
  MAIN=$here/examples/$source.rt WORK=$here/out/build-${together:-$name} bash "$here/tools/build.sh" "$here/out/$name"
  [ -z "${BATTLE_BUILT:-}" ] || echo "$name" > "$BATTLE_BUILT"
fi
limited() { perl -e 'alarm shift; exec @ARGV or die' "$@"; }
finish() {
  # A daemon that answers nothing any more must not keep the run waiting: it is asked for a few seconds, and then ended by its number.
  local it pid
  for it in "$TARAE_HOME"/sessions/*/; do
    [ ! -d "$it" ] || limited 10 "$here/out/$name" kill "$(basename "$it")" > /dev/null 2>&1 || [ $? != 142 ] || break
  done
  if ! limited 10 "$here/out/$name" daemon stop > /dev/null 2>&1; then
    # It alone holds this file, and the keeper of each session its socket. A keeper would go on for good without a daemon.
    for pid in $(limited 10 lsof -t "$TARAE_HOME/daemon.lock" "$TARAE_HOME"/sessions/*/k.sock 2> /dev/null); do
      echo "drive.sh: $pid of the daemon and its sessions didn't stop when asked, so it was ended" >&2
      kill -9 "$pid" 2> /dev/null
    done
  fi
  rm -rf "$TARAE_HOME" "$person"
}
# Whatever a drive starts finds these agents, which only repeat what they are given, and never the person's own with their account (docs/WHY.md 305).
# Its git has nothing of the person's settings either. Some have a home of their own below this one.
person=$TARAE_HOME-p
rm -rf "$person"
mkdir -p "$person/bin"
for it in claude codex; do
  printf '#!/bin/sh\n[ "$1" = --version ] && { echo 2.0.0; exit 0; }\n[ "$1" = auth ] && exit 1\nexec /bin/cat\n' > "$person/bin/$it"
  chmod +x "$person/bin/$it"
done
for it in .zprofile .bash_profile .profile; do echo 'PATH="$HOME/bin:/usr/bin:/bin:/usr/sbin:/sbin"; export PATH' > "$person/$it"; done
printf '[user]\n\tname = Someone\n\temail = one@example.invalid\n[init]\n\tdefaultBranch = main\n' > "$person/.gitconfig"
trap 'finish || true' EXIT
case "$*" in
  *[!a-z\ -]*) ;;
  *)
    pictures=$here/out/pictures/$name${*:+-$(printf %s "$*" | tr ' ' -)}
    mkdir -p "$pictures"
    cd "$pictures" ;;
esac
# Only what a person runs by hand to look at their own records or agents has their home: OWN_HOME=1 tools/drive.sh pace mine
# Where tools/old-check.py keeps what was published, for the drives that try sessions of those.
export BATTLE_OLD=${BATTLE_OLD:-$HOME/.cache/battle-old}
[ -n "${OWN_HOME:-}" ] || export HOME=$person
limited "${SECONDS_MAX:-60}" "$here/out/$name" "$@"
