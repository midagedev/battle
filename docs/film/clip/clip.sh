#!/bin/bash
# clip.sh [LANG] [dark|light] [wide|phone] [OUT.mp4]: the clip of looking back for the site, taken in battle itself and cut, in two minutes. phone is for a narrow page, taken
# in a narrow window. OUT is docs/pictures/look-back[-phone][-LANG].mp4 if it is not said (no -en), with the .webp beside it. What is said in it is in week.LANG.txt.
# What was taken stays in out/clip/LANG-LOOK-SHAPE, with sheet.png; CUT=1 only cuts it again.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd) lang=${1:-en} look=${2:-dark} shape=${3:-wide}
case $shape in wide) of= ;; phone) of=-phone ;; *) echo "wide or phone, not $shape" >&2; exit 2 ;; esac
name=look-back$of; [ "$lang" = en ] || name=$name-$lang
root=$(cd "$here/../../.." && pwd); out=${4:-$root/docs/pictures/$name.mp4} take=$root/out/clip/$lang-$look-$shape pictures=$root/out/clip/pictures
mkdir -p "$take" "$pictures" "$(dirname "$out")"
if [ -z "${CUT:-}" ]; then
  rm -f "$take"/take.mkv "$take"/marks.json "$take"/sheet.png
  # The film's letters aren't in the repository. Those of the system stand in for them.
  ln -sf /System/Library/Fonts/SFNS.ttf "$pictures/Anybody.ttf"
  python3 "$here/../find/pictures.py" "$pictures" "$pictures"
  SECONDS_MAX=${SECONDS_MAX:-170} "$root/tools/drive.sh" site_clip "$take" "$here/week.$lang.txt" "$pictures" "$lang" "$look" "$shape"
fi
python3 "$here/camera.py" "$take" "$out" "${QUALITY:-26}"
