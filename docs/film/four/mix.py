#!/usr/bin/env python3
"""mix.py SONG PICTURE OUT: the sound of the whole film below its picture: the song that cutsong.py has cut, which goes dull while the line is down (12 to 14 s), and few
and soft sounds of its own on the beats of what is seen. -14 LUFS, at most -1 dBTP, and nothing at all from 33.6 to 36 s."""
import json, re, subprocess, sys
import numpy as np
R = 48000; song, film, out = sys.argv[1:]; LONG = 48; N = LONG * R
def read(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "2", "-ar", str(R), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).astype(float)
y = np.zeros((N, 2)); x = read(song)[:N]; y[:len(x)] = x
rng = np.random.default_rng(4)
def band(v, a, b, soft=.35):
    F = np.fft.rfft(v, axis=0); q = np.maximum(np.fft.rfftfreq(len(v), 1 / R), 1); g = 1 / (1 + (a / q) ** 4) / (1 + (q / b) ** 4)
    return np.fft.irfft(F * (g if v.ndim == 1 else g[:, None]), len(v), axis=0)
def ramp(points): return np.interp(np.arange(N) / R, *zip(*points))
# The song all but stops from 24 to 28 s, where the models are chosen: its own beginning, which is on the same bars, goes on below.
y += np.roll(y, 20 * R, axis=0) * ramp([(0, 0), (24, 0), (24.4, .9), (27.6, .9), (28, 0), (LONG, 0)])[:, None]
# Without its line, the song is behind a wall.
wall = ramp([(0, 0), (11.98, 0), (12.06, 1), (13.97, 1), (14.0, 0), (LONG, 0)])[:, None]; y = y * (1 - wall) + band(y, 20, 380) * .5 * wall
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
    "whip": lambda i: .085 * swell(.24, 350, 2600), "sweep": lambda i: .06 * swell(.8, 300, 2400, .4),
    "down": lambda i: .20 * tone(420, .16, .5, 70), "up": lambda i: .13 * tone(196, .22, .7, 392) + .05 * tone(392, .22, .7, 784),
    "pop": lambda i: add(.13 * tone(300 + 26 * i, .045, .18, 520 + 45 * i), .05 * noise(.07, .008, 1500, 6000)),
}
# What is seen when. (kind, second of its attack, place from left to right, how loud)
SEEN = [("coin", 0, -.2, .8), ("whip", .30, 0, 1), ("coin", .5, .3, .7), ("whip", .80, 0, 1), ("coin", 1, -.3, .7), ("whip", 1.36, 0, 1.2)] \
    + [("row", t, p, 1) for t, p in ((5.5, -.3), (5.75, .3), (6, -.2), (6.25, .3), (6.5, -.3), (6.75, .2), (7, -.2), (7.25, .2))] + [("hit", 8, 0, 1), ("row", 8, 0, 1)] \
    + [("coin", 10, -.3, 1), ("coin", 11, .3, .8), ("tick", 11.25, .3, 1), ("tick", 11.5, .3, 1), ("down", 12, -.2, 1), ("up", 14, -.2, 1), ("tick", 14, .3, 1.3), ("tick", 14.25, .3, 1.3), ("tick", 14.5, .3, 1.3), ("coin", 15.5, -.3, .7)] \
    + [("key", 15.8 + n * .0625, .25, 1) for n in range(16)] + [("tick", 17, .25, 1), ("whip", 17.1, 0, .8), ("row", 17.5, -.3, 1.4), ("sweep", 18.3, 0, 1)] \
    + [("pop", at - .02, -.15 + .06 * n, 1) for n, at in enumerate((19.5, 19.75, 20, 20.5, 21.25, 22))] + [("pop", 23.98 + n * .5, -.1 + .1 * n, .8) for n in range(3)] \
    + [("coin", 27.5, .3, 1), ("whip", 27.72, 0, .8), ("coin", 29.5, 0, 1.1), ("whip", 29.55, 0, .7)] \
    + [("coin", 36, -.3, .9), ("tick", 37, .1, 1.6), ("tick", 37.25, .25, 1.6), ("tick", 37.5, .4, 1.6), ("sweep", 37.95, 0, 1.6), ("hit", 38, 0, 1), ("coin", 42, -.3, 1), ("tick", 42.5, .3, 1), ("tick", 43, .3, 1)]
for i, (kind, at, place, loud) in enumerate(SEEN):
    v = KIND[kind](sum(1 for it in SEEN[:i] if it[0] == kind)) * loud; p = round(at * R); v = v[:N - p]
    y[p:p + len(v)] += v[:, None] * np.array([np.cos((place + 1) * np.pi / 4), np.sin((place + 1) * np.pi / 4)]) * 1.2
gate = ramp([(0, 0), (.012, 1), (33.2, 1), (33.6, 0), (35.999, 0), (36, 1), (47.3, 1), (47.98, 0), (LONG, 0)])[:, None]
raw = ["-f", "f32le", "-ar", str(R), "-ac", "2", "-i", "-"]
def limited(v):
    b = subprocess.run(["ffmpeg", "-v", "error", *raw, "-af", "aresample=192000,alimiter=limit=0.79:attack=3:release=80:level=false:latency=true,aresample=48000", "-f", "f32le", "-"], input=v.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    b = np.frombuffer(b, np.float32).reshape(-1, 2).astype(float); w = np.zeros((N, 2)); w[:min(N, len(b))] = b[:N]; return w * gate
def heard(f, v=None):
    s = subprocess.run(["ffmpeg", "-hide_banner", *(raw if v is not None else ["-i", f]), "-map", "0:a", "-af", "loudnorm=I=-14:TP=-1:print_format=json", "-f", "null", "-"], input=None if v is None else v.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    j = json.loads(re.search(r"\{[^{}]*\}", s)[0]); return float(j["input_i"]), float(j["input_tp"])
g = 1.0
for _ in range(5): z = limited(y * gate * g); g *= 10 ** ((-14 - heard("", z)[0]) / 20)
z = limited(y * gate * g)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, *raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", out], input=z.astype(np.float32).tobytes(), check=True)
i, tp = heard(out); w = read(out); quiet = np.abs(w[int(33.62 * R):int(35.98 * R)]).max()
print(f"{out}: {i:.1f} LUFS, {tp:.1f} dBTP, gain {20 * np.log10(g):.1f} dB, loudest in the quiet {20 * np.log10(quiet + 1e-9):.0f} dB")
