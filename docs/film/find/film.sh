#!/bin/bash
# film.sh SONG [EXPOSURES]: the whole film with its sound, into $WORK: film.mp4, and with SHORT=1 film-short.mp4, which has no third act. 64 exposures a picture are the final quality.
# OTHER=song.flac: the same film with another song, too, as film-music-2.mp4.
# Before it: takes.sh (the app's pictures) and arrange.py (the song).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); : "${WORK:?the folder with pics/ and fonts/}"; export WORK; song=$1 n=${2:-64}
name=film to=48; if [ -n "${SHORT:-}" ]; then name=film-short to=36; fi
export CARDS=${CARDS:-${TAKES:-$here/../../../out/f41}/back/cards.json}
python3 "$here/check.py"
nice -n 10 node "$here/render.cjs" whole "$WORK/tmp/$name" movie "$n" 0 "$to"
python3 "$here/mix.py" "$song" "$WORK/tmp/$name/whole-silent.mp4" "$WORK/$name.mp4" 0 "$to"
[ -z "${OTHER:-}" ] || python3 "$here/mix.py" "$OTHER" "$WORK/tmp/$name/whole-silent.mp4" "$WORK/$name-music-2.mp4" 0 "$to"
