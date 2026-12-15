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
    channel preset, owner pick 2026-12-15 "nagyapa", pitch set inside the model, one chain), so every format sounds
    the same. kw: preset (a name from anim.voice.PRESETS), mood. Falls back to the old clean bm_lewis voice if
    anim.voice can't run."""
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
#  Hangulat ingadozása legyen, mint egy tényleges nagypapának."  The VOICE itself is the channel preset
# (anim.voice, owner pick 2026-12-15 "nagyapa"); here: per-line moods + the bleeped opener line.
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


def bleep(sec, sr, f=1000.0):
    """The TV censor tone."""
    n = int(sec * sr); t = np.arange(n) / sr
    env = np.minimum(1, np.minimum(t / 0.008, (sec - t) / 0.008))
    return (0.55 * np.sin(2 * np.pi * f * t) * env).astype(np.float32)


def grandpa_bleeped(pre, post, out_wav, seed=0, mood="hot", preset=None, beep=0.42):
    """Opener line with the swear word BLEEPED, in the channel voice. The word itself is never synthesised, so it can
    never be heard: audio = pre + beep + post through one chain. Returns (wav, beep_start_s, beep_len_s)."""
    import soundfile as sf
    from anim import voice as V
    sr = V.KSR
    parts = []
    if pre.strip():
        parts.append(_trim(V.line(pre.strip(), preset, mood, seed=seed)))
        parts.append(np.zeros(int(0.03 * sr), np.float32))
    t0 = sum(len(x) for x in parts) / sr
    peak = max([float(np.abs(x).max()) for x in parts if len(x)] or [0.5])
    parts.append(bleep(beep, sr) * (0.6 * peak / 0.55))
    if post.strip():
        parts.append(np.zeros(int(0.04 * sr), np.float32))
        parts.append(_trim(V.line(post.strip(), preset, mood, seed=seed + 1)))
    a = np.concatenate(parts + [np.zeros(int(0.15 * sr), np.float32)]).astype(np.float32)
    y = V.chain(a, preset, target_db=-17.0)
    sf.write(out_wav, y, V.OUT_SR)
    return out_wav, t0, beep


def _trim(a, th=0.01):
    """cut the silence around a phrase, so the beep sits tight between the words"""
    a = np.asarray(a, np.float32)
    idx = np.where(np.abs(a) > th)[0]
    if not len(idx):
        return a
    return a[max(0, idx[0] - 240): idx[-1] + 480]
