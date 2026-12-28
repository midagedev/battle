#!/bin/bash
# shots.sh FILM N WIDE COLS T...: stills of FILM at these seconds, on one sheet: $WORK/tmp/s.png.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); cd "${WORK:?the folder with pics/ and fonts/}"; export WORK; f=$1 n=$2 w=$3 c=$4; shift 4
rm -rf tmp/g; mkdir -p tmp; nice -n 10 node "$here/render.cjs" $f tmp/g still $n "$@" 2>&1 | grep -v ANGLE || true
python3 "$here/sheet.py" tmp/s.png $w $c tmp/g/*.png
