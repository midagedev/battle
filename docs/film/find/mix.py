#!/usr/bin/env python3
"""mix.py SONG PICTURE OUT [FROM TO]: the sound of the film below its picture: the song that arrange.py has put together, which holds its breath before the row calls (9.5 s) and
while the one line hangs before the eye (23 s), and few and soft sounds of its own on what is seen. -14 LUFS, at most -1 dBTP. With FROM and TO the picture has only these seconds
of the film. SHORT=1: without the third act, 29 to 41 s. CARDS: cards.json, by which the week ticks as it is turned."""
import json, os, re, subprocess, sys
import numpy as np
R = 48000; song, film, out = sys.argv[1:4]; A, Z = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 4 else (0, 48); LONG = 48; SHORT = bool(os.environ.get('SHORT')); N = LONG * R
def read(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "2", "-ar", str(R), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).astype(float)
y = np.zeros((N, 2)); x = read(song)[:N]; y[:len(x)] = x
rng = np.random.default_rng(4)
def band(v, a, b, soft=.35):
    F = np.fft.rfft(v, axis=0); q = np.maximum(np.fft.rfftfreq(len(v), 1 / R), 1); g = 1 / (1 + (a / q) ** 4) / (1 + (q / b) ** 4)
    return np.fft.irfft(F * (g if v.ndim == 1 else g[:, None]), len(v), axis=0)
def ramp(points): return np.interp(np.arange(N) / R, *zip(*points))
# Two breaths: what still rings goes behind a wall, and away. While the week is turned the song goes a little behind it, and comes back where it stops.
def breath(y, a, z):
    wall = ramp([(0, 0), (a - .02, 0), (a + .04, 1), (z - .015, 1), (z, 0), (LONG, 0)])[:, None]; low = ramp([(0, 1), (a, 1), (a + (z - a) * .75, .10), (z - .03, 0), (z, 1), (LONG, 1)])[:, None]
    return y * (1 - wall) + band(y, 20, 420) * .8 * wall * low
y = breath(breath(y, 9.5, 10), 23, 24)
far = ramp([(0, 0), (29, 0), (30, .75), (33.5, .1), (36, .1), (37.4, .8), (37.99, .8), (38, 0), (LONG, 0)])[:, None]; y = y * (1 - far) + band(y, 20, 900) * far * ramp([(0, 1), (36.5, 1), (37.7, .45), (37.99, .3), (38, 1), (LONG, 1)])[:, None]
def tone(f, d, s, f2=None): t = np.arange(int(s * R)) / R; return np.sin(2 * np.pi * np.cumsum(np.linspace(f, f2 or f, len(t))) / R) * np.exp(-t / d) * np.minimum(t / .001, 1)
def noise(s, d, a, b): n = int(s * R); v = band(rng.normal(size=n), a, b); return v / np.abs(v).max() * np.exp(-np.arange(n) / R / d)
def swell(s, a, b, up=.6): n = int(s * R); v = noise(s, 99, a, b); p = np.arange(n) / n; return v * np.where(p < up, (p / up) ** 2, ((1 - p) / (1 - up)) ** 2)
def add(*all): v = np.zeros(max(len(it) for it in all)); [v.__setitem__(slice(0, len(it)), v[:len(it)] + it) for it in all]; return v
KIND = {
    "row": lambda i: add(.10 * noise(.12, .012, 900, 4200), .15 * tone(210 + 14 * (i % 4), .035, .14, 118)),   # something falls into its place
    "hit": lambda i: add(.42 * tone(92, .17, .8, 42), .10 * noise(.14, .02, 500, 3500)),
    "coin": lambda i: add(.10 * tone(1560, .06, .3), .05 * tone(2340, .05, .3), .06 * noise(.1, .008, 2500, 7000)),  # a press
    "tick": lambda i: add(.055 * tone(980 + 60 * (i % 5), .02, .1), .05 * noise(.05, .006, 1800, 6500)),
    "key": lambda i: (.035 + .012 * (i * 7 % 3)) * noise(.05, .007, 1200, 5200),
    "notch": lambda i: add(.030 * tone(1240 + 40 * (i % 3), .010, .06), .045 * noise(.04, .004, 1500, 5200)),
    "whip": lambda i: .085 * swell(.24, 350, 2600), "sweep": lambda i: .06 * swell(.8, 300, 2400, .4),
    "down": lambda i: .20 * tone(420, .16, .5, 70), "up": lambda i: .13 * tone(196, .22, .7, 392) + .05 * tone(392, .22, .7, 784),
    "pop": lambda i: add(.13 * tone(300 + 26 * i, .045, .18, 520 + 45 * i), .05 * noise(.07, .008, 1500, 6000)),
}
# What is seen when. (kind, second of its attack, place from left to right, how loud)
LETTERS = [21 + n * .25 for n in range(9)]
SEEN = [("tick", t, .1, .7) for t in (.55, .85, 1.3, 1.6, 2.2, 2.8)] + [("whip", .75, -.4, .6)] + [("key", 1.55 + n * .058, -.1, 1.1) for n in range(1, 20)] + [("row", 3.5, .3, .9)] \
    + [("tick", 4.5 + n * .5, .25, .55 + .07 * n) for n in range(1, 10)] + [("hit", 10, .1, .8), ("up", 10, .1, 1), ("coin", 10.12, -.3, 1), ("coin", 10.5, -.2, 1.4), ("whip", 10.62, 0, 1.2), ("row", 11.32, -.3, .9)] \
    + [("key", 11.55 + n * .048, 0, 1.7) for n in range(1, 20)] + [("coin", 12.5, .1, .8), ("sweep", 12.95, 0, .7)] \
    + [("tick", 14.6, 0, 1), ("down", 16.2, 0, .5), ("coin", 17.62, -.3, 1), ("hit", 18, .2, .5), ("coin", 18, .3, 1.2), ("whip", 18.06, 0, .8)] + [("row", 18.62 + n * .19, -.4 + n * .13, .8) for n in range(7)] + [("whip", 20.42, 0, .6)] \
    + [("key", t, -.2, 2.2) for t in LETTERS] + [("whip", t - .02, (-.5, .5)[n % 2], .55 + .07 * n) for n, t in enumerate(LETTERS[1:-1])] + [("tick", 23, .2, 1.6)] \
    + [("sweep", 23.1, .3, .8), ("whip", 23.8, 0, 1.4), ("hit", 24, -.1, 1.15), ("row", 24, -.1, 1.5)] + [("coin", 26, -.2, 1), ("whip", 26.1, .2, 1), ("row", 26.7, .2, 1)] \
    + ([] if SHORT else [("sweep", 29, 0, .7), ("hit", 38, 0, 1.1), ("up", 38, 0, 1), ("row", 38, 0, 1.4)]) + [("sweep", 41.1, 0, .8), ("hit", 43, 0, .5)]
# The week as a wheel: a tick for every hundredth of the bar that it is turned by, so that the ear hears how fast it goes, and that it stops.
if os.environ.get('CARDS') and not SHORT:
    q = [it["part"] for it in json.load(open(os.environ['CARDS']))]; last = int(q[0] * 120)
    for n, p in enumerate(q):
        if int(p * 120) != last: last = int(p * 120); SEEN.append(("notch", 29.08 + n / 60, p * 1.4 - .7, .9))
for i, (kind, at, place, loud) in enumerate(SEEN):
    v = KIND[kind](sum(1 for it in SEEN[:i] if it[0] == kind)) * loud; p = round(at * R); v = v[:N - p]
    y[p:p + len(v)] += v[:, None] * np.array([np.cos((place + 1) * np.pi / 4), np.sin((place + 1) * np.pi / 4)]) * 1.2
if SHORT: y = np.concatenate([y[:29 * R], y[41 * R:]]); LONG = 36; N = LONG * R; Z = min(Z, 36); n = int(.02 * R)
gate = ramp([(0, 0), (A, 0), (A + .02, 1), (Z - .5, 1), (Z - .02, 0), (max(LONG, Z), 0)] if A or Z < LONG else [(0, 0), (.012, 1), (LONG - .7, 1), (LONG - .02, 0), (LONG, 0)])[:, None]
raw = ["-f", "f32le", "-ar", str(R), "-ac", "2", "-i", "-"]
def limited(v):
    b = subprocess.run(["ffmpeg", "-v", "error", *raw, "-af", "aresample=192000,alimiter=limit=0.79:attack=3:release=80:level=false:latency=true,aresample=48000", "-f", "f32le", "-"], input=v.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    b = np.frombuffer(b, np.float32).reshape(-1, 2).astype(float); w = np.zeros((N, 2)); w[:min(N, len(b))] = b[:N]; return w * gate
def heard(f, v=None):
    s = subprocess.run(["ffmpeg", "-hide_banner", *(raw if v is not None else ["-i", f]), "-map", "0:a", "-af", "loudnorm=I=-14:TP=-1:print_format=json", "-f", "null", "-"], input=None if v is None else v.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    j = json.loads(re.search(r"\{[^{}]*\}", s)[0]); return float(j["input_i"]), float(j["input_tp"])
g = 1.0
for _ in range(5): z = limited(y * gate * g); g *= 10 ** ((-14 - heard("", z)[0]) / 20)
z = limited(y * gate * g)[round(A * R):round(Z * R)]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, *raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", out], input=z.astype(np.float32).tobytes(), check=True)
i, tp = heard(out); print(f"{out}: {i:.1f} LUFS, {tp:.1f} dBTP, gain {20 * np.log10(g):.1f} dB")
