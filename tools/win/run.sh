#!/bin/bash
# run.sh MAIN.rt [ARGUMENT]...: sends the sources to the Windows machine, builds MAIN there and runs it for at most a minute,
# with homes for tarae and battle in that folder.
#   WIN_HOST    where ssh goes: WSL on that machine
#   WIN_FOLDER  a folder of ours on drive C, as WSL names it. tools/win/build.sh says what is in it
#   TARAE, YEOUL  checkouts of tarae and yeoul (default: beside this one)
#   BUILD=1     builds only
#   GET=FILE    brings back that file, which the program wrote into WIN_FOLDER, to OUT (default: out/)
set -euo pipefail
here=$(cd "$(dirname "$0")/../.." && pwd)
: "${WIN_HOST:?}" "${WIN_FOLDER:?}"
main=$1; shift
tarae=$(cd "${TARAE:-$here/../tarae}" && pwd)
yeoul=$(cd "${YEOUL:-$here/../yeoul}" && pwd)
cd "$here/.."
version=$(mktemp -d); trap 'rm -rf "$version"' EXIT
# As in tools/build.sh: with the commit.
echo "$(sed -n 's/^version = "\(.*\)"/\1/p' "$tarae/Cargo.toml" | sed -n 1p)+$(git -C "$tarae" rev-parse --short HEAD 2> /dev/null || echo unknown)" > "$version/VERSION"
COPYFILE_DISABLE=1 tar cf - --no-xattrs -s "#^$(basename "$here")/#battle/#" -s "|^VERSION\$|tarae/VERSION|" -s "#^crates#tarae/crates#" -s "#^$(basename "$yeoul")/src#yeoul/src#" \
  "$(basename "$here")"/{src,examples,tools/win,resources/battle.ico,VERSION.windows} -C "$(dirname "$yeoul")" "$(basename "$yeoul")/src" -C "$tarae" crates -C "$version" VERSION |
  ssh -o BatchMode=yes "$WIN_HOST" "mkdir -p '$WIN_FOLDER/src' && tar xmf - -C '$WIN_FOLDER/src'"
# battle.exe itself is src/win/main.rt.
exe=b/$(basename "${main/%src\/win\/main.rt/battle}" .rt).exe
/usr/bin/python3 -I "$here/tools/words.py" pack "$version/words.bin" --made-up --windows
ssh -o BatchMode=yes "$WIN_HOST" "mkdir -p '$WIN_FOLDER/b' && cat > '$WIN_FOLDER/b/words.bin'" < "$version/words.bin"
ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && bash src/battle/tools/win/build.sh 'src/battle/$main' '$exe'"
[ -z "${BUILD:-}" ] || exit 0
ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && mkdir -p t && top=\$(wslpath -w .) &&
  TARAE_HOME=\"\$top\\\\t\\\\run\" BATTLE_HOME=\"\$top\\\\t\\\\run\\\\battle\" WSLENV=TARAE_HOME:BATTLE_HOME timeout 60 './$exe' $(printf '%q ' "$@") < /dev/null"
if [ -n "${GET:-}" ]; then mkdir -p "${OUT:-$here/out}"; scp -q -o BatchMode=yes "$WIN_HOST:$WIN_FOLDER/$GET" "${OUT:-$here/out}/"; fi
