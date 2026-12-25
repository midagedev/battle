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
bash "$here/tools/drive.sh" scene "$at" 4 back found
bash "$here/tools/drive.sh" scene "$at" 9 talk
bash "$here/tools/drive.sh" scene "$at" new
bash "$here/tools/drive.sh" load_window "$at" pictures
# The card under the pointer, from the sessions of the film; and the page of the phone, in a Chrome of its own.
for look in light dark; do
  bash "$here/tools/drive.sh" film "$at/hover-$look" 0 1.5 size=790x600 area=0,0,660,462 scale=2 fps=10 list=272 calm open=offline over-export@0.4 "$(sed s/dark/calm/ <<< $look)"
  mv "$at/hover-$look/00014.png" "$at/hover-$look.png"
done
# Those of docs/ref/attention.md, in Korean, and the crowded list of the web site in both languages. Each is cut to what the text is about, so that it can be read on a phone.
bash "$here/tools/drive.sh" scene "$at" 20 crowd
bash "$here/tools/drive.sh" scene "$at" 20 crowd ko
bash "$here/tools/drive.sh" scene "$at" 20 crowd focus ko
bash "$here/tools/drive.sh" scene "$at" 4 back found narrow ko
mkdir -p "$here/docs/pictures/attention"
for look in light dark; do
  while read -r from to left top right bottom; do
    python3 -c '
import sys
from PIL import Image
box = tuple(int(it) for it in sys.argv[3:])
Image.open(sys.argv[1]).convert("RGB").crop(box).quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(sys.argv[2], optimize=True)
' "$at/$from-$look.png" "$here/docs/pictures/attention/$to-$look.png" "$left" "$top" "$right" "$bottom"
  done << 'E3'
app-20-crowd-ko calls-wide 0 0 2240 1400
app-20-crowd-ko calls 0 170 600 1050
app-20-crowd-ko ../calls-ko 0 170 600 1050
app-20-crowd ../calls-en 0 170 600 1050
app-20-crowd-ko calls-top 0 0 600 1050
app-20-crowd-ko rest 0 740 600 1140
app-20-crowd-focus-ko focus 0 0 600 1050
app-4-back-narrow-ko back 560 1080 1280 1400
E3
done
bash "$here/tools/drive.sh" close
for look in light dark; do
  python3 -c 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGBA").save(sys.argv[2], optimize=True)' "$here/out/pictures/close/close-working-card-$look.png" "$here/docs/pictures/attention/close-$look.png"
done
# What a link to the page shows, where links have pictures.
python3 -c '
import sys
from PIL import Image
Image.open(sys.argv[1]).convert("RGB").crop((0, 0, 2240, 1176)).resize((1200, 630), Image.Resampling.LANCZOS).save(sys.argv[2], optimize=True)
' "$at/app-20-crowd-ko-dark.png" "$here/docs/pictures/attention/card.png"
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
app-4-back back
app-9-talk chat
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
