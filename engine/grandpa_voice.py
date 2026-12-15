"""Offline 'old grandpa' voice: Kokoro TTS (open source, Apache-2.0) + pitch/age processing.

    from grandpa_voice import speak
    speak("Every evening my son asked me to play.", "line.wav")

Needs: pip install kokoro-onnx soundfile; ffmpeg; model files (about 350 MB) from
https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0
(kokoro-v1.0.onnx, voices-v1.0.bin). Set KOKORO_DIR or put them next to this file.
This is a free stand-in. A cloned or designed ElevenLabs voice sounds more human.
"""
import os, subprocess, tempfile
import numpy as np

_K = None
VOICE = "am_onyx"      # deepest built-in male voice (median pitch about 87 Hz)
SPEED = 0.84           # slower, like an old man
PITCH = 0.93           # about 1.25 semitones lower

def _model():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        d = os.environ.get("KOKORO_DIR", os.path.dirname(os.path.abspath(__file__)))
        _K = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
    return _K

def speak(text, out_wav, voice=VOICE, speed=SPEED, pitch=PITCH, seed=0):
    import soundfile as sf
    a, sr = _model().create(text, voice=voice, speed=speed, lang="en-us")
    a = a.astype(np.float32)
    # light breath/gravel: band-limited noise that follows the voice loudness
    rng = np.random.default_rng(seed)
    env = np.convolve(np.abs(a), np.ones(240) / 240, "same")
    noise = np.convolve(rng.normal(0, 1, len(a)), np.ones(3) / 3, "same")
    a = a + noise * env * 0.18
    a = np.tanh(a * 1.6) / np.tanh(1.6)          # soft saturation = a little rasp
    tmp = tempfile.mktemp(suffix=".wav")
    sf.write(tmp, a, sr)
    af = (f"asetrate={int(sr * pitch)},aresample={sr},atempo={1 / pitch:.4f},"
          "vibrato=f=5.2:d=0.05,"                        # slight old-age tremor
          "equalizer=f=110:t=q:w=1.2:g=5,equalizer=f=250:t=q:w=1:g=2,"
          "equalizer=f=3200:t=q:w=1.5:g=-3,highpass=f=60,"
          "acompressor=threshold=0.1:ratio=3:attack=10:release=200,"
          "aecho=0.85:0.5:35|70:0.10|0.05,"              # small warm room
          "apad=pad_dur=0.15,loudnorm=I=-16:TP=-1.5")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-af", af, "-ar", "44100", "-ac", "1", out_wav], check=True)
    os.remove(tmp)
    return out_wav

if __name__ == "__main__":
    import sys
    speak(sys.argv[1], sys.argv[2])


def narrate(text, out_wav, voice="am_michael", speed=1.15):
    """Pleasant, clear male narrator (no ageing effects), slightly brisk."""
    import soundfile as sf
    a, sr = _model().create(text, voice=voice, speed=speed, lang="en-us")
    tmp = tempfile.mktemp(suffix=".wav")
    sf.write(tmp, a.astype(np.float32), sr)
    af = ("equalizer=f=140:t=q:w=1.2:g=3,equalizer=f=4500:t=q:w=1.5:g=1.5,highpass=f=70,"
          "acompressor=threshold=0.12:ratio=2.5:attack=10:release=180,"
          "aecho=0.88:0.4:28:0.06,apad=pad_dur=0.1,loudnorm=I=-15:TP=-1.5")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-af", af, "-ar", "44100", "-ac", "1", out_wav], check=True)
    os.remove(tmp)
    return out_wav


# owner choice 2026-12-10 (sample "2-mely-brit"): deep, clear British grandpa voice,
# no rasp/tremor. Replaces the 2026-12-09 am_santa voice, which the owner disliked.
GRANDPA_VOICE = {"voice": "bm_lewis", "speed": 0.86, "pitch": 0.96, "lang": "en-gb"}

_WARM = ("equalizer=f=120:t=q:w=1.2:g=3,equalizer=f=3000:t=q:w=1.5:g=-1.5,highpass=f=60,"
         "acompressor=threshold=0.12:ratio=2.5:attack=10:release=200,"
         "aecho=0.88:0.4:30:0.06,apad=pad_dur=0.15,loudnorm=I=-16:TP=-1.5")

def grandpa(text, out_wav, seed=0, **kw):
    """Grandpa's own voice for every narrated video. Since 2026-12-14 this is the film voice (anim/voice.py: the
    deep boss voice, pitch lowered inside the model, one chain), so every format sounds the same. kw: preset
    (a name from anim.voice.PRESETS), mood. Falls back to the old clean bm_lewis voice if anim.voice can't run."""
    try:
        import soundfile as sf
        from anim import voice as V
        p = kw.get("preset")
        a = V.line(text, p, kw.get("mood"), seed=seed)
        tail = np.zeros(int(0.15 * V.KSR), np.float32)
        y = V.chain(np.concatenate([a, tail]), p, target_db=-17.0)     # about the old -16 LUFS per line
        sf.write(out_wav, y, V.OUT_SR)
        return out_wav
    except Exception as e:
        print("anim.voice nem ment, régi hang:", repr(e))
    return grandpa_old(text, out_wav, seed=seed, **{k: v for k, v in kw.items() if k in GRANDPA_VOICE})


def grandpa_old(text, out_wav, seed=0, **kw):
    """the 2026-12-10 voice (Kokoro bm_lewis, deep British, clean)"""
    import soundfile as sf
    o = dict(GRANDPA_VOICE); o.update(kw)
    a, sr = _model().create(text, voice=o["voice"], speed=o["speed"], lang=o["lang"])
    tmp = tempfile.mktemp(suffix=".wav")
    sf.write(tmp, a.astype(np.float32), sr)
    p = o["pitch"]
    af = (f"asetrate={int(sr * p)},aresample={sr},atempo={1 / p:.4f}," if p != 1 else "") + _WARM
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-af", af, "-ar", "44100", "-ac", "1", out_wav], check=True)
    os.remove(tmp)
    return out_wav


# ---------------------------------------------------------------- owner 2026-12-11: blunt, raw, moody Grandpa
# "Egy szókimondó nagypapa legyen, aki kemény, nyers nagyon - de olykor érzékeny, amikor kell.
#  Hangulat ingadozása legyen, mint egy tényleges nagypapának."
# A voice = a blend of Kokoro voices + pitch + a little grit. The MOOD of each line changes tempo, loudness and grit,
# so Grandpa snaps, grumbles, then goes quiet and soft like a real old man.
VOICES = {
    "lewis":   {"mix": [("bm_lewis", 1.0)], "lang": "en-gb", "speed": 0.86, "pitch": 0.96, "grit": 0.0},   # 2026-12-10 pick
    "morcos":  {"mix": [("bm_george", 0.6), ("bm_lewis", 0.4)], "lang": "en-gb", "speed": 0.9, "pitch": 0.93, "grit": 0.35},
    "kemeny":  {"mix": [("bm_lewis", 0.55), ("am_onyx", 0.45)], "lang": "en-gb", "speed": 0.9, "pitch": 0.91, "grit": 0.45},
    "nyers":   {"mix": [("am_onyx", 0.5), ("am_fenrir", 0.5)], "lang": "en-us", "speed": 0.9, "pitch": 0.9, "grit": 0.55},
    "medve":   {"mix": [("am_fenrir", 0.55), ("bm_george", 0.45)], "lang": "en-gb", "speed": 0.88, "pitch": 0.87, "grit": 0.7},
    "tengeresz": {"mix": [("bm_daniel", 0.5), ("am_adam", 0.5)], "lang": "en-gb", "speed": 0.9, "pitch": 0.9, "grit": 0.5},
}
# owner 2026-12-11 14:50 "cigis rekedt mély idős hang" (smoky, raspy, deep, old): rasp = smoker's creak + gravel
VOICES.update({
    "cigis":    {"mix": [("bm_lewis", 0.55), ("am_onyx", 0.45)], "lang": "en-gb", "speed": 0.86, "pitch": 0.88, "grit": 0.5, "rasp": 0.55},
    "whiskey":  {"mix": [("am_onyx", 0.6), ("am_fenrir", 0.4)], "lang": "en-us", "speed": 0.86, "pitch": 0.87, "grit": 0.6, "rasp": 0.65},
    "kocsma":   {"mix": [("bm_george", 0.6), ("am_onyx", 0.4)], "lang": "en-gb", "speed": 0.85, "pitch": 0.86, "grit": 0.55, "rasp": 0.75},
    "kavics":   {"mix": [("am_fenrir", 0.5), ("bm_lewis", 0.5)], "lang": "en-gb", "speed": 0.84, "pitch": 0.84, "grit": 0.7, "rasp": 0.85},
    "oreg_cowboy": {"mix": [("am_adam", 0.5), ("am_onyx", 0.5)], "lang": "en-us", "speed": 0.85, "pitch": 0.88, "grit": 0.5, "rasp": 0.6},
    "lewis_rekedt": {"mix": [("bm_lewis", 1.0)], "lang": "en-gb", "speed": 0.85, "pitch": 0.9, "grit": 0.45, "rasp": 0.6},
})
# second round 2026-12-11 16:47 (owner: "csinálj még hangokat")
VOICES.update({
    "mely_lassu":   {"mix": [("am_onyx", 0.7), ("bm_george", 0.3)], "lang": "en-us", "speed": 0.8, "pitch": 0.82, "grit": 0.5, "rasp": 0.5},
    "brit_lord":    {"mix": [("bm_george", 0.7), ("bm_fable", 0.3)], "lang": "en-gb", "speed": 0.85, "pitch": 0.89, "grit": 0.4, "rasp": 0.45},
    "texas":        {"mix": [("am_fenrir", 0.6), ("am_adam", 0.4)], "lang": "en-us", "speed": 0.82, "pitch": 0.86, "grit": 0.6, "rasp": 0.7},
    "suttogo":      {"mix": [("bm_daniel", 0.6), ("bm_lewis", 0.4)], "lang": "en-gb", "speed": 0.84, "pitch": 0.9, "grit": 0.3, "rasp": 0.9},
    "veteran":      {"mix": [("am_eric", 0.5), ("am_michael", 0.5)], "lang": "en-us", "speed": 0.85, "pitch": 0.85, "grit": 0.55, "rasp": 0.65},
    "echo_mely":    {"mix": [("am_echo", 0.5), ("am_onyx", 0.5)], "lang": "en-us", "speed": 0.84, "pitch": 0.84, "grit": 0.6, "rasp": 0.6},
})
VOICE_NAME = "cigis"        # current Grandpa voice (owner picks from the 2026-12-11 samples)

# mood -> tempo x, pitch x, loudness dB, grit x
MOODS = {
    "hot":     (1.10, 0.985, 2.5, 1.6),   # snaps, swears (the bleeped opener)
    "gruff":   (1.04, 0.99, 1.2, 1.25),   # blunt, rough
    "neutral": (1.00, 1.00, 0.0, 1.0),
    "wry":     (0.97, 1.00, -0.5, 0.9),   # dry joke, a smirk
    "tender":  (0.88, 1.012, -3.0, 0.45), # soft, close, sensitive
    "sad":     (0.84, 1.006, -4.0, 0.35), # quiet, slow, heavy
}

_TENDER = ("love", "miss", "grandma", "your grandmother", "mother", "mom", "mum", "hug", "held", "hand", "tears", "cried",
           "sorry", "wish", "last time", "funeral", "goodbye", "waited", "window", "her smile", "his smile", "lost",
           "never came", "too late", "empty chair", "remember")
_GRUFF = ("listen", "kid", "nonsense", "stop", "put it down", "put that", "phone", "nobody", "excuse", "lazy", "idiot",
          "damn", "d*mn", "sh*t", "h*ll", "crap", "cr*p", "rubbish", "bull", "wake up", "never", "now.", "!")

def detect_mood(text):
    """A guess when the script gives no "mood": soft words -> tender, short sharp lines -> gruff."""
    t = " " + (text or "").lower() + " "
    soft = sum(w in t for w in _TENDER)
    hard = sum(w in t for w in _GRUFF) + (1 if len(t.split()) <= 7 else 0)
    if soft >= 2 and soft > hard:
        return "sad" if any(w in t for w in ("funeral", "last time", "too late", "empty chair", "goodbye")) else "tender"
    if soft > hard:
        return "tender"
    if hard >= 2:
        return "gruff"
    return "neutral"

def _style(mix):
    k = _model()
    return sum(k.get_voice_style(v) * w for v, w in mix).astype(np.float32)

def _raw(text, preset, mood, seed=0):
    """Kokoro audio (float32, 24 kHz) for one line in a preset + mood, before the room/grit chain."""
    p = VOICES[preset] if isinstance(preset, str) else preset
    sp, _, _, _ = MOODS.get(mood, MOODS["neutral"])
    rng = np.random.default_rng(seed + 7)
    sp = sp * (1 + rng.uniform(-0.025, 0.025))     # never exactly the same tempo twice: a person, not a machine
    a, sr = _model().create(text, voice=_style(p["mix"]), speed=float(np.clip(p["speed"] * sp, 0.5, 1.6)), lang=p["lang"])
    return a.astype(np.float32), sr

def _finish(a, sr, out_wav, preset, mood):
    import soundfile as sf
    p = VOICES[preset] if isinstance(preset, str) else preset
    _, pm, db, gm = MOODS.get(mood, MOODS["neutral"])
    # owner 2026-12-11 16:57 "miért recseg, jó minőségű hang legyen": NO added noise, creak or clipping any more.
    # The deep, rough character comes from the voice blend, a clean pitch shift (rubberband, formants kept) and EQ only.
    g = p["grit"] * gm
    tmp = tempfile.mktemp(suffix=".wav")
    sf.write(tmp, a, sr)
    pitch = p["pitch"] * pm
    af = (_pitch_filter(pitch, sr) if abs(pitch - 1) > 1e-3 else "")
    af += ("highpass=f=70,"
           f"equalizer=f=120:t=q:w=1.0:g={2.5 + 1.5 * g:.1f},"      # chest
           "equalizer=f=380:t=q:w=1.2:g=-2,"                         # less mud
           f"equalizer=f=2800:t=q:w=1.4:g={1.5 + 0.5 * g:.1f},"     # clear words
           "lowpass=f=11500,"
           "acompressor=threshold=0.15:ratio=2.2:attack=12:release=220,"
           "aecho=0.9:0.35:24:0.04,apad=pad_dur=0.15,loudnorm=I=-16:TP=-2,"
           f"volume={db:.1f}dB,alimiter=limit=0.89")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-af", af, "-ar", "44100", "-ac", "1", out_wav], check=True)
    os.remove(tmp)
    return out_wav

def rasp(a, sr, r, seed=0):
    """Smoker's voice. r 0..1.
    creak: the voice is amplitude-modulated by irregular low pulses (vocal fry, ~35-70 Hz, jittered);
    gravel: band-passed noise (900-4500 Hz) that follows the voice loudness, so it only sits ON the words."""
    rng = np.random.default_rng(seed)
    n = len(a); t = np.arange(n) / sr
    env = np.convolve(np.abs(a), np.ones(int(sr * 0.012)) / int(sr * 0.012), "same")
    # irregular fry pulses: a frequency that wanders 35-70 Hz
    f = 52 + 14 * np.convolve(rng.normal(0, 1, n), np.ones(int(sr * 0.05)) / int(sr * 0.05), "same") * 6
    ph = np.cumsum(np.clip(f, 30, 75)) / sr
    pulse = 0.5 + 0.5 * np.cos(2 * np.pi * ph)
    pulse = pulse ** 3
    creak = 1 - 0.55 * r + 0.55 * r * (0.35 + 0.65 * pulse) * (1 + 0.25 * rng.normal(0, 1, n).clip(-2, 2) * r)
    a = a * creak
    # breathy gravel
    nz = rng.normal(0, 1, n)
    k1, k2 = max(1, int(sr / 4500)), max(2, int(sr / 900))
    band = np.convolve(nz, np.ones(k1) / k1, "same") - np.convolve(nz, np.ones(k2) / k2, "same")
    band *= 0.5 + 0.5 * pulse          # the noise crackles with the fry
    a = a + band * env * (0.9 * r)
    return a.astype(np.float32)

_RB = None
def _pitch_filter(pitch, sr):
    """rubberband (clean, formant-preserving) where ffmpeg has it, else the old resample trick"""
    global _RB
    if _RB is None:
        try:
            _RB = "rubberband" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        except Exception:
            _RB = False
    if _RB:
        return f"rubberband=pitch={pitch:.4f}:formant=preserved:transients=smooth:window=long,"
    return f"asetrate={int(sr * pitch)},aresample={sr},atempo={1 / pitch:.4f},"

def grandpa2(text, out_wav, seed=0, mood=None, preset=None):
    """The 2026-12-11 Grandpa: blunt and raw, soft when it matters. mood None = guessed from the words."""
    mood = mood or detect_mood(text)
    a, sr = _raw(text, preset or VOICE_NAME, mood, seed)
    return _finish(a, sr, out_wav, preset or VOICE_NAME, mood)

def bleep(sec, sr, f=1000.0):
    """The TV censor tone."""
    n = int(sec * sr); t = np.arange(n) / sr
    env = np.minimum(1, np.minimum(t / 0.008, (sec - t) / 0.008))
    return (0.55 * np.sin(2 * np.pi * f * t) * env).astype(np.float32)

def grandpa_bleeped(pre, post, out_wav, seed=0, mood="hot", preset=None, beep=0.42):
    """Opener line with the swear word BLEEPED. The word itself is never synthesised, so it can never be heard:
    audio = pre + beep + post. Returns (wav, beep_start_s, beep_len_s) in the final file's time."""
    preset = preset or VOICE_NAME
    parts, sr = [], 24000
    if pre.strip():
        a, sr = _raw(pre.strip(), preset, mood, seed); parts.append(_trim(a))
    t0 = sum(len(x) for x in parts) / sr + (0.03 if parts else 0)
    parts.append(np.zeros(int(0.03 * sr), np.float32) if len(parts) else np.zeros(0, np.float32))
    parts.append(bleep(beep, sr) * 0.3)
    if post.strip():
        a, sr2 = _raw(post.strip(), preset, mood, seed + 1); parts.append(np.zeros(int(0.04 * sr), np.float32)); parts.append(_trim(a))
    a = np.concatenate(parts)
    _finish(a, sr, out_wav, preset, mood)
    return out_wav, t0, beep      # asetrate+atempo keep the length, so the times hold

def _trim(a, th=0.01):
    """cut the silence Kokoro leaves around a phrase, so the beep sits tight between the words"""
    idx = np.where(np.abs(a) > th)[0]
    if not len(idx):
        return a
    return a[max(0, idx[0] - 240): idx[-1] + 480]

_HEAVY = ("fail", "quit", "alone", "lost", "died", "dead", "bomb", "fire", "burn", "gone", "broke", "cancer", "hospital",
          "never saw", "too late", "last", "cried", "tears", "funeral", "missed", "empty", "flattened", "shook", "fell")

def auto_moods(lines, given=None):
    """One mood per line, swinging like a real grandpa: blunt and gruff most of the time, quiet and soft on the heavy
    beat, a dry joke now and then. A mood the script gives always wins."""
    given = list(given or [None] * len(lines)) + [None] * len(lines)
    out = []
    for i, t in enumerate(lines):
        if given[i]:
            out.append(given[i]); continue
        m = detect_mood(t)
        if m == "neutral" and t:
            import re
            low = t.lower()
            has = lambda ws: any(re.search(r"\b" + w, low) for w in ws)
            if i == next((j for j, x in enumerate(lines) if x), -1):
                m = "gruff"                    # the hook right after the opener: still snapping
            elif has(("quit", "would quit")) and ("didn't" in low or "did not" in low):
                m = "gruff"
            elif "?" in t or has(("chuckl", "laugh", "funny", "joke", "grinn", "smirk")):
                m = "wry"
            elif has(_HEAVY):
                m = "sad" if has(("died", "dead", "funeral", "too late", "last time", "cried")) else "tender"
            elif len(t.split()) <= 8:
                m = "gruff"
        out.append(m)
    spoken = [i for i, t in enumerate(lines) if t]
    if spoken and not any(out[i] in ("tender", "sad") for i in spoken) and len(spoken) >= 4:
        out[spoken[-1]] = "tender"            # every video has one soft moment, usually the lesson at the end
    return out
