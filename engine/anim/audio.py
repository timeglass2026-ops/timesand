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



# ------------------------------------------------------------------ Grandpa's cigar and his cough
# (owner 2026-12-15: "A szivarnak is legyen hangja és köhögjön is néha a papa, hogy még életű legyen")
# A cigar on screen is heard: two short draws (the lips, the air pulled through the leaf, the ember crackling), a
# long relaxed exhale. An old smoker's cough: a quick gasp, two or three coughs (the burst, the rush of air through
# the throat, the voiced "uh" as the cords close, a little rattle), sometimes a throat clear. Built like a voice:
# noise through formant peaks (a vocal tract) and voiced parts as harmonics under the same peaks. No samples.
def _fenv(f, formants):
    H = np.zeros_like(np.asarray(f, dtype=np.float64))
    for F, B, g in formants:
        H = H + g / (1.0 + ((f - F) / (0.5 * B)) ** 2)
    return H


def _shape(x, formants, hi=None, lo=None):
    """noise through a vocal tract: zero-phase FFT filter with formant peaks, optional soft high / low cut"""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n < 8:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    H = _fenv(f, formants)
    if hi:
        H = H / np.sqrt(1.0 + (f / hi) ** 4)
    if lo:
        H = H * (f / lo) ** 2 / (1.0 + (f / lo) ** 2)
    return np.fft.irfft(X * H, n)


def _unit(x):
    return x / (np.abs(x).max() + 1e-9)


def _voiced(dur, f0a, f0b, formants, seed, jitter=0.02, fry=0.0):
    """a voiced sound as harmonics under a formant envelope; f0 glides f0a -> f0b with a little jitter, and
    "fry" adds the creak of an old voice (every other pulse weaker)"""
    n = int(dur * SR)
    if n < 8:
        return np.zeros(max(n, 0))
    tt = np.arange(n) / SR
    rg = np.random.default_rng(int(abs(seed) * 1000 + 17) % (2 ** 31))
    jit = _unit(_lp_np(rg.standard_normal(n), 25.0))
    f0 = (f0a + (f0b - f0a) * tt / dur) * (1.0 + jitter * jit)
    ph = 2 * math.pi * np.cumsum(f0) / SR
    out = np.zeros(n)
    for k in range(1, int(4200 / max(40.0, min(f0a, f0b))) + 1):
        out += _fenv(f0 * k, formants) / k ** 0.8 * np.sin(k * ph + 0.7 * k)
    if fry > 0:
        out *= 1.0 - fry * 0.45 * (1.0 + np.sin(ph * 0.5))
    return out


def _add(dst, i, x):
    if i < 0:
        x = x[-i:]
        i = 0
    m = min(len(x), len(dst) - i)
    if m > 0:
        dst[i:i + m] += x[:m]


def _cigar_draw(seed, draws=((0.04, 1.0), (0.33, 0.85))):
    """two short draws on a cigar: lips close on it (a soft wet smack), air pulled through the leaf (a low tube
    hiss), the ember crackling while it is pulled, the lips letting go (a small 'p')"""
    rg = np.random.default_rng(int(abs(seed) * 1000 + 5) % (2 ** 31))
    n = int(1.0 * SR)
    out = np.zeros(n)
    for k, (t0, a) in enumerate(draws):
        i0 = int(t0 * SR)
        ln = int(0.022 * SR)
        smack = _shape(rg.standard_normal(ln), [(1500, 1400, 1.0), (3300, 1600, 0.45)]) * _env(ln, 0.0007, 0.0045)
        _add(out, i0, _unit(smack) * 0.42 * a)
        dl = 0.24
        m = int(dl * SR)
        u = np.linspace(0, 1, m)
        air = _shape(rg.standard_normal(m), [(650, 520, 1.0), (1400, 900, 0.55), (2600, 1200, 0.2)], hi=3800)
        env = np.sin(math.pi * u) ** 1.3 * (0.75 + 0.25 * u)
        _add(out, i0 + int(0.01 * SR), _unit(air) * env * 0.30 * a)
        cr = np.zeros(m)
        for j in range(26):                      # the ember: tiny dry crackles, denser in the middle of the draw
            pos = int(m * (0.08 + 0.84 * rg.beta(2.0, 2.0)))
            ln2 = int((0.0012 + 0.0022 * rg.random()) * SR)
            if pos + ln2 < m:
                cr[pos:pos + ln2] += _hp_np(rg.standard_normal(ln2), 2600) * _env(ln2, 0.0002, 0.0009) * (0.25 + 0.75 * rg.random())
        _add(out, i0 + int(0.01 * SR), _lp_np(cr, 9000) * env * 0.55 * a)
        lp = int(0.018 * SR)
        pop = _lp_np(rg.standard_normal(lp), 1100) * _env(lp, 0.001, 0.005)
        _add(out, i0 + int(0.01 * SR) + m - int(0.01 * SR), _unit(pop) * 0.22 * a)
    return out * 0.95


# owner 2026-12-21 picked sample "S3": ONE long, calm pull on the cigar (the lips close on it, the air through the
# leaf, the ember crackling) and a slow smoky exhale. "puff" / "draw" = the pull, "exhale" / "exhale_big" = the breath.
def _s3_lips(rg, a=0.35):
    L = int(0.03 * SR)
    return _unit(_shape(rg.standard_normal(L), [(1800, 1200, 1.0)])) * _env(L, 0.0005, 0.004) * a


def _s3_pull(seed, dur=0.55, crackle=1.4):
    rg = np.random.default_rng(int(abs(seed) * 1000 + 31) % (2 ** 31))
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    air = _unit(_shape(rg.standard_normal(n), [(420, 300, 1.0), (1000, 600, 0.35)], hi=2200)) * np.sin(math.pi * u) ** 1.5 * 0.16
    cr = np.zeros(n)
    for j in range(int(30 * crackle)):
        p = int(n * rg.beta(2, 2))
        L = int((0.0006 + 0.0015 * rg.random()) * SR)
        if p + L < n:
            cr[p:p + L] += _hp_np(rg.standard_normal(L), 3000) * _env(L, 0.0001, 0.0005) * rg.random()
    x = air + cr * 0.6 * np.sin(math.pi * u)
    k = int(0.03 * SR)
    x[:k] += _s3_lips(rg)[:k]
    out = np.zeros(n + int(0.1 * SR))
    _add(out, int(0.02 * SR), x)
    return out / (np.sqrt((out ** 2).mean()) + 1e-9) * 0.04          # as loud as the old draws


def _s3_exhale(seed, dur=2.0, a=1.0):
    rg = np.random.default_rng(int(abs(seed) * 1000 + 39) % (2 ** 31))
    n = int(dur * SR)
    tt = np.arange(n) / SR
    body = _unit(_shape(rg.standard_normal(n), [(480, 380, 1.0), (1100, 600, 0.5), (2300, 900, 0.18)], hi=3000))
    env = np.clip(tt / 0.12, 0, 1) ** 1.3 * np.exp(-np.clip(tt - 0.12, 0, None) / (dur * 0.38)) * np.clip((dur - tt) / 0.2, 0, 1)
    fl = 1 + 0.1 * _unit(_lp_np(rg.standard_normal(n), 7))
    pf = np.zeros(n)
    L = int(0.025 * SR)
    pf[:L] = _lp_np(rg.standard_normal(L), 900) * _env(L, 0.001, 0.006) * 1.5
    x = body * env * fl * 0.45 + pf
    return x / (np.sqrt((x ** 2).mean()) + 1e-9) * 0.064 * a        # as loud as the old exhale


def _blow(seed):
    """the smoke blown UP through pursed lips (the way into the story, owner 2026-12-21): a soft 'p' as the lips
    part, then a focused stream of breath ('fhooo'), higher and steadier than a relaxed exhale, dying away"""
    rg = np.random.default_rng(int(abs(seed) * 1000 + 21) % (2 ** 31))
    dur = 1.2
    n = int(dur * SR)
    tt = np.arange(n) / SR
    body = _unit(_shape(rg.standard_normal(n), [(820, 360, 1.0), (1650, 700, 0.55), (3000, 1200, 0.25)], hi=5200))
    lips = _unit(_shape(rg.standard_normal(n), [(3600, 1800, 1.0)], lo=1600))
    env = np.clip(tt / 0.06, 0, 1) ** 1.4 * (1.0 - np.clip((tt - 0.32) / 0.8, 0, 1)) ** 1.6
    flutter = 1.0 + 0.08 * _unit(_lp_np(rg.standard_normal(n), 12.0))
    out = (body * 0.8 + lips * 0.3) * env * flutter
    ln = int(0.03 * SR)
    pop = _lp_np(rg.standard_normal(ln), 900) * _env(ln, 0.001, 0.006)
    _add(out, 0, _unit(pop) * 0.25)
    return out * 0.6


def _exhale2(seed, big=False):
    """a long relaxed exhale of smoke through slightly parted lips: the breath through the vocal tract ('hhh')
    with a little lip hiss at the start; a big one (blowing the smoke into the room) is longer and fuller"""
    rg = np.random.default_rng(int(abs(seed) * 1000 + 9) % (2 ** 31))
    dur = 2.1 if big else 1.55
    n = int(dur * SR)
    tt = np.arange(n) / SR
    body = _unit(_shape(rg.standard_normal(n), [(560, 420, 1.0), (1250, 650, 0.65), (2450, 900, 0.30)], hi=3600))
    lips = _unit(_shape(rg.standard_normal(n), [(4200, 3000, 1.0)], lo=1800))
    tau = 0.80 if big else 0.55
    env = np.clip(tt / 0.07, 0, 1) ** 1.5 * np.exp(-np.clip(tt - 0.07, 0, None) / tau)
    env *= np.clip((dur - tt) / 0.15, 0, 1)
    flutter = 1.0 + 0.14 * _unit(_lp_np(rg.standard_normal(n), 9.0))
    out = (body * 0.85 + lips * 0.22 * np.exp(-tt / 0.28)) * env * flutter
    if big:                                       # a soft push of air at the start (the smoke rolls out)
        out += _lp_np(rg.standard_normal(n), 220) * 3.0 * np.exp(-tt / 0.35) * np.clip(tt / 0.05, 0, 1)
    return out * 0.62


def _smoke_swell(seed, reverse=False):
    """the smoke filling the frame: an airy swell (a rumble under it, the band of air opening up, a faint shimmer);
    reverse = the story drawn back into the cigar, ending on a small ember crackle"""
    rg = np.random.default_rng(int(abs(seed) * 1000 + 13) % (2 ** 31))
    dur = 1.7
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = rg.standard_normal(n)
    k = np.clip(tt / dur, 0, 1)
    band = _lp_np(x, 700) * (1 - k) + _lp_np(x, 3200) * k
    rum = _lp_np(rg.standard_normal(n), 180) * 2.2
    air = _shape(rg.standard_normal(n), [(2600, 2600, 1.0)], lo=900)
    env = np.sin(math.pi * np.clip(tt / dur, 0, 1)) ** 1.3 * (0.6 + 0.4 * np.clip(tt / (dur * 0.55), 0, 1))
    out = (_unit(band) * 0.62 + _unit(rum) * 0.30 + _unit(air) * 0.10) * env
    if reverse:
        out = out[::-1].copy()
        ln = int(0.3 * SR)
        cr = np.zeros(ln)
        for j in range(14):
            pos = int(rg.random() * (ln - 200))
            l2 = int(0.0018 * SR)
            cr[pos:pos + l2] += _hp_np(rg.standard_normal(l2), 2600) * _env(l2, 0.0002, 0.001) * (0.3 + 0.7 * rg.random())
        _add(out, n - ln - int(0.05 * SR), cr * 0.35)
    return out * 0.55


# the coughs (times in seconds from the start of the fit): the act (anim.acts.Cough) moves the body on the
# same bursts. bursts = [(t, strength)], clear = a throat clear at t (or None), len = the whole fit
# owner 2026-12-21 picked sample "K3": a real recorded cough (CC0, freesound FrostyFrost #348364, anim/sfx/
# cough-cc0.ogg) played 0.84x slower = a deeper, older chest. The bursts below are measured on that recording.
COUGH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx", "cough-cc0.ogg")
COUGH_DEEPEN = 0.84
COUGH_LEAD = 0.15                     # silence before the recording (the act takes its breath there)
COUGHS = (
    {"gasp": 0.15, "bursts": [(0.17, 1.0), (0.64, 0.64), (1.05, 0.39)], "clear": None, "len": 1.45},
)


def cough_pattern(variant):
    return COUGHS[int(variant) % len(COUGHS)]


def _cough_burst(seed, amp=1.0, f0=96.0):
    """one cough of an old smoker: the explosive opening (a click + a chest thump), the rush of air through the
    throat (noise through the vocal tract, a little wet rattle in it), the voiced 'uh' as the cords close"""
    rg = np.random.default_rng(int(abs(seed) * 1000 + 21) % (2 ** 31))
    dur = 0.34
    n = int(dur * SR)
    tt = np.arange(n) / SR
    F = [(540 + 80 * rg.random(), 180, 1.0), (1150 + 150 * rg.random(), 240, 0.72),
         (2420 + 120 * rg.random(), 320, 0.40), (3350, 420, 0.18)]
    rush = _unit(_shape(rg.standard_normal(n), F, hi=4200, lo=160))
    env = np.clip(tt / 0.0035, 0, 1) * np.exp(-np.clip(tt - 0.0035, 0, None) / 0.072)
    rattle = 1.0 + 0.30 * np.sin(2 * math.pi * (31 + 9 * rg.random()) * tt + 6 * rg.random()) * np.clip(tt / 0.03, 0, 1)
    x = rush * env * rattle
    lb = int(0.010 * SR)
    burst = _unit(_hp_np(rg.standard_normal(lb), 900)) * _env(lb, 0.0005, 0.0032)
    x[:lb] += burst * 0.55
    thump = np.sin(2 * math.pi * (112 - 45 * tt) * tt) * np.clip(tt / 0.003, 0, 1) * np.exp(-tt / 0.05)
    x += thump * 0.50
    vd = 0.17
    v = _unit(_voiced(vd, f0 * 1.06, f0 * 0.86, [(500, 130, 1.0), (1300, 220, 0.45), (2350, 320, 0.20)],
                      seed + 3.3, jitter=0.035, fry=0.65))
    u = np.linspace(0, 1, len(v))
    v *= np.clip(u / 0.15, 0, 1) * np.exp(-u * 2.2) * 0.40
    _add(x, int(0.095 * SR), v)
    x *= np.clip((dur - tt) / 0.04, 0, 1)
    return x * amp


def _gasp(seed, dur=0.16):
    """the quick breath in before a cough"""
    rg = np.random.default_rng(int(abs(seed) * 1000 + 31) % (2 ** 31))
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = _unit(_shape(rg.standard_normal(n), [(1700, 1100, 1.0), (3000, 1500, 0.5)], lo=500))
    return x * (tt / dur) ** 1.6 * np.clip((dur - tt) / 0.015, 0, 1) * 0.16


def _throat_clear(seed):
    """'khm-khm': a scrape in the throat with a little rattle and a low, irregular hum under it, twice"""
    rg = np.random.default_rng(int(abs(seed) * 1000 + 41) % (2 ** 31))
    out = np.zeros(int(0.45 * SR))
    for j, (t0, d, f0, a) in enumerate(((0.0, 0.14, 100.0, 1.0), (0.20, 0.18, 90.0, 0.8))):
        n = int(d * SR)
        u = np.linspace(0, 1, n)
        tt = u * d
        scr = _unit(_shape(rg.standard_normal(n), [(1500, 700, 1.0), (2600, 900, 0.5)], lo=400))
        rat = 1.0 + 0.45 * np.sin(2 * math.pi * (26 + 6 * rg.random()) * tt + 6 * rg.random())
        v = _unit(_voiced(d, f0, f0 * 0.9, [(260, 110, 1.0), (850, 300, 0.2), (2300, 420, 0.04)], seed + j, 0.07, 0.0))
        irr = 0.55 + 0.45 * _unit(_lp_np(rg.standard_normal(n), 60.0))
        env = np.clip(u / 0.1, 0, 1) * np.clip((1 - u) / 0.4, 0, 1)
        _add(out, int(t0 * SR), (scr * rat * 0.55 * np.exp(-u * 2.5) + v * irr * 0.42) * env * a)
    return out


def _cough(variant):
    try:
        return _cough_k3()
    except Exception:                 # no soundfile / file missing: the old synthesised fit
        return _cough_synth(variant)


def _cough_k3():
    import soundfile as sf
    a, sr = sf.read(COUGH_FILE)
    a = np.asarray(a, dtype=np.float64)
    if a.ndim > 1:
        a = a.mean(1)
    if sr != SR:
        a = resample(a, SR, sr)
    n = int(len(a) / COUGH_DEEPEN)
    x = np.interp(np.arange(n) * COUGH_DEEPEN, np.arange(len(a)), a)
    x = x / (np.abs(x).max() + 1e-9) * 0.58
    return np.concatenate([np.zeros(int(COUGH_LEAD * SR)), x, np.zeros(int(0.15 * SR))])


SYNTH_COUGHS = (
    {"gasp": 0.15, "bursts": [(0.17, 1.0), (0.50, 0.80)], "clear": 0.92, "len": 1.32},
    {"gasp": 0.17, "bursts": [(0.19, 1.0), (0.49, 0.84), (0.76, 0.62)], "clear": None, "len": 1.18},
    {"gasp": 0.13, "bursts": [(0.15, 0.95)], "clear": 0.52, "len": 0.98},
)


def _cough_synth(variant):
    pat = SYNTH_COUGHS[int(variant) % len(SYNTH_COUGHS)]
    sd = int(variant) * 1.37 + 0.5
    out = np.zeros(int((pat["len"] + 0.3) * SR))
    g = _gasp(sd, pat["gasp"])
    _add(out, int((pat["bursts"][0][0] - pat["gasp"]) * SR), g)
    for k, (tb, a) in enumerate(pat["bursts"]):
        _add(out, int(tb * SR), _cough_burst(sd + k * 0.71, a, f0=96.0 - 4 * k))
    if pat.get("clear") is not None:
        _add(out, int(pat["clear"] * SR), _throat_clear(sd + 5) * 0.55)
    return out * 0.62


_CACHE = {}

# every sound make() knows (shot "sfx": [[t, name, gain]]); BEDS loop (shot "beds": [[name, gain]])
NAMES = ("step", "step_soft", "thud", "place", "crumble", "thunder", "rain", "fire", "tv", "exhale", "puff",
         "whoosh", "boom", "riser", "heart", "tick", "pop", "clink", "wind", "sparkle", "write", "door",
         "phone_ring", "phone_buzz", "click", "fizz", "clock", "bleep",
         "beep", "flatline", "whistle", "train", "birds", "crickets", "waves", "gulls", "cafe", "hum",
         "smoke", "smoke_in", "cough", "exhale_big", "draw", "blow", "thud_snow", "catch")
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
    elif name == "exhale":                     # the smoke breathed out (owner 2026-12-15: the cigar is heard)
        out = _s3_exhale(seed)
    elif name == "exhale_big":                 # a big plume blown into the room
        out = _s3_exhale(seed, 2.4, 1.4)
    elif name == "puff":                       # owner's pick S3: one long, calm pull (lips, leaf, ember crackle)
        out = _s3_pull(seed)
    elif name == "draw":                       # the pull on the cigar before the story (S3, a little shorter)
        out = _s3_pull(seed, 0.45)
    elif name == "blow":                       # the smoke blown up through pursed lips (the way into the story)
        out = _blow(seed)
    elif name == "smoke":                      # the cigar smoke fills the frame (the story comes out of it)
        out = _smoke_swell(seed)
    elif name == "smoke_in":                   # the story drawn back into the cigar
        out = _smoke_swell(seed, reverse=True)
    elif name == "cough":                      # an old smoker's cough; seed = the variant (COUGHS)
        out = _cough(int(round(seed)))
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
    elif name == "thud_snow":                  # a ball landing in snow: a dull knock (with mids: a phone has no bass)
        n = int(0.42 * SR)                     # and the snow packing under it
        tt = _t(0.42)
        out = np.sin(2 * math.pi * (95 * tt + 2.2 * (1 - np.exp(-tt * 28)))) * _env(n, 0.002, 0.055) * 0.5
        out += _unit(_shape(_noise(n, seed), [(420, 260, 1.0), (800, 420, 0.6)], hi=1600, lo=250)) * _env(n, 0.002, 0.05) * 1.2
        out += _unit(_hp_np(_lp_np(_noise(n, seed + 1), 2600, 2), 900)) * _env(n, 0.012, 0.05) * 0.16
        out = _unit(out) * 0.85
    elif name == "catch":                      # a ball caught in two small (mittened) hands: two soft pats, no bass
        n = int(0.30 * SR)
        out = np.zeros(n)
        for j, (d0, a) in enumerate(((0.0, 1.0), (0.028, 0.6))):
            m = n - int(d0 * SR)
            pat = _unit(_shape(_noise(m, seed + j), [(620, 420, 1.0), (1500, 900, 0.5)], hi=3200, lo=220))
            _add(out, int(d0 * SR), pat * _env(m, 0.0025, 0.026) * a)
        rub = _unit(_hp_np(_lp_np(_noise(n, seed + 5), 3500, 2), 1200))      # the wool closing on it
        out += rub * np.clip(_t(0.30) / 0.05, 0, 1) * np.exp(-_t(0.30) / 0.06) * 0.10
        out = _unit(out) * 0.85
    else:
        out = np.zeros(int(0.1 * SR))
    out = np.asarray(out, dtype=np.float64)
    _CACHE[key] = out
    return out


def resample(x, sr_to, sr_from=SR):
    """linear resampling after a gentle low-pass (for effects that go onto the 24 kHz voice track)"""
    x = np.asarray(x, dtype=np.float64)
    if sr_to == sr_from or len(x) < 4:
        return x
    if sr_to < sr_from:
        x = _lp_np(x, 0.45 * sr_to, order=4)
    n = int(round(len(x) * sr_to / sr_from))
    return np.interp(np.arange(n) * (sr_from / sr_to), np.arange(len(x)), x)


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


def _loudness(path):
    """(integrated loudness in LUFS, true peak in dBTP) of a sound file, measured by ffmpeg (EBU R128)"""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true:framelog=quiet",
                          "-f", "null", "-"], capture_output=True, check=True, timeout=300).stderr.decode("utf-8", "replace")
    tail = err[err.rindex("Summary:"):]
    val = lambda key: float(tail.split(key, 1)[1].split()[0])
    return val("I:"), val("Peak:")


def loudnorm(path, target=-14.0):
    """to "target" LUFS with ONE gain for the whole film: measured first, then a linear gain and a true-peak limiter
    at -1.5 dBTP. (ffmpeg's one-pass loudnorm rides the level all the time and lifts every pause and whisper.)
    The limiter eats a little loudness, so the gain is corrected on the measured result."""
    tmp = path + ".n.wav"
    try:
        have, _ = _loudness(path)
        if not have > -69.0:                                  # (nearly) silent file: nothing to normalise
            return
        gain = min(40.0, target - have)
        for k in range(4):
            # 4x oversampled, so the limiter sees the peaks between the samples; 0.2 dB spare for the way back
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-af",
                            "volume=%.3fdB:precision=double,aresample=192000,alimiter=limit=%.5f:attack=4:release=60:"
                            "level=0:latency=1,aresample=48000" % (gain, 10 ** (-1.7 / 20)),
                            "-ar", "48000", "-c:a", "pcm_s16le", tmp], check=True, timeout=300)
            got, _ = _loudness(tmp)
            if abs(got - target) <= 0.3 or k == 3:
                break
            gain = min(40.0, gain + min(3.0, target - got))
        os.replace(tmp, path)
    except Exception as e:
        print("loudnorm kihagyva:", e)
        if os.path.exists(tmp):
            os.remove(tmp)
