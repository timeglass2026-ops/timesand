"""Trendy background music v2 (owner 2026-12-10: "the music is bad, we need new trendy tracks").

Every note is still composed HERE (our own melodies, chords and beats -> no Content ID, no licence), but instead of
pure sine-wave synthesis the notes are played by real sampled instruments: FluidR3_GM SoundFont (MIT licence, Debian
package fluid-soundfont-gm) rendered with FluidSynth, then mixed like a modern producer would: punchy own 808/kick,
sidechain pumping, plate reverb, tape slow-down, vinyl, loudness.

Styles (current Shorts/TikTok sounds, own versions):
  slowed    - "slowed + reverb" sad piano: piano + pad + soft trap beat, then slowed 0.84x, huge reverb, lo-pass
  phonk     - dark drift / Brazilian phonk: cowbell riff, distorted 808 glides, clap, hat rolls
  succession- dark neoclassical: staccato piano ostinato + strings/cello + brass, boom-bap + 808 (rich-family vibe)
  memory    - nostalgic fairy-tale: music box + harp + warm strings + choir, gentle heartbeat; for sad/happy time stories
  lofi      - lo-fi hip hop: Rhodes 7th/9th chords, nylon guitar licks, swung dusty drums, wow + vinyl
  hybrid    - cinematic trailer: spiccato strings ostinato, braam brass, taikos, choir, riser -> impact

compose(total, seed, style=None, sr=44100) -> (stereo float32 array [n,2], style)
"""
import math
import os
import random
import shutil
import subprocess
import tempfile

import numpy as np

try:
    import mido
except ImportError:          # old installs: the engine falls back to engine/music.py
    mido = None

try:
    import music as M          # reuse our own drum / 808 synths
except ImportError:            # pragma: no cover
    from engine import music as M

STYLES = ("slowed", "phonk", "succession", "memory", "lofi", "hybrid")
SF2_CANDIDATES = (os.environ.get("TG_SF2", ""), "/usr/share/sounds/sf2/FluidR3_GM.sf2",
                  "/opt/homebrew/share/soundfonts/FluidR3_GM.sf2", os.path.expanduser("~/TimeGlass/sf2/FluidR3_GM.sf2"))
LAST = {"bpm": None, "beat_from": 0.0}

# GM programs
PIANO, EPIANO, MUSICBOX, VIBES, NYLON, CELLO, STRINGS, SLOWSTR, PIZZ, HARP = 0, 4, 10, 11, 24, 42, 48, 49, 45, 46
CHOIR, BRASS, FRHORN, WARMPAD, HALOPAD, AGOGO, TAIKO, TIMP = 52, 61, 60, 89, 94, 113, 116, 47


def sf2():
    for p in SF2_CANDIDATES:
        if p and os.path.exists(p):
            return p
    raise RuntimeError("FluidR3_GM.sf2 not found (apt install fluid-soundfont-gm / brew install fluid-synth)")


def available():
    if mido is None:
        return False
    try:
        sf2()
        return shutil.which("fluidsynth") is not None
    except RuntimeError:
        return False


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


class Score:
    """notes in seconds -> MIDI file (120 bpm grid, 960 ticks per second) -> FluidSynth stereo wav."""

    def __init__(self):
        self.notes = {}        # ch -> list
        self.progs = {}
        self.ctl = {}

    def inst(self, ch, prog, vol=100, pan=64, rev=0, cho=0):
        self.progs[ch] = prog
        self.ctl[ch] = [(7, vol), (10, pan), (91, rev), (93, cho)]

    def n(self, ch, t, dur, note, vel=90):
        if t < 0 or dur <= 0:
            return
        self.notes.setdefault(ch, []).append((t, dur, int(note), int(max(1, min(127, vel)))))

    def render(self, total, sr):
        mid = mido.MidiFile(ticks_per_beat=480)
        tr = mido.MidiTrack(); mid.tracks.append(tr)
        tr.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
        ev = []
        for ch, prog in self.progs.items():
            ev.append((0, 0, mido.Message("program_change", channel=ch, program=prog)))
            for c, v in self.ctl[ch]:
                ev.append((0, 0, mido.Message("control_change", channel=ch, control=c, value=v)))
        for ch, lst in self.notes.items():
            for t, d, nt, v in lst:
                a = int(round(t * 960)); b = max(a + 1, int(round((t + d) * 960)))
                ev.append((a, 2, mido.Message("note_on", channel=ch, note=nt, velocity=v)))
                ev.append((b, 1, mido.Message("note_off", channel=ch, note=nt, velocity=0)))
        ev.sort(key=lambda e: (e[0], e[1]))
        now = 0
        for tick, _, msg in ev:
            msg.time = tick - now; now = tick; tr.append(msg)
        tr.append(mido.MetaMessage("end_of_track", time=int((total + 3) * 960) - now if (total + 3) * 960 > now else 0))
        d = tempfile.mkdtemp()
        try:
            mp, wp = os.path.join(d, "s.mid"), os.path.join(d, "s.wav")
            mid.save(mp)
            subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.5", "-r", str(sr), "-R", "0", "-C", "0",
                            "-T", "wav", "-O", "float", "-F", wp, sf2(), mp], check=True, capture_output=True)
            x = _read_wav(wp)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        n = int(total * sr)
        if len(x) < n:
            x = np.vstack([x, np.zeros((n - len(x), 2), np.float32)])
        return norm(x[:n], 0.1)


def norm(x, rms=0.1):
    """scale so the loud part sits at a known level (SoundFont output is ~-36 dB, our drums ~0 dB)"""
    a = np.abs(x if x.ndim == 1 else x.mean(1))
    blk = a[: len(a) // 2205 * 2205].reshape(-1, 2205)
    e = np.sqrt((blk ** 2).mean(1)) if len(blk) else np.array([0.0])
    ref = np.percentile(e, 80) if e.max() > 0 else 1
    return (x * (rms / (ref + 1e-9))).astype(np.float32)


def _read_wav(path):
    import wave
    try:
        import soundfile as sfile           # float wavs
        x, _ = sfile.read(path, dtype="float32", always_2d=True)
        return x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, 1)
    except ImportError:
        pass
    with open(path, "rb") as f:
        raw = f.read()
    # minimal RIFF parser for 32-bit float / 16-bit pcm
    i = 12; fmt = None; data = None
    while i < len(raw) - 8:
        cid = raw[i:i + 4]; sz = int.from_bytes(raw[i + 4:i + 8], "little")
        if cid == b"fmt ":
            fmt = (int.from_bytes(raw[i + 8:i + 10], "little"), int.from_bytes(raw[i + 10:i + 12], "little"),
                   int.from_bytes(raw[i + 22:i + 24], "little"))
        elif cid == b"data":
            data = raw[i + 8:i + 8 + sz]
        i += 8 + sz + (sz & 1)
    code, chans, bits = fmt
    x = np.frombuffer(data, np.float32 if code == 3 else np.int16).astype(np.float32)
    if code != 3:
        x /= 32768
    x = x.reshape(-1, chans)
    return x[:, :2] if chans >= 2 else np.repeat(x, 2, 1)


# ---------------------------------------------------------------- DSP helpers (numpy only)
def _st(x):
    return np.repeat(x[:, None], 2, 1) if x.ndim == 1 else x


def place(n, sr, hits):
    """hits: list of (t, sig, gain) -> mono track"""
    out = np.zeros(n, np.float32)
    for t, sig, g in hits:
        i0 = int(t * sr)
        if 0 <= i0 < n:
            k = min(len(sig), n - i0); out[i0:i0 + k] += sig[:k] * g
    return out


def lowpass(x, cutoff, sr):
    a = math.exp(-2 * math.pi * cutoff / sr)
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], lfilter([1 - a], [1, -a], x, axis=0), axis=0).astype(np.float32)
    except ImportError:
        k = max(1, int(sr / cutoff / 2))
        ker = np.ones(k) / k
        if x.ndim == 1:
            return np.convolve(x, ker, "same").astype(np.float32)
        return np.stack([np.convolve(x[:, c], ker, "same") for c in range(x.shape[1])], 1).astype(np.float32)


def highpass(x, cutoff, sr):
    return (x - lowpass(x, cutoff, sr)).astype(np.float32)


def reverb(x, sr, size=2.2, wet=0.3, seed=7, damp=5000, pre=0.02):
    """stereo convolution reverb with a decaying-noise impulse (FFT)."""
    x = _st(x)
    rng = np.random.default_rng(seed)
    L = int(size * sr); t = np.arange(L) / sr
    out = np.zeros_like(x)
    for c in range(2):
        ir = rng.standard_normal(L) * np.exp(-t * 6.9 / size)
        ir = lowpass(ir, damp, sr); ir[: int(pre * sr)] = 0
        ir /= np.sqrt((ir ** 2).sum()) + 1e-9
        nfft = 1 << int(math.ceil(math.log2(len(x) + L)))
        y = np.fft.irfft(np.fft.rfft(x[:, c], nfft) * np.fft.rfft(ir, nfft), nfft)[: len(x)]
        out[:, c] = y
    return (x * (1 - wet * 0.5) + out * wet).astype(np.float32)


def sidechain(x, sr, hits_t, depth=0.6, rel=0.22):
    n = len(x); g = np.ones(n, np.float32)
    for t in hits_t:
        i0 = int(t * sr)
        if 0 <= i0 < n:
            k = min(int(rel * 1.6 * sr), n - i0)
            tt = np.arange(k) / sr
            g[i0:i0 + k] = np.minimum(g[i0:i0 + k], 1 - depth * np.exp(-tt / (rel / 3)))
    return x * (g[:, None] if x.ndim == 2 else g)


def slow_down(x, factor):
    """tape slow-down (pitch + tempo together, like 'slowed' edits)."""
    n = len(x); m = int(n / factor)
    pos = np.arange(m) * factor
    return np.stack([np.interp(pos, np.arange(n), x[:, c]) for c in range(2)], 1).astype(np.float32)


def wow(x, sr, depth=0.0012, rate=0.55):
    n = len(x); t = np.arange(n) / sr
    pos = np.clip(np.arange(n) + depth * sr * np.sin(2 * math.pi * rate * t), 0, n - 1)
    return np.stack([np.interp(pos, np.arange(n), x[:, c]) for c in range(2)], 1).astype(np.float32)


def vinyl(n, sr, seed, amt=1.0):
    return _st(M.crackle(n, sr, seed).astype(np.float32) * 0.35 * amt)


def finish(mix, total, sr, fade_in=0.3, fade_out=1.5, drive=1.25, peak=0.5):
    n = len(mix); t = np.arange(n) / sr
    env = np.clip(t / fade_in, 0, 1) * np.clip((total - t) / fade_out, 0, 1)
    mix = mix * env[:, None]
    mix = mix / (np.abs(mix).max() + 1e-9)
    mix = np.tanh(mix * drive) / np.tanh(drive)          # soft glue / loudness
    return (mix * peak).astype(np.float32)


def ws(m, s):
    """width: mono-ish low end, wide top"""
    mid = (m[:, 0] + m[:, 1]) / 2; side = (m[:, 0] - m[:, 1]) / 2
    return np.stack([mid + side * s, mid - side * s], 1)


def kick808(sr, punch=1.0, length=0.55, f0=48):
    t = M._tt(length, sr); f = f0 + 140 * punch * np.exp(-t * 32)
    body = np.sin(2 * math.pi * np.cumsum(f) / sr) * np.exp(-t * 6)
    click = M._noise(length, sr, 5) * np.exp(-t * 400) * 0.35
    return np.tanh((body + click) * 2.2).astype(np.float32)


def scale_note(tonic, sc, d, octv=0):
    return tonic + sc[d % len(sc)] + 12 * (d // len(sc)) + 12 * octv


MINOR = (0, 2, 3, 5, 7, 8, 10)
HARM = (0, 2, 3, 5, 7, 8, 11)
PHRYG = (0, 1, 3, 5, 7, 8, 10)
MAJOR = (0, 2, 4, 5, 7, 9, 11)


def triad(sc, deg, sev=False):
    ds = [deg, deg + 2, deg + 4] + ([deg + 6] if sev else [])
    return ds


# ---------------------------------------------------------------- styles
def s_slowed(total, seed, sr):
    """composed at normal speed, then slowed 0.84x -> rendered length total/0.84"""
    r = random.Random(seed * 11 + 1)
    f = 0.84; T = total * f + 0.5
    bpm = r.uniform(84, 92); beat = 60 / bpm; bar = 4 * beat
    tonic = 57 + r.choice([0, 2, -2, 3, -4])
    sc = MINOR
    prog = r.choice([[0, 5, 2, 6], [0, 5, 3, 4], [5, 3, 0, 4], [0, 3, 5, 4]])
    mot = [r.choice([0, 2, 4, 4, 7, 6, 5, 3]) for _ in range(8)]
    rh = r.choice([[0, 0.5, 1, 2, 2.5, 3], [0, 1, 1.5, 2.5, 3], [0.5, 1, 2, 3, 3.5]])
    S = Score(); S.inst(0, PIANO, 110, 54); S.inst(1, HALOPAD, 70, 74); S.inst(2, PIANO, 95, 70)
    S.inst(3, SLOWSTR, 60, 64)
    nb = int(T / bar) + 2
    kicks, hits = [], []
    for b in range(nb):
        t0 = b * bar; d = prog[b % 4]; ch = triad(sc, d)
        for i in range(8):        # gentle broken chord
            dd = [ch[0], ch[1], ch[2], ch[1] + 7, ch[2], ch[1], ch[0] + 7, ch[2]][i]
            S.n(0, t0 + i * beat / 2, beat * 1.3, scale_note(tonic, sc, dd, -1), 58 + (12 if i == 0 else 0))
        S.n(0, t0, bar, scale_note(tonic, sc, d, -2), 70)
        for x in ch:
            S.n(1, t0, bar + 0.2, scale_note(tonic, sc, x, -1), 70)
        if b >= 2:
            for x in ch:
                S.n(3, t0, bar, scale_note(tonic, sc, x, 0), 50)
        if b >= 1:
            for j, p in enumerate(rh):
                dg = mot[(j + b * 3) % 8] + (d if b % 2 else 0) // 2
                S.n(2, t0 + p * beat, beat * 1.4, scale_note(tonic, sc, dg, 1), 72 + r.randint(-8, 8))
        if b >= 2:   # soft trap: kick, snap, hats with rolls
            for k in ([0, 2.5] if b % 2 == 0 else [0, 1.75, 2.5]):
                kicks.append(t0 + k * beat); hits.append((t0 + k * beat, kick808(sr, 0.6, 0.9, 44), 0.8))
            hits.append((t0 + 2 * beat, M.clap(sr), 0.32))
            for i in range(8):
                hits.append((t0 + i * beat / 2, M.hat(sr), 0.12))
            if b % 4 == 3:
                for i in range(6):
                    hits.append((t0 + 3 * beat + i * beat / 6, M.hat(sr), 0.1))
    n = int(T * sr)
    mus = S.render(T, sr)
    drums = _st(lowpass(place(n, sr, hits), 6000, sr))
    sub = place(n, sr, [(b * bar, M.glide808(mtof(scale_note(tonic, sc, prog[b % 4], -3)),
                                             mtof(scale_note(tonic, sc, prog[b % 4], -3)), bar * 0.9, sr), 0.5)
                        for b in range(2, nb)])
    mix = sidechain(mus, sr, kicks, 0.3) + drums * 0.5 + _st(sub) * 0.3
    mix = slow_down(mix, f)
    mix = reverb(mix, sr, 3.2, 0.42, damp=3500)
    mix = lowpass(mix, 7000, sr)
    mix = mix[: int(total * sr)] + vinyl(int(total * sr), sr, seed, 0.6)[: int(total * sr)]
    LAST.update(bpm=bpm * f, beat_from=2 * bar / f)
    return finish(ws(mix, 1.3), total, sr, 0.8, 2.0)


def s_phonk(total, seed, sr):
    r = random.Random(seed * 13 + 2)
    bpm = r.uniform(128, 136); beat = 60 / bpm; bar = 4 * beat
    tonic = 61 + r.choice([0, 1, 2, -1, -2])
    sc = PHRYG
    riff = [r.choice([0, 0, 1, 2, 4, 3, -1, 6]) for _ in range(16)]
    pos = r.choice([[0, 0.75, 1.5, 2, 2.75, 3.5], [0, 0.5, 1.5, 2, 3, 3.5], [0, 0.75, 1.25, 2, 2.5, 3.25, 3.75]])
    roots = r.choice([[0, 0, 5, 1], [0, 3, 1, 0], [0, 5, 4, 1], [0, 1, 0, 6]])
    S = Score(); S.inst(0, AGOGO, 115, 64); S.inst(1, WARMPAD, 60, 64); S.inst(2, CHOIR, 55, 80)
    nb = int(total / bar) + 2; intro = 2
    kicks, hits, bass = [], [], []
    cb = []
    for b in range(nb):
        t0 = b * bar; root = roots[b % 4]
        for j, p in enumerate(pos):
            m = scale_note(tonic, sc, riff[(j + (b % 2) * 8) % 16], 0)
            S.n(0, t0 + p * beat, beat * 0.5, m, 100 if j == 0 else 85)
            cb.append((t0 + p * beat, M.cowbell(mtof(m), beat * 0.9, sr, 0.9), 0.55))
        for x in triad(sc, root):
            S.n(1, t0, bar, scale_note(tonic, sc, x, -1), 65)
            if b >= intro and b % 8 >= 4:
                S.n(2, t0, bar, scale_note(tonic, sc, x, 0), 55)
        if b < intro:
            continue
        bf = mtof(scale_note(tonic, sc, root, -3))
        nf = mtof(scale_note(tonic, sc, roots[(b + 1) % 4], -3))
        bass.append((t0, M.glide808(bf, bf, beat * 1.5, sr), 1.0))
        bass.append((t0 + 1.5 * beat, M.glide808(bf * 2, bf, beat * 1.0, sr, 0.08), 0.8))
        bass.append((t0 + 2.5 * beat, M.glide808(bf, nf, beat * 1.4, sr, 0.18), 0.9))
        for k in (0, 1.5, 2.5):
            kicks.append(t0 + k * beat); hits.append((t0 + k * beat, kick808(sr, 1.1, 0.35, 52), 1.0))
        for s_ in (1, 3):
            hits.append((t0 + s_ * beat, M.clap(sr), 0.6)); hits.append((t0 + s_ * beat, M.snare(sr), 0.25))
        for i in range(16):
            roll = b % 4 == 3 and i >= 12
            if i % 2 == 0 or roll:
                hits.append((t0 + i * beat / 4, M.hat(sr), 0.22 if i % 4 == 0 else 0.15))
            if roll:
                hits.append((t0 + i * beat / 4 + beat / 8, M.hat(sr), 0.12))
    n = int(total * sr)
    mus = S.render(total, sr)
    cowb = _st(place(n, sr, cb))
    lead = reverb(mus * 0.5 + cowb * 0.7, sr, 1.4, 0.3, damp=6000)
    b808 = np.tanh(place(n, sr, bass) * 2.5)
    drums = place(n, sr, hits)
    mix = sidechain(lead, sr, kicks, 0.45) + _st(b808) * 0.6 + _st(drums) * 0.75
    LAST.update(bpm=bpm, beat_from=intro * bar)
    return finish(ws(mix, 1.2), total, sr, 0.05, 1.0, drive=1.6)


def s_succession(total, seed, sr):
    r = random.Random(seed * 17 + 3)
    bpm = r.uniform(84, 92); beat = 60 / bpm; bar = 4 * beat
    tonic = 50 + r.choice([0, 2, -2, 3, 5])
    sc = HARM
    prog = r.choice([[0, 5, 3, 4], [0, 5, 1, 4], [0, 3, 5, 4], [0, 6, 5, 4]])
    S = Score()
    S.inst(0, PIANO, 112, 58); S.inst(1, STRINGS, 85, 64); S.inst(2, CELLO, 95, 50); S.inst(3, BRASS, 70, 70)
    S.inst(4, PIZZ, 80, 80); S.inst(5, PIANO, 95, 66)
    nb = int(total / bar) + 2; intro = 2
    pat = r.choice([[0, 2, 4, 2], [0, 4, 2, 4], [0, 2, 4, 7]])
    mot = [r.choice([4, 2, 3, 1, 0, 5, 4, 2]) for _ in range(6)]
    kicks, hits, bass = [], [], []
    for b in range(nb):
        t0 = b * bar; d = prog[b % 4]; ch = triad(sc, d); sect = b // 4
        for i in range(16):     # the signature staccato 16th ostinato
            dg = d + pat[i % 4]
            S.n(0, t0 + i * beat / 4, beat * 0.22, scale_note(tonic, sc, dg, 0), 74 + (14 if i % 4 == 0 else 0))
        S.n(0, t0, bar * 0.95, scale_note(tonic, sc, d, -1), 80)
        S.n(0, t0, bar * 0.95, scale_note(tonic, sc, d, -2), 70)
        for x in ch:
            S.n(1, t0, bar, scale_note(tonic, sc, x, 0 if sect else -1), 70 if sect == 0 else 88)
        S.n(2, t0, bar, scale_note(tonic, sc, d, -2), 90)
        if sect >= 1:
            S.n(3, t0, beat * 0.6, scale_note(tonic, sc, ch[0], -1), 85)
            S.n(3, t0, beat * 0.6, scale_note(tonic, sc, ch[2], -1), 85)
            S.n(3, t0 + 2.5 * beat, beat * 0.5, scale_note(tonic, sc, ch[1], -1), 70)
        if b >= intro:
            for j, p in enumerate((0, 1, 1.5, 3)):
                S.n(5, t0 + p * beat, beat * 0.9, scale_note(tonic, sc, d + mot[(j + b) % 6], 1), 80)
            for i in (0.5, 1.5, 2.5, 3.5):
                S.n(4, t0 + i * beat, beat * 0.3, scale_note(tonic, sc, ch[int(i) % 3], 1), 60)
            for k in (0, 1.75, 2.5):
                kicks.append(t0 + k * beat); hits.append((t0 + k * beat, kick808(sr, 0.9, 0.5, 46), 0.95))
            for s_ in (1, 3):
                hits.append((t0 + s_ * beat, M.snare(sr), 0.45)); hits.append((t0 + s_ * beat, M.clap(sr), 0.3))
            for i in range(8):
                hits.append((t0 + i * beat / 2 + (0.03 if i % 2 else 0), M.hat(sr), 0.18 if i % 2 else 0.25))
            bf = mtof(scale_note(tonic, sc, d, -3))
            bass += [(t0, M.sub808(bf, beat * 2, sr), 0.9), (t0 + 2.5 * beat, M.sub808(bf, beat * 1.3, sr), 0.7)]
    n = int(total * sr)
    mus = reverb(S.render(total, sr), sr, 2.6, 0.32, damp=6000)
    mix = sidechain(mus, sr, kicks, 0.25) + _st(place(n, sr, hits)) * 0.42 + _st(place(n, sr, bass)) * 0.32
    LAST.update(bpm=bpm, beat_from=intro * bar)
    return finish(ws(mix, 1.15), total, sr, 0.2, 1.5)


def s_memory(total, seed, sr):
    r = random.Random(seed * 19 + 4)
    bpm = r.uniform(68, 76); beat = 60 / bpm; bar = 4 * beat
    tonic = 60 + r.choice([0, 2, -2, 5, -3])
    major = r.random() < 0.55
    sc = MAJOR if major else MINOR
    prog = r.choice([[0, 4, 5, 3], [0, 5, 3, 4], [3, 4, 0, 5]] if major else [[0, 5, 2, 6], [0, 3, 6, 2], [5, 6, 0, 0]])
    mot = [r.choice([0, 2, 4, 5, 4, 2, 7, 6]) for _ in range(8)]
    S = Score(); S.inst(0, MUSICBOX, 95, 80); S.inst(1, HARP, 90, 46); S.inst(2, SLOWSTR, 80, 64)
    S.inst(3, CHOIR, 55, 64); S.inst(4, CELLO, 75, 50); S.inst(5, PIANO, 80, 64)
    nb = int(total / bar) + 2
    beats = []
    for b in range(nb):
        t0 = b * bar; d = prog[b % 4]; ch = triad(sc, d)
        for i in range(8):
            dg = [ch[0], ch[1], ch[2], ch[0] + 7, ch[2] + 7, ch[0] + 7, ch[2], ch[1]][i]
            S.n(1, t0 + i * beat / 2, beat * 2, scale_note(tonic, sc, dg, -1), 62)
        for x in ch:
            S.n(2, t0, bar + 0.1, scale_note(tonic, sc, x, -1), 60 + min(b, 6) * 4)
        S.n(4, t0, bar, scale_note(tonic, sc, d, -2), 70 if b >= 2 else 0)
        for j, p in enumerate((0, 1, 1.5, 2, 3)):
            S.n(0, t0 + p * beat, beat * 1.5, scale_note(tonic, sc, mot[(j + b * 2) % 8], 1), 78 if j == 0 else 66)
        if b >= 4:
            for x in ch:
                S.n(3, t0, bar, scale_note(tonic, sc, x, 0), 50)
            S.n(5, t0, bar, scale_note(tonic, sc, d, 0), 50)
        if b >= 2:
            beats += [(t0, M.pulse_beat(sr), 0.5), (t0 + beat * 0.45, M.pulse_beat(sr), 0.3),
                      (t0 + 2 * beat, M.pulse_beat(sr), 0.5), (t0 + 2.45 * beat, M.pulse_beat(sr), 0.3)]
    n = int(total * sr)
    mus = reverb(S.render(total, sr), sr, 3.5, 0.45, damp=5000)
    mix = mus + _st(place(n, sr, beats)) * 0.35 + vinyl(n, sr, seed, 0.3)
    LAST.update(bpm=bpm, beat_from=2 * bar)
    return finish(ws(mix, 1.35), total, sr, 0.6, 2.0)


def s_lofi(total, seed, sr):
    r = random.Random(seed * 23 + 5)
    bpm = r.uniform(76, 86); beat = 60 / bpm; bar = 4 * beat
    tonic = 50 + r.choice([0, 2, 3, 5, -2])
    progs = [[(2, "m9"), (7, "9"), (0, "M9"), (9, "m7")], [(0, "M9"), (9, "m9"), (5, "M7"), (7, "9")],
             [(9, "m9"), (5, "M9"), (0, "M7"), (7, "7")], [(5, "M9"), (4, "m7"), (2, "m9"), (0, "M9")]]
    shape = {"m7": (0, 3, 7, 10), "m9": (0, 3, 7, 10, 14), "7": (0, 4, 7, 10), "9": (0, 4, 10, 14),
             "M7": (0, 4, 7, 11), "M9": (0, 4, 7, 11, 14)}
    prog = r.choice(progs)
    S = Score(); S.inst(0, EPIANO, 105, 60); S.inst(1, NYLON, 80, 82); S.inst(2, 32, 100, 64); S.inst(3, VIBES, 60, 40)
    nb = int(total / bar) + 2
    mot = [r.choice([0, 2, 4, 7, 9, 12, 14]) for _ in range(6)]
    kicks, hits = [], []
    sw = 0.2 * beat / 2
    for b in range(nb):
        t0 = b * bar; root, q = prog[b % 4]
        for i, iv in enumerate(shape[q]):
            S.n(0, t0 + i * 0.02, bar * 0.6, tonic + root + iv, 62)
            S.n(0, t0 + 2.5 * beat + sw + i * 0.015, beat * 1.2, tonic + root + iv, 48)
        S.n(2, t0, beat * 1.6, tonic - 12 + root % 12, 95); S.n(2, t0 + 2.5 * beat + sw, beat, tonic - 12 + root % 12, 80)
        if b >= 1:
            for j, p in enumerate((0.5, 1.5, 2.0, 3.0, 3.5)):
                if r.random() < 0.65:
                    S.n(1, t0 + p * beat + (sw if p % 1 else 0), beat * 0.8, tonic + 12 + root % 12 + mot[(j + b) % 6], 75)
        if b >= 4 and b % 2 == 0:
            S.n(3, t0 + beat, beat * 2, tonic + 24 + root % 12 + 7, 60)
        if b == 0:
            continue
        for k in (0, 1.75 if b % 2 else 2.25, 2.5):
            kicks.append(t0 + k * beat); hits.append((t0 + k * beat, M.kick(sr), 0.75))
        for s_ in (1, 3):
            hits.append((t0 + s_ * beat + 0.012, M.snare(sr), 0.5))
        for i in range(8):
            hits.append((t0 + i * beat / 2 + (sw if i % 2 else 0), M.hat(sr), 0.16 if i % 2 else 0.24))
    n = int(total * sr)
    mus = wow(S.render(total, sr), sr)
    drums = _st(lowpass(place(n, sr, hits), 5000, sr))
    mix = sidechain(mus, sr, kicks, 0.3) + drums * 0.7
    mix = reverb(mix, sr, 1.6, 0.22, damp=4000)
    mix = lowpass(mix, 5200, sr) + vinyl(n, sr, seed, 1.0)
    LAST.update(bpm=bpm, beat_from=bar)
    return finish(ws(mix, 1.2), total, sr, 0.3, 1.5)


def s_hybrid(total, seed, sr):
    r = random.Random(seed * 29 + 6)
    bpm = r.uniform(88, 96); beat = 60 / bpm; bar = 4 * beat
    tonic = 50 + r.choice([0, 2, -2, 3, -3])
    sc = MINOR
    prog = r.choice([[0, 5, 2, 6], [0, 5, 3, 4], [0, 6, 5, 6], [0, 2, 5, 4]])
    S = Score(); S.inst(0, STRINGS, 100, 64); S.inst(1, BRASS, 95, 64); S.inst(2, CHOIR, 80, 64)
    S.inst(3, FRHORN, 90, 50); S.inst(4, TIMP, 100, 64); S.inst(5, PIANO, 90, 70); S.inst(6, CELLO, 100, 44)
    nb = int(total / bar) + 2
    hits = []; kicks = []
    for b in range(nb):
        t0 = b * bar; d = prog[b % 4]; ch = triad(sc, d); sect = min(b // 2, 3)
        for i in range(16):    # spiccato ostinato
            dg = [ch[0], ch[0], ch[2], ch[0], ch[1], ch[0], ch[2], ch[1]][i % 8]
            S.n(6, t0 + i * beat / 4, beat * 0.2, scale_note(tonic, sc, dg, -1), 80 + 15 * (i % 4 == 0))
        for x in ch:
            S.n(0, t0, bar, scale_note(tonic, sc, x, 0), 55 + 15 * sect)
        if sect >= 1:
            S.n(3, t0, bar * 0.9, scale_note(tonic, sc, ch[0], 0), 80); S.n(3, t0, bar * 0.9, scale_note(tonic, sc, ch[2], 0), 70)
        if sect >= 2:
            for x in ch:
                S.n(2, t0, bar, scale_note(tonic, sc, x, 1), 70)
            S.n(1, t0, beat * 1.5, scale_note(tonic, sc, d, -1), 100); S.n(1, t0, beat * 1.5, scale_note(tonic, sc, d + 4, -1), 95)
        S.n(5, t0, beat * 3, scale_note(tonic, sc, ch[2], 1), 70)
        if b >= 1:
            ks = (0, 0.75, 1.5, 2, 3, 3.5) if sect >= 2 else (0, 2)
            for k in ks:
                hits.append((t0 + k * beat, M.taiko(sr), 0.9 if k in (0, 2) else 0.55)); kicks.append(t0 + k * beat)
            if b % 2 == 1:
                S.n(4, t0, beat, scale_note(tonic, sc, 0, -2), 110)
            if sect >= 2:
                hits.append((t0, M.braam(mtof(scale_note(tonic, sc, d, -3)), bar, sr), 0.45))
                hits.append((t0 + beat, M.snare(sr), 0.3)); hits.append((t0 + 3 * beat, M.snare(sr), 0.3))
    n = int(total * sr)
    rs = 4 * bar
    hits.append((max(0, rs - 2 * bar), M.riser(2 * bar, sr), 0.35))
    hits.append((rs, M.impact(sr), 0.7))
    mus = reverb(S.render(total, sr), sr, 3.0, 0.38, damp=6500)
    mix = sidechain(mus, sr, kicks, 0.15) + _st(place(n, sr, hits)) * 0.6
    LAST.update(bpm=bpm, beat_from=bar)
    return finish(ws(mix, 1.25), total, sr, 0.3, 1.8)


FUN = {"slowed": s_slowed, "phonk": s_phonk, "succession": s_succession, "memory": s_memory,
       "lofi": s_lofi, "hybrid": s_hybrid}
FORMAT_STYLES = {
    "money": ("phonk", "succession", "hybrid", "phonk"),
    "compare": ("phonk", "lofi", "succession", "slowed"),
    "legend": ("hybrid", "succession", "slowed"),
    "drama": ("slowed", "memory", "lofi"),
    "story": ("slowed", "memory", "lofi", "hybrid"),
}


def pick(seed, hint=None, fmt=None):
    if hint in FUN:
        return hint
    opts = FORMAT_STYLES.get(fmt, STYLES)
    return random.Random(seed * 7919 + 31).choice(opts)


def compose(total, seed, style=None, sr=44100, fmt=None):
    style = pick(seed, style, fmt)
    return FUN[style](total, seed, sr), style


def write_wav(path, x, sr):
    import wave
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/zene2"
    os.makedirs(out, exist_ok=True)
    for st in (sys.argv[2:] or STYLES):
        x, _ = compose(30.0, 20261210, st)
        write_wav(os.path.join(out, st + ".wav"), x, 44100)
        print(st, LAST)
