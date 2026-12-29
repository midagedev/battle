#!/bin/bash
# bundle.sh                      makes out/battle.app, for trying: "battle dev", with sessions and settings of its own
# bundle.sh --install [FOLDER]   makes the real one and puts it into FOLDER (default: ~/Applications), in place of the
#                                one there; out/ keeps no copy, which macOS could open instead
# bundle.sh --release FOLDER     the real one, made as FOLDER/battle.app for tools/release.sh, and not installed
#   OPT=1          optimized, as in tools/build.sh
#   BACKGROUND=1   out/battle-background.app, which never comes to the front, for trying a bundle while somebody works
#   SIGN=NAME      an identity in the keychain to sign with (default: -, which is none)
#   HARDEN=1       the hardened runtime also for out/, where it is off so that heap, vmmap and lldb can look inside. The real
#                  one always has it, so that what is worked in every day is what others get
#
# The one executable is the app, the daemon, the keepers and the command line. Those that run go on with the file that
# they were started from, so it must never be written over: macOS kills a process whose signed pages have changed. A new
# bundle is made beside the old one and takes its name in one step, and the old file stays until its last process ends.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
install='' release='' folder=$HOME/Applications
case ${1:-} in
  '') ;;
  --install) install=1 folder=${2:-$folder} ;;
  --release) release=1 folder=${2:?bundle.sh: --release into which folder?} ;;
  *) echo "bundle.sh: what is $1?" >&2; exit 64 ;;
esac
version=$(cat "$here/VERSION")
# The oldest macOS that the executable says it runs on. Only 27 has been tried here. 15 is the first that knows how to load a
# framework at its first use (tools/build.sh), and nothing that battle calls was found to be newer.
export MACOSX_DEPLOYMENT_TARGET=${MACOSX_DEPLOYMENT_TARGET:-15.0}
name=battle
[ -z "${BACKGROUND:-}" ] || { name=battle-background; export MAIN=$here/examples/bundle.rt; }

swap() { # swap NEW OLD: exchanges two folders in one step
  /usr/bin/python3 -I -c '
import ctypes, os, sys
c = ctypes.CDLL(None, use_errno=True)
if c.renamex_np(os.fsencode(sys.argv[1]), os.fsencode(sys.argv[2]), 2):  # RENAME_SWAP
    sys.exit("bundle.sh: cannot exchange the bundles: " + os.strerror(ctypes.get_errno()))
' "$1" "$2"
}
place() { # place NEW AT: gives NEW the name AT, and removes what had it
  if [ -e "$2" ]; then swap "$1" "$2"; else mv "$1" "$2"; fi
  rm -rf "$1"
}

mkdir -p "$here/out"
new=$(mktemp -d "$here/out/bundle.XXXXXX")
trap 'rm -rf "$new"' EXIT
app=$new/$name.app
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
opt=${OPT:-}
[ "$opt" != 0 ] || opt=
WORDS=$app/Contents/Resources/words.bin WORK=$here/out/build-$name${opt:+-opt} bash "$here/tools/build.sh" "$app/Contents/MacOS/battle"
# The names of functions, which only a crash report would show: a seventh of the file. out/build-$name*/linked.o has them.
strip -x "$app/Contents/MacOS/battle" 2> /dev/null
cp "$here/resources/battle.icns" "$here/LICENSE" "$here/resources/THIRD_PARTY.txt" "$app/Contents/Resources/"
/usr/bin/python3 -I "$here/tools/words.py" strings "$app/Contents/Resources"
plist=$app/Contents/Info.plist
cp "$here/resources/Info.plist" "$plist"
commit_of() { # the commit of a checkout, with a + if it isn't quite that
  local it
  it=$(git -C "$1" rev-parse --short=12 HEAD)
  [ -z "$(git -C "$1" status --porcelain)" ] || it=$it+
  echo "$it"
}
commit=$(commit_of "$here")
set_text() { plutil -replace "$1" -string "$2" "$plist"; }
set_text CFBundleShortVersionString "$version"
set_text CFBundleVersion "$(git -C "$here" rev-list --count HEAD)"
set_text BattleCommit "$commit"
set_text BattleTaraeCommit "$(commit_of "${TARAE:-$here/../tarae}")"
set_text BattleYeoulCommit "$(commit_of "${YEOUL:-$here/../yeoul}")"
set_text LSMinimumSystemVersion "$MACOSX_DEPLOYMENT_TARGET"
if [ -z "$install$release" ] || [ -n "${BACKGROUND:-}" ]; then
  # Neither the real identifier nor the real sessions: somebody may be at work in the installed battle, on this one.
  # `open --env` still goes before what is said here. A socket's path has to be short.
  own=/tmp/battle-dev-$(printf %s "$here" | shasum | cut -c1-6)
  set_text CFBundleIdentifier "dev.midagedev.$name.dev"
  set_text CFBundleName "battle dev"
  set_text CFBundleDisplayName "battle dev"
  # Or macOS could open the address of a session with this one, which has none of the person's.
  plutil -remove CFBundleURLTypes "$plist"
  plutil -replace LSEnvironment -json "{\"TARAE_HOME\": \"$own\", \"BATTLE_HOME\": \"$own/settings\"}" "$plist"
  [ -z "${BACKGROUND:-}" ] || plutil -replace LSUIElement -bool true "$plist"
fi
plutil -lint -s "$plist"
# Last, as it covers every other file.
how=(--force --sign "${SIGN:--}")
[ -z "$install$release${HARDEN:-}" ] || how+=(--options runtime --entitlements "$here/resources/battle.entitlements")
# Apple's clock says when it was signed, so that the signature outlives the certificate. It is asked over the network.
[ "${SIGN:--}" = - ] || how+=(--timestamp)
codesign "${how[@]}" "$app"
codesign --verify --deep --strict "$app"
echo "$name.app: $version ($commit)"
if [ -n "$release" ]; then
  mkdir -p "$folder"
  place "$app" "$folder/$name.app"
  exit 0
fi
if [ -z "$install" ]; then
  place "$app" "$here/out/$name.app"
  echo "made: out/$name.app"
  exit 0
fi

mkdir -p "$folder"
at=$(cd "$folder" && pwd)/$name.app
# On the same disk as where it goes, or it could not take the name in one step.
staged=$(mktemp -d "$(dirname "$at")/.battle.XXXXXX")
trap 'rm -rf "$new" "$staged"' EXIT
ditto "$app" "$staged/$name.app"
codesign --verify --deep --strict "$staged/$name.app"
place "$staged/$name.app" "$at"
echo "installed: $at"
echo "Sessions go on. An open battle and the daemon are still the old ones: quit battle, then"
echo "  \"$at/Contents/MacOS/battle\" daemon stop"
echo "and open battle. That starts the new daemon, which finds the sessions again."
