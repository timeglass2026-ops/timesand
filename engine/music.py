"""Our own background music, composed and synthesised here (no samples, no licences, no Content ID claims).
Owner 2026-12-01 13:28: the music must not always be the same; base vibe = the dark, grand "rich family" sound
(neoclassical piano ostinato + strings over a slow hip-hop beat and a deep bass). Every melody here is our own.

compose(total, seed, theme=None, sr=44100) -> mono float array, peak 0.3.
Themes: "empire" (main theme: piano ostinato + strings + boom-bap + 808, minor), "ledger" (slower, pizzicato + piano chords,
soft trap hats), "dynasty" (baroque harpsichord arpeggios over a beat), "heirloom" (warm major, piano + strings, no drums),
"nightfall" (sparse piano + heartbeat pulse, for the quiet stories).
"vault" (owner 2026-12-02, PULSE beat-edit format: dark trap/phonk money-edit feel; quiet eerie bell + pad intro,
a riser, then a hard DROP with 808 glides, claps and hat rolls; phrygian-dominant scale; hard stop at the end).
Only "vault" listens to bpm/drop (the PULSE editor cuts the picture on its beats).
"""
import math
import random
import numpy as np

THEMES = ("empire", "ledger", "dynasty", "heirloom", "nightfall")
WEIGHTS = (0.40, 0.17, 0.17, 0.14, 0.12)
EXTRA = ("vault",)            # only on request (script "music"), never picked at random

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
    if hint in THEMES or hint in EXTRA:
        return hint
    r = random.Random(seed * 7919 + 13)
    return r.choices(THEMES, WEIGHTS)[0]


def compose(total, seed, theme=None, sr=44100, mood=None, bpm=None, drop=None):
    r = random.Random(seed)
    theme = pick_theme(seed, theme)
    if theme == "vault":
        return vault(total, seed, sr, bpm or 108, drop if drop is not None else 4 * 4 * 60.0 / (bpm or 108)), theme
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


# ---------------------------------------------------------------- VAULT (PULSE beat edits)
PHRYG_DOM = (0, 1, 4, 5, 7, 8, 10)


def bell(f, sec, sr, vel=1.0):
    """glassy music-box bell: inharmonic partials, slow decay."""
    t = _tt(sec, sr); out = np.zeros_like(t)
    for ratio, amp, dec in ((1, 1.0, 2.2), (2.0, 0.35, 3.5), (3.01, 0.22, 5.0), (4.2, 0.12, 7.0), (5.43, 0.08, 9.0)):
        if f * ratio < sr / 2.2:
            out += amp * np.sin(2 * math.pi * f * ratio * t) * np.exp(-t * dec)
    return out * np.clip(t / 0.003, 0, 1) * np.clip((sec - t) / 0.05, 0, 1) * vel


def pad(f, sec, sr, vel=1.0):
    """dark detuned saw pad, low-passed by a moving average."""
    t = _tt(sec, sr); out = np.zeros_like(t)
    for det in (-0.006, 0.0, 0.007):
        ph = 2 * math.pi * f * (1 + det) * t
        for n in range(1, 7):
            out += np.sin(n * ph) / n
    out = _smooth(out, 9)
    env = np.clip(t / 0.9, 0, 1) * np.clip((sec - t) / 0.6, 0, 1)
    return out * env * vel / 5


def glide808(f0, f1, sec, sr, glide=0.12):
    t = _tt(sec, sr)
    g = np.clip(t / glide, 0, 1) if f1 != f0 else np.ones_like(t)
    fr = f0 * (f1 / f0) ** g * (1 + 0.10 * np.exp(-t * 30))
    x = np.sin(2 * math.pi * np.cumsum(fr) / sr)
    return np.tanh(x * 2.6) * np.exp(-t * 0.9) * np.clip(t / 0.004, 0, 1) * np.clip((sec - t) / 0.04, 0, 1)


def clap(sr):
    t = _tt(0.32, sr); nz = _noise(0.32, sr, 9)
    band = _smooth(nz, 2) - _smooth(nz, 10)
    env = np.zeros_like(t)
    for o in (0.0, 0.011, 0.022):                       # three quick hands
        env += np.where(t >= o, np.exp(-(t - o) * 60), 0)
    env += np.exp(-t * 11) * 0.5
    return band * env * 1.3


def riser(sec, sr):
    t = _tt(sec, sr); nz = _noise(sec, sr, 21)
    p = t / sec
    hp = nz - _smooth(nz, max(2, int(18 - 15 * p[-1])))
    sw = np.sin(2 * math.pi * np.cumsum(180 + 1400 * p ** 2) / sr) * 0.25
    return (hp * 0.8 + sw) * p ** 2.2


def impact(sr):
    t = _tt(2.2, sr)
    boom = np.sin(2 * math.pi * np.cumsum(38 + 70 * np.exp(-t * 9)) / sr) * np.exp(-t * 1.6)
    nz = _noise(2.2, sr, 33); crash = (nz - _smooth(nz, 3)) * np.exp(-t * 3.0) * 0.35
    return np.tanh((boom + crash) * 1.5)


def vault(total, seed, sr=44100, bpm=108, drop=8.9):
    r = random.Random(seed * 31 + 5)
    n = int(total * sr)
    tonic = 48 + r.choice([0, 1, 2, -1, -2, 3])           # C3 +- : every video in its own key
    beat = 60.0 / bpm; bar = 4 * beat
    scale = PHRYG_DOM
    def deg(d, octv=0):
        return tonic + scale[d % 7] + 12 * (d // 7) + 12 * octv
    # original 2-bar motif per video (eighth-note grid), walking the phrygian-dominant scale; ends on the tonic
    steps = [r.choice([0, 0, 1, 2, 4, -1, 3]) for _ in range(5)]
    pos = r.choice([[0, 1, 2, 3.5, 4.5, 6], [0, 1.5, 2, 3, 4, 6], [0, 0.5, 1.5, 3, 4.5, 5.5]])
    degs = [steps[0]]
    for s_ in steps[1:]:
        degs.append(max(-2, min(7, degs[-1] + r.choice([-1, 1, 2, -2]) if s_ else 0)))
    degs.append(0)
    bass_pat = r.choice([[0, 1, 0, 5], [0, 0, 5, 1], [0, 5, 4, 1]])        # bar roots (scale degrees)
    lead, padb, drums, bass, fxb = (Bus(n, sr) for _ in range(5))
    K, C, H, HO = kick(sr), clap(sr), hat(sr), hat(sr, True)
    nb = int(total / bar) + 2
    dbar = max(1, int(round(drop / bar)))                  # the drop always lands on a bar line
    drop = dbar * bar
    for b in range(nb):
        t0 = b * bar
        post = b >= dbar
        root = bass_pat[b % 4]
        # pad drone (always), darker before the drop
        for m in (deg(root, -1), deg(root + 2, -1), deg(root + 4, -1)):
            padb.add(t0, pad(mtof(m), bar + 0.7, sr, 0.55 if not post else 0.8))
        # bell motif, every bar alternating the two halves of the 2-bar phrase
        half = b % 2
        for j, p in enumerate(pos):
            if (p >= 4) != bool(half):
                continue
            tt = t0 + (p - 4 * half) * beat
            m = deg(degs[j], 2)
            lead.add(tt, bell(mtof(m), beat * 2.2, sr, 0.8 if post else 0.6))
            if post:
                lead.add(tt, bell(mtof(m - 12), beat * 1.6, sr, 0.3))
        if not post:
            # sparse soft hats from the 2nd bar of the intro; a filtered heartbeat kick
            if b >= 1:
                for i in range(8):
                    drums.add(t0 + i * beat / 2, H, 0.18 if i % 2 else 0.26)
            drums.add(t0, pulse_beat(sr), 0.5)
            continue
        # DROP: 808 with glides, kick, claps on 2 & 4, hat rolls
        bf = mtof(deg(root, -2)); nxt = mtof(deg(bass_pat[(b + 1) % 4], -2))
        bass.add(t0, glide808(bf, bf, beat * 1.5, sr))
        bass.add(t0 + beat * 1.5, glide808(bf, bf, beat * 1.0, sr), 0.8)
        bass.add(t0 + beat * 2.75, glide808(bf, nxt if b % 2 else bf * 2 ** (1 / 12), beat * 1.25, sr), 0.85)
        for k in (0, 1.5, 2.75):
            drums.add(t0 + k * beat, K, 0.95)
        for c in (1, 3):
            drums.add(t0 + c * beat, C, 0.6)
        i = 0.0
        while i < 4:
            roll = (b % 2 == 1 and i >= 3)                 # triplet / 32nd rolls at the end of every 2nd bar
            st = beat / (6 if roll else 2)
            drums.add(t0 + i * beat, H, 0.30 if roll else (0.42 if (i * 2) % 2 == 0 else 0.30))
            i += st / beat
        if b % 4 == 3:
            drums.add(t0 + 3.5 * beat, HO, 0.3)
    # the riser into the drop + the impact on it
    rs = min(drop, 2 * beat * 2)
    if drop > rs:
        fxb.add(drop - rs, riser(rs, sr), 0.55)
    fxb.add(drop, impact(sr), 0.8)
    # last beat: everything stops on one final hit (the hard ending of a beat edit)
    mix = (lead.x * 0.55 + padb.x * 0.35 + drums.x * 0.55 + bass.x * 0.42 + fxb.x * 0.5).astype(np.float64)
    end = total - 0.05
    cut = int(max(0, end - beat * 0.5) * sr)
    tail = np.zeros(n); tail_imp = impact(sr) * 0.7
    k0 = max(0, cut); k1 = min(n, k0 + len(tail_imp)); tail[k0:k1] = tail_imp[:k1 - k0]
    t = np.arange(n) / sr
    mix *= np.clip(t / 0.15, 0, 1) * np.where(t < cut / sr, 1.0, np.exp(-(t - cut / sr) * 14))
    mix += tail
    mix *= np.clip((total - t) / 0.08, 0, 1)
    mix = np.tanh(mix * 1.6) / 1.6
    return mix / (np.abs(mix).max() + 1e-9) * 0.32
