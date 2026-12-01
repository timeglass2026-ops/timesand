"""Our own background music, composed and synthesised here (no samples, no licences, no Content ID claims).
Owner 2026-12-01 13:28: the music must not always be the same; base vibe = the dark, grand "rich family" sound
(neoclassical piano ostinato + strings over a slow hip-hop beat and a deep bass). Every melody here is our own.

compose(total, seed, theme=None, sr=44100) -> mono float array, peak 0.3.
Themes: "empire" (main theme: piano ostinato + strings + boom-bap + 808, minor), "ledger" (slower, pizzicato + piano chords,
soft trap hats), "dynasty" (baroque harpsichord arpeggios over a beat), "heirloom" (warm major, piano + strings, no drums),
"nightfall" (sparse piano + heartbeat pulse, for the quiet stories).
"""
import math
import random
import numpy as np

THEMES = ("empire", "ledger", "dynasty", "heirloom", "nightfall")
WEIGHTS = (0.40, 0.17, 0.17, 0.14, 0.12)

# chord = (root semitone from tonic, quality)
PROGS = {
    "empire": [[(0, "m"), (8, "M"), (5, "m"), (7, "M")], [(0, "m"), (3, "M"), (8, "M"), (7, "M")]],
    "ledger": [[(0, "m"), (5, "m"), (8, "M"), (7, "M")], [(0, "m"), (10, "M"), (8, "M"), (7, "M")]],
    "dynasty": [[(0, "m"), (7, "M"), (8, "M"), (3, "M")], [(0, "m"), (5, "m"), (10, "M"), (3, "M")]],
    "heirloom": [[(0, "M"), (7, "M"), (9, "m"), (5, "M")], [(0, "M"), (5, "M"), (9, "m"), (7, "M")]],
    "nightfall": [[(0, "m"), (8, "M"), (3, "M"), (10, "M")], [(0, "m"), (5, "m"), (8, "M"), (7, "M")]],
}
TEMPO = {"empire": 86, "ledger": 74, "dynasty": 94, "heirloom": 70, "nightfall": 66}


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def chord_notes(root, q):
    return [root, root + (3 if q == "m" else 4), root + 7]


class Bus:
    def __init__(self, n, sr):
        self.x = np.zeros(n, np.float32); self.sr = sr

    def add(self, t, sig, gain=1.0):
        i0 = int(t * self.sr)
        if i0 >= len(self.x) or i0 < 0:
            return
        n = min(len(sig), len(self.x) - i0)
        self.x[i0:i0 + n] += (sig[:n] * gain).astype(np.float32)


# ---------------------------------------------------------------- instruments
def _tt(sec, sr):
    return np.arange(int(sec * sr)) / sr


def piano(f, sec, sr, vel=1.0, bright=1.0):
    t = _tt(sec, sr); out = np.zeros_like(t)
    B = 0.0004
    for n in range(1, 9):
        fn = f * n * math.sqrt(1 + B * n * n)
        if fn > sr / 2.2:
            break
        amp = (1.0 / n ** (1.25 - 0.3 * bright)) * vel
        dec = 1.1 + 0.9 * n + f / 420
        out += amp * np.sin(2 * math.pi * fn * t) * np.exp(-t * dec)
    att = np.clip(t / 0.004, 0, 1)
    rel = np.clip((sec - t) / 0.08, 0, 1)
    return out * att * rel


def pluck(f, sec, sr, vel=1.0):          # harpsichord / pizzicato
    t = _tt(sec, sr); out = np.zeros_like(t)
    for n in range(1, 12):
        fn = f * n
        if fn > sr / 2.2:
            break
        out += (1.0 / n ** 0.9) * np.sin(2 * math.pi * fn * t) * np.exp(-t * (4 + 2.2 * n))
    return out * np.clip(t / 0.002, 0, 1) * vel


def strings(f, sec, sr, vel=1.0, att=0.6):
    t = _tt(sec, sr); out = np.zeros_like(t)
    vib = 1 + 0.004 * np.sin(2 * math.pi * 5.2 * t) * np.clip(t / 0.8, 0, 1)
    for det in (-0.006, 0.0, 0.0065):
        ph = 2 * math.pi * f * (1 + det) * np.cumsum(vib) / sr
        for n in range(1, 9):
            if f * n > sr / 2.5:
                break
            out += np.sin(n * ph) / n ** 1.6
    env = np.clip(t / att, 0, 1) ** 1.5 * np.clip((sec - t) / 0.5, 0, 1)
    return out * env * vel / 3


def kick(sr):
    t = _tt(0.45, sr); f = 46 + 90 * np.exp(-t * 28)
    body = np.sin(2 * math.pi * np.cumsum(f) / sr) * np.exp(-t * 7.5)
    click = np.random.default_rng(1).uniform(-1, 1, len(t)) * np.exp(-t * 300) * 0.25
    return np.tanh((body + click) * 1.6)


def _noise(sec, sr, seed):
    return np.random.default_rng(seed).uniform(-1, 1, int(sec * sr))


def _smooth(x, k):
    return np.convolve(x, np.ones(k) / k, "same")


def snare(sr):
    t = _tt(0.3, sr); nz = _noise(0.3, sr, 2)
    band = _smooth(nz, 3) - _smooth(nz, 18)
    tone = np.sin(2 * math.pi * 185 * t) * np.exp(-t * 30)
    return (band * 1.6 * np.exp(-t * 16) + tone * 0.6)


def hat(sr, open_=False):
    sec = 0.22 if open_ else 0.06; t = _tt(sec, sr); nz = _noise(sec, sr, 3)
    hp = nz - _smooth(nz, 4)
    return hp * np.exp(-t * (18 if open_ else 75)) * 0.9


def sub808(f, sec, sr):
    t = _tt(sec, sr)
    fr = f * (1 + 0.12 * np.exp(-t * 25))
    x = np.sin(2 * math.pi * np.cumsum(fr) / sr)
    return np.tanh(x * 1.8) * np.exp(-t * 1.4) * np.clip((sec - t) / 0.05, 0, 1)


def pulse_beat(sr):
    t = _tt(0.35, sr)
    return np.sin(2 * math.pi * (50 + 40 * np.exp(-t * 30)) * t) * np.exp(-t * 11)


# ---------------------------------------------------------------- composition
def pick_theme(seed, hint=None):
    if hint in THEMES:
        return hint
    r = random.Random(seed * 7919 + 13)
    return r.choices(THEMES, WEIGHTS)[0]


def compose(total, seed, theme=None, sr=44100, mood=None):
    r = random.Random(seed)
    theme = pick_theme(seed, theme)
    n = int(total * sr)
    tonic = 50 + r.choice([0, 2, -2, 3, -3, 5])                 # D3 +- : every video in its own key
    bpm = TEMPO[theme] * r.uniform(0.95, 1.06)
    beat = 60.0 / bpm; bar = 4 * beat
    prog = r.choice(PROGS[theme])
    swing = 0.12 if theme in ("empire", "ledger") else 0.04
    piano_b, str_b, drum_b, bass_b, lead_b = (Bus(n, sr) for _ in range(5))
    K, S, H, HO = kick(sr), snare(sr), hat(sr), hat(sr, True)
    drums_from = 2 * bar if theme != "heirloom" else 1e9      # intro: piano + strings, then the beat drops
    # an original motif per video: chord-tone steps, repeated with variation (memorable but never someone else's)
    motif = [r.choice([0, 1, 2, 1, 2, 3]) for _ in range(6)]
    rhythm = r.choice([[0, 1.5, 2, 3, 3.5], [0, 0.75, 1.5, 2.5, 3], [0, 1, 1.75, 2.5, 3.5]])
    nbars = int(total / bar) + 2
    for b in range(nbars):
        t0 = b * bar
        root, q = prog[b % 4]
        cn = chord_notes(root, q)
        sect = b // 4                                          # 4-bar sections build up
        # strings: sustained chord (low) + an octave above in later sections
        for i, m in enumerate(cn):
            str_b.add(t0, strings(mtof(tonic + m - 12 + (12 if i else 0)), bar + 0.4, sr, 0.5 if sect == 0 else 0.7))
        if sect >= 1 and theme in ("empire", "dynasty", "heirloom"):
            str_b.add(t0, strings(mtof(tonic + cn[0] + 12), bar + 0.4, sr, 0.35, att=1.0))
        # piano / pluck ostinato
        if theme in ("empire", "nightfall", "heirloom"):
            pat = [cn[0], cn[2], cn[0] + 12, cn[2]] if theme == "empire" else [cn[0], cn[1], cn[2], cn[1] + 12]
            step = beat / (4 if theme == "empire" else 2)
            cnt = int(bar / step)
            for i in range(cnt):
                if theme == "nightfall" and i % 2:
                    continue
                m = tonic + 12 + pat[i % 4]
                piano_b.add(t0 + i * step, piano(mtof(m), step * 3 + 0.3, sr, 0.55 if i % 4 else 0.75))
            if theme in ("empire", "heirloom"):
                for m in cn:                                   # left-hand chord on the downbeat
                    piano_b.add(t0, piano(mtof(tonic + m), bar, sr, 0.45, 0.6))
        elif theme == "dynasty":
            arp = [cn[0], cn[1], cn[2], cn[0] + 12, cn[2], cn[1]] * 2
            step = beat / 3
            for i in range(12):
                piano_b.add(t0 + i * step, pluck(mtof(tonic + 12 + arp[i]), 0.5, sr, 0.6))
        elif theme == "ledger":
            for i in range(8):
                if i in (0, 3, 5, 6):
                    piano_b.add(t0 + i * beat / 2, pluck(mtof(tonic + cn[i % 3] + (12 if i > 4 else 0)), 0.6, sr, 0.55))
            for m in cn:
                piano_b.add(t0 + beat * 2, piano(mtof(tonic + 12 + m), beat * 2, sr, 0.35, 0.5))
        # high melody from section 2 (or 1 for the main theme)
        if sect >= (1 if theme == "empire" else 2) and theme != "nightfall":
            for j, pos in enumerate(rhythm):
                deg = motif[(j + b) % len(motif)]
                m = tonic + 24 + cn[deg % 3] + (12 if deg == 3 else 0)
                if b % 4 == 3 and j == len(rhythm) - 1:
                    m = tonic + 24 + cn[0]
                inst = piano(mtof(m), beat * 1.6, sr, 0.5, 1.2) if theme != "dynasty" else pluck(mtof(m), 0.5, sr, 0.6)
                lead_b.add(t0 + pos * beat, inst)
        # bass
        if t0 >= drums_from or theme == "heirloom":
            bf = mtof(tonic - 12 + root % 12)
            if theme == "heirloom":
                bass_b.add(t0, piano(bf, bar, sr, 0.6, 0.3))
            else:
                bass_b.add(t0, sub808(bf, beat * 2.2, sr)); bass_b.add(t0 + beat * 2.5, sub808(bf, beat * 1.4, sr), 0.8)
        # drums
        if t0 >= drums_from:
            if theme == "nightfall":
                for i in range(4):
                    drum_b.add(t0 + i * beat, pulse_beat(sr), 0.8)
                continue
            kicks = [0, 1.5, 2.5] if theme != "dynasty" else [0, 0.75, 2, 2.5]
            for k in kicks:
                drum_b.add(t0 + k * beat, K, 0.9)
            for s in (1, 3):
                drum_b.add(t0 + s * beat, S, 0.55)
            for i in range(8 if theme != "ledger" else 16):
                sub = (beat / 2) if theme != "ledger" else (beat / 4)
                sw = swing * sub if i % 2 else 0
                drum_b.add(t0 + i * sub + sw, H, 0.32 if i % 2 else 0.45)
            if b % 4 == 3:
                drum_b.add(t0 + 3.5 * beat, HO, 0.3)
    mix = (piano_b.x * 0.75 + str_b.x * 0.32 + lead_b.x * 0.6 + bass_b.x * 0.33 + drum_b.x * 0.45).astype(np.float64)
    t = np.arange(n) / sr
    mix *= np.clip(t / 0.8, 0, 1) * np.clip((total - t) / 1.6, 0, 1)
    mix = np.tanh(mix * 1.4) / 1.4
    return mix / (np.abs(mix).max() + 1e-9) * 0.3, theme
