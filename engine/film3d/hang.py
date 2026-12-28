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


def street(c, put, lib, bed):
    """first film: same pay, same street"""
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


def flutter(d=2.2, n=34):
    """many sheets of paper in the air at once"""
    x = np.zeros(int((d + .4) * SR))
    for i in range(n):
        q = paper(rg.uniform(.10, .30), 100 + i); a = int(d * rg.uniform(0, 1) ** 1.4 * SR); q = q[:len(x) - a]; x[a:a + len(q)] += q * rg.uniform(.25, 1)
    return unit(x)


def scribble(d=.5, f=11.0):
    """a wax crayon on paper"""
    t = t_(d); return unit(band(rg.normal(0, 1, len(t)), 900, 5200) * (.15 + np.abs(np.sin(np.pi * f * t))) * np.minimum(1, t / .02) * np.minimum(1, (d - t) / .04))


def thud(f=95, d=.25, k=.05):
    t = t_(d); return unit(np.sin(2 * np.pi * f * t * (1 - .5 * t)) * np.exp(-t / k) + .25 * noise(d, 200, 1600, .001, .02))


def dad(c, put, lib, bed):
    """second film: the jar"""
    bed(c[21], c[22], "crickets", .040); bed(c[21], c[22], "wind", .022); put(c[21] + .05, coin(2100, .4, .05), .035); put(c[21] + 1.05, paper(.35, 5), .05); put(c[21] + 1.92, thud(80), .22); [put(c[21] + 2.05 + .16 * i, crunch(), .055, -.1 + .1 * i) for i in range(3)]
    bed(c[22], c[23], "wind", .055); bed(c[22], c[23], "crickets", .012); [put(c[22] + t, crunch(), g) for t, g in ((.06, .12), (.22, .09), (.42, .07))]; put(c[22] + .82, unit(np.repeat(1, 1) * scribble(.40, 9) * .6 + .5 * noise(.40, 1800, 6000, .05, .3)), .055); put(c[22] + 1.32, unit(thud(210, .30, .035) + .5 * noise(.30, 700, 5000, .001, .03)), .34); lib(c[22] + 1.32, "whoosh", .20); put(c[22] + 1.40, flutter(2.0, 46), .20); put(c[22] + 1.9, coin(2400, .5, .06), .05, .5); [put(c[22] + 1.55 + .11 * i, coin(1800 + 210 * i, .9, .22), .016, (-1) ** i * .5) for i in range(7)]
    bed(c[23], c[24], "wind", .030); bed(c[23], c[24], "crickets", .016); [put(c[23] + .16 + i * .33, coin(1450 + 140 * (i % 3), .22, .035), .050, -.2) for i in range(4)]
    bed(c[24], c[25], "clock", .070); [put(c[24] + .10 + .45 * i, paper(.12, 60 + i), .05, -.3) for i in range(2)]; put(c[24] + .06, unit(band(rg.normal(0, 1, int(1.2 * SR)), 380, 2600) * (.4 + .6 * np.abs(np.sin(2 * np.pi * 2.3 * t_(1.2))))), .010, -.3)
    bed(c[25], c[26], "wind", .085); [put(c[25] + .02 + .275 * i, crunch(), .13, -.5 + .2 * i) for i in range(6)]
    bed(c[26], c[28], "fire", .085); bed(c[26], c[27], "clock", .040); [put(c[26] + .18 + .13 * i, paper(.09, 70 + i), .040, (-1) ** i * .3) for i in range(9)]; put(c[26] + 1.36, paper(.22, 82), .10); put(c[26] + 1.40, thud(140, .15, .02), .06)
    put(c[27] + .56, paper(.30, 84), .09); put(c[27] + 1.30, paper(.42, 85), .15); lib(c[27] + 1.28, "whoosh", .045); [put(c[27] + 1.84 + .09 * i, coin(f, 1.6, .42), .020, (-1) ** i * .4) for i, f in enumerate((1046, 1318, 1568, 2093))]
    bed(c[28], c[29], "crickets", .020); put(c[28] + .02, scribble(.46, 10), .075, .1); put(c[28] + .60, paper(.22, 88), .06); put(c[28] + 1.30, paper(.16, 89), .07, -.2); put(c[28] + 1.42, coin(3100, .5, .07), .040, -.2)
    bed(c[29], c[30], "fire", .085); bed(c[29], c[30], "waves", .035, .4); put(c[29] + .92, paper(.26, 90), .08); put(c[29] + 1.02, coin(1568, 1.2, .30), .018)
    bed(c[30], END, "birds", .050); bed(c[30], END, "wind", .030); [put(c[30] + t, thud(150, .18, .03), .16, p) for t, p in ((.45, .3), (1.55, -.3), (2.72, .3))]; [lib(c[30] + t - .1, "whoosh", .035) for t in (.9, 2.0)]; put(c[30] + 1.02, scribble(.24, 6), .10); lib(c[30] + 1.62, "pop", .10); [put(c[30] + 1.66 + .07 * i, coin(f, 1.5, .4), .018, (-1) ** i * .4) for i, f in enumerate((1318, 1568, 2093, 2637))]


def diner_bed(put, bed, a, b, g=1.0):
    """a small room at night: the wall clock, the neon's hum, wind behind the glass"""
    bed(a, b, "clock", .040 * g); bed(a, b, "wind", .030 * g)


def hum(d, f=120):
    t = t_(d); return unit(np.sin(2 * np.pi * f * t) * .5 + np.sin(2 * np.pi * 2 * f * t) * .3 + np.sin(2 * np.pi * 5 * f * t) * .08) * np.minimum(1, np.minimum(t / .15, (d - t) / .15))


def shopbell():
    """the bell over the door"""
    d = 1.6; t = t_(d); return unit(sum(np.sin(2 * np.pi * f * t) * np.exp(-t / k) * a for f, k, a in ((2093, .50, 1), (3140, .32, .5), (4186, .22, .4), (5400, .12, .25))) + .8 * np.roll(np.sin(2 * np.pi * 2349 * t) * np.exp(-t / .4), int(.11 * SR)) * (t > .11))


def slide(d=.7):
    t = t_(d); return unit(noise(d, 500, 2600, .06, d * .5) * (1 + .3 * np.sin(2 * np.pi * 17 * t)))


def chairs(c, put, lib, bed):
    """third film: the empty chair"""
    diner_bed(put, bed, c[31], c[33]); put(c[31] + 0, hum(6.2), .010, -.3); put(c[31] + .14, slide(.75), .075); put(c[31] + .92, coin(1900, .5, .06), .050, -.2); put(c[31] + 1.62, coin(2500, .4, .05), .030, .2); put(c[31] + 2.45, coin(1750, .5, .06), .045, .3)
    for j in range(1, 9):
        t = c[32] + j * .355; put(t, coin(1700 + 90 * j, .30, .045), .055, -.2); put(t + .02, thud(170, .10, .02), .07); lib(t - .07, "whoosh", .022)
    bed(c[33], c[34], "birds", .050); q = noise(.9, 260, 1500, .05, .8); put(c[33] + .35, unit(q * (.5 + .5 * np.sign(np.sin(2 * np.pi * 14 * t_(.9))))), .050); put(c[33] + 1.30, unit(noise(.35, 200, 900, .01, .10) * (.5 + .5 * np.sin(2 * np.pi * 32 * t_(.35)))), .075)
    diner_bed(put, bed, c[34], c[35], .7); [put(c[34] + x, breath(.35), .05, p) for x, p in ((.10, .3), (.55, -.3), (.95, .3))]; put(c[34] + 1.30, breath(.35), .05, -.3); put(c[34] + 1.78, thud(75, .35, .06), .42); put(c[34] + 1.80, coin(2300, .6, .07), .07); put(c[34] + 1.82, coin(3100, .5, .05), .05, .3); put(c[34] + 1.91, flutter(.7, 14), .07)
    bed(c[35], c[36], "wind", .16); [put(c[35] + 1.02 + .30 * i, crunch(), .13, .2 - .06 * i) for i in range(7)]; put(c[35] + .12, coin(900, .25, .03), .05, .3)
    diner_bed(put, bed, c[36], c[38]); put(c[36] + 1.45, coin(2900, .3, .04), .03, .2); put(c[36] + 3.26, shopbell(), .085, -.3); put(c[36] + 3.97, coin(3300, .5, .06), .085, .2); put(c[36] + 4.05, coin(2700, .5, .07), .055, .2); put(c[36] + 1.2, hum(4.0, 118), .008, .3); put(c[39] + .05, crunch(), .10); put(c[39] + .40, crunch(), .10)
    put(c[37] + .12, paper(.55, 95), .085); put(c[37] + .80, thud(150, .12, .02), .06); bed(c[38], END, "wind", .085); lib(c[38] + .45, "whoosh", .040); put(c[38] + 1.80, coin(1568, 1.6, .40), .022); put(c[38] + 1.88, coin(2093, 1.6, .40), .018); diner_bed(put, bed, c[38], END, .5)


def snore(d=1.0, seed=3):
    """breath in through a heavy moustache"""
    t = t_(d); return unit(noise(d, 90, 620, .12, d * .55) * (.35 + .65 * np.maximum(0, np.sin(2 * np.pi * 27 * t)) ** 2))


def smash():
    """a hammer through hollow metal: one clang, then the pieces"""
    d = 1.8; t = t_(d); x = sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t / k) * a for i, (f, k, a) in enumerate(((213, .28, 1), (391, .40, .8), (577, .22, .7), (1210, .30, .5), (2380, .16, .4), (3870, .10, .3)))) + 1.6 * noise(d, 300, 7000, .0008, .05)
    for j in range(26):
        i = int((.05 + .9 * rg.random() ** 1.5) * SR); y = coin(1500 + 3200 * rg.random(), .3, .03) * .22 * (1 - i / SR / 1.2); x[i:i + len(y)] += y[:max(0, len(x) - i)]
    return unit(x)


def theft(c, put, lib, bed):
    """fourth film: twenty dollars every Friday"""
    bed(c[41], c[43], "fire", .050); bed(c[41], c[42], "clock", .050); bed(c[41], c[44], "tv", .016); put(c[41] + .10, paper(.30, 21), .10, -.4); put(c[41] + .45, paper(.42, 22), .060, -.4); put(c[41] + .30, snore(.75), .085, .1); put(c[41] + 1.36, snore(.34, 5), .20, .1); put(c[41] + 1.46, unit(np.sin(2 * np.pi * 620 * t_(.10)) * np.exp(-t_(.10) / .03)), .05, -.4); [put(c[41] + 2.45 + .22 * i, thud(180, .08, .015), .05, -.5) for i in range(4)]
    for j in range(9):
        t = c[42] + j * .345; put(t + .03, paper(.20, 30 + j), .10, -.3); put(t, coin(1200 * 2 ** (j / 12 * 1.5), .5, .09), .050, -.1); lib(t - .07, "whoosh", .020)
    bed(c[43], c[44], "fire", .055); put(c[43] + .95, paper(.24, 41), .11); put(c[43] + 1.68, thud(150, .14, .03), .10, -.3); put(c[43] + 2.35, snore(.55, 7), .07)
    bed(c[44], c[46], "rain", .085); lib(c[44] + .05, "thunder", .12); [put(c[44] + .05 + .37 * i, thud(105, .16, .035), .12, -.4 + .15 * i) for i in range(6)]; put(c[44] + 1.1, unit(noise(.5, 180, 900, .08, .25) * (1 + .6 * np.sin(2 * np.pi * 19 * t_(.5)))), .035, .3)
    put(c[45] + .36, thud(210, .16, .03), .13); put(c[45] + .38, coin(1450, .5, .06), .045); put(c[45] + 1.16, breath(.30), .06, .3); lib(c[45] + 1.42, "whoosh", .030)
    H = 1.95; put(c[46] + .85, breath(.45), .06, .3); lib(c[46] + H - .24, "whoosh", .090); put(c[46] + H, smash(), .50); put(c[46] + H, thud(62, .5, .10), .42); put(c[46] + H + .15, flutter(2.6, 46), .11); put(c[46] + H + .7, flutter(2.0, 38), .08, .2); [put(c[46] + H + .15 + .11 * i, coin(1046 * 2 ** (i / 12), .5, .07), .022 + .0006 * i, (-1) ** i * .3) for i in range(18)]
    put(c[47] + 0, flutter(2.6, 40), .09); put(c[47] + .05, coin(2093, 1.6, .40), .040); put(c[47] + .10, coin(2637, 1.6, .40), .030); put(c[47] + .48, claps(.9, 22), .030); lib(c[47] + .40, "whoosh", .05); lib(c[47] + .92, "whoosh", .05)
    bed(c[48], END, "fire", .085); bed(c[48], END, "waves", .030, .4); bed(c[48], END, "clock", .030); put(c[48] + .20, paper(.36, 51), .08, -.4); put(c[48] + 1.86, coin(880, .7, .12), .075, -.4); put(c[48] + 1.90, coin(1320, .7, .10), .045, -.4); put(c[48] + 2.40, coin(1568, 1.6, .40), .022)


def blub(f=420, d=.16, k=1.0):
    """one air bubble"""
    t = t_(d); return unit(np.sin(2 * np.pi * (f * t + f * 1.9 * t ** 2 / d * k)) * np.sin(np.pi * t / d) ** 1.5)


def creak(d=.6, f=310, seed=1):
    """old wood or a dry hinge"""
    t = t_(d); w = np.cumsum(f * (1 + .28 * np.sin(2 * np.pi * 1.3 * t / d + seed) + .05 * np.sin(2 * np.pi * 11 * t))) / SR; return unit((np.sign(np.sin(2 * np.pi * w)) * .4 + np.sin(4 * np.pi * w)) * (.55 + .45 * np.sin(2 * np.pi * 37 * t)) * np.sin(np.pi * t / d) ** .8)


def deep(put, c, d, g=1.0, seed=0):
    """under water"""
    put(c, unit(noise(d, 38, 210, .12, d * 3)), .20 * g); put(c, unit(noise(d, 300, 620, .3, d * 2)), .022 * g); q = np.random.default_rng(5 + seed); [put(c + float(x), blub(260 + 520 * q.random(), .07 + .11 * q.random()), (.030 + .045 * q.random()) * g, q.random() - .5) for x in np.sort(q.random(int(9 * d)) * d)]


def lake(c, put, lib, bed):
    """fifth film: a line without a hook"""
    deep(put, c[51], 2.9); put(c[51] + .05, coin(1318, 1.4, .35), .030); put(c[51] + 1.20, blub(300, .24, .4), .16, -.3); put(c[51] + 1.36, blub(520, .16), .11, .3); put(c[51] + 1.75, blub(700, .12), .07, -.1)
    bed(c[52], c[53], "birds", .060); bed(c[52], c[53], "waves", .050); put(c[52] + .10, blub(620, .10), .10, .3); [put(c[52] + x, blub(900 + 200 * i, .06), .06 - .01 * i, .3) for i, x in enumerate((.30, .52, .80))]; put(c[52] + .16, creak(.5, 190), .030, -.2); put(c[52] + 1.52, blub(330, .2, .5), .10, .4)
    bed(c[53], c[54], "rain", .15); bed(c[53], c[54], "wind", .13); lib(c[53] + .56, "thunder", .30); put(c[53] + .20, creak(.7, 150, 3), .045); put(c[53] + .9, blub(240, .25, .5), .10)
    bed(c[54], c[55], "birds", .040); bed(c[54], c[55], "waves", .045); [put(c[54] + .02 + .245 * i, thud(118, .16, .030), .16 + .010 * i, .15) for i in range(5)]; [put(c[54] + .05 + .49 * i, coin(640 + 60 * i, .35, .05), .030, .3) for i in range(3)]; put(c[54] + .30, creak(.35, 210, 2), .020); put(c[54] + 1.52, breath(.32), .075, -.3); put(c[54] + 1.95, breath(.32), .075, .3); put(c[54] + 1.78, coin(560, .5, .08), .040, .3); put(c[54] + 2.45, breath(.55), .055, .2)
    put(c[55] + .08, unit(noise(.75, 700, 4200, .10, .5) * (.4 + .6 * np.abs(np.sin(2 * np.pi * 2.6 * t_(.75))))), .060); put(c[55] + .98, coin(2100, .22, .02), .075); put(c[55] + 1.00, thud(240, .10, .015), .10); put(c[55] + 1.10, creak(.75, 420, 5), .055); bed(c[55], c[57], "birds", .014); put(c[55] + 1.85, breath(.40), .055)
    [put(c[56] + .14 + .11 * i, coin(1500 + 130 * i, .16, .015), .035) for i in range(9)]; put(c[56] + .12, creak(.8, 520, 7), .030); [put(c[56] + x, paper(.30, 61 + i), .12, p) for i, (x, p) in enumerate(((1.05, -.3), (1.80, .2), (2.02, .3), (2.70, 0), (2.84, .1)))]; [put(c[56] + x, coin(f, .9, .20), .024) for x, f in ((1.45, 1046), (2.32, 1174), (3.08, 1318))]
    bed(c[57], c[58], "birds", .055); bed(c[57], c[58], "waves", .050); put(c[57] + .1, creak(.5, 180, 4), .018); put(c[57] + 1.25, paper(.25, 71), .07, -.2); put(c[57] + 1.50, breath(.55), .10, -.2); put(c[57] + 2.10, creak(.5, 200, 6), .028); put(c[57] + 2.46, thud(170, .10, .02), .06, .3)
    bed(c[58], END, "waves", .065); bed(c[58], END, "birds", .030); put(c[58] + 1.66, blub(560, .12), .12, .3); [put(c[58] + 1.90 + .16 * i, blub(900 + 160 * i, .06), .05, .3) for i in range(4)]; put(c[58] + 2.45, paper(.25, 81), .06, -.2); put(c[58] + 2.75, coin(1318, 1.8, .45), .032); put(c[58] + 2.85, coin(1568, 1.8, .45), .026); put(c[58] + 2.95, coin(1976, 1.8, .45), .020)
    deep(put, c[59], 1.7, .9, 3); put(c[59] + .02, coin(1318, 1.5, .4), .034); put(c[59] + .10, coin(1976, 1.5, .4), .022); put(c[59] + .42, blub(420, .2, .5), .12)


def applause(d=1.6):
    return unit(claps(d, 260) * np.interp(t_(d + .2), [0, .25, d * .7, d + .2], [0, 1, .9, 0]))


def whinny(f0, f1, d, a=.02, h=6, w=0.0):
    """a voiced glide: horns, sirens, a violin far away"""
    t = t_(d); f = np.interp(t, [0, d], [f0, f1]) * (1 + w * np.sin(2 * np.pi * 5.5 * t)); p = 2 * np.pi * np.cumsum(f) / SR; return unit(sum(np.sin(p * k) / k ** 1.3 for k in range(1, h)) * np.minimum(1, t / a) * np.minimum(1, (d - t) / .05))


def chuckle(d=1.0, f=190):
    """a warm short laugh, no words"""
    x = np.zeros(int((d + .3) * SR)); m = int(d / .17)
    for i in range(m):
        q = .13; t = t_(q); s = sum(np.sin(2 * np.pi * f * (1.15 - .30 * i / m) * h * t * (1 - .5 * t)) / h for h in range(1, 10)); s = (band(s, 420, 1300) + .25 * rg.normal(0, .3, len(t))) * np.sin(np.pi * t / q) ** 1.2; a = int(i * .17 * SR); x[a:a + len(s)] += s * (1 - .5 * i / m)
    return unit(x)


def named(name, seed=0):
    """(sound, loudness) of a name used in the data; None: it is in the library of engine/anim/audio.py"""
    s = int(seed)
    return {
        "paper": lambda: (paper(.32, 200 + s), .095), "glass": lambda: (unit(coin(1450, .5, .06) + .5 * thud(210, .5, .03)), .080), "wood": lambda: (unit(thud(190, .22, .035) + .4 * noise(.22, 700, 2600, .001, .02)), .13), "thud": lambda: (thud(95, .30, .05), .20), "cloth": lambda: (unit(noise(.30, 300, 1900, .06, .12)), .045),
        "clink": lambda: (coin(2700, .5, .07), .055), "click": lambda: (coin(1900, .10, .012), .080), "ring": lambda: (unit(np.sin(2 * np.pi * 1180 * t_(.7)) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 22 * t_(.7)))) * np.minimum(1, (.7 - t_(.7)) / .1)), .045), "keys": lambda: (bells(6, 31 + s), .085), "tick": lambda: (coin(3300, .08, .008), .060), "leaves": lambda: (unit(noise(.35, 1500, 7000, .05, .14)), .045),
        "coin": lambda: (coin(2900, .7, .12), .070), "metal": lambda: (unit(coin(980, .6, .09) + .6 * coin(2210, .6, .05)), .10), "scribble": lambda: (scribble(.42, 9), .080), "step_wood": lambda: (unit(thud(118, .16, .030) + .25 * noise(.16, 900, 2600, .001, .012)), .13), "step_stone": lambda: (unit(noise(.12, 90, 900, .002, .025) + .3 * noise(.12, 1800, 5200, .001, .010)), .11),
        "step_grass": lambda: (unit(noise(.16, 500, 4200, .02, .05)), .060), "step_sand": lambda: (unit(noise(.20, 400, 3000, .03, .07)), .060), "step_tile": lambda: (unit(noise(.10, 200, 1500, .001, .018) + .4 * coin(1700, .10, .012)), .10), "step_carpet": lambda: (thud(85, .14, .03), .085), "crunch": lambda: (crunch(), .12), "breath": lambda: (breath(.45), .060),
        "claps": lambda: (claps(1.2, 24), .060), "applause": lambda: (applause(1.8), .11), "cheer": lambda: (cheer(1.8), .11), "lid": lambda: (unit(np.concatenate([creak(.28, 420, 5), np.zeros(int(.02 * SR))])[:int(.30 * SR)] * .6 + thud(180, .30, .03) * .8), .085), "chime": lambda: (unit(sum(np.pad(coin(f, 1.8, .45), (int(.09 * i * SR), 0))[:int(1.8 * SR)] * (1 - .15 * i) for i, f in enumerate((1318, 1568, 1976)))), .050),
        "flutter": lambda: (flutter(2.0, 34), .10), "camera": lambda: (unit(np.concatenate([noise(.05, 900, 6000, .001, .012), np.zeros(int(.07 * SR)), noise(.06, 700, 5000, .001, .016)])), .11), "bell": lambda: (shopbell(), .080), "doorbell": lambda: (unit(np.concatenate([coin(988, .42, .30), coin(784, 1.0, .40)])), .075), "knock": lambda: (unit(np.concatenate([thud(165, .20, .028)] * 3)), .20),
        "door": lambda: (unit(np.concatenate([creak(.55, 260, 2) * .5, thud(110, .30, .05)])), .12), "creak": lambda: (creak(.6, 230, s + 1), .040), "snore": lambda: (snore(.8), .080), "smash": lambda: (smash(), .42), "splash": lambda: (unit(noise(.8, 300, 5200, .01, .20)), .16), "blub": lambda: (blub(420, .2, .5), .11), "engine": lambda: (motor(2.2, 58, 92, .5, .35) * np.interp(t_(2.2), [0, .4, 1.6, 2.2], [.2, 1, .8, .1]), .16),
        "horn": lambda: (unit(np.tanh(3 * (np.sin(2 * np.pi * 392 * t_(.35)) + np.sin(2 * np.pi * 494 * t_(.35)))) * np.minimum(1, t_(.35) / .012) * np.minimum(1, (.35 - t_(.35)) / .03)), .050), "projector": lambda: (unit(noise(2.6, 700, 3600, .1, 9.0) * (.2 + np.maximum(0, np.sin(2 * np.pi * 21 * t_(2.6))) ** 3)), .040), "heart": lambda: (unit(np.concatenate([thud(58, .22, .06), thud(52, .60, .06) * .8])), .26),
        "bat": lambda: (unit(thud(420, .25, .02) + .8 * noise(.25, 900, 4200, .0008, .012)), .30), "magic": lambda: (bells(12, 7, 2200, 6800, 1.0, .055), .055), "laugh": lambda: (chuckle(.9), .070), "drum": lambda: (unit(np.concatenate([thud(170, .09, .03) * (.4 + .06 * i) for i in range(10)])), .10), "monitor": lambda: (np.sin(2 * np.pi * 980 * t_(.12)) * np.hanning(int(.12 * SR)), .030), "siren": lambda: (whinny(620, 980, 1.6, .3, 4), .030),
        "shutter": lambda: (unit(np.concatenate([noise(.05, 260, 2600, .001, .02) * (.5 + .05 * i) for i in range(11)])), .10), "cash": lambda: (unit(np.pad(coin(2350, .9, .20), (int(.12 * SR), 0)) + np.pad(noise(.2, 400, 3000, .001, .03), (0, int(.82 * SR)))[:int(1.02 * SR)] * .7), .10), "rain_start": lambda: (unit(noise(1.5, 900, 7000, .5, 1.0)), .06),
    }.get(name)


LIB = dict(thunder=.24, whoosh=.09, boom=.22, pop=.07, write=.11, train=.12, phone_ring=.09, wind=.05)       # sounds that come from the library


def kit(c, put, lib, bed):
    """a film written as data: the places are heard, then what people and things do, then what the data ask for"""
    import adat
    from helyek import PLACES
    E = adat.expand(adat.read(cut.FILM)); last = {}
    for m, (k, s, j) in enumerate(E):
        nx = c[E[m + 1][0]] if m + 1 < len(E) else END; o = s.get("opts", {}); beds = [list(b) for b in PLACES[s["place"]]["bed"]]
        if o.get("ido") in ("snow", "storm", "rain", "morning", "dawn"):
            beds = [b for b in beds if b[0] != "crickets"] + ([["birds", .030]] if o["ido"] in ("morning", "dawn") and not any(b[0] == "birds" for b in beds) else [])
        if o.get("ido") in ("storm", "rain") or o.get("eso") or any(x[0] == "rain" for x in s.get("fx", [])):
            beds = [b for b in beds if b[0] != "birds"] + [["rain", .10]]
        if o.get("ido") in ("snow",) and s["place"] in ("foutca", "kert", "allomas", "veranda", "bejarat", "temeto"):
            beds = [b for b in beds if b[0] != "wind"] + [["wind", .085]]
        for b in s.get("bed", beds):
            bed(c[k], nx, b[0], b[1], .10 if "beat" in s else .25)
        if m == 0 or s["place"] != E[m - 1][1]["place"]:
            lib(c[k] - .05, "whoosh", .030 if m else .001, m * .7)
        for n, (name, t, g, pan) in enumerate(adat.heard(adat.read(cut.FILM), s) + [(q[0], q[1], q[2] if len(q) > 2 else 1.0, q[3] if len(q) > 3 else 0.0) for q in s.get("sound", [])]):
            f = named("crunch" if name == "step_crunch" else name, k * 3 + n)
            if f:
                x, a = f(); put(c[k] + t, x, a * g * (1.0 + .12 * np.sin(n * 2.1)), pan)
            elif name in LIB:
                lib(c[k] + t, name, LIB[name] * g, n * .37, pan)
            else:
                raise SystemExit("nincs ilyen hang: " + name)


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
    c = {k: At(k) for k in [*range(200), *cut.SRC]}; {"street": street, "dad": dad, "chairs": chairs, "theft": theft, "lake": lake}.get(cut.FILM, kit)(c, put, lib, bed)
    # the sounds step back while he talks
    e = np.abs(V); k = int(.06 * SR); e = np.convolve(e, np.ones(k) / k, "same"); g = 1 - .45 * np.clip(e / .05, 0, 1); k = int(.12 * SR); g = np.convolve(g, np.ones(k) / k, "same"); fade = np.ones(n); fade[-int(.5 * SR):] = np.linspace(1, 0, int(.5 * SR))
    V *= .82 / (np.abs(V).max() + 1e-9); A.write_wav(out, (V[:, None] + S * g[:, None] * 1.25) * fade[:, None]); A.loudnorm(out)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
