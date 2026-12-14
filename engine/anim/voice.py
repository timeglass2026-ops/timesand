"""anim.voice: Grandpa's narration for films, made to FLOW.

OWNER of this module from 2026-12-14 18:23 Budapest: the voice thread "Grandpa hangjának tökéletesítése".
film.py only relies on line() (raw, trimmed, 24 kHz float32), pause_after() and chain() (whole track -> 44.1 kHz,
same timing). Draft by the anim thread, smoke-tested only (not listened to).

Owner 2026-12-14: the voice was choppy ("darabos") and not gangster / mafia enough ("a hangszín se olyan gangszteres
maffiás"). Owner 2026-12-11: "miért recseg" -> never add crackle, creak or clipping.

How it works:
  * every line is synthesized raw (Kokoro, open source) with a blend of deep voices and a touch of the Italian voice
    = the old mob boss: low, slow, calm, a little husky,
  * each line is trimmed tight (no TTS silence at the ends),
  * the film lays the lines on ONE track with natural pauses (by punctuation, see pause_after),
  * the whole narration then goes through ONE chain: a clean pitch shift that keeps the formants (rubberband),
    chest EQ, close-mic compression, a small dark room. No per-line loudness jumps, the room tail bridges the pauses.

    from anim import voice
    raw = voice.line("Put the phone down, kid.", preset="boss", mood="gruff", cache="/tmp/hang")   # float32, 24 kHz
    out = voice.chain(track_24k, preset="boss")                                                    # float32, 44.1 kHz
"""
import hashlib
import json
import os
import subprocess
import tempfile

import numpy as np

KSR = 24000          # Kokoro sample rate
OUT_SR = 44100

# mix = Kokoro style blend; speed = TTS tempo; pitch = shift after synthesis (formants kept); husk = soft breath
PRESETS = {
    # default: the deep American boss with a hint of Italian. Slow, low, calm, never shouting.
    "boss":   {"mix": [("am_onyx", 0.55), ("am_fenrir", 0.25), ("im_nicola", 0.20)], "lang": "en-us",
               "speed": 0.92, "pitch": 0.88, "husk": 0.10},
    # older and heavier: the Don
    "don":    {"mix": [("am_onyx", 0.50), ("bm_george", 0.25), ("im_nicola", 0.25)], "lang": "en-us",
               "speed": 0.88, "pitch": 0.85, "husk": 0.14},
    # British gangster: calm, cold, deliberate
    "shelby": {"mix": [("bm_lewis", 0.45), ("bm_george", 0.35), ("am_onyx", 0.20)], "lang": "en-gb",
               "speed": 0.93, "pitch": 0.90, "husk": 0.08},
    # the old clean British grandpa voice (owner pick 2026-12-10), kept for comparison
    "lewis":  {"mix": [("bm_lewis", 1.0)], "lang": "en-gb", "speed": 0.86, "pitch": 0.96, "husk": 0.0},
}
DEFAULT = "boss"

# mood -> (tempo x, gain dB). The boss never rushes: the spread is small so the narration still flows.
MOODS = {
    "neutral": (1.00, 0.0),
    "hot":     (1.07, 1.5),    # snaps
    "gruff":   (1.03, 0.8),    # blunt order
    "wry":     (0.97, -0.5),   # dry joke, a smirk
    "cold":    (0.95, -1.0),   # quiet threat
    "tender":  (0.93, -2.0),   # soft, close
    "sad":     (0.90, -3.0),
    "slow":    (0.86, 0.0),    # the punchline, word by word
}

_K = None


def _model():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        d = os.environ.get("KOKORO_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        _K = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
    return _K


def preset(p):
    if isinstance(p, dict):
        q = dict(PRESETS[DEFAULT]); q.update(p)
        return q
    return PRESETS.get(p or DEFAULT, PRESETS[DEFAULT])


def _style(mix):
    k = _model()
    return sum(k.get_voice_style(v) * w for v, w in mix).astype(np.float32)


def trim(a, sr=KSR, floor_db=-38.0, head=0.025, tail=0.07):
    """cut the TTS silence at both ends; short fades so nothing clicks"""
    if len(a) == 0:
        return a
    k = max(1, int(sr * 0.01))
    env = np.sqrt(np.convolve(a.astype(np.float64) ** 2, np.ones(k) / k, "same"))
    thr = env.max() * 10 ** (floor_db / 20)
    idx = np.nonzero(env > thr)[0]
    if len(idx) == 0:
        return a[:0]
    i0 = max(0, idx[0] - int(head * sr))
    i1 = min(len(a), idx[-1] + int(tail * sr))
    b = a[i0:i1].astype(np.float32).copy()
    fi, fo = min(len(b), int(0.008 * sr)), min(len(b), int(0.035 * sr))
    if fi:
        b[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo:
        b[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return b


def husk(x, amt, sr=KSR, seed=1):
    """a soft breath layer: noise shaped like the voice's own spectral envelope (harmonics smoothed away), only in the
    1-8 kHz band. Smooth, so it reads as a husky close voice, never as crackle."""
    if amt <= 0 or len(x) < 2048:
        return x
    n, hop = 1024, 256
    win = np.hanning(n)
    pad = np.concatenate([np.zeros(n), x.astype(np.float64), np.zeros(n)])
    frames = (len(pad) - n) // hop + 1
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    F = np.fft.rfft(pad[idx] * win, axis=1)
    mag = np.abs(F)
    kk = 9
    c = np.cumsum(np.pad(mag, ((0, 0), (kk // 2 + 1, kk // 2)), mode="edge"), axis=1)
    env = (c[:, kk:] - c[:, :-kk]) / kk                     # moving average across frequency
    env = env[:, :mag.shape[1]]
    f = np.fft.rfftfreq(n, 1.0 / sr)
    w = np.clip((f - 900) / 900, 0, 1) * np.clip((8000 - f) / 3000, 0, 1)
    rng = np.random.default_rng(seed)
    N = env * w[None, :] * np.exp(2j * np.pi * rng.random(env.shape))
    y = np.fft.irfft(N, n=n, axis=1) * win
    out = np.zeros(len(pad))
    for i in range(frames):
        out[i * hop:i * hop + n] += y[i]
    out = out[n:n + len(x)] / 1.5
    return (x + amt * out).astype(np.float32)


def line(text, preset_name=None, mood=None, speed=None, cache=None, seed=0):
    """raw line, trimmed, 24 kHz float32 (before the chain)"""
    p = preset(preset_name)
    sp, db = MOODS.get(mood or "neutral", MOODS["neutral"])
    spd = float(np.clip((speed or p["speed"]) * sp, 0.5, 1.6))
    key = hashlib.sha1(json.dumps([text, p["mix"], p["lang"], round(spd, 4), db, p.get("husk", 0), 3]).encode()).hexdigest()[:14]
    path = os.path.join(cache, "l-%s.npy" % key) if cache else None
    if path and os.path.exists(path):
        return np.load(path)
    a, sr = _model().create(text, voice=_style(p["mix"]), speed=spd, lang=p["lang"])
    a = trim(np.asarray(a, np.float32), sr)
    a = husk(a, float(p.get("husk", 0.0)), sr, seed=seed + 1)
    a = (a * 10 ** (db / 20)).astype(np.float32)
    if path:
        os.makedirs(cache, exist_ok=True)
        np.save(path, a)
    return a


def pause_after(text, nxt=None):
    """natural gap after a line (seconds), by how the line ends"""
    t = (text or "").strip()
    if not t:
        return 0.0
    if t.endswith(("...", "…")):
        return 0.55
    if t.endswith("?"):
        return 0.36
    if t.endswith("!"):
        return 0.24
    if t.endswith((".", ":", ";")):
        return 0.28
    if t.endswith(("-", "—", "–")):
        return 0.06
    return 0.12            # comma or no mark: the sentence goes on in the next shot


_RB = None


def _pitch_filter(pitch, sr):
    """rubberband (clean, formants kept) where ffmpeg has it, else the resample trick"""
    global _RB
    if _RB is None:
        try:
            _RB = "rubberband" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True,
                                                 text=True).stdout
        except Exception:
            _RB = False
    if abs(pitch - 1) < 1e-3:
        return ""
    if _RB:
        return "rubberband=pitch=%.4f:formant=preserved:transients=smooth:window=long," % pitch
    return "asetrate=%d,aresample=%d,atempo=%.4f," % (int(sr * pitch), sr, 1 / pitch)


def chain(track, preset_name=None, sr=KSR, target_db=-19.0):
    """the whole narration through one chain -> float32 at 44.1 kHz, same timing as the input"""
    import soundfile as sf
    p = preset(preset_name)
    lead = int(0.5 * sr)                                  # head room for the pitch shifter's latency
    x = np.concatenate([np.zeros(lead, np.float32), track.astype(np.float32), np.zeros(int(0.8 * sr), np.float32)])
    fd, tin = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    fd, tout = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    sf.write(tin, x, sr, subtype="FLOAT")
    af = (_pitch_filter(float(p.get("pitch", 1.0)), sr) +
          "highpass=f=60,lowpass=f=10500,"
          "equalizer=f=105:t=q:w=1.1:g=4,"         # chest
          "equalizer=f=320:t=q:w=1.3:g=-2,"        # less mud
          "equalizer=f=2400:t=q:w=1.4:g=2,"        # the words stay clear
          "equalizer=f=6500:t=q:w=1.5:g=-2.5,"     # dark, smoky top
          "acompressor=threshold=0.09:ratio=3.5:attack=6:release=140:makeup=2,"
          "aecho=0.86:0.5:31|57:0.10|0.06")         # a small dark room: the tail bridges the pauses
    try:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tin, "-af", af, "-ar", str(OUT_SR), "-ac", "1",
                        "-c:a", "pcm_f32le", tout], check=True)
        y, _ = sf.read(tout, dtype="float32")
    finally:
        for f in (tin, tout):
            try:
                os.remove(f)
            except OSError:
                pass
    if y.ndim > 1:
        y = y.mean(axis=1)
    # undo the head room + any shifter latency: align by cross-correlating the envelopes
    ref = np.abs(np.interp(np.arange(len(y)) * (sr / OUT_SR), np.arange(len(x)), x))
    shift = _lag(ref, np.abs(y), OUT_SR)
    i0 = int(round(lead * OUT_SR / sr)) + shift
    n = int(round(len(track) * OUT_SR / sr)) + int(0.6 * OUT_SR)
    y = y[max(0, i0):max(0, i0) + n]
    if len(y) < n:
        y = np.concatenate([y, np.zeros(n - len(y), np.float32)])
    # one level for the whole narration (RMS of the spoken parts), then a soft safety on peaks
    k = int(0.05 * OUT_SR)
    env = np.sqrt(np.convolve(y.astype(np.float64) ** 2, np.ones(k) / k, "same"))
    spoken = env > env.max() * 0.08
    rms = float(np.sqrt(np.mean(y[spoken].astype(np.float64) ** 2))) if spoken.any() else 1e-6
    y = y * (10 ** (target_db / 20) / max(rms, 1e-6))
    pk = float(np.max(np.abs(y))) if len(y) else 0.0
    if pk > 0.92:
        y = np.sign(y) * np.where(np.abs(y) < 0.8, np.abs(y), 0.8 + 0.12 * np.tanh((np.abs(y) - 0.8) / 0.12))
    return y.astype(np.float32)


def _lag(a, b, sr, max_s=0.25):
    """samples by which b lags a (envelope cross-correlation, coarse then fine)"""
    k = max(1, int(sr * 0.004))
    m = min(len(a), len(b))
    if m < sr // 2:
        return 0
    ea = np.convolve(a[:m], np.ones(k) / k, "same")[::k]
    eb = np.convolve(b[:m], np.ones(k) / k, "same")[::k]
    L = int(max_s * sr / k)
    best, bl = -1e18, 0
    for l in range(-L, L + 1):
        if l >= 0:
            v = float(np.dot(ea[:len(ea) - l], eb[l:]))
        else:
            v = float(np.dot(ea[-l:], eb[:len(eb) + l]))
        if v > best:
            best, bl = v, l
    return bl * k


def sample(text, out_wav, preset_name=None, mood=None, cache=None):
    """one line through the full chain into a wav (for listening tests)"""
    import soundfile as sf
    a = line(text, preset_name, mood, cache=cache)
    y = chain(a, preset_name)
    sf.write(out_wav, y, OUT_SR)
    return out_wav
