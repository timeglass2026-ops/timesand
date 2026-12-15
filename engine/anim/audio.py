"""anim.audio: the sound of a film - Grandpa's voice per shot, foley synced to the animation (footsteps on every
planted foot, the thud of a fall, the exhale of a cigar), room tone and weather beds, transition whooshes.
All effects are synthesised here with numpy: our own sounds, no licences, no downloads.
"""
import math
import os
import subprocess
import wave

import numpy as np

SR = 44100


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _noise(n, seed):
    return np.random.default_rng(int(seed * 1000) % (2 ** 31)).uniform(-1, 1, n)


def _lp_np(x, cutoff, order=1):
    """low-pass via FFT (one-pole magnitude response, zero phase) - vectorised, no scipy needed"""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n < 4:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    Hm = 1.0 / np.sqrt(1.0 + (f / max(1.0, cutoff)) ** (2 * order))
    return np.fft.irfft(X * Hm, n)


def _hp_np(x, cutoff):
    return x - _lp_np(x, cutoff)


def _env(n, attack, decay):
    t = np.arange(n) / SR
    return np.clip(t / max(1e-4, attack), 0, 1) * np.exp(-t / max(1e-4, decay))


_CACHE = {}

# every sound make() knows (shot "sfx": [[t, name, gain]]); BEDS loop (shot "beds": [[name, gain]])
NAMES = ("step", "step_soft", "thud", "place", "crumble", "thunder", "rain", "fire", "tv", "exhale", "puff",
         "whoosh", "boom", "riser", "heart", "tick", "pop", "clink", "wind", "sparkle", "write", "door",
         "phone_ring", "phone_buzz", "click", "fizz", "clock", "bleep",
         "beep", "flatline", "whistle", "train", "birds", "crickets", "waves", "gulls", "cafe", "hum")
BEDS = ("rain", "fire", "tv", "wind", "write", "clock", "train", "birds", "crickets", "waves", "cafe", "hum")


def make(name, seed=0.0):
    key = (name, round(seed, 2))
    if key in _CACHE:
        return _CACHE[key]
    r = np.random.default_rng(int(abs(seed) * 977 + len(name) * 31))
    if name == "step":
        n = int(0.16 * SR)
        x = _lp_np(_noise(n, seed + 1), 700 + 400 * r.random()) * _env(n, 0.002, 0.03)
        x += np.sin(2 * math.pi * (70 + 20 * r.random()) * _t(0.16)) * _env(n, 0.001, 0.02) * 0.6
        out = x * 0.9
    elif name == "step_soft":
        n = int(0.12 * SR)
        out = _lp_np(_noise(n, seed + 2), 500) * _env(n, 0.004, 0.025) * 0.7
    elif name == "thud":
        n = int(0.9 * SR)
        tt = _t(0.9)
        out = np.sin(2 * math.pi * (55 * np.exp(-tt * 3) + 38) * tt) * _env(n, 0.002, 0.18)
        out += _lp_np(_noise(n, seed), 300) * _env(n, 0.001, 0.08) * 1.5
        out *= 1.1
    elif name == "place":                      # heavy block set down + a small golden chime
        n = int(1.1 * SR)
        tt = _t(1.1)
        out = np.sin(2 * math.pi * 90 * tt) * _env(n, 0.002, 0.07) * 0.9
        out += _lp_np(_noise(n, seed), 900) * _env(n, 0.001, 0.03) * 0.8
        f0 = 880 * (1.0 + 0.5 * (int(seed) % 3) / 2)
        ch = sum(a * np.sin(2 * math.pi * f0 * m * tt) * np.exp(-tt * (3 + m)) for m, a in ((1, 0.35), (2.01, 0.12), (3.0, 0.06)))
        out += ch * np.clip((tt - 0.03) / 0.01, 0, 1)
    elif name == "crumble":
        n = int(1.8 * SR)
        x = np.zeros(n)
        for k in range(40):
            i0 = int(r.random() * 1.4 * SR)
            ln = int((0.02 + 0.08 * r.random()) * SR)
            seg = _lp_np(_noise(ln, seed + k), 600 + 1500 * r.random()) * _env(ln, 0.001, 0.03)
            x[i0:i0 + ln] += seg[:max(0, min(ln, n - i0))] * (0.3 + 0.7 * r.random())
        out = x * 0.8
    elif name == "thunder":
        n = int(4.5 * SR)
        tt = _t(4.5)
        x = _lp_np(_noise(n, seed), 160) * 6
        crack = _hp_np(_noise(n, seed + 3), 1500) * _env(n, 0.002, 0.12) * 0.6
        rum = np.clip(tt / 0.15, 0, 1) * np.exp(-tt / 1.4) * (1 + 0.6 * np.sin(tt * 7 + seed))
        out = x * rum + crack
        out /= (np.abs(out).max() + 1e-9)
        out *= 0.9
    elif name == "rain":                       # a 6 s loopable rain bed
        n = int(6 * SR)
        x = _lp_np(_hp_np(_noise(n, seed), 400), 5000) * 0.25
        drops = np.zeros(n)
        idx = r.integers(0, n - 400, 900)
        for i in idx:
            drops[i:i + 200] += _env(200, 0.0003, 0.002) * (r.random() - 0.5) * 0.6
        out = x + _hp_np(drops, 2000)
    elif name == "fire":                       # fireplace crackle bed, 6 s
        n = int(6 * SR)
        x = _lp_np(_noise(n, seed), 400) * 0.25
        for k in range(160):
            i0 = int(r.random() * (n - 800))
            ln = int((0.002 + 0.01 * r.random()) * SR)
            x[i0:i0 + ln] += _hp_np(_noise(ln, seed + k), 1500) * _env(ln, 0.0002, 0.003) * (0.3 + r.random())
        out = x
    elif name == "tv":                         # muffled TV voices + laugh track, 6 s
        n = int(6 * SR)
        tt = _t(6)
        x = _lp_np(_noise(n, seed), 900)
        mod = 0.5 + 0.5 * np.sin(2 * math.pi * 3.3 * tt + np.sin(tt * 1.7) * 3)
        laugh = np.clip(np.sin(2 * math.pi * tt / 3.1), 0, 1) ** 6 * (0.6 + 0.4 * np.sin(2 * math.pi * 9 * tt))
        out = x * (mod * 0.6 + laugh * 1.2) * 0.6
    elif name == "exhale":
        n = int(1.4 * SR)
        x = _lp_np(_hp_np(_noise(n, seed), 300), 2200)
        e = np.sin(np.linspace(0, math.pi, n)) ** 1.5
        out = x * e * 0.5
    elif name == "puff":                       # a slow pull on the cigar: soft crackle + inhale
        n = int(0.9 * SR)
        x = _lp_np(_hp_np(_noise(n, seed), 600), 3000) * np.sin(np.linspace(0, math.pi, n)) * 0.18
        for k in range(30):
            i0 = int(r.random() * (n - 300))
            x[i0:i0 + 120] += _hp_np(_noise(120, seed + k), 2500) * _env(120, 0.0002, 0.0015) * 0.6
        out = x
    elif name == "whoosh":
        n = int(0.55 * SR)
        x = _noise(n, seed)
        lo, hi = _lp_np(x, 500), _lp_np(x, 4000)
        k = np.sin(np.linspace(0, math.pi, n)) ** 2
        out = (lo * (1 - k) + hi * k) * k * 0.9
    elif name == "boom":
        n = int(2.2 * SR)
        tt = _t(2.2)
        out = np.sin(2 * math.pi * (48 + 30 * np.exp(-tt * 6)) * tt) * _env(n, 0.003, 0.6)
        out += _lp_np(_noise(n, seed), 120) * _env(n, 0.002, 0.3) * 2
        out *= 0.9
    elif name == "riser":
        n = int(2.0 * SR)
        tt = _t(2.0)
        f = 200 + 1400 * (tt / 2.0) ** 2
        ph = 2 * math.pi * np.cumsum(f) / SR
        out = (np.sin(ph) * 0.2 + _hp_np(_noise(n, seed), 2000) * 0.3) * (tt / 2.0) ** 2
    elif name == "heart":
        n = int(0.9 * SR)
        tt = _t(0.9)
        b = lambda d: np.sin(2 * math.pi * 52 * (tt - d)) * np.exp(-np.clip(tt - d, 0, None) * 18) * (tt >= d)
        out = (b(0.0) + 0.7 * b(0.22)) * 0.9
    elif name == "tick":
        n = int(0.05 * SR)
        out = _hp_np(_noise(n, seed), 3000) * _env(n, 0.0002, 0.004) * 0.6
    elif name == "bleep":                      # TV censor tone for the opener's swear word (owner 2026-12-11)
        n = int(0.42 * SR)
        tt = _t(0.42)
        out = np.sin(2 * math.pi * 1000 * tt) * np.clip(np.minimum(tt, 0.42 - tt) / 0.008, 0, 1) * 0.5
    elif name == "pop":                        # caption box appears
        n = int(0.12 * SR)
        tt = _t(0.12)
        out = np.sin(2 * math.pi * (900 - 2500 * tt) * tt) * _env(n, 0.001, 0.025) * 0.35
    elif name == "clink":
        n = int(0.8 * SR)
        tt = _t(0.8)
        out = sum(a * np.sin(2 * math.pi * f * tt) * np.exp(-tt * d) for f, a, d in ((2400, 0.3, 9), (3650, 0.2, 12), (5200, 0.12, 15)))
    elif name == "wind":
        n = int(6 * SR)
        tt = _t(6)
        x = _lp_np(_noise(n, seed), 500)
        out = x * (0.6 + 0.4 * np.sin(2 * math.pi * tt / 6.0 * 2 + seed)) * 1.2
    elif name == "sparkle":
        n = int(1.2 * SR)
        tt = _t(1.2)
        out = np.zeros(n)
        for k in range(9):
            d = 0.06 * k
            f = 1800 + 2200 * r.random()
            out += np.sin(2 * math.pi * f * tt) * np.exp(-np.clip(tt - d, 0, None) * 9) * (tt >= d) * 0.12
    elif name == "write":                      # pen on paper, 3 s loop
        n = int(3 * SR)
        x = _hp_np(_noise(n, seed), 2500) * 0.12
        tt = _t(3)
        out = x * (0.5 + 0.5 * np.sin(2 * math.pi * 3.1 * tt) ** 2) * (np.sin(2 * math.pi * 0.35 * tt) > -0.6)
    elif name == "door":
        n = int(1.0 * SR)
        tt = _t(1.0)
        f = 300 + 200 * np.sin(tt * 9)
        ph = 2 * math.pi * np.cumsum(f) / SR
        out = np.sin(ph) * 0.08 * np.sin(np.linspace(0, math.pi, n)) + _lp_np(_noise(n, seed), 400) * _env(n, 0.6, 0.1) * 0.0
    elif name == "phone_ring":                 # an old bell telephone: brr-brr (0.4 s, 0.2 s gap, 0.4 s)
        n = int(1.25 * SR)
        out = np.zeros(n)
        tb = _t(0.22)
        bells = []
        for f0 in (1175.0, 1405.0):            # the clapper hits two bells in turn
            b = sum(a * np.sin(2 * math.pi * f0 * m * tb + m) * np.exp(-tb * d)
                    for m, a, d in ((1.0, 0.5, 14), (2.76, 0.22, 22), (5.40, 0.10, 30), (8.93, 0.05, 40)))
            bells.append(b * np.clip(tb / 0.0015, 0, 1))
        for b0 in (0.0, 0.6):
            for j in range(int(0.4 * 40)):    # 40 strikes a second
                i = int((b0 + j / 40.0) * SR)
                b = bells[j % 2] * (0.75 + 0.25 * r.random())
                m = min(len(b), n - i)
                out[i:i + m] += b[:m]
        out = out / (np.abs(out).max() + 1e-9) * 0.8
    elif name == "phone_buzz":                 # a phone vibrating on a wooden table top
        n = int(0.5 * SR)
        tt = _t(0.5)
        motor = np.sign(np.sin(2 * math.pi * 172 * tt)) * 0.5 + np.sin(2 * math.pi * 344 * tt) * 0.3
        rattle = _lp_np(_noise(n, seed), 2400) * (0.5 + 0.5 * np.sign(np.sin(2 * math.pi * 43 * tt)))
        env = np.clip(tt / 0.02, 0, 1) * np.clip((0.45 - tt) / 0.03, 0, 1)
        out = _lp_np(motor * 0.6 + rattle * 0.5, 3000) * env * 0.7
    elif name == "click":                      # a lamp switch
        n = int(0.12 * SR)
        tt = _t(0.12)
        out = _hp_np(_noise(n, seed), 2500) * _env(n, 0.0002, 0.004) * 0.9
        out += np.sin(2 * math.pi * 180 * tt) * _env(n, 0.0005, 0.012) * 0.5
        tail = int(0.035 * SR)
        out[tail:] += (_hp_np(_noise(n - tail, seed + 1), 3000) * _env(n - tail, 0.0002, 0.003) * 0.45)
    elif name == "fizz":                       # a dying bulb: crackle and buzz for half a second, then a tiny tink
        n = int(0.62 * SR)
        tt = _t(0.62)
        hum = np.sin(2 * math.pi * 100 * tt) * 0.25 + np.sin(2 * math.pi * 200 * tt) * 0.12
        gate = np.zeros(n)
        for j, v in enumerate((0.35, 1.0, 0.12, 0.9, 0.0, 0.7, 0.05, 0.45, 0.0, 0.2, 0.0, 0.0)):
            i0, i1 = int(j * 0.5 / 12 * SR), int((j + 1) * 0.5 / 12 * SR)
            gate[i0:i1] = v
        gate = np.convolve(gate, np.ones(80) / 80, "same")
        crackle = np.zeros(n)
        for k in range(60):
            i0 = int(r.random() * 0.48 * SR)
            ln = int(0.002 * SR)
            crackle[i0:i0 + ln] += _hp_np(_noise(ln, seed + k), 2000) * (0.3 + 0.7 * r.random())
        out = (hum + crackle * 0.8) * gate * 0.7
        i = int(0.5 * SR)
        m = n - i
        out[i:] += np.sin(2 * math.pi * 3900 * tt[:m]) * np.exp(-tt[:m] * 60) * 0.25
    elif name == "clock":                      # a slow tick-tock bed, 6 s loop (time running out)
        n = int(6 * SR)
        out = np.zeros(n)
        for j in range(6):
            ln = int(0.05 * SR)
            f = 2600 if j % 2 == 0 else 2100
            hit = (_hp_np(_noise(ln, seed + j), 1500) * 0.5 + np.sin(2 * math.pi * f * _t(0.05)) * 0.35) * _env(ln, 0.0002, 0.006)
            i = int(j * SR)
            out[i:i + ln] += hit * (1.0 if j % 2 == 0 else 0.8)
        out += _lp_np(_noise(n, seed + 9), 200) * 0.02
    # ---- the places (anim.places, 2026-12-15): hospital, station, park, beach, diner
    elif name == "beep":                       # the heart monitor: one soft beep
        n = int(0.16 * SR)
        tt = _t(0.16)
        env = np.clip(tt / 0.004, 0, 1) * np.clip((0.13 - tt) / 0.012, 0, 1)
        out = (np.sin(2 * math.pi * 988 * tt) * 0.8 + np.sin(2 * math.pi * 1976 * tt) * 0.08) * env * 0.55
    elif name == "flatline":                   # the monitor's long flat tone (4 s, fades at the end)
        n = int(4.0 * SR)
        tt = _t(4.0)
        env = np.clip(tt / 0.01, 0, 1) * np.clip((4.0 - tt) / 0.9, 0, 1)
        out = (np.sin(2 * math.pi * 988 * tt) * 0.8 + np.sin(2 * math.pi * 1976 * tt) * 0.08) * env * 0.5
    elif name == "whistle":                    # an old train whistle: three pipes in a chord, a breath of steam
        n = int(1.6 * SR)
        tt = _t(1.6)
        bend = 1 - 0.04 * np.exp(-tt * 8)
        out = np.zeros(n)
        for f, a in ((370.0, 0.5), (466.0, 0.4), (554.0, 0.34)):
            ph = 2 * math.pi * np.cumsum(f * bend) / SR
            out += a * (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph))
        out = out / (np.abs(out).max() + 1e-9) * 0.7 + _hp_np(_lp_np(_noise(n, seed), 3000), 300) * 0.2
        out *= np.clip(tt / 0.08, 0, 1) * np.clip((1.6 - tt) / 0.35, 0, 1) * 0.6
    elif name == "train":                      # wheels over the rail joints (ta-dum ... ta-dum) + rumble, 2 s loop
        n = int(2.0 * SR)
        out = _lp_np(_noise(n, seed), 160) * 1.6 + _lp_np(_noise(n, seed + 1), 900) * 0.12
        for d0 in (0.0, 0.17, 1.0, 1.17):
            ln = int(0.09 * SR)
            hit = (_lp_np(_noise(ln, seed + 2 + d0), 1800) * 0.9 + np.sin(2 * math.pi * 90 * _t(0.09)) * 0.6) * _env(ln, 0.001, 0.025)
            i = int(d0 * SR)
            out[i:i + ln] += hit
        out *= 0.5
    elif name == "birds":                      # songbirds in the trees, 6 s loop
        n = int(6 * SR)
        out = np.zeros(n)
        for k in range(14):
            t0 = r.random() * 5.2
            f0 = 2600 + 2200 * r.random()
            up = r.random() > 0.5
            for j in range(2 + int(r.random() * 4)):
                ln = int((0.05 + 0.06 * r.random()) * SR)
                u = np.arange(ln) / ln
                ph = 2 * math.pi * np.cumsum(f0 * (1 + (0.35 if up else -0.25) * u)) / SR
                i = int((t0 + j * 0.11) * SR)
                m = min(ln, n - i)
                if m > 0:
                    out[i:i + m] += (np.sin(ph) * np.sin(math.pi * u) ** 2)[:m] * (0.08 + 0.07 * r.random())
        out += _lp_np(_noise(n, seed + 3), 400) * 0.05
    elif name == "crickets":                   # a summer night, 6 s loop
        n = int(6 * SR)
        tt = _t(6)
        out = np.zeros(n)
        for k, (f, per, ph0) in enumerate(((4400, 0.6, 0.0), (4900, 0.75, 0.3), (4100, 0.5, 0.17))):
            gate = ((np.sin(2 * math.pi * 28 * tt) > 0.2) & (((tt + ph0) % per) < 0.14)).astype(float)
            out += np.sin(2 * math.pi * f * tt) * np.convolve(gate, np.ones(60) / 60, "same") * (0.06 - 0.015 * k)
        out += _lp_np(_noise(n, seed), 300) * 0.04
    elif name == "waves":                      # the surf: two waves break and pull back, 8 s loop
        n = int(8 * SR)
        tt = _t(8)
        sw = np.zeros(n)
        for c0 in (-7.4, -3.6, 0.6, 4.4):      # the waves of the loop before too, so the loop is seamless
            x = tt - c0
            sw += np.clip(x / 0.5, 0, 1) ** 2 * np.exp(-np.clip(x, 0, None) / 1.6) * (x > 0)
        out = _lp_np(_noise(n, seed), 600) * (0.35 + 1.1 * sw) + _hp_np(_lp_np(_noise(n, seed + 1), 5000), 800) * (0.04 + 0.32 * sw)
        out *= 0.7
    elif name == "gulls":                      # two or three seagull cries
        n = int(1.3 * SR)
        out = np.zeros(n)
        for j, t0 in enumerate((0.0, 0.32, 0.62)):
            ln = int(0.26 * SR)
            tc = np.arange(ln) / SR
            u = tc / (ln / SR)
            ph = 2 * math.pi * np.cumsum(1100 + 900 * np.sin(math.pi * u) ** 0.6 - 300 * u) / SR
            tone = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph) + 0.15 * np.sin(4 * ph)
            i = int(t0 * SR)
            m = min(ln, n - i)
            out[i:i + m] += (tone * (1 + 0.3 * np.sin(2 * math.pi * 70 * tc)) * np.sin(math.pi * u) ** 1.5)[:m] * (0.2 - 0.05 * j)
    elif name == "cafe":                       # a diner full of people: murmur, cups and forks, 6 s loop
        n = int(6 * SR)
        tt = _t(6)
        out = np.zeros(n)
        for k in range(6):
            v = _hp_np(_lp_np(_noise(n, seed + k), 1300 + 250 * k), 250)
            syl = (0.5 + 0.5 * np.sin(2 * math.pi * (3.0 + 0.5 * k) * tt + 1.7 * k)) ** 2
            out += v * syl * (0.5 + 0.5 * np.sin(2 * math.pi * tt / 6.0 * (k % 3 + 1) + k)) * 0.25
        for k in range(5):
            ln = int(0.5 * SR)
            tc = _t(0.5)
            f = 2600 + 1800 * r.random()
            ding = (np.sin(2 * math.pi * f * tc) * 0.5 + np.sin(2 * math.pi * f * 1.52 * tc) * 0.25) * np.exp(-tc * 14)
            i = int(r.random() * 5.4 * SR)
            out[i:i + ln] += ding * (0.05 + 0.05 * r.random())
    elif name == "hum":                        # a hospital room at night: air vent + the lights' hum, 6 s loop
        n = int(6 * SR)
        tt = _t(6)
        out = (np.sin(2 * math.pi * 100 * tt) * 0.04 + np.sin(2 * math.pi * 200 * tt) * 0.02
               + _lp_np(_noise(n, seed), 500) * 0.35 + _hp_np(_noise(n, seed + 1), 4000) * 0.012)
    else:
        out = np.zeros(int(0.1 * SR))
    out = np.asarray(out, dtype=np.float64)
    _CACHE[key] = out
    return out


def play(track, t, name, gain=0.5, seed=0.0):
    x = make(name, seed)
    i = int(t * SR)
    if i < 0:
        x = x[-i:]; i = 0
    n = min(len(x), len(track) - i)
    if n > 0:
        track[i:i + n] += x[:n] * gain


def bed(track, t0, t1, name, gain=0.2, fade=0.6, seed=0.0):
    """loop an ambience bed between t0 and t1 with fades"""
    x = make(name, seed)
    i0, i1 = max(0, int(t0 * SR)), min(len(track), int(t1 * SR))
    if i1 <= i0:
        return
    n = i1 - i0
    reps = int(math.ceil(n / len(x))) + 1
    y = np.tile(x, reps)[:n]
    env = np.ones(n)
    fl = int(fade * SR)
    if fl > 0:
        k = min(fl, n // 2)
        env[:k] = np.linspace(0, 1, k)
        env[-k:] = np.linspace(1, 0, k)
    track[i0:i1] += y * env * gain


def decode(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768.0


def write_wav(path, x):
    x = np.asarray(x)
    if x.ndim == 1:
        x = np.repeat(x[:, None], 2, 1)
    pk = np.abs(x).max()
    if pk > 0.98:
        x = x * (0.98 / pk)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def loudnorm(path, target=-14.0):
    tmp = path + ".n.wav"
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-af", f"loudnorm=I={target}:TP=-1.5:LRA=9",
                        "-ar", "48000", tmp], check=True, timeout=300)
        os.replace(tmp, path)
    except Exception as e:
        print("loudnorm kihagyva:", e)
