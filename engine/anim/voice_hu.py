"""anim.voice_hu: Grandpa's HUNGARIAN voice (owner 2026-12-21: "Létre tudunk hozni ezek mellett egy magyar oldalt is
ugyan ezekből?" -> a Hungarian channel with the same films).

Kokoro (the English channel voice) has no Hungarian, so the Hungarian films speak with Piper (MIT, offline, free):
the male voice hu_HU-imre-medium. To make him an old, warm grandpa the speech is synthesised a little faster and
then played back slower (resampled by `deep`), which lowers the pitch AND the formants together (a bigger, older
chest) and brings the tempo back to `speed`. Word timings come from Piper's own phoneme alignment, so the
word-synced subtitles and the lip-sync work as in English.

voice.lines() hands a preset with "engine": "piper" here; the result has the same shape (Lines: 24 kHz clips +
.gaps + .words). The model is downloaded once into PIPER_DIR (default ~/.cache/piper): Hugging Face first, a
GitHub LFS mirror second (the cloud sandbox cannot reach Hugging Face).
"""
import hashlib
import json
import os
import pickle
import re
import urllib.request

import numpy as np

KSR = 24000
VERSION = 1

_HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main/{lang}/{loc}/{spk}/{q}/{name}"
_MIRROR = "https://media.githubusercontent.com/media/smseagle/piper-voices/HEAD/{lang}/{loc}/{spk}/{q}/{name}"
_RAW = "https://raw.githubusercontent.com/smseagle/piper-voices/HEAD/{lang}/{loc}/{spk}/{q}/{name}"
_VOICES = {}


def piper_dir():
    return os.environ.get("PIPER_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "piper")


def ensure_model(model="hu_HU-imre-medium"):
    """download <model>.onnx + .onnx.json once; returns the .onnx path"""
    loc, spk, q = model.split("-")
    parts = dict(lang=loc.split("_")[0], loc=loc, spk=spk, q=q)
    d = piper_dir()
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, model + ".onnx")
    for name, srcs in ((model + ".onnx", (_HF, _MIRROR)), (model + ".onnx.json", (_HF, _RAW))):
        path = os.path.join(d, name)
        if os.path.exists(path) and os.path.getsize(path) > (1_000_000 if name.endswith(".onnx") else 100):
            continue
        err = None
        for src in srcs:
            try:
                tmp = path + ".part"
                urllib.request.urlretrieve(src.format(name=name, **parts), tmp)
                ok = os.path.getsize(tmp) > (1_000_000 if name.endswith(".onnx") else 100)
                if ok:
                    os.replace(tmp, path)
                    break
                os.remove(tmp)
            except Exception as e:                      # noqa: BLE001 - try the next source
                err = e
        else:
            raise RuntimeError("Piper hang letöltése nem sikerült: %s (%r)" % (name, err))
    return out


def _voice(model):
    if model not in _VOICES:
        try:
            from piper_tts import PiperVoice
        except ImportError:                              # older package name
            from piper import PiperVoice
        _VOICES[model] = PiperVoice.load(ensure_model(model), include_alignments=True)
    return _VOICES[model]


def _resample(a, sr_in, sr_out):
    if len(a) == 0 or sr_in == sr_out:
        return a.astype(np.float32)
    n = int(round(len(a) * sr_out / sr_in))
    x = np.arange(n) * (sr_in / sr_out)
    return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def _say(text, p, tempo):
    """one line -> (24 kHz clip, [(t0, t1)] per spoken word)"""
    from piper_tts import SynthesisConfig
    v = _voice(p.get("model", "hu_HU-imre-medium"))
    deep = float(p.get("deep", 0.9))                    # < 1 = lower and bigger (pitch + formants)
    speed = float(p.get("speed", 0.9)) * tempo          # 1 = Piper's own tempo
    cfg = SynthesisConfig(length_scale=deep / max(0.3, speed), noise_scale=float(p.get("noise", 0.6)),
                          noise_w_scale=float(p.get("noise_w", 0.75)))
    t = text.replace("...", "…").replace("—", ", ").replace("–", ", ").strip()
    audio, spans, pos = [], [], 0
    sr = 22050
    for k, c in enumerate(v.synthesize(t, syn_config=cfg, include_alignments=True)):
        sr = c.sample_rate
        a = c.audio_float_array.astype(np.float32)
        al = c.phoneme_alignments
        if al:
            cur, w0, wl = pos, None, None
            for ph in al:
                n = int(ph.num_samples)
                if ph.phoneme == " ":
                    if w0 is not None:
                        spans.append((w0, wl))
                    w0 = wl = None
                elif ph.phoneme not in "^$_.,!?;:…—-\"'ˈˌ":
                    if w0 is None:
                        w0 = cur
                    wl = cur + n                 # a word ends with its last sound, not its punctuation
                cur += n
            if w0 is not None:
                spans.append((w0, wl))
        audio.append(a)
        pos += len(a)
        gap = int(sr * float(p.get("sentence_gap", 0.12)))     # a breath between the sentences of one line
        audio.append(np.zeros(gap, np.float32)); pos += gap
    if not audio:
        return np.zeros(0, np.float32), []
    a = np.concatenate(audio)
    # play it back at sr*deep: lower, slower; then to 24 kHz
    eff = sr * deep
    y = _resample(a, eff, KSR)
    f = KSR / eff
    spans = [(s * f / KSR, e * f / KSR) for s, e in spans]
    # trim the silence at both ends, move the word times with it
    env = np.abs(y)
    k = max(1, int(KSR * 0.01))
    m = len(env) // k
    fr = env[:m * k].reshape(m, k).max(1) if m else env
    thr = (fr.max() if len(fr) else 0) * 0.02
    idx = np.nonzero(fr > thr)[0]
    if len(idx) == 0:
        return np.zeros(0, np.float32), []
    i0 = max(0, idx[0] * k - int(0.02 * KSR))
    i1 = min(len(y), (idx[-1] + 1) * k + int(0.08 * KSR))
    y = y[i0:i1].copy()
    L = len(y) / KSR
    off = i0 / KSR
    spans = [(round(min(L, max(0.0, s - off)), 3), round(min(L, max(0.0, e - off)), 3)) for s, e in spans]
    fi, fo = min(len(y), int(0.006 * KSR)), min(len(y), int(0.03 * KSR))
    if fi:
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo:
        y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32) ** 1.5
    peak = float(np.max(np.abs(y))) or 1.0
    return (y * (0.7 / peak)).astype(np.float32), spans


def lines(texts, p, moods, cache, moods_table, fallback_pause, mark, word_times, spoken_re):
    """same contract as voice.lines(): (clips, gaps, words)"""
    key = None
    if cache:
        key = hashlib.sha1(json.dumps([texts, p, moods, VERSION, "piper"], sort_keys=True, default=str)
                           .encode()).hexdigest()[:16]
        path = os.path.join(cache, "hu-%s.pkl" % key)
        if os.path.exists(path):
            try:
                with open(path, "rb") as f:
                    return pickle.load(f)
            except Exception:
                pass
    clips = [None] * len(texts)
    gaps = [0.0] * len(texts)
    words = [[] for _ in texts]
    for i, t in enumerate(texts):
        if not spoken_re.search(t or ""):
            continue
        mood = moods_table.get(moods[i] or "neutral", moods_table["neutral"])
        a, spans = _say(t, p, mood[0])
        if len(a) == 0:
            continue
        if mood[1]:
            a = (a * 10 ** (mood[1] / 20)).astype(np.float32)
        clips[i] = a
        gaps[i] = fallback_pause(t) + float(p.get("pause", {}).get(mark(t), 0.0)) + mood[2]
        words[i] = word_times(t, None, spans)
    out = (clips, gaps, words)
    if cache and key:
        try:
            os.makedirs(cache, exist_ok=True)
            with open(os.path.join(cache, "hu-%s.pkl" % key), "wb") as f:
                pickle.dump(out, f)
        except Exception:
            pass
    return out


def sample(text, out_wav, p=None):
    import soundfile as sf
    a, _ = _say(text, dict(p or {}), 1.0)
    sf.write(out_wav, a, KSR)
