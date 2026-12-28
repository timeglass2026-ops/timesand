"""film3d.ellenor: looks for the faults a viewer would see.

python ellenor.py klip  s22.mp4 ...                 rendered shots: blinking light, frozen or doubled pictures, black pictures
python ellenor.py film  film.mp4 [FILM]             the finished film: length, 60 pictures/s, size, loudness, silence, words on time
Prints one line per fault ("HIBA") or "OK"; the exit code is the number of faults."""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def small(path, w=54, h=96):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=%d:%d:flags=area" % (w, h), "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE); b = p.stdout.read(); return np.frombuffer(b, np.uint8).reshape(-1, h, w).astype(np.float32)


def blinks(v, k=6, limit=3.0, share=.72):
    """light that jumps and comes back within a few pictures: nearly every point of a field (6 x 4 of them) gets brighter or darker together,
    which a thing that flies past does not do; (picture, field, how much)"""
    n = len(v); H, W = v.shape[1:]; f = v[:, :H // k * k, :W // 4 * 4].reshape(n, k, H // k, 4, W // 4).transpose(0, 1, 3, 2, 4).reshape(n, k * 4, -1); out = []
    for i in range(1, n - 3):
        for g in (1, 2):                                                     # one or two pictures that do not fit between their neighbours
            a, b, c = f[i - 1], f[i + g], f[i:i + g].mean(0); d = c - (a + b) / 2; still = np.abs(a - b) < np.abs(d) * .6; up = ((d > limit * .5) & still).mean(1); lo = ((d < -limit * .5) & still).mean(1); m = np.abs(np.median(d, 1)); q = np.where((np.maximum(up, lo) > share) & (m > limit), m, 0); j = int(q.argmax())
            if q[j] > 0:
                out.append((i, j, round(float(np.median(d[j])), 1)))
    return out


def clip(path):
    v = small(path); n = len(v); bad = []; d = np.abs(np.diff(v, axis=0)).mean((1, 2)); m = v.mean((1, 2)); b = blinks(v)
    if b:
        bad.append("villogas: " + ", ".join("%d. kep %+.1f" % (i, x) for i, _, x in b[:6]))
    same = [i + 1 for i in range(len(d)) if d[i] < .010]
    if len(same) > max(2, n * .03):
        bad.append("alló vagy dupla képek: %d db, az elso a(z) %d." % (len(same), same[0]))
    if (m < 6).any():
        bad.append("fekete kep: %d." % int(np.argmax(m < 6)))
    j = [i + 1 for i in range(len(d)) if d[i] > 14 and d[i] > 5 * np.median(d)]
    if j:
        bad.append("ugras a képben: %s" % j[:6])
    if m.mean() < 22:
        bad.append("nagyon sotet: %.0f" % m.mean())
    return bad, dict(n=n, light=round(float(m.mean()), 1), move=round(float(np.median(d)), 2))


def film(path, name=None):
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path], capture_output=True, text=True).stdout); s = {x["codec_type"]: x for x in q["streams"]}; bad = []; T = float(q["format"]["duration"]); v = s["video"]
    if T > 24.3:
        bad.append("hosszu: %.1f mp (legfeljebb 24)" % T)
    if (v["width"], v["height"]) != (1080, 1920) or v["r_frame_rate"] != "60/1":
        bad.append("meret vagy kepszam: %sx%s %s" % (v["width"], v["height"], v["r_frame_rate"]))
    if abs(int(v.get("nb_frames", 0)) - T * 60) > 6:
        bad.append("hianyzo kepek: %s" % v.get("nb_frames"))
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true,silencedetect=n=-48dB:d=0.5", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr; L = float(e.rsplit("I:", 1)[1].split("LUFS")[0]); pk = float(e.rsplit("Peak:", 1)[1].split("dBFS")[0]); q_ = [float(x.split(":")[1].split()[0]) for x in e.splitlines() if "silence_start" in x]
    if not -16.5 < L < -12.5:
        bad.append("hangero: %.1f LUFS (jo: -14 korul)" % L)
    if pk > -.3:
        bad.append("torzit: csucs %.1f dB" % pk)
    if [x for x in q_ if x < T - .8]:
        bad.append("nema resz: %s" % [round(x, 1) for x in q_])
    if name:
        os.environ["FILM"] = name; sys.path.insert(0, HERE); import cut
        if abs(cut.END - T) > .1:
            bad.append("a vagas %.2f mp, a film %.2f" % (cut.END, T))
        if cut.STARTS[0] > .15:
            bad.append("az elso szo kesik: %.2f" % cut.STARTS[0])
    return bad, dict(T=round(T, 2), LUFS=L, peak=pk)


if __name__ == "__main__":
    n = 0
    if sys.argv[1] == "klip":
        for p in sys.argv[2:]:
            b, i = clip(p); n += len(b); print(os.path.basename(p), i, "OK" if not b else "HIBA: " + " | ".join(b))
    else:
        b, i = film(*sys.argv[2:4]); n = len(b); print(i, "OK" if not b else "HIBA: " + " | ".join(b))
    sys.exit(min(n, 99))
