#!/usr/bin/env python3
"""opening.py FOLDER OUT: makes OUT.mp4 and OUT-frames.png of what `tools/drive.sh opening film FOLDER` has taken: each picture stays as
long as it did, and on the sheet there is one for every 60 ms of what matters, cut to the three and their words."""
import os
import subprocess
import sys

folder, out = sys.argv[1:3]
SCENES = ["0.1", "0.5", "3", "10", "fails"]
# What of each is on the sheet, in seconds: (from, to).
SHEET = {"0.1": [(0, 0.42)], "0.5": [(0.12, 0.96)], "3": [(0.12, 0.96), (1.44, 2.28), (2.88, 3.3)], "10": [(7.8, 8.22), (9.84, 10.26)], "fails": [(1.2, 2.04)]}


def run(*words): subprocess.run(["ffmpeg", "-v", "error", "-y", *words], check=True)


def pictures(scene):
    at = os.path.join(folder, scene)
    return [(int(it[:-4]) / 1000, os.path.join(at, it)) for it in sorted(os.listdir(at)) if it.endswith(".png")]


with open(f"{out}.txt", "w") as list_:
    for scene in SCENES:
        all_ = pictures(scene)
        for (at, path), (after, _) in zip(all_, all_[1:] + [(all_[-1][0] + 0.03, "")]):
            list_.write(f"file '{os.path.abspath(path)}'\nduration {after - at:.3f}\n")
run("-f", "concat", "-safe", "0", "-i", f"{out}.txt", "-vf", "fps=60,scale=1000:-2", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", f"{out}.mp4")
os.remove(f"{out}.txt")

rows = []
for scene in SCENES:
    all_ = pictures(scene)
    for begins, ends in SHEET[scene]:
        row = []
        for n in range(15):
            at = begins + n * 0.06
            row += ["-i", min(all_, key=lambda it: abs(it[0] - at))[1]] if at <= ends + 0.001 else ["-f", "lavfi", "-i", "color=gray:s=2000x1240"]
        path = f"{out}-{len(rows)}.png"
        # The window is 1000 wide and its list 280; the three are in the middle of the rest.
        cut = "".join(f"[{n}]crop=600:420:980:300,scale=240:-1,setsar=1[p{n}];" for n in range(15))
        run(*row, "-filter_complex", cut + "".join(f"[p{n}]" for n in range(15)) + "hstack=15", "-frames:v", "1", path)
        rows.append(path)
run(*[it for path in rows for it in ("-i", path)], "-filter_complex", f"vstack={len(rows)}", "-frames:v", "1", f"{out}-frames.png")
for path in rows: os.remove(path)
