#!/usr/bin/env python3
"""Makes every sound in Ballyhoo from scratch, so there's nothing to license.

    python3 Tools/sounds.py

Needs numpy and ffmpeg. Writes Ballyhoo/Audio/<name>.m4a; Booth plays whatever has the same name.
"""
import os, subprocess, tempfile, wave
import numpy as np

R = 44100
OUT = os.path.join(os.path.dirname(__file__), "..", "Ballyhoo", "Audio")
rng = np.random.default_rng(7)

def t(sec): return np.arange(int(R * sec)) / R
def env(n, attack=.004, decay=.2):
    x = np.arange(n) / R
    return np.minimum(1, x / max(attack, 1e-4)) * np.exp(-x / decay)
def tone(f, sec, decay=.3, attack=.004, partials=((1, 1),), glide=0):
    x = t(sec); f = f * (1 + glide * x / sec)
    ph = 2 * np.pi * np.cumsum(f) / R
    return sum(a * np.sin(ph * k) for k, a in partials) * env(len(x), attack, decay)
BELL = ((1, 1), (2.76, .45), (5.4, .2), (8.9, .08))
MARIMBA = ((1, 1), (4, .25), (10, .05))
BRASS = tuple((k, .9 / k) for k in range(1, 9))
def noise(sec, decay=.05, attack=.001): return rng.uniform(-1, 1, int(R * sec)) * env(int(R * sec), attack, decay)
def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x): acc += a * (v - acc); y[i] = acc
    return y
def band(x, lo, hi): return lowpass(x, hi) - lowpass(x, lo)
def at(*parts, length=None):
    """Mixes (start seconds, sound) pairs."""
    n = length and int(R * length) or max(int(R * s) + len(x) for s, x in parts)
    out = np.zeros(n)
    for s, x in parts:
        i = int(R * s); out[i:i + len(x)] += x[: max(0, n - i)]
    return out
def snap(gain=1, bright=.5): return band(noise(.05, .012), .05, bright) * 3 * gain
def knock(f=180, gain=1): return at((0, tone(f, .18, .05, partials=((1, 1), (2.3, .3)))), (0, snap(.3, .3))) * gain
def note(m): return 440 * 2 ** ((m - 69) / 12)

S = {}
S["tap"] = knock(520, .6)
S["tick"] = at((0, snap(.7, .7)), (0, tone(1800, .05, .015) * .3))
S["join"] = at((0, tone(note(76), .6, .35, partials=MARIMBA)), (.09, tone(note(83), .8, .45, partials=MARIMBA)))
S["open"] = at(*[(i * .11, tone(note(m), 1.1, .5, partials=BELL) * .8) for i, m in enumerate([72, 76, 79, 84])])
S["win"] = at(*[(i * .1, tone(note(m), 1.6 if i == 5 else .5, .9 if i == 5 else .25, partials=BRASS) * .5) for i, m in enumerate([67, 72, 76, 79, 76, 84])],
              (.5, tone(note(96), 1.4, .6, partials=BELL) * .35), (.55, tone(note(91), 1.4, .6, partials=BELL) * .3))
S["deal"] = at(*[(i * .085, snap(.9, .45)) for i in range(7)])
whoosh = band(noise(.22, .09, .05), .01, .18) * 2.2
S["flick"] = at((0, whoosh), (.16, snap(1.2, .6)), (.17, knock(240, .5)))
S["eight"] = at((0, S["flick"]), (.18, tone(note(88), 1.2, .5, partials=BELL) * .6), (.26, tone(note(95), 1.2, .5, partials=BELL) * .45))
S["draw"] = band(noise(.3, .12, .02), .01, .12) * 2
S["pass"] = knock(150, .8)
S["shuffle"] = at(*[(i * .018 + rng.uniform(0, .006), snap(.35 + .3 * np.sin(i / 7), .6)) for i in range(42)])
S["last"] = at((0, tone(note(84), .4, .15, partials=BELL) * .7), (.16, tone(note(84), .5, .2, partials=BELL) * .7))
S["out"] = at((0, snap(1.3, .6)), *[(0.05 + i * .06, tone(note(m), .7, .3, partials=BELL) * .5) for i, m in enumerate([84, 88, 91, 96])])
S["rattle"] = at(*[(rng.uniform(0, .7), knock(rng.uniform(700, 1300), rng.uniform(.25, .6))) for _ in range(34)], length=.85)
S["settle"] = at((0, knock(160, 1)), (.07, knock(220, .6)), (.13, knock(190, .5)), (.2, knock(260, .35)))
S["bid"] = at((0, knock(200, .9)), (.02, tone(note(55), .5, .2, partials=BRASS) * .25))
S["liar"] = at((0, tone(note(43), 1.2, .5, partials=BRASS) * .5), (0, tone(note(50), 1.2, .5, partials=BRASS) * .4), (0, tone(note(55), 1.2, .5, partials=BRASS) * .35), (0, band(noise(1, .35, .002), .02, .6) * 1.2))
S["lift"] = band(noise(.5, .25, .12), .02, .3) * 1.8
S["lose"] = at((0, tone(note(62), .5, .3, partials=BRASS) * .45), (.28, tone(note(58), .9, .45, partials=BRASS, glide=-.03) * .45))
S["night"] = at((0, tone(note(45), 3.0, 1.4, attack=.6, partials=((1, 1), (2, .4), (3, .15))) * .4), (0, tone(note(52), 3.0, 1.4, attack=.8, partials=((1, 1), (2, .3))) * .3),
               (.9, tone(note(81), 1.8, .8, partials=BELL) * .25), (1.4, tone(note(76), 1.8, .8, partials=BELL) * .2))
S["dawn"] = at(*[(i * .16, tone(note(m), 1.6, .8, attack=.05, partials=BELL) * .35) for i, m in enumerate([67, 71, 74, 79, 83])])
gong_p = ((1, 1), (1.47, .6), (2.09, .45), (2.56, .3), (3.2, .2))
S["gong"] = tone(note(40), 3.2, 1.3, attack=.01, partials=gong_p) * .6
S["banish"] = at((0, knock(90, 1.4)), (.05, tone(note(48), 1.4, .6, partials=BRASS, glide=-.06) * .45))
S["word"] = at((0, band(noise(.25, .08, .03), .02, .4) * 1.5), (.12, tone(note(79), 1.0, .4, partials=BELL) * .5))
S["fooled"] = at((0, tone(note(67), .45, .2, partials=MARIMBA, glide=.5) * .8), (.2, snap(.6, .5)))
S["real"] = at(*[(i * .05, tone(note(m), 1.4, .6, partials=BELL) * .4) for i, m in enumerate([76, 79, 84, 88])])
S["scores"] = at(*[(i * .045, snap(.3 + i / 40, .35)) for i in range(18)], (.85, tone(note(84), 1.0, .4, partials=BELL) * .6))

os.makedirs(OUT, exist_ok=True)
for name, x in S.items():
    x = x / max(1e-6, np.abs(x).max()) * .85
    fade = min(len(x), int(R * .02)); x[-fade:] *= np.linspace(1, 0, fade)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f: tmp = f.name
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((x * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "aac", "-b:a", "96k", os.path.join(OUT, name + ".m4a")], check=True)
    os.unlink(tmp)
print(f"Made {len(S)} sounds in {os.path.abspath(OUT)}")
