#!/bin/bash
# site.sh FILM VERSION [SECOND]: the small film for the site and its poster, docs/pictures/film-VERSION.mp4 and .webp. The poster is the picture at SECOND.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); to="$here/../../pictures/film-$2"
ffmpeg -v error -y -i "$1" -vf scale=1280:-2:flags=lanczos -c:v libx264 -preset slow -crf 29 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 128k -movflags +faststart "$to.mp4" < /dev/null
png=$(mktemp -d)/poster.png; ffmpeg -v error -y -ss "${3:-10.3}" -i "$1" -frames:v 1 -update 1 "$png" < /dev/null
python3 -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').resize((1280, 720), Image.LANCZOS).save(sys.argv[2], quality=80, method=6)" "$png" "$to.webp"; rm -f "$png"
ls -la "$to".*
