"""beszed.py : Grandpa's voice for a film from data (films/NAME.json) -> WORK/voice24.pkl (the sound of every line, its words with their times, the text)

  python3 gyart.py NAME hang         calls this one with the right Python;  by hand:  VOICEPY beszed.py NAME WORK

The channel voice since 2026-12-29 is the ElevenLabs take cut by beszed_el.py (WORK/voice.pkl); REGIHANG=1 = the old free voice (engine/anim/voice.py, preset "oldmoney"). Then the dead air is cut: silence before and after a line goes, a pause
inside it is shortened to .34 s after a sentence, .20 after a comma, .12 elsewhere, and the whole is played a little faster (1.00-1.10) only when needed."""
import glob
import json
import os
import pickle
import subprocess
import sys

import numpy as np

SR = 24000; HERE = os.path.dirname(os.path.abspath(__file__)); PAUSE = {".": .34, "?": .36, "!": .30, ",": .20, ":": .28, ";": .26}; MAXV = 1.10


def speech(a, gap=.08):
    """[[start, end]] seconds in which somebody is heard"""
    w = int(.02 * SR); e = np.array([np.sqrt((a[j:j + w] ** 2).mean()) for j in range(0, max(1, len(a) - w), w)]); on = e > .035 * e.max(); s, st = [], None
    for j, x in enumerate(list(on) + [False]):
        if x and st is None:
            st = j
        if not x and st is not None:
            if s and (st - s[-1][1]) * .02 < gap:
                s[-1][1] = j
            else:
                s.append([st, j])
            st = None
    s = [p for p in s if (p[1] - p[0]) * .02 >= .06] or [[0, len(on)]]; return [[p * .02, q * .02] for p, q in s]


def tidy(a, words, text):
    """the line without dead air -> sound, words"""
    a = np.asarray(a, float); parts = speech(a); out, at, t = [], [], 0.0; T = text.split(); words = [(w[0], float(w[1]), float(w[2])) for w in words]
    for i, (x, y) in enumerate(parts):
        last = i + 1 == len(parts); x0, y0 = max(0, x - .03), min(len(a) / SR, y + (.10 if last else .05))
        if out:
            x0 = max(x0, at[-1][1])
        q = a[int(x0 * SR):int(y0 * SR)].copy(); f, g = int(.010 * SR), int(.04 * SR); q[:f] *= np.linspace(0, 1, f); q[-g:] *= np.linspace(1, 0, g); at.append((x0, y0, t)); out.append(q); t += len(q) / SR
        if not last:
            said = [w for w in words if (w[1] + w[2]) / 2 < (y + parts[i + 1][0]) / 2]; end = T[len(said) - 1][-1] if said and len(words) == len(T) else ""; want = PAUSE.get(end, .12); p = max(0, min(parts[i + 1][0] - y, want) - .08); out.append(np.zeros(int(p * SR))); t += int(p * SR) / SR

    def new(s):
        for x0, y0, t0 in reversed(at):
            if s >= x0:
                return t0 + min(s, y0) - x0
        return 0.0
    return np.concatenate(out), [(w, new(x), max(new(x) + .06, new(y))) for w, x, y in words]


def faster(a, words, v):
    if v <= 1.004:
        return a, words
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", "atempo=%.4f" % v, "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], input=a.astype(np.float32).tobytes(), capture_output=True, check=True); return np.frombuffer(p.stdout, np.float32).astype(float), [(w, x / v, y / v) for w, x, y in words]


def speak(T, cache):
    """the channel voice says the lines (about 25 s a line on 4 cores, needs 9 GB of memory: no Blender beside it)"""
    sys.path[:0] = [os.environ.get("ANIM", os.path.join(HERE, ".."))]; from anim import voice, voice_qwen
    snap = glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--Qwen--Qwen3-TTS-12Hz-1.7B-Base/snapshots/*"))
    if snap and not os.environ.get("QWEN_TTS_DIR"):
        voice_qwen.model_path = lambda p: snap[0]
    r = voice.lines(T, moods=[None] * len(T), cache=cache); return dict(a=list(r), words=r.words, gaps=r.gaps, T=T)


def make(film, work, target=None):
    T = [l["say"] for l in film["lines"]]; raw = os.path.join(work, "voice.pkl"); v = pickle.load(open(raw, "rb")) if os.path.exists(raw) else None
    if (not v or v["T"] != T) and os.environ.get("REGIHANG") != "1":
        raise SystemExit("nincs felvetel ehhez a szoveghez: python3 beszed_el.py raw %s FELVETEL.mp3 %s   (a regi, ingyenes hang: REGIHANG=1)" % (film["name"], work))
    if not v or v["T"] != T:
        os.makedirs(os.path.join(work, "v"), exist_ok=True); v = speak(T, os.path.join(work, "v")); pickle.dump(v, open(raw, "wb"))
    L = [tidy(a, w, t) for a, w, t in zip(v["a"], v["words"], T)]; total = sum(len(a) for a, _ in L) / SR; room = target or film.get("voice_max", 21.0); f = min(MAXV, max(1.0, film.get("tempo", total / room)))
    L = [faster(a, w, f) for a, w in L]; pickle.dump(dict(a=[a for a, _ in L], words=[w for _, w in L], T=T), open(os.path.join(work, "voice24.pkl"), "wb"))
    print("hang: %d mondat, %.1f mp nyersen, %.1f mp szunetek nelkul, tempo %.2f" % (len(T), sum(len(a) for a in v["a"]) / SR, total, f)); [print("  %d  %.2f mp  %s" % (i, len(a) / SR, t)) for i, ((a, _), t) in enumerate(zip(L, T))]
    return [len(a) / SR for a, _ in L]


if __name__ == "__main__":
    make(json.load(open(os.path.join(HERE, "films", sys.argv[1] + ".json"), encoding="utf8")), sys.argv[2])
