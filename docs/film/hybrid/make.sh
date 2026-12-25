#!/bin/bash
# make.sh DIR MUSIC.flac [keep]: the film about the conversation above the terminal, as DIR/battle-read-above.mp4: 30.6 s, 1080 by 1350, 60 frames a second, for a
# phone's timeline. `keep` takes the pictures that are in DIR/take and DIR/phone. PLAYWRIGHT as in render.cjs; python3 needs numpy and Pillow. Some six minutes, and 1 GB in DIR/take.
#
# The music was made on a Mac by a model, ACE Music V1 Flash, and isn't in the repository. lyrics.txt: [intro] [instrumental] [instrumental] [outro], an empty line between.
#   acemusic run "Instrumental warm electronic, 100 BPM, calm and curious. Round soft bass, short muted synth plucks, light soft kick, quiet hats, small Rhodes chords. \
#     Lots of space, tasteful product film music. Starts at once with a soft pluck motif, the bass comes early, gentle ending with a held chord. No vocals." \
#     --lyrics-file lyrics.txt --duration 32 --seed 23 -o music.flac
# It gets louder at 9.6 s, where the film goes from reading to writing. What happens is on its beat, 0.6 s; it starts 0.07 s late for that.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd) dir=$(cd "$1" && pwd) music=$2
if [ "${3:-}" != keep ]; then rm -rf "$dir/take"; SECONDS_MAX=900 "$here/../../../tools/drive.sh" film_chat "$dir/take" 60
  rm -rf "$dir/phone"; mkdir "$dir/phone"; SECONDS_MAX=900 "$here/../../../tools/drive.sh" phone_page "$dir/phone" reel 60 | grep -v POST; fi
node "$here/render.cjs" "$dir/take" "$dir/out" movie 60
python3 "$here/../launch/sound.py" "$dir/out/sounds.json" "$dir/out/film.wav"
ffmpeg -v error -y -i "$music" -af "adelay=70:all=1,atrim=0:30.6,afade=t=out:st=29.4:d=1.2" "$dir/out/music.wav"
EFFECTS_DB=-20 "$here/../launch/score.sh" "$dir/out/film.mp4" "$dir/out/film.wav" "$dir/out/music.wav" "$dir/battle-read-above.mp4"
