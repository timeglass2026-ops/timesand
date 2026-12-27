"""film3d.hang: voice + sounds of the film, no music.  python hang.py voice.pkl out.wav   (needs engine/anim/audio.py next door)"""
import os
import pickle
import sys

import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("ANIM", os.path.join(HERE, "..")))
from anim import audio as A                                                    # noqa: E402
import cut                                                                    # noqa: E402

SR, STARTS, END = A.SR, cut.STARTS, cut.END
rg = np.random.default_rng(5)


class At:
    """a second inside a shot; the cut decides where in the film that is"""

    def __init__(self, k, s=0.0):
        self.k, self.s = k, s

    def __add__(self, x):
        return At(self.k, self.s + x)

    def __sub__(self, x):
        return At(self.k, self.s - x)

    def place(self, x):
        """-> (second of the film, sound), the sound without what was cut away"""
        if self.k not in cut.SRC:
            return None
        a, b, v = cut.SRC[self.k]; d = len(x) / SR; s = self.s
        if s >= b - .02 or (s < a - .12 and (d < .6 or s + d < a + .25)):
            return None
        if s < a and d >= .6:
            x = x[int((a - s) * SR):] * np.minimum(1, np.arange(len(x) - int((a - s) * SR)) / (.05 * SR)); s = a
        m = int(((b - s) / v + .15) * SR)
        if d > 1.2 and len(x) > m:
            x = x[:m] * np.clip((m - np.arange(m)) / (.18 * SR), 0, 1)
        return cut.START[self.k] + (s - a) / v, x


def t_(d):
    return np.arange(int(d * SR)) / SR


def band(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo / (SR / 2), min(.98, hi / (SR / 2))], "band", output="sos"), x)


def noise(d, lo, hi, a=.003, k=.08):
    t = t_(d); return band(rg.normal(0, 1, len(t)), lo, hi) * np.minimum(1, t / a) * np.exp(-t / k)


def unit(x):
    return x / (np.abs(x).max() + 1e-9)


def motor(d, f0, f1, rough=.5, wet=0.0):
    """an old eight-cylinder: a pulse train through a pipe, plus tyres"""
    t = t_(d); f = np.interp(t, [0, d], [f0, f1]); ph = np.cumsum(f) / SR; x = sum(np.sin(2 * np.pi * ph * h + h * .7) / h ** .8 for h in (1, 2, 3, 4, 6, 8)); x *= 1 + rough * np.sin(2 * np.pi * ph / 4) + .3 * np.sin(2 * np.pi * ph / 2 + 1); x = band(np.tanh(x * .8), 38, 900); return unit(x) * (1 - wet) + wet * unit(band(rg.normal(0, 1, len(t)), 500, 4200))


def coin(f=2900, d=.7, k=.12):
    t = t_(d); return unit(sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (k / r ** .5)) for r, a in ((1, 1), (1.47, .7), (2.09, .5), (2.76, .35), (3.9, .2))))


def bells(n=5, seed=1, lo=3200, hi=6200, d=.8, gap=.05):
    r = np.random.default_rng(seed); x = np.zeros(int((d + n * gap) * SR))
    for i in range(n):
        c = coin(r.uniform(lo, hi), d, .08) * r.uniform(.4, 1); a = int(i * gap * SR + r.uniform(0, .02) * SR); x[a:a + len(c)] += c[:len(x) - a]
    return unit(x)


def paper(d=.35, seed=0):
    n = int(d * SR); r = np.random.default_rng(seed); e = np.abs(np.interp(np.arange(n), np.linspace(0, n, 14), r.uniform(.1, 1, 14))) * np.hanning(n) ** .5; return unit(band(r.normal(0, 1, n), 1500, 8000) * e)


def cheer(d=1.9):
    """a few people far off: voiced vowels with moving formants under noise"""
    t = t_(d); x = np.zeros(len(t))
    for i in range(9):
        r = np.random.default_rng(i); f = r.uniform(180, 420) * (1 + .10 * np.sin(2 * np.pi * r.uniform(.5, 1.4) * t + i)); ph = np.cumsum(f) / SR; s = sum(np.sin(2 * np.pi * ph * h) / h for h in range(1, 9)); s = band(s, 650 + 60 * i, 1500 + 90 * i); a = np.clip((t - r.uniform(0, .25)) / .18, 0, 1) * np.clip((d - t) / .7, 0, 1); x += s * a * r.uniform(.5, 1)
    return unit(x + .5 * unit(band(rg.normal(0, 1, len(t)), 900, 3200)) * np.hanning(len(t)))


def claps(d=1.6, n=60):
    x = np.zeros(int((d + .2) * SR))
    for i in range(n):
        c = noise(.05, 900, 4500, .001, .010); a = int(rg.uniform(0, d) * SR); x[a:a + len(c)] += c * rg.uniform(.3, 1)
    return unit(x)


def stamp():
    return unit(noise(.22, 60, 420, .002, .035) + .35 * noise(.22, 1200, 4500, .001, .010))


def breath(d=.55):
    t = t_(d); return unit(band(rg.normal(0, 1, len(t)), 500, 2600) * np.sin(np.pi * t / d) ** 1.5)


def crunch():
    return unit(noise(.20, 700, 5200, .015, .05) * (1 + .8 * np.sign(np.sin(2 * np.pi * 47 * t_(.20)))) + .5 * noise(.20, 90, 300, .004, .04))


def build(voice, out):
    v = pickle.load(open(voice, "rb")); n = int(END * SR); V = np.zeros(n); S = np.zeros((n, 2))
    for a, s in zip(v["a"], STARTS):
        x = resample_poly(np.asarray(a, float), SR, 24000); i = int(s * SR); V[i:i + len(x)] += x[:n - i]

    def put(t, x, g=.3, pan=0.0):
        if isinstance(t, At):
            q = t.place(x)
            if q is None:
                return
            t, x = q
        i = int(t * SR); x = x[max(0, -i):]; i = max(0, i); m = min(len(x), n - i)
        if m > 0:
            S[i:i + m, 0] += x[:m] * g * min(1, 1 - pan); S[i:i + m, 1] += x[:m] * g * min(1, 1 + pan)

    def lib(t, name, g=.3, seed=0.0, pan=0.0):
        put(t, unit(np.asarray(A.make(name, seed), float)), g, pan)

    def bed(t0, t1, name, g, fade=.25, seed=0.0):
        t0, t1 = (cut.START.get(q.k) if isinstance(q, At) else q for q in (t0, t1))
        if t0 is None:
            return
        m = np.zeros(n); A.bed(m, t0, END if t1 is None else t1, name, g / (np.abs(A.make(name, seed)).max() + 1e-9), fade, seed); S[:, 0] += m; S[:, 1] += m
    c = {k: At(k) for k in range(13)}
    # the street in the evening
    for a, b in ((c[1], c[10]), (c[2], c[4])):
        bed(a, b, "wind", .030); bed(a, b, "crickets", .018)
    put(.10, paper(.45, 1), .10, -.3); [put(.42 + .16 * i, paper(.13, i + 3), .09, -.3) for i in range(4)]; lib(1.02, "catch", .08, 0, -.3)
    # the library: fire, sea, smoke
    for a, b in ((c[10], c[2]), (c[8], c[9]), (c[11], c[12])):
        bed(a, b, "fire", .085); bed(a, b, "waves", .040, .4)
    lib(c[10] - .10, "whoosh", .10); lib(c[10] + .20, "draw", .10); lib(c[10] + 1.0, "exhale", .07); lib(c[10] + 2.05, "clink", .06)
    # the new car
    m = motor(1.75, 95, 42, .5, .35) * np.interp(t_(1.75), [0, .9, 1.45, 1.75], [.15, .8, 1, 0]); put(c[2] - .05, m, .22); put(c[2] + 1.02, unit(noise(.55, 400, 6000, .02, .14)), .22, .2); put(c[2] + 1.22, unit(band(np.sign(np.sin(2 * np.pi * np.cumsum(np.interp(t_(.28), [0, .28], [1500, 1150])) / SR)) * np.hanning(int(.28 * SR)), 900, 4200)), .035); put(c[2] + 1.55, cheer(1.7), .13); put(c[2] + 1.6, claps(1.35), .06); lib(c[2] + 1.9, "pop", .16); lib(c[2] + 1.95, "sparkle", .07)
    # under the bonnet
    for i in range(6):
        put(c[3] + .16 + i * .235, coin(1450 + 140 * (i % 3), .22, .035) * .6 + .0, .055)
    put(c[3] + 1.62, unit(noise(.7, 45, 900, .001, .10) + .5 * noise(.7, 1500, 7000, .001, .05)), .42); put(c[3] + 1.70, unit(noise(1.3, 1200, 5200, .06, .5)), .05); lib(c[3] + 2.02, "cough", .12); m = motor(2.1, 60, 95, .5, .4) * np.interp(t_(2.1), [0, .8, 1.25, 2.1], [0, .7, 1, .15]); put(c[3] + 1.95, m, .17, .2); put(c[3] + 2.62, unit(noise(.5, 400, 6000, .02, .13)), .16, .3)
    f = lambda q, d: unit(np.tanh(3 * (np.sin(2 * np.pi * 392 * t_(d)) + np.sin(2 * np.pi * 494 * t_(d)))) * np.minimum(1, t_(d) / .012) * np.minimum(1, (d - t_(d)) / .03)); put(c[3] + 2.72, f(0, .13), .045, .3); put(c[3] + 2.92, f(0, .24), .045, .4)
    # the kitchen
    bed(c[4], c[5], "clock", .055); bed(c[4], c[5], "crickets", .012); lib(c[4] + .28, "write", .13); lib(c[4] + 1.0, "write", .12, 2.0); put(c[4] + 2.12, bells(3, 4, d=.4), .06); put(c[4] + 2.72 + .17, unit(coin(1900, .6, .10) + .8 * noise(.6, 300, 2400, .001, .04)), .20); put(c[4] + 2.98, bells(3, 8, d=.4), .05)
    # twenty years
    bed(c[5], c[6], "wind", .045)
    for j in range(20):
        t = c[5] + .10 + 3.55 * (j / 20) ** .92; lib(t, "pop", .085, j * .7, -.2); put(t, motor(.16, 90 + 6 * (j % 5), 70, .5, .3) * np.hanning(int(.16 * SR)), .06, -.2)
    for t in (.55, 1.05, 1.55, 2.05, 2.45, 2.85, 3.20):
        put(c[5] + t + .04, stamp(), .22); lib(c[5] + t + .10, "click", .07)
    # the winter
    bed(c[6], c[8], "wind", .085); m = motor(3.4, 58, 104, .7, .25) * np.interp(t_(3.4), [0, .4, 3.4], [.4, .9, .15]); put(c[6], m, .17, .25); [put(c[6] + .05 + .24 * i, crunch(), .11, -.1) for i in range(7)]; [put(c[6] + .3 + .45 * i, bells(2, 20 + i, 1500, 2600, .25), .022, .3) for i in range(5)]; put(c[6] + 1.45, breath(.5), .05); put(c[6] + 2.1, breath(.7), .06); put(c[6] + 2.8, breath(.6), .05)
    # the letter
    put(c[7] + .25, paper(.4, 11), .08); put(c[7] + 1.08, unit(coin(1250, .30, .03) + .4 * noise(.3, 800, 3000, .001, .02)), .09); put(c[7] + 1.50, unit(coin(980, .45, .05) + .9 * noise(.45, 150, 1200, .001, .03)), .16); put(c[7] + 1.95, breath(.7), .05)
    # the answer
    put(c[8] + .15, paper(.5, 21), .07); put(c[8] + 1.35, paper(.4, 22), .08); put(c[8] + 2.05, stamp(), .06); put(c[8] + 3.10, bells(6, 31), .09); put(c[8] + 3.62, bells(6, 35), .10); put(c[8] + 3.85, bells(4, 37), .06)
    # the morning after
    bed(c[9], c[12], "birds", .045); bed(c[9], c[12], "wind", .025); [put(c[9] + t, unit(noise(.12, 90, 900, .002, .025)), .11, -.1) for t in (.56, 1.0)]; put(c[9] + 1.45, breath(.35), .03); lib(c[9] + .32, "pop", .06); lib(c[9] + 1.40, "pop", .06); lib(c[9] + 2.45, "pop", .06)
    # the toast and the house
    put(c[11] + 1.45, unit(coin(2600, .8, .16)), .035); put(c[11] + 2.42, unit(coin(2350, 1.4, .34) + .5 * coin(3720, 1.4, .22)), .10)
    bed(c[12], END, "waves", .07, .4); bed(c[12], END, "crickets", .018, .3); m = motor(2.2, 44, 38, .25, .30) * np.interp(t_(2.2), [0, .5, 2.2], [.3, .8, .5]); put(c[12], m, .10); lib(c[12] + .05, "boom", .16)
    # the sounds step back while he talks
    e = np.abs(V); k = int(.06 * SR); e = np.convolve(e, np.ones(k) / k, "same"); g = 1 - .45 * np.clip(e / .05, 0, 1); k = int(.12 * SR); g = np.convolve(g, np.ones(k) / k, "same"); fade = np.ones(n); fade[-int(.5 * SR):] = np.linspace(1, 0, int(.5 * SR))
    V *= .82 / (np.abs(V).max() + 1e-9); A.write_wav(out, (V[:, None] + S * g[:, None] * 1.25) * fade[:, None]); A.loudnorm(out)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
