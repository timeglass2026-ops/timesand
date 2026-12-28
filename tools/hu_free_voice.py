"""Ingyenes magyar nagypapahang (owner pick 12-28 "3-as C, kicsit gyorsabban"): Piper hu_HU-imre (MIT, CC0 data)
-> OpenVoice V2 tone converter (MIT) to timbre no. 3 of the 12-23 lifelike menu (tau .5) -> pitch .94 + warm EQ/room.
Sandbox-only (needs /tmp/ov OpenVoice clone, /tmp/ovck checkpoint, /tmp/ovt/ref3.wav + piper.wav).
usage: FILM=street python tools/hu_free_voice.py STORY.json OUT.voice.pkl"""
import os, sys, types, pickle, subprocess, tempfile
import numpy as np, soundfile as sf
sys.path[:0] = ["/tmp/ov", os.path.join(os.path.dirname(__file__), "..", "engine"),
                os.path.join(os.path.dirname(__file__), "..", "engine", "film3d")]
for m in ("openvoice.text", "openvoice.text.cleaners"):
    mod = types.ModuleType(m); mod.text_to_sequence = None; mod.cleaned_text_to_sequence = None; sys.modules[m] = mod
from openvoice.api import ToneColorConverter
from anim import voice as V
import cut, hu as H

V.PRESETS["ingyenes_hu"] = dict(V.PRESETS["nagyapa_hu"], speed=1.0, deep=1.0, noise=0.75, noise_w=0.95, sentence_gap=0.25)
WARM = ("rubberband=pitch=0.94:formant=preserved,highpass=f=60,equalizer=f=140:t=q:w=1:g=3,"
        "equalizer=f=3200:t=q:w=1.5:g=-3,equalizer=f=7000:t=q:w=1:g=-4,"
        "acompressor=threshold=-20dB:ratio=2.5:attack=15:release=200,aecho=0.8:0.85:28|47:0.12|0.07,aresample=24000")
story, out = sys.argv[1], sys.argv[2]
s, hu = H.story_hu(story)
texts = [x if isinstance(x, str) else x.get("say", "") for x in hu["lines"]]
starts = list(cut.STARTS)[:len(texts)]
wins = [(starts[i + 1] if i + 1 < len(starts) else cut.END - .45) - starts[i] - .12 for i in range(len(texts))]
tc = ToneColorConverter("/tmp/ovck/converter/config.json", device="cpu", enable_watermark=False)
tc.load_ckpt("/tmp/ovck/converter/checkpoint.pth")
s_se = tc.extract_se(["/tmp/ovt/piper.wav"]); t_se = tc.extract_se(["/tmp/ovt/ref3.wav"])
clips, words, rep = [], [], []
td = tempfile.mkdtemp()
for i, t in enumerate(texts):
    speed = 1.0
    for _ in range(4):
        got = V.lines([t], preset="ingyenes_hu", speed=speed)
        a, w = np.asarray(got[0], np.float32), got.words[0]
        L = len(a) / H.KSR
        if L <= wins[i] or speed >= 1.3:
            break
        speed = min(1.3, speed * L / wins[i] * 1.02)
    p0, p1, p2 = [os.path.join(td, "%d%s.wav" % (i, k)) for k in "abc"]
    sf.write(p0, a, H.KSR)
    tc.convert(p0, s_se, t_se, output_path=p1, tau=0.5)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p1, "-af", WARM, "-ac", "1", p2], check=True)
    y, _ = sf.read(p2, dtype="float32")
    y = y[:len(a)] if len(y) >= len(a) else np.pad(y, (0, len(a) - len(y)))
    n = min(len(y), int(.012 * H.KSR)); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
    y = (y / max(1e-6, np.abs(y).max()) * 0.7).astype(np.float32)
    clips.append(y); words.append([(wd, float(t0), float(t1)) for wd, t0, t1 in w])
    rep.append("%d. %.2f s / %.2f s x%.2f%s  %s" % (i + 1, L, wins[i], speed, "  TÚL HOSSZÚ" if L > wins[i] + .05 else "", t))
pickle.dump({"a": clips, "words": words, "lang": "hu", "texts": texts,
             "voice": "ingyenes: piper imre + openvoice ref3 tau .5 + pitch .94"}, open(out, "wb"))
print("\n".join(rep))
