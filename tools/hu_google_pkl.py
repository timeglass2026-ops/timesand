"""Google line mp3s (tools/hu_google_lines.py) -> the film's voice.pkl for hang.py: silence trimmed, a line longer than
its window sped up (atempo, max 1.3x), light warm EQ, word times spread over the spoken part by letters.
usage: FILM=street python tools/hu_google_pkl.py STORY.json MP3DIR OUT.voice.pkl"""
import os, sys, pickle, subprocess
import numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "engine"), os.path.join(os.path.dirname(__file__), "..", "engine", "film3d")]
import cut, hu as H
story, d, out = sys.argv[1:4]
s, hu = H.story_hu(story)
name = os.path.basename(story)[:-5]
texts = [x if isinstance(x, str) else x.get("say", "") for x in hu["lines"]]
starts = list(cut.STARTS)[:len(texts)]
wins = [(starts[i + 1] if i + 1 < len(starts) else cut.END - .45) - starts[i] - .12 for i in range(len(texts))]
SR = H.KSR
def dec(path, af):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                        capture_output=True, check=True).stdout, np.float32).copy()
clips, words, rep = [], [], []
for i, t in enumerate(texts):
    p = os.path.join(d, f"{name}__{i}.mp3")
    y = dec(p, "anull")
    e = np.abs(y) > 0.02 * np.abs(y).max()
    a, b = np.argmax(e), len(e) - np.argmax(e[::-1])
    a, b = max(0, a - int(.05 * SR)), min(len(y), b + int(.12 * SR))
    y = y[a:b]
    # pauses inside the line (between sentences) cut to 0.22 s first: Enceladus pauses long, the film windows are tight
    fr = int(.01 * SR); en = np.array([np.abs(y[k:k + fr]).max() for k in range(0, len(y), fr)]) < 0.02 * np.abs(y).max()
    keep, run = [], 0
    for k, q in enumerate(en):
        run = run + 1 if q else 0
        if run <= 22:
            keep.append(y[k * fr:(k + 1) * fr])
    y = np.concatenate(keep)
    tmp = p + ".trim.wav"
    import soundfile as sf; sf.write(tmp, y, SR)
    p, a, b = tmp, 0, len(y)
    L = (b - a) / SR
    f = min(float(os.environ.get("MAXF", "1.25")), L / wins[i] * 1.01) if L > wins[i] else 1.0
    af = f"atrim=start={a / SR:.3f}:end={b / SR:.3f},asetpts=N/SR/TB,atempo={f:.3f},highpass=f=60,equalizer=f=140:t=q:w=1:g=2,equalizer=f=6500:t=q:w=1:g=-2"
    x = dec(p, af)
    n = int(.012 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    x = (x / max(1e-6, np.abs(x).max()) * 0.7).astype(np.float32)
    ws = t.split(); tot = sum(len(w) for w in ws) + .0; t0 = .05 / f; span = len(x) / SR - (.05 + .12) / f; pos = t0; wl = []
    for w in ws:
        dd = span * len(w) / tot; wl.append((w, round(pos, 3), round(pos + dd, 3))); pos += dd
    clips.append(x); words.append(wl)
    rep.append("%d. %.2f s / %.2f s x%.2f%s  %s" % (i + 1, L, wins[i], f, "  TÚL HOSSZÚ" if L / f > wins[i] + .05 else "", t))
pickle.dump({"a": clips, "words": words, "lang": "hu", "texts": texts, "voice": os.environ.get("VOICE", "google chirp3-hd Enceladus")}, open(out, "wb"))
print("\n".join(rep))
