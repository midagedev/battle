#!/bin/bash
# make.sh DIR [draft] [keep]: the whole film from nothing, into DIR: takes/, battle-launch.mp4 with music, the same with -effects (no
# music) and -silent, two sheets, scenes.json (the name, the beginning and the length of each scene, in seconds), and for the README the
# first 14.4 seconds as readme.mp4 and readme.webp, with poster.png.
# DIR has fonts/Anybody.ttf (OFL, github.com/google/fonts) and facts.md already. `keep` takes the pictures that are there.
# MUSIC=the music (score.sh says how it was made; without it there is no battle-launch.mp4).
# CLAIMS_FILE=claims.md of the comparison; PLAYWRIGHT=the folder of a playwright-core on this Mac. python3 needs numpy; img2webp comes with libwebp.
# Some 20 minutes on a busy Mac: the takes 15, and the rest 5. The takes are 2.5 GB.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
dir=$(cd "$1" && pwd)
draft= keep= name=launch
for it in "${@:2}"; do case $it in draft) draft=draft name=draft ;; keep) keep=1 ;; *) echo "make.sh: what is $it?" >&2; exit 64 ;; esac; done
export FACTS=$dir/facts.md
work=$dir/work
rm -rf "$work"; mkdir -p "$work"
page() { nice -n 10 node "$here/render.cjs" "$dir/takes" "$dir/fonts" "$@"; }
[ -n "$keep" ] || "$here/takes.sh" "$dir/takes"
nice -n 10 "$here/check.sh" "$dir/takes" "$dir/fonts" $draft | tee "$dir/check.txt"
page "$work" movie
page "$work" sounds
python3 "$here/sound.py" "$work/sounds.json" "$work/film.wav"
mv "$work/film.mp4" "$dir/battle-$name-silent.mp4"
ffmpeg -v error -y -i "$dir/battle-$name-silent.mp4" -i "$work/film.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart "$dir/battle-$name-effects.mp4"
[ -z "${MUSIC:-}" ] || "$here/score.sh" "$dir/battle-$name-silent.mp4" "$work/film.wav" "$MUSIC" "$dir/battle-$name.mp4"
python3 - "$work/sounds.json" > "$dir/scenes.json" <<'PY'
import json, sys
it = json.load(open(sys.argv[1]))
print(json.dumps({"lasts": round(it["lasts"], 3), "beat": 0.6, "scenes": [{"name": one["id"], "start": round(one["from"], 3), "lasts": round(one["to"] - one["from"], 3)} for one in it["scenes"]]}, indent=1))
PY
# Each scene at its beginning, middle and end; and the middles as wide as a phone shows them.
times=$(python3 -c 'import json,sys
for it in json.load(open(sys.argv[1]))["scenes"]: print(*(f"{it["from"]+(it["to"]-it["from"])*p:.2f}" for p in (.12,.4,.88)))' "$work/sounds.json")
page "$work/still" still $times
ffmpeg -v error -y -pattern_type glob -i "$work/still/*.png" -vf "scale=480:-1:flags=lanczos,tile=6x7:padding=8:color=0x888888" -frames:v 1 "$dir/sheet.png"
ffmpeg -v error -y -pattern_type glob -i "$work/still/*.png" -vf "scale=390:-1:flags=lanczos,select='not(mod(n-1\,3))',tile=5x3:padding=12:color=0x888888" -frames:v 1 "$dir/sheet-390.png"
# The README's: a page on GitHub shows no mp4 of the repository's own, but a webp.
page "$work/still" still 2.4
cp "$work/still/02.40.png" "$dir/poster.png"
ffmpeg -v error -y -t 14.4 -i "$dir/battle-$name-silent.mp4" -an -vf "fps=30,scale=1280:-2:flags=lanczos" -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart "$dir/readme.mp4"
mkdir "$work/loop"
ffmpeg -v error -y -t 14.4 -i "$dir/battle-$name-silent.mp4" -vf "fps=15,scale=1120:-2:flags=lanczos" "$work/loop/%04d.png"
img2webp -loop 0 -d 67 -lossy -q 60 -m 4 "$work"/loop/*.png -o "$dir/readme.webp" > /dev/null
rm -rf "$work"
ls -l "$dir"/battle-$name*.mp4 "$dir"/readme.* "$dir/poster.png"
