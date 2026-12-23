#!/bin/bash
# smoke.sh BATTLE.app   whether a bundle works on a Mac that has nothing else of battle: no checkout, no compiler, no settings,
#                       no git, no agent and no network. The bundle is copied first, into a folder with a space in its name
#
# On this Mac all of that is there, so macOS's sandbox takes it away. It also shows that nothing calls out: the network is
# refused, and what is checked works all the same. A window opens only for a bundle made with BACKGROUND=1, which takes no
# focus, or with WINDOW=1, for a machine where nobody works. Sessions run /bin/sh. The home folder is one of its own.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
app=${1:?smoke.sh: which bundle?}
top=$(mktemp -d /tmp/ba-smoke.XXXXXX)
top=$(cd "$top" && pwd -P)
home="$top/a home"
mkdir -p "$home" "$top/an app" "$top/t"
ditto "$app" "$top/an app/battle.app"
app="$top/an app/battle.app"
battle=$app/Contents/MacOS/battle

real() { (cd "$1" 2> /dev/null && pwd -P) || echo "$1"; }
hidden=
for it in "$here" "${TARAE:-$here/../tarae}" "${YEOUL:-$here/../yeoul}" "${RATTLE_HOME:-$HOME/.cache/battle-rattle}" \
  "$HOME/.tarae" "$HOME/.claude" "$HOME/.local" "$HOME/Library/Application Support/battle" /opt/homebrew /usr/local; do
  hidden+="(subpath \"$(real "$it")\")"
done
cat > "$top/profile" <<E2
(version 1)
(allow default)
(deny file-read* file-write* $hidden)
(deny process-exec* (literal "/usr/bin/git") (subpath "/Applications/Xcode.app") (subpath "/Library/Developer"))
(deny network*)
(allow network* (local unix) (remote unix))
E2
# As it would be without the variables, so this also shows what is left behind and where.
clean=(env -i HOME="$home" CFFIXED_USER_HOME="$home" USER=nobody SHELL=/bin/sh PATH=/usr/bin:/bin TMPDIR="$top/t/" \
  BATTLE_HOME="$home/Library/Application Support/battle" LANG=en_US.UTF-8 sandbox-exec -f "$top/profile")

small=$(plutil -extract LSUIElement raw "$app/Contents/Info.plist" 2> /dev/null) || small=
window=
finish() {
  [ -z "$window" ] || kill "$window" 2> /dev/null || true
  for it in "$home"/.tarae/sessions/*/; do [ ! -d "$it" ] || "${clean[@]}" "$battle" kill "$(basename "$it")" > /dev/null 2>&1 || true; done
  "${clean[@]}" "$battle" daemon stop > /dev/null 2>&1 || true
  rm -rf "$top"
}
trap finish EXIT
bad=0
check() { # check WHAT COMMAND...
  local what=$1
  shift
  if "$@" > "$top/said" 2>&1; then echo "ok      $what"; else echo "FAILED  $what"; sed 's/^/        /' "$top/said" | head -20; bad=1; fi
}
shows() { # shows SESSION TEXT: within five seconds
  local n
  for ((n = 0; n < 50; n++)); do
    if "${clean[@]}" "$battle" read "$1" 2> /dev/null | grep -F -- "$2" > /dev/null; then return 0; fi
    sleep 0.1
  done
  "${clean[@]}" "$battle" read "$1"
  return 1
}

refused() { # refused COMMAND...: by the sandbox, and for no other reason
  local said
  said=$(sandbox-exec -f "$top/profile" "$@" 2>&1) && { echo "it worked"; return 1; }
  echo "$said"
  case $said in *"not permitted"*) ;; *) return 1 ;; esac
}

check "the signature" codesign --verify --deep --strict "$app"
check "it is hidden what this Mac has" refused /bin/ls "$here"
check "the network is refused" refused /usr/bin/perl -MIO::Socket::INET -e 'IO::Socket::INET->new("127.0.0.1:9") or die "$!\n"'
check "the command line" "${clean[@]}" "$battle" --version
session=$("${clean[@]}" "$battle" run --cwd "$home" -- /bin/sh) || { echo "FAILED  a session starts"; exit 1; }
session=$(printf %s "$session" | tr -d '[:space:]')
"${clean[@]}" "$battle" type "$session" "$(printf 'printf "%%s\\n" "$((6*7)) 한글 $TERM_PROGRAM"')" > /dev/null
"${clean[@]}" "$battle" keys "$session" enter > /dev/null
check "a session runs a shell, and takes Korean" shows "$session" "42 한글"
"${clean[@]}" "$battle" daemon stop > /dev/null
check "the session outlives the daemon" shows "$session" "42 한글"
# One made with BACKGROUND=1 has examples/bundle.rt in it, without this command.
[ "$small" = true ] || check "a picture of the app's letters" "${clean[@]}" "$battle" look "$top/t/look.png"
if [ -n "${WINDOW:-}" ] || [ "$small" = true ]; then
  "${clean[@]}" "$battle" > "$top/window" 2>&1 &
  window=$!
  sleep "${SECONDS_OPEN:-8}"
  check "the window stays open" kill -0 "$window"
  # The app starts the daemon, and looks for the login shell's environment.
  check "it says nothing on stderr" test ! -s "$top/window"
  [ ! -s "$top/window" ] || sed 's/^/        /' "$top/window"
  kill "$window" 2> /dev/null || true
  wait "$window" 2> /dev/null || true
  window=
  check "the session outlives the window" shows "$session" "42 한글"
fi
echo "what it left in the home folder, the caches of macOS aside:"
(cd "$top" && find "a home" -type f -o -type l -o -type s | sed 's/[0-9a-f]\{8,\}/…/g' | grep -v '/Caches/com.apple' | sort | sed -n 1,40p | sed 's/^/        /')
exit $bad
