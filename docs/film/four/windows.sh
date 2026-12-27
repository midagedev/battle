#!/bin/bash
# windows.sh OUT: the pictures of battle on Windows, drawn by the app itself on a Windows machine, as lossless webp in OUT. WIN_HOST and WIN_FOLDER are as
# for tools/win/run.sh of the branch `windows`, whose committed state is what is built. TMP_WIN is where the copy of it goes.
set -euo pipefail
: "${WIN_HOST:?}" "${WIN_FOLDER:?}"
here=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1"; out=$(cd "$1" && pwd); top=$(cd "$here/../../.." && pwd)
tmp=${TMP_WIN:-$(mktemp -d)}; mkdir -p "$tmp/battle"
git -C "$top" archive "${BRANCH:-windows}" src examples/win tools/win resources/battle.ico VERSION.windows | tar xf - -C "$tmp/battle"
ln -sfn "$(cd "$top/../yeoul" && pwd)" "$tmp/yeoul"
cp "$here/win/film4_win.rt" "$tmp/battle/examples/win/"
export TARAE=${TARAE:-$top/../tarae}
BUILD=1 bash "$tmp/battle/tools/win/run.sh" examples/win/film4_win.rt
ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && rm -rf b/film t/film && mkdir -p b/film t/film && top=\$(wslpath -w .) && export TARAE_HOME=\"\$top\\\\t\\\\film\\\\tarae\" BATTLE_HOME=\"\$top\\\\t\\\\film\\\\battle\" WSLENV=TARAE_HOME:BATTLE_HOME && timeout 60 ./b/film4_win.exe b/film < /dev/null && tar czf - -C b/film . > b/film.tgz"
mkdir -p "$tmp/film"; ssh -o BatchMode=yes "$WIN_HOST" "cat '$WIN_FOLDER/b/film.tgz'" | tar xzf - -C "$tmp/film"
python3 - "$tmp/film" "$out" <<'PY'
import sys,glob,os
from PIL import Image
for f in glob.glob(sys.argv[1]+'/*.bmp'):Image.open(f).convert('RGB').save(f"{sys.argv[2]}/{os.path.basename(f)[:-4]}.webp",lossless=True,method=2);os.remove(f)
PY
