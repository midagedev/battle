#!/bin/bash
# film.sh [--take] SONG OUT [SCENE]...: the film, from the pictures in $WORK/pics to what is given out: OUT/battle-0.4.0.mp4 (1080x1350, 60 a second),
# OUT/battle-0.4.0-site.mp4 (720x900, small), and OUT/battle-0.4.0-poster.png and .webp, which are of the first act and give nothing of the end away.
# With SCENEs only those are drawn again; the others are in $WORK/parts from the last time (all are drawn if there is no SCENE). --take has the app draw
# the pictures of these scenes first. N is how many exposures a frame is made of.
#   SCENE   seconds       its pictures                      the lead's row
#   gather  0 to 9.2      takes.sh mac desk studio list     only "Start the lead"
#   line    9.2 to 15.5   takes.sh list                     only "Start the lead"
#   lead    15.5 to 18.45 takes.sh list                     yes, it is what is shown
#   sheet   18.45 to 27.5 takes.sh start list               yes, out of focus behind the sheet
#   end     27.5 to 34    takes.sh list                     yes, until it is dark (29 s)
#   more    34 to 48      windows.sh (WIN_HOST, WIN_FOLDER) only "Start the lead"
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); : "${WORK:?the folder with pics/ and fonts/}"; WORK=$(cd "$WORK" && pwd); export WORK
take=; if [ "$1" = --take ]; then take=1; shift; fi
song=$1; mkdir -p "$2" "$WORK/parts"; out=$(cd "$2" && pwd); shift 2
all="gather line lead sheet end more"; [ $# -gt 0 ] || set -- $all
span() { case $1 in gather) echo 0 9.2;; line) echo 9.2 15.5;; lead) echo 15.5 18.45;; sheet) echo 18.45 27.5;; end) echo 27.5 34;; more) echo 34 48;; *) echo "film.sh: no scene $1" >&2; return 1;; esac; }
takes() { case $1 in gather) echo mac desk studio list;; sheet) echo start list;; more) ;; *) echo list;; esac; }
for it; do span "$it" > /dev/null; done
if [ -n "$take" ]; then
  what=$(for it; do takes "$it" | tr ' ' '\n'; done | sort -u); [ -z "$what" ] || bash "$here/takes.sh" "$WORK/pics" $what
  case " $* " in *" more "*) bash "$here/windows.sh" "$WORK/pics";; esac
fi
python3 "$here/check.py"
for it; do CRF=${CRF:-13} nice -n 5 node "$here/render.cjs" whole "$WORK/parts/$it" movie "${N:-64}" $(span "$it") | tail -1; done
for it in $all; do echo "file '$WORK/parts/$it/whole-silent.mp4'"; done > "$WORK/parts/all.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$WORK/parts/all.txt" -c copy "$WORK/parts/whole.mp4" < /dev/null
python3 "$here/mix.py" "$song" "$WORK/parts/whole.mp4" "$out/battle-0.4.0.mp4"; rm "$WORK/parts/whole.mp4"
ffmpeg -v error -y -i "$out/battle-0.4.0.mp4" -vf scale=720:-2:flags=lanczos -c:v libx264 -preset slow -crf 25 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 128k -movflags +faststart "$out/battle-0.4.0-site.mp4" < /dev/null
nice -n 5 node "$here/render.cjs" whole "$WORK/parts/poster" still 96 2.2 > /dev/null
mv "$WORK/parts/poster/02.200.png" "$out/battle-0.4.0-poster.png"; python3 -c "import sys;from PIL import Image;Image.open(sys.argv[1]).save(sys.argv[2],quality=88,method=6)" "$out/battle-0.4.0-poster.png" "$out/battle-0.4.0-poster.webp"
ls -la "$out"
