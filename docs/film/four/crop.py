#!/usr/bin/env python3
"""crop.py TAKES OUT: the app's pictures as lossless webp. For the first trial, the two lines at the foot of the list (this Mac's login and load) are covered with the list's own ground."""
import sys, glob, os, json, shutil, hashlib
from PIL import Image
takes, out = sys.argv[1:]
os.makedirs(out + "/open", exist_ok=True)
for path in sorted(glob.glob(takes + "/*.png") + glob.glob(takes + "/open/*.png")):
    a = Image.open(path).convert("RGB")
    if "mirror" not in path and "start-" not in path:
        ground = a.getpixel((20, a.height - 8))
        a.paste(ground, (0, a.height - 74 * 4, 279 * 4, a.height))
    a.save(out + path[len(takes):-3] + "webp", lossless=True, method=2)
# The studio of the first acts is a machine of which nothing is said yet: no lights of a Mac are drawn on it, as it has none.
for path in glob.glob(out + "/studio-*.webp"):
    a = Image.open(path); a.paste(a.getpixel((20, 100)), (0, 0, 72 * 4, 28 * 4)); a.save(path, lossless=True, method=2)
for path in glob.glob(takes + "/*.json"): shutil.copy(path, out)
# Of the pictures of the motion only those that differ; open.json says which one belongs to each sixtieth of a second.
seen, order = {}, []
for path in sorted(glob.glob(out + "/open/*.webp")):
    key = hashlib.sha256(Image.open(path).tobytes()).hexdigest()
    if key in seen: os.remove(path)
    order.append(seen.setdefault(key, os.path.basename(path)[:-5]))
if order: json.dump(order, open(out + "/open.json", "w"))
