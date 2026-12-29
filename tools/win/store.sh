#!/bin/bash
# store.sh BATTLE.exe: makes out/store/battle-VERSION-x64.msix for the Microsoft Store, on the Windows machine, whose Windows SDK packs it.
# WIN_HOST and WIN_FOLDER are as for tools/win/run.sh. The package isn't signed: the Store does that, and Windows installs it from nowhere else.
# It uploads nothing.
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd)
: "${WIN_HOST:?}" "${WIN_FOLDER:?}"
exe=$1 out=$here/out/store version=$(cat "$here/VERSION.windows")
# Four numbers, the last 0 and the first not: Partner Center takes no others, and a later package has to have a higher one. So 0.4.0-beta.2 is
# 1.4.2.0, 0.4.0 is 1.4.99.0 and 0.4.1 is 1.4.199.0. That is never to be changed back.
IFS=. read -r major minor patch <<< "${version%%-*}"
case $version in *-beta.*) nth=${version##*-beta.};; *-*) echo "store.sh: $version: only -beta.N is known" >&2; exit 1;; *) nth=99;; esac
number=$((major + 1)).$minor.$((patch * 100 + nth)).0
rm -rf "$out"; mkdir -p "$out/in/Assets"
cp "$exe" "$out/in/battle.exe"; /usr/bin/python3 -I "$here/tools/words.py" pack "$out/in/words.bin" --windows; cp "$here/LICENSE" "$out/in/LICENSE.txt"; cp "$here/resources/windows/THIRD_PARTY.txt" "$out/in/"
sed "s/Version=\"VERSION\"/Version=\"$number\"/" "$here/resources/windows/store/AppxManifest.xml" > "$out/in/AppxManifest.xml"
icon() { sips -s format png -z "$1" "$1" "$here/resources/battle.icns" --out "$out/in/Assets/$2.png" > /dev/null; }
for it in 100 200 400; do icon $((150 * it / 100)) Square150x150Logo.scale-$it; icon $((44 * it / 100)) Square44x44Logo.scale-$it; icon $((50 * it / 100)) StoreLogo.scale-$it; done
# Without a plate of Windows' own behind it, in the taskbar and in lists.
for it in 16 24 32 48 256; do for how in unplated lightunplated; do icon $it Square44x44Logo.targetsize-${it}_altform-$how; done; done
COPYFILE_DISABLE=1 tar --no-xattrs -C "$out" -cf - in | ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && rm -rf store && mkdir store && tar -C store -xmf - 2> /dev/null && cd store &&
  kit=\$(ls -d '/mnt/c/Program Files (x86)/Windows Kits/10/bin/'10.*/x64 | tail -1) &&
  \"\$kit/makepri.exe\" createconfig /cf pri.xml /dq en-US /o > made.txt && \"\$kit/makepri.exe\" new /pr in /cf pri.xml /mn in/AppxManifest.xml /of in/resources.pri /o >> made.txt &&
  \"\$kit/makeappx.exe\" pack /d in /p battle.msix /o >> made.txt || { cat made.txt; exit 1; }"
scp -q -o BatchMode=yes "$WIN_HOST:$WIN_FOLDER/store/battle.msix" "$out/battle-$version-x64.msix"
rm -r "$out/in"
ls -l "$out" | awk 'NF > 8 { printf "%.2f MB  %s  (%s)\n", $5 / 1e6, $9, "'"$number"'" }'
