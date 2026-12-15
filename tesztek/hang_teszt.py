"""Grandpa voice check (anim/voice.py). Run: KOKORO_DIR=<dir with kokoro-v1.0.onnx + voices-v1.0.bin> python3 tesztek/hang_teszt.py

Checks that the narration FLOWS (owner 2026-12-14: "akadozik", "robotszerű"):
  1. the patched model (pitch/tempo controls) gives the original model's audio bit for bit at its defaults,
  2. lines(): one clip per spoken line, None for silent shots, natural gaps (no dead air), word times inside clips,
  3. pause_after() returns the measured gap, the preset really lowers the pitch,
  4. chain(): same timing as its input (no shifted voice under the picture), no clipping, no NaN.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))

FAIL = []


def check(ok, msg):
    print(("OK   " if ok else "HIBA ") + msg)
    if not ok:
        FAIL.append(msg)


def f0_median(a, sr):
    """median pitch (Hz) by autocorrelation on voiced 40 ms frames"""
    n, hop = int(0.04 * sr), int(0.01 * sr)
    lo, hi = int(sr / 250), int(sr / 55)
    out = []
    peak = np.abs(a).max() + 1e-9
    for i in range(0, len(a) - n, hop):
        x = a[i:i + n].astype(np.float64)
        if np.sqrt(np.mean(x ** 2)) < 0.05 * peak:
            continue
        x = x - x.mean()
        r = np.correlate(x, x, "full")[n - 1:]
        if r[0] <= 0:
            continue
        k = lo + int(np.argmax(r[lo:hi]))
        if r[k] / r[0] > 0.5:
            out.append(sr / k)
    return float(np.median(out)) if out else 0.0


def main():
    d = os.environ.get("KOKORO_DIR") or os.path.join(HERE, "..", "engine")
    if not os.path.exists(os.path.join(d, "kokoro-v1.0.onnx")):
        print("KIHAGYVA: nincs Kokoro modell (KOKORO_DIR)")
        return 0
    from anim import voice as V
    import onnxruntime as rt

    e = V._engine()
    check(e.patched, "a hangmodell kiegészítve (hangmagasság + tempó a modellen belül)")
    # 1. defaults = original
    if e.patched:
        so = rt.SessionOptions(); so.log_severity_level = 3
        orig = rt.InferenceSession(os.path.join(d, "kokoro-v1.0.onnx"), so, providers=["CPUExecutionProvider"])
        toks = e.k.tokenizer.tokenize(e.k.tokenizer.phonemize("Put the phone down, kid.", "en-us"))
        st = e.k.voices["am_onyx"][len(toks) - 1].astype(np.float32)
        feed = {"tokens": np.array([[0, *toks, 0]], np.int64), "style": st, "speed": np.array([1.0], np.float32)}
        a0 = orig.run(None, feed)[0].ravel()
        a1 = e.sess.run(None, feed)[0].ravel()
        check(len(a0) == len(a1) and float(np.abs(a0 - a1).max()) == 0.0, "alapértéken bitre azonos az eredeti modellel")
    # 2. lines()
    texts = ["Put the phone down, kid.", "", "Nineteen seventy-six. Twenty-five years old. Broke.",
             "Forty years later...", "I own that bar now."]
    got = V.lines(texts, preset="boss")
    check(got[1] is None and all(got[i] is not None and len(got[i]) > 0.4 * V.KSR for i in (0, 2, 3, 4)),
          "minden kimondott sorhoz egy klip, a néma snitthez semmi")
    gaps = [got.gaps[i] for i in (0, 2, 3)]
    check(all(0.05 <= g <= 1.0 for g in gaps), "természetes szünetek a sorok között: %s s" % [round(g, 2) for g in gaps])
    tr0 = V.track(texts, preset="boss", lead=0.0)
    env = np.sqrt(np.convolve(tr0.astype(np.float64) ** 2, np.ones(240) / 240, "same"))
    quiet = env < env.max() * 0.01
    def silence_after(i):                      # the longest silence the listener hears around the end of line i
        t0 = sum(len(got[j]) + int(got.gaps[j] * V.KSR) for j in range(i) if got[j] is not None) + len(got[i])
        lo, hi = max(0, t0 - int(0.3 * V.KSR)), min(len(quiet), t0 + int((got.gaps[i] + 0.3) * V.KSR))
        best = cur = 0
        for q in quiet[lo:hi]:
            cur = cur + 1 if q else 0
            best = max(best, cur)
        return best / V.KSR
    s2, s3 = silence_after(2), silence_after(3)
    check(s3 > s2, "a '...' után hosszabb a csend (%.2f s), mint a pont után (%.2f s)" % (s3, s2))
    ok_words = True
    for c, w in zip(got, got.words):
        if c is None:
            continue
        L = len(c) / V.KSR
        ok_words &= bool(w) and all(0 <= a <= b <= L + 0.05 for _, a, b in w) and all(
            w[i][1] <= w[i + 1][1] for i in range(len(w) - 1))
    check(ok_words, "szóidők a klipeken belül, sorrendben (szavanként szinkron felirathoz)")
    # 3. pause_after + pitch
    check(abs(V.pause_after(texts[0]) - got.gaps[0]) < 1e-6, "pause_after() a mért szünetet adja")
    lew = V.lines(["Nineteen seventy-six. Twenty-five years old. Broke."], preset="lewis")[0]
    fb, fl = f0_median(got[2], V.KSR), f0_median(lew, V.KSR)
    check(60 < fb < 95, "a boss hang mély: %.0f Hz (régi brit hang: %.0f Hz)" % (fb, fl))
    # 4. chain timing
    tr = V.track(texts, preset="boss")
    y = V.chain(tr, "boss")
    check(abs(len(y) - round(len(tr) * V.OUT_SR / V.KSR)) <= 1, "a lánc nem változtat a hosszon")
    check(bool(np.all(np.isfinite(y))) and float(np.abs(y).max()) < 0.96, "nincs NaN, nincs túlvezérlés (csúcs %.2f)"
          % float(np.abs(y).max()))
    on_in = np.argmax(np.abs(tr) > 0.02 * np.abs(tr).max()) / V.KSR
    on_out = np.argmax(np.abs(y) > 0.02 * np.abs(y).max()) / V.OUT_SR
    check(abs(on_in - on_out) < 0.015, "a hang nem csúszik el a képhez képest (%.1f ms)" % (1000 * (on_out - on_in)))
    print("\n%d hiba" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
