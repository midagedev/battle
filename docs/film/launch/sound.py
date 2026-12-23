#!/usr/bin/env python3
"""The film's sounds, made here from nothing but sines and noise: sound.py SOUNDS.json OUT.wav. Needs numpy.

Each is short and dry, and belongs to something that is seen (window.SOUNDS in film.html). All tones are from one chord, D with its
fifth and ninth, so that music in any key of that family can be laid under it. No music and no recording.
"""
import json, sys, wave
import numpy as np

RATE = 48000
SHIFT = 2 ** (-1 / 12)  # from D to C sharp, the key of the music
rng = np.random.default_rng(7)


def time(lasts): return np.arange(int(RATE * lasts)) / RATE
def fall(t, half): return 0.5 ** (t / half)
def rise(t, over): return np.clip(t / over, 0, 1)


def noise(lasts, low, high):
    n = int(RATE * lasts)
    wave_, at = np.fft.rfft(rng.standard_normal(n)), np.fft.rfftfreq(n, 1 / RATE)
    wave_ *= 1 / (1 + (low / np.maximum(at, 1)) ** 4) / (1 + (at / high) ** 4)
    out = np.fft.irfft(wave_, n)
    return out / np.max(np.abs(out))


def tone(hz, lasts, half, over=.002, parts=((1, 1),)):
    t = time(lasts)
    hz *= SHIFT
    return sum(much * np.sin(2 * np.pi * hz * part * t) * fall(t, half / part ** .7) for part, much in parts) * rise(t, over)


def ask(n):  # wood, twice: the strip that comes out and calls
    a, b = tone(587.33, .5, .06, parts=((1, 1), (2.76, .35), (5.4, .12))), tone(880, .6, .09, parts=((1, 1), (2.76, .3), (5.4, .1)))
    out = np.zeros(int(RATE * .8)); out[:len(a)] += a * .7; at = int(RATE * .11); out[at:at + len(b)] += b
    return out * .42
def askmore(n): return tone([0, 440, 493.88][n], .4, .045, parts=((1, 1), (2.76, .25))) * .2
def key(n):  # down, and up again
    t = time(.16); down = noise(.16, 900, 5200) * fall(t, .006) + .8 * np.sin(2 * np.pi * (150 - 20 * n) * t) * fall(t, .014)
    up = np.roll(noise(.16, 2200, 8000) * fall(t, .004), int(RATE * .075)); up[:int(RATE * .075)] = 0
    return down * .5 + up * .16
def move(n): t = time(.7); return noise(.7, 180, 900) * np.sin(np.pi * np.clip(t / .7, 0, 1) ** .6) ** 2 * .13
def strips(n): t = time(.42); return noise(.42, 700, 4200) * np.clip(t / .3, 0, 1) ** 2 * np.clip((.42 - t) / .08, 0, 1) * .16
def thread(n): return tone([293.66, 440, 659.26, 587.33, 880, 329.63][n % 6], .3, .03, parts=((1, 1), (3.01, .3))) * .17 + np.pad(noise(.05, 1500, 6000) * fall(time(.05), .006) * .08, (0, int(RATE * .3) - int(RATE * .05)))
def low(n): t = time(.9); return np.sin(2 * np.pi * np.cumsum(73.42 + 60 * fall(t, .03)) / RATE) * fall(t, .14) * rise(t, .003) * .5
def fold(n): return np.concatenate([tone(it, .055, .03) for it in ((440, 587.33, 659.26) if n == 0 else (659.26, 587.33, 440))] + [np.zeros(2000)]) * .16
def air(n):  # the word that loses its weight: a fifth that goes up and thins out
    t = time(1.7); f = 146.83 * 2 ** (2 * np.clip(t / 1.3, 0, 1) ** 1.5); at = 2 * np.pi * np.cumsum(f) / RATE
    return (np.sin(at) + .5 * np.sin(at * 1.5)) * np.sin(np.pi * np.clip(t / 1.7, 0, 1)) ** 1.5 * .12


given = json.load(open(sys.argv[1]))
out = np.zeros((int(RATE * given["lasts"]), 2))
for n, (at, what, more) in enumerate(given["sounds"]):
    one, start = globals()[what](more), int(RATE * at)
    one = one[:len(out) - start]
    left = .5 + (.12 if n % 2 else -.12) * (what in ("thread", "askmore", "strips"))
    out[start:start + len(one)] += one[:, None] * np.array([left, 1 - left]) * 1.6
# A small room, so that nothing stands alone.
for late, much in ((.023, .12), (.041, .09), (.067, .05)):
    n = int(RATE * late); out[n:] += out[:-n, ::-1] * much
out[-int(RATE * .3):] *= np.linspace(1, 0, int(RATE * .3))[:, None]
out = np.tanh(out / np.max(np.abs(out)) * 1.1) * .7
with wave.open(sys.argv[2], "wb") as file:
    file.setnchannels(2); file.setsampwidth(2); file.setframerate(RATE); file.writeframes((out * 32767).astype("<i2").tobytes())
