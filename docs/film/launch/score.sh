#!/bin/bash
# score.sh SILENT.mp4 EFFECTS.wav MUSIC OUT.mp4: the film with its music, and the few effects of sound.py under it. -14 LUFS, true peak under -1.5 dB.
#
# The music isn't in the repository. It was made on a Mac by a model, ACE Music V1 Flash (Apple silicon, 41 s to load and some 20 s to make):
#
#   acemusic service start
#   acemusic run "Instrumental lo-fi house, 100 BPM, cozy and optimistic. Rounded bass line, soft four-on-the-floor kick, short Rhodes chords, \
#     vinyl-soft hats, tiny marimba motif. Lots of space, tasteful product film music. Quiet breakdown near two thirds, gentle ending with a \
#     held chord. No vocals." --lyrics-file lyrics.txt --duration 60 --seed 42 -o music.flac
#   acemusic service stop
#
# lyrics.txt has five lines with an empty one between each two: [intro] [instrumental] [break] [instrumental] [outro]
#
# It came out at 100 beats a minute to within 5 ms over the whole minute, with the first beat at 0, in C sharp major. Beat 16: the bass comes. 30: a
# breath. 32: the drums. 64: they go. 88: the last part. 95: its last sound, which is over by 96, and so is the film. Nothing of it is cut.
# Another run may come out differently, and then the scenes of film.html have to be cut to that.
set -euo pipefail
silent=$1 effects=$2 music=$3 out=$4
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
lasts=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$silent")
ffmpeg -v error -y -i "$music" -i "$effects" -filter_complex "[1]aresample=48000,volume=${EFFECTS_DB:--15}dB[e];[0]aresample=48000[m];[m][e]amix=inputs=2:duration=longest:normalize=0,atrim=0:$lasts,afade=t=out:st=$(echo "$lasts - 0.1" | bc):d=0.1" \
  -c:a pcm_f32le "$work/mix.wav"
said() { ffmpeg -hide_banner -i "$1" -map 0:a -af ebur128=peak=true -f null - 2>&1 | awk '/Integrated/ { i = 1 } i && /I:/ { l = $2 } i && /Peak:/ { p = $2 } END { print l, p }'; }
# What the limiter takes away makes it a little quieter, so more than once.
gain=0
for _ in 1 2 3 4; do
  ffmpeg -v error -y -i "$work/mix.wav" -af "volume=${gain}dB,aresample=192000,alimiter=limit=$(python3 -c 'print(10 ** (-2.2 / 20))'):attack=3:release=80:level=disabled:latency=1,aresample=48000" -c:a pcm_s24le "$work/loud.wav"
  read -r loud _ <<< "$(said "$work/loud.wav")"
  gain=$(echo "$gain - 14 - ($loud)" | bc)
done
ffmpeg -v error -y -i "$silent" -i "$work/loud.wav" -map 0:v -map 1:a -c:v copy -c:a aac_at -b:a 256k -t "$lasts" \
  -metadata title="battle" -metadata comment="The music was made with AI: ACE Music V1 Flash. The sessions are demos." -movflags +faststart "$out"
read -r loud peak <<< "$(said "$out")"
echo "$out: $loud LUFS, true peak $peak dB"
python3 -c 'import sys; loud, peak = map(float, sys.argv[1:]); sys.exit(abs(loud + 14) > .5 or peak > -1.5)' "$loud" "$peak" || { echo "score.sh: not as loud as it should be" >&2; exit 1; }
