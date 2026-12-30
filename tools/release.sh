#!/bin/bash
# release.sh                      makes out/release/battle-VERSION-arm64.zip from what is committed, and tries it as
#                                 somebody would who has only that file. Nothing leaves this Mac. Then it says what is left
#   SIGN=NAME                     signs with that "Developer ID Application" identity of the keychain. Apple's clock is asked
#   --notarize PROFILE            sends the zip to Apple, waits, and staples the answer to the app. It needs SIGN. PROFILE is
#                                 a name that `xcrun notarytool store-credentials` has put into the keychain
#
#   NO_LINUX=1                    without the file for Linux, for which Docker is needed. That version's app then asks a person for it
#
# There is no step here that tags, pushes, uploads or publishes: those are for a person, and are printed at the end.
# TARAE, YEOUL and RATTLE_HOME are as in tools/build.sh.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
profile=''
case ${1:-} in
  '') ;;
  --notarize) profile=${2:?release.sh: --notarize with which profile of the keychain?} ;;
  *) echo "release.sh: what is $1?" >&2; exit 64 ;;
esac
stop() { echo "release.sh: $*" >&2; exit 1; }
[ -z "$profile" ] || [ -n "${SIGN:-}" ] || stop "Apple takes only what is signed: SIGN is not set"
case ${SIGN:-Developer ID Application} in
  "Developer ID Application"* | [0-9A-F][0-9A-F][0-9A-F][0-9A-F]*) ;;
  *) stop "only a Developer ID Application identity is good on another Mac" ;;
esac
home=$(cd "${RATTLE_HOME:-$HOME/.cache/battle-rattle}" && pwd)
out=$here/out/release
src=$out/src

echo "== what goes in"
# The compiler that .github/compiler.sh names, and notices that were made for its library.
compiler=$(sed -n 's/^commit=//p' "$here/.github/compiler.sh")
hash=$(sed -n 's/  rattle-aarch64-macos$//p' "$here/.github/compiler.sh")
[ "$(shasum -a 256 "$home/bin/rattle" | cut -d' ' -f1)" = "$hash" ] || stop "$home/bin/rattle is not the compiler of .github/compiler.sh"
grep -q "for Rattle $compiler\." "$here/resources/THIRD_PARTY.txt" || stop "resources/THIRD_PARTY.txt was made for another compiler: see resources/third-party.py"
clean() { [ -z "$(git -C "$2" status --porcelain)" ] || stop "$1 has changes that are not committed"; }
clean battle "$here"
clean tarae "${TARAE:-$here/../tarae}"
clean yeoul "${YEOUL:-$here/../yeoul}"
rm -rf "$out"
mkdir -p "$src"
copy() { # copy NAME FROM: what is committed there, and nothing else
  git clone --quiet --no-hardlinks "$2" "$src/$1"
  local commit
  commit=$(git -C "$2" rev-parse HEAD)
  echo "$1 $commit" | tee -a "$out/commits.txt"
  # Others can build this only from what is there to be had. Not asked over the network: it is what was last seen there.
  [ -n "$(git -C "$2" branch --remotes --contains "$commit")" ] || echo "note: no remote branch of $1 known here has that commit"
}
copy battle "$here"
copy tarae "${TARAE:-$here/../tarae}"
copy yeoul "${YEOUL:-$here/../yeoul}"
echo "rattle $compiler" | tee -a "$out/commits.txt"

unset TARAE YEOUL MAIN WORK TEST BACKGROUND LINUX_SUMS
linux=
if [ -z "${NO_LINUX:-}" ]; then
  echo "== build for Linux"
  # The compiler for ARM64 stands beside this checkout, and not beside the copy.
  ARM64_HOME=${ARM64_HOME:-$here/../rattle-aarch64-linux} bash "$src/battle/tools/linux/release.sh" "$out"
  export LINUX_SUMS=$out/SHA256SUMS
  # Those that the app has a hash of, with their notices: the one for ARM64 too, if ARM64=1 had it built.
  linux=$(cd "$out" && printf ' %s' $(awk '{ sub("[*]", "", $2); print $2 }' SHA256SUMS) battle-linux*-LICENSES.txt SHA256SUMS)
fi

echo "== build"
RATTLE_HOME=$home OPT=1 bash "$src/battle/tools/bundle.sh" --release "$out"
app=$out/battle.app
exe=$app/Contents/MacOS/battle
version=$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")
zip=$out/battle-$version-arm64.zip

echo "== look at it"
[ "$(lipo -archs "$exe")" = arm64 ] || stop "not for Apple silicon alone, as the name says"
wants=$(plutil -extract LSMinimumSystemVersion raw "$app/Contents/Info.plist")
[ "$(vtool -show-build "$exe" | awk '$1 == "minos" { print $2 }')" = "$wants" ] || stop "the executable and Info.plist name different versions of macOS"
[ -z "$(otool -L "$exe" | tail -n +2 | grep -vE '^[[:space:]]+(/System/Library/Frameworks|/usr/lib)/')" ] || stop "it needs a library that isn't the Mac's"
# Of a folder or a person, there is to be nothing. Texts of the source stand there without a gap, so `/api/home` is taken out
# first, as `/api/pair` may come right after it. `/private/tmp/` alone is a name in the source too (src/back/made.rt), also with another right
# after it: a folder of this Mac goes on with a name.
found=$(strings -a "$exe" | sed 's,/api/home,,g' | grep -E "/Users/|/home/[a-z]|/private/tmp/[^/]|\.cache/|$(id -un)|$(hostname -s)" || true)
[ -z "$found" ] || stop "the executable has names from this Mac in it: $(printf %s "$found" | wc -l) or more lines of strings(1)"
# Not grep -q, which ends at the first match: codesign would then fail for want of a reader, now and then.
codesign -d --verbose=2 "$app" 2>&1 | grep 'flags=.*runtime' > /dev/null || stop "no hardened runtime"
echo "ok      for arm64 and macOS $wants, with the Mac's own libraries, no names from here, and the hardened runtime"

pack() { rm -f "$zip"; ditto -c -k --norsrc --keepParent "$app" "$zip"; }
pack
if [ -n "$profile" ]; then
  echo "== Apple"
  xcrun notarytool submit "$zip" --keychain-profile "$profile" --wait --output-format json | tee "$out/notary.json"
  [ "$(plutil -extract status raw "$out/notary.json")" = Accepted ] \
    || stop "not accepted: xcrun notarytool log $(plutil -extract id raw "$out/notary.json") --keychain-profile $profile"
  xcrun stapler staple "$app"
  xcrun stapler validate "$app"
  pack
fi
(cd "$out" && shasum -a 256 "$(basename "$zip")" | tee "$(basename "$zip").sha256")

echo "== as somebody else gets it"
got=$(mktemp -d "$out/got.XXXXXX")
trap 'rm -rf "$got"' EXIT
ditto -x -k "$zip" "$got"
# As a browser marks what it has loaded. Only asked about, not opened: macOS would show a window about it.
xattr -w com.apple.quarantine "0083;$(printf %x "$(date +%s)");Safari;" "$got/battle.app"
said=$(spctl --assess --type execute --verbose=2 "$got/battle.app" 2>&1) && good=1 || good=
printf '%s\n' "$said" | sed "s|$got/||; s/^/        /"
xattr -d com.apple.quarantine "$got/battle.app"
[ -n "$good" ] || [ -z "$profile" ] || stop "macOS would not open it"
bash "$src/battle/tools/smoke.sh" "$got/battle.app"
ls -l "$zip" | awk '{ printf "%.1f MB to load, ", $5 / 1e6 }'
du -sk "$app" | awk '{ printf "%.1f MB on disk\n", $1 / 1000 }'

echo "== what is left"
[ -n "$good" ] || echo "- macOS refuses this one on any other Mac, as it is ${SIGN:+signed but }not notarized. For one to give away:
    SIGN='Developer ID Application: …' tools/release.sh --notarize PROFILE"
[ -z "$profile" ] || echo "- the disk image: tools/dmg.sh $profile, with the same SIGN"
echo "- by hand, once it was opened on another Mac:
    git tag -a v$version $(git -C "$src/battle" rev-parse --short=12 HEAD) -m 'battle $version' && git push origin v$version
    gh release create v$version --verify-tag --draft $(basename "$zip") $(basename "$zip").sha256$linux"
[ -z "$linux" ] || echo "  This app has the hash of that very battle-linux-x64 in it: a machine loads it from v$version and takes no other. Once it is public:
    curl -sIL https://github.com/midagedev/battle/releases/download/v$version/battle-linux-x64 | grep -i '^HTTP'"
