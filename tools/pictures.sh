#!/bin/bash
# pictures.sh   draws the pictures of the README again, into docs/pictures: the real app with made-up sessions, in the background.
#               Look at each before you commit it. It needs Pillow (python3 -m pip install pillow), to make them small
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
python3 -c 'import PIL'
at=$(mktemp -d /tmp/ba-pictures.XXXXXX)
trap 'rm -rf "$at"' EXIT
export SECONDS_MAX=120
bash "$here/tools/drive.sh" scene "$at" 9
bash "$here/tools/drive.sh" scene "$at" 9 full crowd tiles
bash "$here/tools/drive.sh" scene "$at" 4 back found
bash "$here/tools/drive.sh" scene "$at" new
bash "$here/tools/drive.sh" load_window "$at" pictures
# The card under the pointer, from the sessions of the film; and the page of the phone, in a Chrome of its own.
for look in light dark; do
  bash "$here/tools/drive.sh" film "$at/hover-$look" 0 1.5 size=790x600 area=0,0,660,462 scale=2 fps=10 list=272 calm open=offline over-export@0.4 "$(sed s/dark/calm/ <<< $look)"
  mv "$at/hover-$look/00014.png" "$at/hover-$look.png"
done
mkdir -p "$at/phone"
bash "$here/tools/drive.sh" phone_page "$at/phone" readme | grep -v GET
mkdir -p "$here/docs/pictures"
for look in light dark; do
  while read -r from to; do
    python3 -c '
import sys
from PIL import Image
Image.open(sys.argv[1]).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(sys.argv[2], optimize=True)
' "$at/$from-$look.png" "$here/docs/pictures/$to-$look.png"
  done << 'E2'
app-9 waiting
app-9-crowd-tiles-full tiles
app-4-back back
app-new new
busy-disk-en load
hover hover
E2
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
both.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(sys.argv[3], optimize=True)
' "$at/phone/list-$look.png" "$at/phone/asks-$look.png" "$here/docs/pictures/phone-$look.png"
done
ls -l "$here/docs/pictures"
