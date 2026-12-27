#!/usr/bin/env python3
"""sheet.py OUT.png WIDE COLUMNS PICTURE...: pictures side by side, each with its name (the time)."""
import sys, os
from PIL import Image, ImageDraw
out, wide, cols, *all = sys.argv[1:]; wide, cols = int(wide), int(cols)
high = round(wide * 1350 / 1080); s = Image.new("RGB", (cols * (wide + 6), -(-len(all) // cols) * (high + 6)), (120, 120, 120)); d = ImageDraw.Draw(s)
for n, f in enumerate(all):
    a = Image.open(f).convert("RGB").resize((wide, high), Image.LANCZOS); x, y = n % cols * (wide + 6), n // cols * (high + 6); s.paste(a, (x, y)); d.text((x + 6, y + high - 14), os.path.basename(f)[:-4], fill=(255, 120, 90))
s.save(out)
