#!/bin/bash
# pictures.sh [LANG…]   draws the pictures of the README and of the web site again, into docs/pictures: the real app with made-up sessions, in the background.
#               With languages only those of the web site, in these: NAME-LANG-LOOK.webp, and NAME-LOOK.webp in English. What is said in them is in examples/scene/LANG.txt;
#               the app has to speak it as well. The first picture of looking back is made with its clip, by docs/film/clip/clip.sh.
#               AT=FOLDER keeps the whole windows there, that these are cut out of. Look at each before you commit it. It needs Pillow (python3 -m pip install pillow), to make them small
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
python3 -c 'import PIL'
at=${AT:-$(mktemp -d /tmp/ba-pictures.XXXXXX)}
[ -n "${AT:-}" ] || trap 'rm -rf "$at"' EXIT
export SECONDS_MAX=170
drive() { bash "$here/tools/drive.sh" "$@"; }

# What the web site has is WebP without loss, which is a third smaller than PNG.
# PICTURE NAME [LEFT TOP RIGHT BOTTOM]   A line of text that the upper edge would cut through is left out.
keep() {
  local name=$2
  [[ $name == *.webp ]] || name=$name.png
  python3 -c '
import sys
from PIL import Image
it = Image.open(sys.argv[1]).convert("RGB")
if sys.argv[3:]:
    it = it.crop(tuple(int(n) for n in sys.argv[3:]))
    if "who_there" in sys.argv[2]:
        # Right of what the list throws its shadow on.
        wide, back = it.width, it.getpixel((it.width - 2, 2))
        cut = next(y for y in range(it.height) if it.crop((24, y, wide, y + 1)).getcolors(1))
        it.paste(back, (24, 0, wide, cut))
it = it.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
if sys.argv[2].endswith(".webp"): it.convert("RGB").save(sys.argv[2], lossless=True, quality=100, method=6)
else: it.save(sys.argv[2], optimize=True)
' "$1" "$here/docs/pictures/$name" "${@:3}"
}

# The window, the yellow row and what is under the terminal close by, two of the phone, and the crowded list for the card of a link (tools/site.py card).
site() {
  local lang=$1 of=-$1
  [ "$lang" != en ] || of=
  drive scene "$at" 9 "$lang"
  drive scene "$at" 9 crowd back near "$lang"
  drive scene "$at" 9 crowd back machines "$lang"
  drive scene "$at" 20 crowd "$lang"
  keep "$at/app-20-crowd$of-dark.png" "calls-$lang-dark" 0 170 600 1050
  mkdir -p "$at/phone$of"
  drive phone_page "$at/phone$of" readme "$lang" | grep -v GET
  for look in light dark; do
    keep "$at/app-9$of-$look.png" "waiting$of-$look.webp"
    keep "$at/near-$lang-list-$look.png" "who_list$of-$look.webp" 0 968 760 1658
    keep "$at/machines-$lang-$look.png" "machines$of-$look.webp" 0 265 760 1370
    keep "$at/near-$lang-there-$look.png" "who_there$of-$look.webp" 752 300 1728 990
    python3 -c '
import sys
from PIL import Image, ImageDraw
two = [Image.open(it).convert("RGB") for it in sys.argv[1:3]]
wide, high = two[0].size
both = Image.new("RGBA", (wide * 2 + 48, high), (128, 128, 128, 0))
for n, it in enumerate(two):
    mask = Image.new("L", (wide, high), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, wide - 1, high - 1), 56, fill=255)
    ImageDraw.Draw(it).rounded_rectangle((0, 0, wide - 1, high - 1), 56, outline=(128, 128, 128), width=2)
    both.paste(it, (n * (wide + 48), 0), mask)
both.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA").save(sys.argv[3], lossless=True, quality=100, method=6)
' "$at/phone$of/list-$look.png" "$at/phone$of/asks-$look.png" "$here/docs/pictures/phone$of-$look.webp"
  done
}
mkdir -p "$here/docs/pictures"
if [ $# -gt 0 ]; then
  for lang in "$@"; do site "$lang"; done
  exit
fi
site en
for it in "$here"/examples/scene/*.txt; do site "$(basename "$it" .txt)"; done
bash "$here/tools/drive.sh" scene "$at" 4 back found
bash "$here/tools/drive.sh" scene "$at" 9 talk
mkdir -p "$at/new" && BATTLE_LANGUAGE=en bash "$here/tools/drive.sh" new_page "$at/new" look some
bash "$here/tools/drive.sh" load_window "$at" pictures
# The card under the pointer, from the sessions of the film; and the page of the phone, in a Chrome of its own.
for look in light dark; do
  bash "$here/tools/drive.sh" film "$at/hover-$look" 0 1.5 size=790x600 area=0,0,660,462 scale=2 fps=10 list=272 calm open=offline over-export@0.4 "$(sed s/dark/calm/ <<< $look)"
  mv "$at/hover-$look/00014.png" "$at/hover-$look.png"
done
# Those of docs/ref/attention.md, in Korean. Each is cut to what the text is about, so that it can be read on a phone.
bash "$here/tools/drive.sh" scene "$at" 20 crowd focus ko
bash "$here/tools/drive.sh" scene "$at" 4 back found narrow ko
mkdir -p "$here/docs/pictures/attention"
for look in light dark; do
  while read -r from to left top right bottom; do
    keep "$at/$from-$look.png" "attention/$to-$look" "$left" "$top" "$right" "$bottom"
  done << 'E3'
app-20-crowd-ko calls-wide 0 0 2240 1400
app-20-crowd-ko calls 0 170 600 1050
app-20-crowd-ko calls-top 0 0 600 1050
app-20-crowd-ko rest 0 740 600 1140
app-20-crowd-focus-ko focus 0 0 600 1050
app-4-back-narrow-ko back 560 1080 1280 1400
E3
done
bash "$here/tools/drive.sh" close
for look in light dark; do
  python3 -c 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGBA").save(sys.argv[2], optimize=True)' "$here/out/pictures/close${AS:+-$AS}/close-working-card-$look.png" "$here/docs/pictures/attention/close-$look.png"
done
# The page for a new session, down to its last row.
for look in light dark; do
  python3 -c 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGB").crop((0, 0, 2000, 1120)).save(sys.argv[2], optimize=True)' "$at/new/new-some-1000-written-$look.png" "$here/docs/pictures/new-$look.png"
done
# What a link to the page shows, where links have pictures.
python3 -c '
import sys
from PIL import Image
Image.open(sys.argv[1]).convert("RGB").crop((0, 0, 2240, 1176)).resize((1200, 630), Image.Resampling.LANCZOS).save(sys.argv[2], optimize=True)
' "$at/app-20-crowd-ko-dark.png" "$here/docs/pictures/attention/card.png"
for look in light dark; do
  while read -r from to; do
    keep "$at/$from-$look.png" "$to-$look"
  done << 'E2'
app-4-back back
app-9-talk chat
busy-disk-en load
hover hover
E2
done
ls -l "$here/docs/pictures"
