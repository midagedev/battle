#!/bin/bash
# dmg.sh   puts the app of tools/release.sh into a disk image beside its zip: battle, and Applications to drag it to.
#          Run it after `tools/release.sh --notarize PROFILE`, with the same SIGN
#   SIGN='Developer ID Application: …' tools/dmg.sh PROFILE   signs the image and has Apple notarize it too
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
out=$here/out/release app=$out/battle.app
stop() { echo "dmg.sh: $*" >&2; exit 1; }
profile=${1:?dmg.sh: with which profile of notarytool?} sign=${SIGN:?dmg.sh: SIGN with which identity?}
xcrun stapler validate -q "$app" || stop "the app isn't notarized: run tools/release.sh --notarize first"
version=$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")
dmg=$out/battle-$version-arm64.dmg
from=$(mktemp -d "$out/dmg.XXXXXX") at=''
trap '[ -z "$at" ] || hdiutil detach -quiet "$at"; rm -rf "$from"' EXIT
mkdir "$from/image" "$from/at"
ditto "$app" "$from/image/battle.app"
ln -s /Applications "$from/image/Applications"
rm -f "$dmg"
hdiutil create -quiet -volname battle -srcfolder "$from/image" -fs HFS+ -format ULFO "$dmg"
codesign --sign "$sign" --timestamp "$dmg"
xcrun notarytool submit "$dmg" --keychain-profile "$profile" --wait --output-format json | tee "$out/notary-dmg.json"
[ "$(plutil -extract status raw "$out/notary-dmg.json")" = Accepted ] || stop "not accepted"
xcrun stapler staple -q "$dmg"
xcrun stapler validate "$dmg"
spctl --assess --type open --context context:primary-signature --verbose=2 "$dmg"
# What is in it is the app that was tried, and still signed.
hdiutil attach -quiet -nobrowse -readonly -mountpoint "$from/at" "$dmg"; at=$from/at
codesign --verify --strict "$at/battle.app"
spctl --assess --type execute --verbose=2 "$at/battle.app"
diff -r "$app" "$at/battle.app"
[ "$(readlink "$at/Applications")" = /Applications ] || stop "no Applications in it"
(cd "$out" && shasum -a 256 "$(basename "$dmg")" | tee "$(basename "$dmg").sha256")
# The site and the README load the latest release by this name, so every release has to have it.
cp "$dmg" "$out/battle-arm64.dmg"
echo "ok      battle-arm64.dmg is the same, and goes into the release too: https://github.com/midagedev/battle/releases/latest/download/battle-arm64.dmg"
ls -l "$dmg" | awk '{ printf "%.1f MB to load\n", $5 / 1e6 }'
