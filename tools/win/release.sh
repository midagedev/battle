#!/bin/bash
# release.sh: makes out/release-windows/battle-VERSION-windows-x64.zip on the Windows machine from what is committed, and tries it there as
# somebody would who has only that file. It publishes nothing: at the end it says what is left for a person.
# WIN_HOST and WIN_FOLDER are as for tools/win/run.sh; TARAE and YEOUL as for tools/build.sh.
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd)
: "${WIN_HOST:?}" "${WIN_FOLDER:?}"
stop() { echo "release.sh: $*" >&2; exit 1; }
far() { ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && $1"; }
out=$here/out/release-windows
version=$(cat "$here/VERSION.windows")
name=battle-$version-windows-x64

echo "== what goes in"
commit=$(sed -n 's/^commit=\([0-9a-f]*\).*/\1/p' "$here/tools/win/compiler.sh")
grep -q "for Rattle $commit\." "$here/resources/windows/THIRD_PARTY.txt" || stop "resources/windows/THIRD_PARTY.txt was made for another compiler"
rm -rf "$out"
mkdir -p "$out/src" "$out/$name"
copy() { # copy NAME FROM: what is committed there, and nothing else
  [ -z "$(git -C "$2" status --porcelain)" ] || stop "$1 has changes that are not committed"
  git clone --quiet --no-hardlinks "$2" "$out/src/$1"
  echo "$1 $(git -C "$2" rev-parse HEAD)" | tee -a "$out/commits.txt"
  # Others can build this only from what is there to be had.
  [ "$1" = battle ] || [ -n "$(git -C "$2" branch --remotes --contains HEAD)" ] || echo "note: no remote branch of $1 known here has that commit"
}
copy battle "$here"
copy tarae "${TARAE:-$here/../tarae}"
copy yeoul "${YEOUL:-$here/../yeoul}"
echo "rattle $commit" | tee -a "$out/commits.txt"

echo "== build"
ssh -o BatchMode=yes "$WIN_HOST" "bash -s '$WIN_FOLDER'" < "$here/tools/win/compiler.sh"
# Nothing from an earlier build, and the sources all new.
far "rm -rf src b release"
BUILD=1 TARAE=$out/src/tarae bash "$out/src/battle/tools/win/run.sh" examples/win/lower.rt 2>&1 | grep -v '^note' || true
far "OPT=1 bash src/battle/tools/win/build.sh src/battle/src/win/main.rt b/release.exe" 2>&1 | grep -v '^note' || true
scp -q -o BatchMode=yes "$WIN_HOST:$WIN_FOLDER/b/release.exe" "$out/$name/battle.exe"

echo "== look at it"
exe=$out/$name/battle.exe
found=$(strings -a "$exe" | grep -iE "/Users/|\\\\Users\\\\[a-z]|/home/[a-z]|/mnt/c|$(id -un)|$(hostname -s)|${WIN_HOST%%@*}" || true)
# Texts of Windows are of two bytes a letter.
found+=$(python3 -I - "$exe" "$(id -un)" "${WIN_HOST%%@*}" << 'PY'
import sys
data = open(sys.argv[1], "rb").read().lower()
print("".join(name for name in sys.argv[2:] if name.lower().encode("utf-16-le") in data))
PY
)
[ -z "$found" ] || stop "the executable has names from a machine in it: $(printf %s "$found" | head -c 300)"
/usr/bin/python3 -I "$out/src/battle/tools/words.py" pack "$out/$name/words.bin" --windows
cp "$here/LICENSE" "$out/$name/LICENSE.txt"
cp "$here/resources/windows/THIRD_PARTY.txt" "$out/$name/"
sed "s/VERSION/$version/" "$here/resources/windows/README.txt" > "$out/$name/README.txt"
# Notepad knows by the mark that it is UTF-8.
for it in "$out/$name"/*.txt; do python3 -I -c 'import sys; p = sys.argv[1]; t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8-sig", newline="\r\n").write(t)' "$it"; done
# The site and the README load the one without a version in its name, from the latest release.
(cd "$out" && zip -q -X -r "$name.zip" "$name" && cp "$name.zip" battle-windows-x64.zip && shasum -a 256 "$name.zip" battle-windows-x64.zip | tee SHA256SUMS)

echo "== as somebody else gets it"
far "rm -rf 'got it' && mkdir -p 'got it'"
scp -q -o BatchMode=yes "$out/$name.zip" "$WIN_HOST:$WIN_FOLDER/got it/"
far "cd 'got it' && python3 -I -m zipfile -e $name.zip . && cd $name && python3 -I '../../src/battle/tools/win/smoke.py' '$version'"
far "rm -rf 'got it'"
ls -l "$out/$name.zip" "$exe" | awk '{ printf "%.1f MB  %s\n", $5 / 1e6, $NF }' | sed "s|$out/||"

echo "== what is left, by hand, once somebody has worked with it
    gh release upload v$(cat "$here/VERSION") $name.zip battle-windows-x64.zip SHA256SUMS
into the release that has the Mac's app: the site and the README load both from the latest one, so every release needs battle-windows-x64.zip"
