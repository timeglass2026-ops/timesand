"""anim.voice_qwen: the LIFELIKE channel voice.

Owner 2026-12-22 on the old voice: "A hang nem jó ... küldj nekem élethű mintákat ami nem ilyen ai szerű". From the
lifelike menu (/mnt/project-files/nagypapa-videok/hangmintak-2026-12-23/elethu-hangvalaszto-1-8.mp4) the owner
picked no. 2 "Old money úr" on 2026-12-23 ("2es"): a rich, elegant old Italian-American gentleman, a retired boss;
very deep, low, smooth voice with an aged, slightly gravelly texture; calm and quietly amused.

Engine: Qwen3-TTS (Alibaba Qwen team, Apache-2.0, released 2026-01), the 12 Hz *Base* model, which clones a voice
from a short clip. The clip is hangok/old-money-ur.wav, the exact menu sample the owner heard. That sample was made
with Qwen3-TTS VoiceDesign from a text description, but VoiceDesign gives a slightly different voice for every text,
so production only ever clones the clip. Clone mode "xvec" (the clip's speaker vector): in the 2026-12-23 tests it
kept the clip's timbre and pitch best and was about twice as fast as "icl" (which also feeds the clip's sound tokens).

voice.lines() calls lines() here for presets with "engine": "qwen" and falls back to the preset's "fallback" (Kokoro)
when torch / qwen-tts / the model are missing or anything fails.
  * utterances: a shot whose text doesn't end a sentence runs on into the next shot, and both are spoken as ONE
    utterance, then cut at the pause between them (forced alignment + the quietest spot). Every other shot is its own
    utterance. All the utterances of a film are generated in batches of similar length.
  * every take is checked (pace per syllable, dead air, what the speech recogniser hears). Autoregressive TTS now and
    then skips, repeats or mumbles; such an utterance is made again with the next seed (at most 3 takes, the best
    one is kept).
  * .words from forced alignment (anim/align.py); .gaps = the pause inside the utterance at a cut, else by the
    punctuation + the preset's "pause" extras + the mood's extra pause.
Model files: env QWEN_TTS_DIR = a folder that holds <model name>/ (the workflows cache it there), else the Hugging
Face id is downloaded. The 1.7B model takes ~9 GB of RAM (float32 on CPU); release() drops it, and it is dropped
automatically before any fork (the film's render workers), so the workers never carry it.
"""
import gc
import os
import re
import time

import numpy as np

KSR = 24000
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
MAX_TAKES = 3
GOOD = 0.45                 # a take scoring at most this is kept without another try (0 = perfect)
_M = {}
_PR = {}
_SPOKEN = re.compile(r"[A-Za-z0-9]")
_END = re.compile(r"(?:[.!?…]|\.\.\.)[\"'”’)\]]*$")


def release():
    """drop the model (frees ~9 GB): before a render forks its workers or starts a 16:9 child process"""
    if _M or _PR:
        _M.clear()
        _PR.clear()
        gc.collect()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(before=release)


def model_path(p):
    mid = p.get("model") or DEFAULT_MODEL
    d = os.environ.get("QWEN_TTS_DIR")
    if d:
        for c in (os.path.join(d, mid.split("/")[-1]), d):
            if os.path.isfile(os.path.join(c, "config.json")) and os.path.isfile(os.path.join(c, "model.safetensors")):
                return c
    return mid


def available(p=None):
    """can this machine speak with the lifelike voice? (packages importable; the model may still need a download)"""
    try:
        import torch  # noqa: F401
        import qwen_tts  # noqa: F401
        return True
    except Exception:
        return False


def _model(p):
    path = model_path(p)
    if path not in _M:
        import torch
        from qwen_tts import Qwen3TTSModel
        n = int(os.environ.get("QWEN_TTS_THREADS") or 0) or (os.cpu_count() or 2)
        torch.set_num_threads(max(1, min(16, n)))
        release()
        t = time.time()
        _M[path] = Qwen3TTSModel.from_pretrained(path, device_map="cpu", dtype=torch.float32)
        print("élethű hang: modell betöltve (%s, %.0f mp)" % (path, time.time() - t), flush=True)
    return _M[path]


def _prompt(m, p):
    key = (model_path(p), p["ref"], p.get("clone", "xvec"))
    if key not in _PR:
        import soundfile as sf
        x, sr = sf.read(os.path.join(HERE, p["ref"]), dtype="float32")
        if x.ndim > 1:
            x = x.mean(axis=1)
        icl = p.get("clone", "xvec") == "icl"
        _PR[key] = m.create_voice_clone_prompt(ref_audio=(x, sr), ref_text=p.get("ref_text") if icl else None,
                                               x_vector_only_mode=not icl)
    return _PR[key]


# ------------------------------------------------------------------ text
def utterances(texts, max_words=45):
    """[[shot index, ...]]: a shot whose text doesn't end a sentence runs on into the next one"""
    out, cur, nw = [], [], 0
    for i, t in enumerate(texts):
        t = (t or "").strip()
        if not _SPOKEN.search(t):
            if cur:
                out.append(cur)
                cur, nw = [], 0
            continue
        cur.append(i)
        nw += len(t.split())
        if _END.search(t) or nw >= max_words:
            out.append(cur)
            cur, nw = [], 0
    if cur:
        out.append(cur)
    return out


def syllables(text):
    ws = re.sub(r"[^a-z0-9 ]", " ", (text or "").lower().replace("-", " ")).split()
    n = 0
    for w in ws:
        n += 3 * len(w) if w.isdigit() else max(1, len(re.findall(r"[aeiouy]+", w)))
    return max(1, n)


# ------------------------------------------------------------------ audio helpers
def _env(a, frame=0.01):
    n = max(1, int(KSR * frame))
    m = len(a) // n
    if m == 0:
        return np.zeros(0)
    return np.sqrt((a[:m * n].astype(np.float64).reshape(m, n) ** 2).mean(1) + 1e-12)


def _quiet(env, floor_db=-40.0):
    return env <= (env.max() * 10 ** (floor_db / 20) if len(env) else 0)


def _longest_quiet_inside(env, floor_db=-40.0):
    """longest silence (s) between the first and the last sound"""
    q = _quiet(env, floor_db)
    on = np.nonzero(~q)[0]
    if len(on) < 2:
        return 0.0
    best = cur = 0
    for v in q[on[0]:on[-1] + 1]:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best * 0.01


def check(a, text):
    """how bad a take is: 0 = perfect. Pace per syllable (a skipped or mumbled phrase is far too quick, a stuck one
    far too slow), dead air inside, and what the recogniser heard (when pocketsphinx is installed)."""
    env = _env(a)
    if len(env) == 0 or env.max() < 1e-4:
        return 9.0
    q = _quiet(env)
    on = np.nonzero(~q)[0]
    dur = (on[-1] - on[0] + 1) * 0.01 if len(on) else 0.0
    if dur < 0.25:
        return 9.0
    bad = 0.0
    spd = dur / syllables(text)
    if spd < 0.10 or spd > 0.55:
        bad += 1.0
    elif spd < 0.13 or spd > 0.45:
        bad += 0.3
    slow = "..." in text or "…" in text
    if _longest_quiet_inside(env) > (2.6 if slow else 1.6):
        bad += 1.0
    try:
        from . import align
        m = align.match(a, KSR, text)
    except Exception:
        m = None
    if m is not None:
        bad += max(0.0, 0.85 - m) * 1.5         # the recogniser is rough: up to 15 % off costs nothing
    return round(bad, 3)


# ------------------------------------------------------------------ speaking
def max_frames(texts):
    """a ceiling on the sound tokens (12.5 per second): an autoregressive model that misses its stop would otherwise
    babble on for minutes and hold up the whole batch. 0.6 s per syllable + 3 s is far slower than he ever speaks."""
    return int(min(4096, 12.5 * (max(syllables(t) for t in texts) * 0.6 + 3.0)))


def _generate(m, p, texts, seed):
    import torch
    torch.manual_seed(int(seed))
    wavs, sr = m.generate_voice_clone(text=list(texts), language=["English"] * len(texts),
                                      voice_clone_prompt=_prompt(m, p), max_new_tokens=max_frames(texts))
    out = []
    for w in wavs:
        w = np.asarray(w, np.float32).reshape(-1)
        if sr != KSR:
            n = int(round(len(w) * KSR / sr))
            w = np.interp(np.arange(n) * (sr / KSR), np.arange(len(w)), w).astype(np.float32)
        out.append(w)
    return out


def speak(texts, p, seed=0, batch=None, log=True):
    """one clean take per text (24 kHz float32), checked; bad takes are made again with the next seed"""
    from .voice import trim
    m = _model(p)
    batch = int(batch or p.get("batch") or 6)
    best = [None] * len(texts)
    score = [99.0] * len(texts)
    todo = list(range(len(texts)))
    t0 = time.time()
    for take in range(MAX_TAKES):
        if not todo:
            break
        todo.sort(key=lambda i: len(texts[i]))
        for b in range(0, len(todo), batch):
            ids = todo[b:b + batch]
            wavs = _generate(m, p, [texts[i] for i in ids], seed * 1000 + 11 + take)
            for i, w in zip(ids, wavs):
                w = trim(w, KSR, floor_db=-42.0, head=0.03, tail=0.12)
                s = check(w, texts[i])
                if s < score[i]:
                    best[i], score[i] = w, s
        todo = [i for i in todo if score[i] > GOOD]
        if todo and log:
            print("élethű hang: %d mondat újra (%d. felvétel után): %s" % (
                len(todo), take + 1, "; ".join("%r %.2f" % (texts[i][:40], score[i]) for i in todo)), flush=True)
    if log:
        aud = sum(len(w) for w in best if w is not None) / KSR
        print("élethű hang: %d mondat, %.1f mp beszéd, %.0f mp alatt" % (len(texts), aud, time.time() - t0), flush=True)
    return best, score


def _cuts(a, words, n_first):
    """sample index where shot A ends and shot B starts, between word n_first-1 and word n_first of the utterance"""
    fr = int(KSR * 0.01)
    env = _env(a)
    q = _quiet(env)
    end_a = words[n_first - 1][2]
    start_b = words[n_first][1]
    A = max(0, int(end_a * 100) - 8)
    B = min(len(env), int(start_b * 100) + 12)
    if B <= A + 1:
        c = int(start_b * KSR)
        return c, c
    best = bl = cur = cs = 0
    for j, v in enumerate(q[A:B]):
        if v:
            if cur == 0:
                cs = j
            cur += 1
            if cur > best:
                best, bl = cur, cs
        else:
            cur = 0
    if best >= 3:                                   # a real pause (>= 30 ms): split it
        s0, s1 = (A + bl) * fr, (A + bl + best) * fr
        mid = (s0 + s1) // 2
        return min(mid, s0 + int(0.08 * KSR)), max(mid, s1 - int(0.03 * KSR))
    c = (A + int(np.argmin(env[A:B]))) * fr         # runs on: the quietest 10 ms
    return c, c


def lines(texts, p, moods=None, seed=0):
    """voice.lines() for the lifelike engine -> (clips, gaps, words), one entry per text"""
    from . import align
    from .voice import MOODS, _fade, _fallback_pause, _mark
    texts = [(t or "").strip() for t in texts]
    moods = list(moods or [None] * len(texts))
    moods += [None] * (len(texts) - len(moods))
    clips = [None] * len(texts)
    gaps = [0.0] * len(texts)
    words = [[] for _ in texts]
    groups = utterances(texts)
    if not groups:
        return clips, gaps, words
    utt = [" ".join(texts[i] for i in g) for g in groups]
    takes, _ = speak(utt, p, seed=seed)
    pause = p.get("pause", {}) or {}
    for g, a in zip(groups, takes):
        if a is None or len(a) == 0:
            continue
        toks = [texts[i].split() for i in g]
        if len(g) == 1:
            clips[g[0]] = a
            words[g[0]] = align.words(a, KSR, texts[g[0]])
        else:
            wd = align.words(a, KSR, " ".join(" ".join(t) for t in toks))
            bounds, k, s = [], 0, 0
            for j in range(len(g) - 1):
                k += len(toks[j])
                e, s2 = _cuts(a, wd, k)
                bounds.append((s, e))
                s = s2
            bounds.append((s, len(a)))
            k = 0
            for j, i in enumerate(g):
                s, e = bounds[j]
                clips[i] = _fade(a[s:e].astype(np.float32).copy())
                words[i] = [(w, round(max(0.0, t0 - s / KSR), 3), round(max(0.0, t1 - s / KSR), 3))
                            for (w, t0, t1) in wd[k:k + len(toks[j])]]
                k += len(toks[j])
                if j + 1 < len(g):
                    gaps[i] = max(0.0, (bounds[j + 1][0] - e) / KSR)
        for i in g:
            mood = MOODS.get(moods[i] or "neutral", MOODS["neutral"])
            if mood[1] and clips[i] is not None:
                clips[i] = (clips[i] * 10 ** (mood[1] / 20)).astype(np.float32)
        last = g[-1]
        gaps[last] = _fallback_pause(texts[last]) + float(pause.get(_mark(texts[last]), 0.0)) + \
            MOODS.get(moods[last] or "neutral", MOODS["neutral"])[2]
    return clips, gaps, words
