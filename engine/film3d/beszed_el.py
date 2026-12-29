"""beszed_el.py : the channel voice since 2026-12-29 (owner's pick "A4" = ElevenLabs "Grandpa Spuds Oxley", voice_id NOpBlnGInO9m6vDvFkFC, eleven_v4).

  python3 beszed_el.py raw NAME TAKE.mp3 WORK      a NEW film: the take, cut into lines -> WORK/voice.pkl, then `gyart.py NAME hang` makes the lengths
  python3 beszed_el.py fit NAME TAKE.mp3 OUT.pkl [KEY]   a film that is already drawn: the take is laid on its timeline (cut.STARTS); KEY = varolista item with the lines

The whole film is read in ONE take (all lines joined with a space, one variation, about half a credit a letter; again only if it is faulty).
fit: the pauses are shortened, then a tight line is made quicker, as little as possible, with the others at most .10 behind it; a line may begin up to LATE s after its picture, never before it."""
import json
import os
import pickle
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
SR = 24000; LATE = .55; GAP = .10; VOICE = "elevenlabs NOpBlnGInO9m6vDvFkFC"


def load(p):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)


def lines(a, T):
    """one take -> [(sound, words)] a line; words the aligner does not know borrow the sound of a word it knows"""
    from anim import align
    align._aligner(); like = {"pawnbroker": "pawn broker", "unties": "on ties"}; toks = " ".join(T).split(); ask = []
    for t in toks:
        p = align._parts(t); p = [q for x in p for q in like.get(x, x).split()]; bad = [x for x in p if x not in align._DICT]
        if bad:
            raise SystemExit("ismeretlen szo az igazitonak: %s (vedd fel a like listaba)" % bad)
        ask.append("-".join(p))
    W = align.words(a, SR, " ".join(ask)); out, j = [], 0
    for t in T:
        n = len(t.split()); ws = [(w, x[1], x[2]) for w, x in zip(t.split(), W[j:j + n])]; lo = W[j - 1][2] if j else 0.0; j += n; hi = W[j][1] if j < len(W) else len(a) / SR
        # the cut is at the quietest place between the lines
        def quiet(x, y):
            x, y = max(0, x - .06), min(len(a) / SR, y + .06); k = int(.02 * SR); q = np.arange(int(x * SR), max(int(x * SR) + 1, int(y * SR) - k), k // 2); return (q[int(np.argmin([np.square(a[i:i + k]).mean() for i in q]))] + k // 2) / SR
        s = quiet(lo, ws[0][1]) if len(out) else 0.0; e = quiet(ws[-1][2], hi) if j < len(W) else len(a) / SR; out.append((a[int(s * SR):int(e * SR)], [(w, max(0, x - s), y - s) for w, x, y in ws]))
    return out


def speed(a, words, v):
    if v <= 1.004:
        return a, words
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", "rubberband=tempo=%.4f:formant=preserved:pitchq=quality:window=short" % v, "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], input=np.asarray(a, np.float32).tobytes(), capture_output=True, check=True)
    y = np.frombuffer(p.stdout, np.float32).astype(float); return y, [(w, s / v, e / v) for w, s, e in words]


def fit(L, S, end, tight=None):
    """-> sound and words of every line, beginning at S (silence in front where a line is late); tight(i) = line i with shorter pauses"""
    D = [len(a) / SR for a, _ in L]; n = len(L)

    def lay(base):
        t, at, v = 0.0, [], []
        for i, (d, s) in enumerate(zip(D, S)):
            b = max(s, t); room = (S[i + 1] + LATE - GAP if i + 1 < n else end) - b; at.append(b); v.append(max(base, d / room)); t = b + d / v[-1] + GAP
        return at, v
    base = 1.0
    while base < 1.4 and max(lay(base)[1]) > base + .10:                       # a line may be at most .10 quicker than the others
        base += .005
    at, v = lay(base); A, W = [], []
    if tight and max(v) > 1.05:
        return fit([tight(i) if f > base + .03 or f > 1.05 else l for i, (l, f) in enumerate(zip(L, v))], S, end)
    for (a, w), b, s, f in zip(L, at, S, v):
        a, w = speed(a, w, f); q = b - s; A.append(np.concatenate([np.zeros(int(round(q * SR))), a]).astype(np.float32)); W.append([(x, y + q, z + q) for x, y, z in w])
    print("tempo %s, legnagyobb keses %.2f mp, vege %.2f / %.2f" % (" ".join("%.2f" % f for f in v), max(b - s for b, s in zip(at, S)), S[-1] + len(A[-1]) / SR, end)); return A, W


if __name__ == "__main__":
    how, name, take, out = sys.argv[1:5]
    if how == "raw":
        T = [l["say"] for l in json.load(open(os.path.join(HERE, "films", name + ".json"), encoding="utf8"))["lines"]]; L = lines(load(take), T); os.makedirs(out, exist_ok=True)
        pickle.dump(dict(a=[a for a, _ in L], words=[w for _, w in L], gaps=[0.0] * len(T), T=T, voice=VOICE), open(os.path.join(out, "voice.pkl"), "wb"))
    else:
        os.environ["FILM"] = name; import cut; import beszed
        T = [l["say"] for l in (json.load(open(os.path.join(ROOT, "varolista", sys.argv[5] + ".json"), encoding="utf8"))["script"] if len(sys.argv) > 5 else json.load(open(os.path.join(HERE, "films", name + ".json"), encoding="utf8")))["lines"]]
        R = lines(load(take), T); L = [beszed.tidy(a, w, t) for (a, w), t in zip(R, T)]

        def tight(i, P=dict(beszed.PAUSE)):
            beszed.PAUSE = {k: x * .5 for k, x in P.items()}; q = beszed.tidy(*R[i], T[i]); beszed.PAUSE = P; return q
        A, W = fit(L, list(cut.STARTS), cut.END - .30, tight); pickle.dump(dict(a=A, words=W, T=T, voice=VOICE), open(out, "wb"))
        for a, w, s, t in zip(A, W, cut.STARTS, T):
            print("  %5.2f  %.2f-%.2f  %s" % (s, s + w[0][1], s + len(a) / SR, t))
