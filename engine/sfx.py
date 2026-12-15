"""Sound effects, synthesised with numpy (no downloads, no licences): every one is our own.
Owner 2026-11-30 22:22: "hang effekt pl pénz hang ... legyen élménydús a videó".

play(track, t, name, gain) adds one effect into a mono float track at time t (seconds).
Names: coin, cash, whoosh, pop, tick, ding, buzz, boom, rise, chime, phone, heart, birds, typing, step, swish, sparkle, clock, door.
"""
import math
import numpy as np

SR = 44100
_CACHE = {}
NAMES = ("coin", "cash", "whoosh", "pop", "tick", "ding", "buzz", "boom", "rise", "chime", "phone", "heart", "birds",
         "typing", "step", "swish", "sparkle", "clock", "door")


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _noise(sec, seed):
    return np.random.default_rng(seed).uniform(-1, 1, int(sec * SR))


def _lowpass(x, cutoff):
    """one-pole lowpass with a per-sample cutoff (Hz, scalar or array)."""
    c = np.broadcast_to(np.asarray(cutoff, float), x.shape)
    a = 1 - np.exp(-2 * math.pi * c / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s += a[i] * (x[i] - s); y[i] = s
    return y


def _add(out, k, x):
    n = min(len(x), len(out) - k)
    if n > 0:
        out[k:k + n] += x[:n]


def _bell(f, sec, decay, partials=((1, 1.0), (2.76, 0.45), (5.4, 0.25), (8.9, 0.1))):
    t = _t(sec)
    out = sum(a * np.sin(2 * math.pi * f * m * t) * np.exp(-t * decay * (1 + 0.6 * m)) for m, a in partials)
    return out * np.clip(t / 0.002, 0, 1)


def _make(name):
    if name == "coin":           # bright "ching" + a second smaller hit
        a = _bell(2350, 0.7, 5.0, ((1, 1), (1.5, 0.6), (2.3, 0.35), (3.6, 0.15)))
        b = _bell(3100, 0.5, 7.0, ((1, 1), (1.6, 0.4)))
        out = np.zeros(int(0.8 * SR)); _add(out, 0, a); d = int(0.07 * SR); _add(out, d, 0.55 * b)
        return out * 0.5
    if name == "cash":           # drawer ratchet + bell: the "money" sound
        r = np.zeros(int(1.3 * SR))
        for i in range(7):
            k = int((0.02 + i * 0.035) * SR); n = _noise(0.012, i) * np.exp(-_t(0.012) * 400)
            _add(r, k, n * 0.5)
        bell = _bell(1980, 0.95, 3.2, ((1, 1), (2.0, 0.5), (3.0, 0.3), (4.2, 0.15)))
        k = int(0.28 * SR); _add(r, k, bell * 0.8)
        return r * 0.55
    if name == "whoosh":         # filtered noise sweeping up then down
        sec = 0.55; t = _t(sec); env = np.sin(np.clip(t / sec, 0, 1) * math.pi) ** 2
        cut = 400 + 3800 * np.sin(np.clip(t / sec, 0, 1) * math.pi)
        return _lowpass(_noise(sec, 3), cut) * env * 1.4
    if name == "swish":          # short, quick whoosh
        sec = 0.28; t = _t(sec); env = np.sin(np.clip(t / sec, 0, 1) * math.pi) ** 3
        return _lowpass(_noise(sec, 4), 1200 + 5000 * t / sec) * env * 1.2
    if name == "pop":
        t = _t(0.12); f = 260 + 700 * np.exp(-t * 40)
        return np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 32) * 0.7
    if name == "tick":
        t = _t(0.04); return (np.sin(2 * math.pi * 2600 * t) * 0.6 + _noise(0.04, 5) * 0.3) * np.exp(-t * 160) * 0.45
    if name == "clock":          # tick ... tock
        out = np.zeros(int(1.0 * SR))
        for i, f in enumerate((2400, 1800)):
            t = _t(0.05); s = np.sin(2 * math.pi * f * t) * np.exp(-t * 140) * 0.5
            k = int(i * 0.5 * SR); _add(out, k, s)
        return out
    if name == "ding":           # the good choice: two clean bell notes
        a = _bell(1318.5, 1.2, 2.6); b = _bell(1975.5, 1.1, 2.6)
        out = np.zeros(int(1.4 * SR)); _add(out, 0, a); k = int(0.11 * SR); _add(out, k, b * 0.8)
        return out * 0.42
    if name == "buzz":           # the bad choice: soft low "nope"
        t = _t(0.32); f = 150 - 40 * t / 0.32
        x = np.sign(np.sin(2 * math.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * math.pi * np.cumsum(f) / SR) * 0.5
        return _lowpass(x, 900) * np.clip(t / 0.01, 0, 1) * np.exp(-t * 6) * 0.55
    if name == "boom":           # hook impact
        t = _t(1.3); f = 38 + 70 * np.exp(-t * 9)
        body = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
        hit = _lowpass(_noise(1.3, 6), 900) * np.exp(-t * 14) * 0.8
        return (body + hit) * 0.9
    if name == "rise":           # chart line / counter growing
        sec = 1.6; t = _t(sec); f = 220 * 2 ** (2.0 * t / sec)
        env = np.clip(t / 0.3, 0, 1) * np.clip((sec - t) / 0.25, 0, 1)
        ph = 2 * math.pi * np.cumsum(f) / SR
        return (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3.01 * ph)) * env * 0.22
    if name == "chime":          # warm three-note ending
        out = np.zeros(int(2.4 * SR))
        for i, f in enumerate((783.99, 987.77, 1318.5)):
            b = _bell(f, 1.8, 1.6); k = int(i * 0.16 * SR); _add(out, k, b * (0.5 - 0.06 * i))
        return out * 0.6
    if name == "phone":          # buzz-buzz vibration
        out = np.zeros(int(0.9 * SR))
        for k0 in (0.0, 0.45):
            t = _t(0.32); x = np.sin(2 * math.pi * 175 * t) * (0.6 + 0.4 * np.sin(2 * math.pi * 31 * t))
            x = _lowpass(x * np.clip(t / 0.01, 0, 1) * np.clip((0.32 - t) / 0.02, 0, 1), 1200)
            k = int(k0 * SR); _add(out, k, x)
        return out * 0.6
    if name == "heart":          # lub-dub
        out = np.zeros(int(0.7 * SR))
        for k0, amp in ((0.0, 1.0), (0.2, 0.65)):
            t = _t(0.25); x = np.sin(2 * math.pi * (50 + 35 * np.exp(-t * 30)) * t) * np.exp(-t * 14) * amp
            k = int(k0 * SR); _add(out, k, x)
        return out * 0.9
    if name == "birds":          # a few chirps for outdoor places
        rng = np.random.default_rng(7); out = np.zeros(int(2.2 * SR))
        for i in range(7):
            sec = rng.uniform(0.06, 0.12); t = _t(sec)
            f = rng.uniform(3000, 4300) + rng.uniform(-1600, 1600) * t / sec
            x = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.sin(np.clip(t / sec, 0, 1) * math.pi)
            k = int((i * 0.27 + rng.uniform(0, 0.12)) * SR); _add(out, k, x * 0.18)
        return out
    if name == "typing":
        rng = np.random.default_rng(8); out = np.zeros(int(1.4 * SR))
        for i in range(14):
            t = _t(0.03); x = (_noise(0.03, 20 + i) * 0.6 + np.sin(2 * math.pi * rng.uniform(1500, 2300) * t) * 0.4) * np.exp(-t * 220)
            k = int((i * 0.09 + rng.uniform(0, 0.04)) * SR); _add(out, k, x * 0.35)
        return out
    if name == "step":
        out = np.zeros(int(1.6 * SR))
        for i in range(4):
            t = _t(0.12); x = _lowpass(_noise(0.12, 30 + i), 500) * np.exp(-t * 40) * 1.6
            k = int(i * 0.38 * SR); _add(out, k, x)
        return out * 0.5
    if name == "sparkle":
        rng = np.random.default_rng(9); out = np.zeros(int(1.0 * SR))
        for i in range(6):
            b = _bell(rng.uniform(2600, 4200), 0.4, 9.0, ((1, 1), (2.1, 0.3)))
            k = int(i * 0.07 * SR); _add(out, k, b * 0.18)
        return out
    if name == "bleep":          # TV censor tone (the bleeped swear word of the opener, owner 2026-12-11)
        sec = 0.42; t = _t(sec); env = np.clip(np.minimum(t, sec - t) / 0.008, 0, 1)
        return np.sin(2 * math.pi * 1000 * t) * env * 0.6
    if name == "door":
        t = _t(0.5); x = _lowpass(_noise(0.5, 11), 300) * np.exp(-t * 12) * 1.5
        return x + np.sin(2 * math.pi * 90 * t) * np.exp(-t * 18) * 0.5
    raise ValueError(name)


def get(name):
    if name not in _CACHE:
        x = _make(name).astype(np.float32)
        _CACHE[name] = x / (np.abs(x).max() + 1e-9)
    return _CACHE[name]


def play(track, t, name, gain=0.5):
    x = get(name) * gain
    i0 = int(max(0.0, t) * SR)
    n = min(len(x), len(track) - i0)
    if n > 0:
        track[i0:i0 + n] += x[:n]
