"""Lifelike Grandpa voice check (anim/voice_qwen.py, owner pick 2026-12-23 "2es" = "Old money úr").
Run: python3 tesztek/elethu_hang_teszt.py            (logic only, no model needed)
     QWEN_TTS_DIR=<folder with Qwen3-TTS-12Hz-1.7B-Base/> python3 tesztek/elethu_hang_teszt.py   (+ real speech)

  1. the channel voice is the lifelike preset, its reference clip (the menu sample the owner picked) is in the repo,
  2. utterances: a sentence running across shots is ONE utterance, empty shots are skipped, sentences split,
  3. cutting an utterance between two shots lands in the pause, never inside a word; a silent take scores as bad,
  4. with the model: one clip per spoken shot, None for a silent one, word times inside each clip, natural gaps,
     a deep voice (median pitch well under 150 Hz), the chain keeps the timing; the old voice is the fallback.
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


def main():
    from anim import voice as V
    from anim import voice_qwen as Q

    # 1. the pick
    p = V.preset(None)
    check(V.DEFAULT == "oldmoney" and p.get("engine") == "qwen", "a csatorna hangja az élethű 2-es (oldmoney)")
    ref = os.path.join(os.path.dirname(os.path.abspath(V.__file__)), p["ref"])
    import soundfile as sf
    x, sr = sf.read(ref, dtype="float32")
    check(sr == 24000 and 12.0 < len(x) / sr < 15.0, "a választott menüminta a repóban (%.1f mp)" % (len(x) / sr))
    check(p.get("fallback") in V.PRESETS and V.PRESETS[p["fallback"]].get("engine") is None,
          "tartalék: a régi Kokoro-hang (%s)" % p.get("fallback"))

    # 2. utterances
    u = Q.utterances(["Forty years later,", "I own that bar now.", "", "Broke. Alone.", "What if?"])
    check(u == [[0, 1], [3], [4]], "mondat két snitten át = egy megszólalás, üres snitt kimarad: %s" % u)
    check(Q.utterances(["Wait...", "Nothing."]) == [[0], [1]], "a három pont lezárja a mondatot")
    check(Q.max_frames(["One hour a night is fifteen days a year."]) < 400, "a hossz korlátja észszerű")

    # 3. cutting + checks on synthetic sound: two 'words' with a 0.4 s pause
    k = Q.KSR
    t = np.arange(int(0.6 * k)) / k
    word = (0.3 * np.sin(2 * np.pi * 110 * t)).astype(np.float32)
    a = np.concatenate([word, np.zeros(int(0.4 * k), np.float32), word])
    wd = [("A", 0.0, 0.6), ("B", 1.0, 1.6)]
    e, s = Q._cuts(a, wd, 1)
    check(0.6 * k <= e <= s <= 1.0 * k, "a vágás a szünetbe esik (%.2f-%.2f mp)" % (e / k, s / k))
    check(Q.check(np.zeros(k, np.float32), "Hello there.") >= 9, "a néma felvétel rossznak számít")

    # 4. real speech
    if not (Q.available() and os.path.isdir(Q.model_path(p))):
        print("KIHAGYVA: nincs élethű hangmodell (QWEN_TTS_DIR + torch + qwen-tts)")
        return
    texts = ["Put the phone down, kid.", "Forty years later,", "I own that bar now.", "",
             "One hour a night is fifteen days a year."]
    got = V.lines(texts)
    check(len(got) == len(texts) and got[3] is None and all(got[i] is not None for i in (0, 1, 2, 4)),
          "egy klip minden beszélt snitthez, a néma snitt None")
    check(all(0.0 <= g < 1.5 for g in got.gaps), "természetes szünetek: %s" % [round(g, 2) for g in got.gaps])
    ok = True
    for i in (0, 1, 2, 4):
        L = len(got[i]) / V.KSR
        w = got.words[i]
        ok = ok and len(w) == len(texts[i].split()) and all(0 <= a0 <= a1 <= L + 0.01 for _, a0, a1 in w)
    check(ok, "szóidők a klipeken belül (feliratokhoz)")
    import parselmouth
    tr = V.track(texts, lead=0.0)
    f0 = parselmouth.Sound(tr.astype(np.float64), sampling_frequency=V.KSR).to_pitch_ac(
        time_step=0.01, pitch_floor=60, pitch_ceiling=400).selected_array["frequency"]
    med = float(np.median(f0[f0 > 0]))
    check(70 < med < 150, "mély férfihang (medián %.0f Hz)" % med)
    y = V.chain(tr)
    check(abs(len(y) / V.OUT_SR - len(tr) / V.KSR) < 0.02 and np.isfinite(y).all() and np.abs(y).max() < 0.99,
          "a lánc megtartja az időzítést, nincs torzítás")


if __name__ == "__main__":
    main()
    if FAIL:
        print("\n%d HIBA" % len(FAIL))
        sys.exit(1)
    print("\nMinden rendben.")
