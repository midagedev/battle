#!/usr/bin/env python3
"""camera.py TAKE OUT.mp4 [QUALITY]: the clip out of what examples/site_clip.rt took (TAKE/take.mkv, TAKE/marks.json), with a camera that goes nearer where there is
something to read, so that it can be read on a phone. Beside it OUT.webp, the first picture, and TAKE/sheet.png, a picture for each half second.
Nothing is added to what the app drew."""
import json, pathlib, subprocess, sys
from PIL import Image, ImageDraw

take, out, quality = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), (sys.argv + ["26"])[3]
said = json.load(open(take / "marks.json")); mark = dict(said["marks"])
# Left out: when the hand stops after it went fast, the app takes the card at the hand away for half a second and brings the same one again. Seconds after a step began.
LEFT_OUT = [("there", -.18, .44)]
skip = set()
for name, a, b in LEFT_OUT: skip |= set(range(mark[name] + round(a * 60), mark[name] + round(b * 60)))
mark = {name: at - sum(n < at for n in skip) for name, at in mark.items()}
W, H = said["size"]; S = 2; is_phone = W < 600; OUT = (960, 1200) if is_phone else (1440, 900)
# When it begins to move, how long, how near, and to what point of the window: seconds after a step began. It is all of the window at first and at the end; where
# one has no time it is a cut: from the card with the picture to the same picture in its conversation.
WAY = [("now", 0, 0, 1, 600, 375), ("there", -.35, .9, 1.42, 600, 480), ("found", .1, .9, 1, 600, 375), ("next", .0, 1.1, 1.25, 600, 430), ("return", 0, 0, 1.35, 605, 200), ("return", .55, 1, 1, 600, 375)]
# In the narrow window all can be read as it is.
if is_phone: WAY = [("now", 0, 0, 1, W / 2, H / 2)]
def smooth(t): t = min(max(t, 0), 1); return t * t * t * (t * (6 * t - 15) + 10)
def at(n):
    now = None
    for name, after, long, near, x, y in WAY:
        begin = mark[name] + after * 60; to = (W / near, x, y)
        p = 1.0 if now is None or not long and n >= begin else 0.0 if not long else smooth((n - begin) / (long * 60))
        now = to if now is None else tuple(a + (b - a) * p for a, b in zip(now, to))
    wide, x, y = now; high = wide * H / W
    left, top = min(max(x - wide / 2, 0), W - wide), min(max(y - high / 2, 0), H - high)
    return tuple(it * S for it in (left, top, left + wide, top + high))

read = subprocess.Popen(["ffmpeg", "-v", "error", "-i", take / "take.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
write = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % OUT, "-r", "60", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-an", "-c:v", "libx264", "-preset", "veryslow",
    "-crf", quality, "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
SMALL = (OUT[0] // 2, OUT[1] // 2); w, h = SMALL[0] + 8, SMALL[1] + 28; across = 6 if is_phone else 4
size, count, sheet = W * S * H * S * 3, mark["end"], []
n = -1
for taken in range(count + len(skip)):
    data = read.stdout.read(size)
    if len(data) < size: raise SystemExit(f"the take has only {taken} pictures")
    if taken in skip: continue
    n += 1
    it = Image.frombuffer("RGB", (W * S, H * S), data).resize(OUT, Image.LANCZOS, at(n))
    if n == 0: it.save(out.with_suffix(".webp"), quality=82, method=6)
    if n % 30 == 0: sheet.append((n / 60, it.resize(SMALL, Image.LANCZOS)))
    write.stdin.write(it.tobytes())
write.stdin.close(); read.stdout.close(); read.terminate()
if write.wait(): raise SystemExit("ffmpeg")
rows = -(-len(sheet) // across); all = Image.new("RGB", (across * w, rows * h), "#777"); d = ImageDraw.Draw(all)
for k, (t, it) in enumerate(sheet): x, y = k % across * w + 4, k // across * h + 24; all.paste(it, (x, y)); d.text((x, y - 18), f"{t:.1f} s", fill="white", font_size=16)
all.save(take / "sheet.png")
print(f"{count / 60:.1f} s, {out.stat().st_size / 1e6:.2f} MB, the first picture {out.with_suffix('.webp').stat().st_size / 1000:.0f} kB; {take / 'sheet.png'}")
