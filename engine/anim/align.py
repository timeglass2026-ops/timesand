"""anim.align: where each word of a narration clip is (forced alignment), and what a clip says (speech recognition).

Used by the lifelike voice (anim/voice_qwen.py), whose model gives no word timings: the word-synced captions and the
cuts between shots come from here. Both need pocketsphinx (pip, comes with its English model); without it, words are
spread by syllables over the voiced part and check() can't listen (returns None).

    words(x, sr, text) -> [(token, t0, t1)] for text.split() (punctuation kept), s from the clip start
    heard(x, sr)       -> what pocketsphinx hears ("" if nothing), None without pocketsphinx
    match(x, sr, text) -> 0..1, how much of the text was heard (letters, so "birth day" = "birthday"), None without it
"""
import difflib
import os
import re

import numpy as np

_A = None        # aligner (no language model)
_R = None        # recogniser (English language model)
_DICT = None


def _model_dir():
    from pocketsphinx import get_model_path
    return os.path.join(get_model_path(), "en-us")


def _aligner():
    global _A, _DICT
    if _A is None:
        from pocketsphinx import Decoder
        mp = _model_dir()
        cfg = Decoder.default_config()
        cfg.set_string("-hmm", os.path.join(mp, "en-us"))
        cfg.set_string("-dict", os.path.join(mp, "cmudict-en-us.dict"))
        cfg.set_string("-logfn", os.devnull)
        cfg.set_float("-samprate", 16000)
        _A = Decoder(cfg)
        _DICT = set()
        with open(os.path.join(mp, "cmudict-en-us.dict"), encoding="latin-1") as f:
            for ln in f:
                _DICT.add(ln.split(" ", 1)[0])
    return _A


def _recogniser():
    global _R
    if _R is None:
        from pocketsphinx import Decoder
        mp = _model_dir()
        cfg = Decoder.default_config()
        cfg.set_string("-hmm", os.path.join(mp, "en-us"))
        cfg.set_string("-lm", os.path.join(mp, "en-us.lm.bin"))
        cfg.set_string("-dict", os.path.join(mp, "cmudict-en-us.dict"))
        cfg.set_string("-logfn", os.devnull)
        cfg.set_float("-samprate", 16000)
        _R = Decoder(cfg)
    return _R


def _parts(tok):
    """dictionary words in one text token ("twenty-five," -> ["twenty", "five"])"""
    return [p for p in re.sub(r"[^a-z' ]", " ", tok.lower().replace("-", " ")).split() if p.strip("'")]


def _syl(w):
    return max(1, len(re.findall(r"[aeiouy]+", w.lower())))


def _pcm16k(x, sr):
    x = np.asarray(x, np.float64)
    if sr != 16000:
        n = int(round(len(x) * 16000 / sr))
        x = np.interp(np.arange(n) * (sr / 16000), np.arange(len(x)), x)
    return (np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()


def _voiced(x, sr, db=-38):
    k = max(1, int(0.02 * sr))
    e = np.sqrt(np.convolve(np.asarray(x, np.float64) ** 2, np.ones(k) / k, "same"))
    on = np.nonzero(e > e.max() * 10 ** (db / 20))[0] if len(e) and e.max() > 0 else []
    if len(on) == 0:
        return 0.0, len(x) / sr
    return on[0] / sr, on[-1] / sr


def spread(x, sr, text):
    """no aligner: the words share the voiced part by syllables"""
    toks = text.split()
    if not toks:
        return []
    a, b = _voiced(x, sr)
    w = np.array([sum(_syl(p) for p in _parts(t)) or 1 for t in toks], float)
    edges = a + (b - a) * np.concatenate([[0], np.cumsum(w)]) / w.sum()
    return [(t, float(edges[i]), float(edges[i + 1])) for i, t in enumerate(toks)]


def words(x, sr, text):
    """[(token, t0, t1)] for text.split(): forced alignment when every word is in the dictionary"""
    toks = text.split()
    if not toks or len(x) == 0:
        return []
    try:
        d = _aligner()
    except Exception:
        return spread(x, sr, text)
    sub = [(i, p) for i, t in enumerate(toks) for p in _parts(t)]
    if not sub or any(p not in _DICT for _, p in sub):
        return spread(x, sr, text)
    try:
        d.set_align_text(" ".join(p for _, p in sub))
        d.start_utt()
        d.process_raw(_pcm16k(x, sr), full_utt=True)
        d.end_utt()
        segs = [(s.word, s.start_frame / 100.0, (s.end_frame + 1) / 100.0) for s in d.seg()]
    except Exception:
        return spread(x, sr, text)
    segs = [s for s in segs if s[0] not in ("<s>", "</s>", "<sil>", "[NOISE]") and not s[0].startswith("+")]
    if len(segs) != len(sub):
        return spread(x, sr, text)
    out = {}
    for (i, _), (_, t0, t1) in zip(sub, segs):
        a, b = out.get(i, (t0, t1))
        out[i] = (min(a, t0), max(b, t1))
    if len(out) != len(toks):                       # a token with no letters (e.g. "—")
        return spread(x, sr, text)
    dur = len(x) / sr
    return [(t, float(min(out[i][0], dur)), float(min(out[i][1], dur))) for i, t in enumerate(toks)]


def heard(x, sr):
    try:
        d = _recogniser()
    except Exception:
        return None
    d.start_utt()
    d.process_raw(_pcm16k(x, sr), full_utt=True)
    d.end_utt()
    h = d.hyp()
    return h.hypstr if h else ""


def _letters(t):
    return re.sub(r"[^a-z]", "", (t or "").lower())


def match(x, sr, text):
    """0..1: how much of the text was heard (letters compared, so word splits don't count). None = can't listen.
    Numbers written as digits are skipped (the recogniser spells them out)."""
    h = heard(x, sr)
    if h is None:
        return None
    want = _letters(" ".join(w for w in text.split() if not re.search(r"\d", w)))
    if not want:
        return None
    return difflib.SequenceMatcher(None, want, _letters(h)).ratio()
