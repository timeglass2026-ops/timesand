"""Voice lines -> cut list: word times (pocketsphinx forced alignment), shot lengths, a mouth curve for every frame.
python3 -m mese.timing HANG_DIR out.json"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

LINES = {"01": "This man bought my evenings. A thousand dollars each.", "02": "So I sold him one.", "03": "Then a birthday.", "04": "Then a whole summer.",
         "05": "I bought a mansion. Nobody was in it.", "06": "So I ran back. I'll pay anything... for one evening!", "07": "Sir... I only buy.",
         "08": "But I had hidden one.", "09": "My last evening.", "10": "And I'm spending it on you, kid."}
# line -> shots; a line with two shots is cut before the word with this index
CUT = [("01", ["01", "02"], 5), ("02", ["03"], None), ("03", ["04"], None), ("04", ["05"], None), ("05", ["06", "07"], 4), ("06", ["08", "09"], 4),
       ("07", ["10"], None), ("08", ["11"], None), ("09", ["12"], None), ("10", ["13"], None)]
LEAD = {"01": 0.35, "03": 0.15, "04": 0.15, "05": 0.25, "07": 0.45, "08": 0.35, "09": 0.15, "10": 0.35}      # picture before the voice
TAIL = {"01": 0.05, "02": 0.15, "03": 0.45, "04": 0.55, "05": 0.35, "06": 0.25, "07": 0.55, "08": 0.35, "09": 0.30, "10": 2.6}
SPEAKS = {"09": "06", "10": "07", "13": "10"}                 # shots where the speaker's mouth is seen
FPS = 24


def words(path, text):
    from pocketsphinx import Decoder
    x, sr = sf.read(path); y = resample_poly(x, 1, sr // 16000); pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()
    w = [re.sub(r"[^a-z']", "", q.lower()) for q in text.split()]
    d = Decoder(samprate=16000, bestpath=False); d.set_align_text(" ".join(w)); d.start_utt(); d.process_raw(pcm, full_utt=True); d.end_utt()
    seg = [(s.word, s.start_frame / 100, (s.end_frame + 1) / 100) for s in d.seg() if not s.word.startswith("<") and not s.word.startswith("[")]
    assert len(seg) == len(w), (seg, w)
    return [(t, round(a, 3), round(b, 3)) for t, (_, a, b) in zip(text.split(), seg)], x, sr


def mouth(x, sr, t):
    """(open, round) at second t from loudness and brightness"""
    i = int(t * sr); s = x[max(0, i - 700):max(0, i + 700)]
    if len(s) < 400:
        return 0.0, 0.0
    e = float(np.sqrt((s ** 2).mean())); o = min(1.0, max(0.0, (e - 0.02) / 0.20)) ** 0.7
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))); f = np.fft.rfftfreq(len(s), 1 / sr); c = float((sp * f).sum() / max(1e-9, sp.sum()))
    return o, o * 0.8 * float(np.clip((750 - c) / 450, 0, 1))


def main(d, out):
    t = 0.0; shots, caps, voice = {}, [], []; order = []; data = {}
    for line, ss_, cut in CUT:
        w, x, sr = words(os.path.join(d, line + ".wav"), LINES[line]); data[line] = (x, sr); L = len(x) / sr
        t0 = t; tv = t0 + LEAD.get(line, 0.0); end = tv + L - 0.18 + TAIL.get(line, 0.1); voice.append((line, round(tv, 3)))
        caps += [(q, round(tv + a, 3), round(tv + b, 3), line) for q, a, b in w]
        marks = [t0] + ([tv + w[cut][1] - 0.12] if cut else []) + [end]
        marks = [round(m * FPS) / FPS for m in marks]
        for s, a, b in zip(ss_, marks, marks[1:]):
            shots[s] = dict(start=a, dur=round(b - a, 5), n=round((b - a) * FPS)); order.append(s)
            if s in SPEAKS:
                m = [mouth(x, sr, a + k / FPS - tv) for k in range(shots[s]["n"] + 1)]
                shots[s]["mouth"] = [(round(p, 3), round(q, 3)) for p, q in m]
        t = marks[-1]
    json.dump(dict(shots=shots, order=order, words=caps, voice=voice, total=t, **shots), open(out, "w"))
    print("total", round(t, 2), {k: round(v["dur"], 2) for k, v in shots.items()}); print([(a, b) for a, b, *_ in caps])


if __name__ == "__main__":
    main(*sys.argv[1:3])
