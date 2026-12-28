#!/bin/bash
# takes.sh OUT [WHAT]...: the app's pictures for the film, drawn by the app itself, cropped, as lossless webp in OUT. All of them if there is no WHAT:
#   turn   the sessions at work, the one that waits, ⌘J (examples/film41_turn.rt)     first act
#   room find   the pages of all conversations, and ⌘K (examples/film41.rt)           second act
#   back   looking back over the week, 60 pictures a second (examples/film41_back.rt) third act
# TAKES keeps them as they came (default: out/f41); the pictures of `back` are used from there. HAND is how fast the time is turned.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd) out=$1; shift; [ $# -gt 0 ] || set -- turn room find back
mkdir -p "$out"; out=$(cd "$out" && pwd); cd "$here/../../.."; t=$PWD/${TAKES:-out/f41}; mkdir -p "$t"
python3 "$here/pictures.py" "$t/pictures" "${WORK:?the folder with fonts/}/fonts"
HAND=${HAND:-0:0 .8:0 2.8:1 6.1:1 7.2:.3 8:.09 8.6:0}
for it; do case $it in
  turn) rm -rf "$t/turn"; SECONDS_MAX=500 nice -n 5 tools/drive.sh film41_turn "$t/turn";;
  back) rm -rf "$t/back"; OPT=1 SECONDS_MAX=1500 nice -n 5 tools/drive.sh film41_back "$t/back" "hand=$HAND" long=14;;
  *) SECONDS_MAX=500 nice -n 5 tools/drive.sh film41 "$t" "$it" "$here/talks.txt";;
esac; done
python3 "$here/crop.py" "$t" "$out"
