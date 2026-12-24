"""Puts "The man who sold his evenings" together: shots, camera life, captions, voice and foley.
python3 -m mese.evenings_film CLIPS.json VOICE_DIR OUT.mp4 [test t t ...]
CLIPS.json: {"01": [[file, from second, seconds, speed, zoom from, zoom to], ...], ...}   (60 fps, 1080x1920 files)
            "_camera": {"study": mozgas.json, "02": 14, ...}    shot 02 moves like shot 14 of the studied video"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
import soundfile as sf

from anim import audio as A

from .captions import Captions
from .evenings_den import START, T
from .mozgas import fit, load, move
from .penz import Rain

FPS, W, H = 60, 1080, 1920
ALL = float(T["total"])


def ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)


class Film:
    def __init__(self, clips):
        self.seg, self.cap, self.rain = [], {}, Rain(); self.still = clips.get("_puppets", False)       # puppet shots bring their own camera
        q = clips.get("_camera", {}); M = load(q["study"])["shots"] if q else []; self.cam = {s: fit(M[i], T["shots"][s]["dur"]) for s, i in q.items() if s != "study"}
        for s in T["order"]:
            t = START[s]; end = t + T["shots"][s]["dur"]; q = clips[s]
            for i, (f, a, d, v, z0, z1) in enumerate(q):
                e = end if i == len(q) - 1 else t + d; self.seg.append((t, e, f, a, v, z0, z1, s)); t = e
        self.C = Captions(T["words"], y=.775); y, x = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((x - W / 2) / W, (y - H * .47) / H * 1.25)
        self.vig = (1 - 0.42 * np.clip((r - 0.36) / 0.42, 0, 1) ** 1.5)[..., None]

    def read(self, f, n):
        if f not in self.cap:
            self.cap[f] = [cv2.VideoCapture(f), -1, None]
        c = self.cap[f]; n = max(0, n)
        if n < c[1]:
            c[0].set(cv2.CAP_PROP_POS_FRAMES, n); c[1] = n - 1
        while c[1] < n:
            ok, im = c[0].read()
            if not ok:
                break
            c[1] += 1; c[2] = im
        return c[2]

    def picture(self, t):
        g = next((q for q in self.seg if q[0] <= t < q[1]), self.seg[-1]); t0, e, f, a, v, z0, z1, s = g
        im = self.read(f, int((a + (t - t0) * v) * FPS + .01)); u = (t - t0) / (e - t0); z = z0 + (z1 - z0) * u; life = 0.0 if s in ("11", "13") else 1.0; own = life and self.still
        hit = math.exp(-(t - t0) * 9) if s in ("02", "08", "09") else 0.0                # the picture is knocked when a hard shot lands
        life, vig = (0.0, True) if own else (life, life)
        x = life * (2.2 * math.sin(t * 2.3) + 1.6 * math.sin(t * 5.1 + 1)) + hit * 16 * math.sin(t * 61); y = life * (2.4 * math.sin(t * 1.9 + 2) + 1.3 * math.sin(t * 4.3)) + hit * 13 * math.sin(t * 53 + 1); z = z + 0.008 * life + 0.05 * hit
        if abs(z - 1) > 1e-3 or life or hit > .01:
            M = cv2.getRotationMatrix2D((W / 2, H * .45), life * .12 * math.sin(t * 1.7) + hit * .8 * math.sin(t * 47), z); M[0, 2] += x; M[1, 2] += y; im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        if s in self.cam:
            c, base, k = self.cam[s]; im = move(im, *c(t - START[s]), base=base)
        im = im.astype(np.float32) / 255
        if vig:
            im = im * self.vig; b = cv2.resize(np.clip(im - .62, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA); im = im + .30 * cv2.resize(cv2.GaussianBlur(b, (0, 0), 14), (W, H))
        if s == "02":
            im = self.rain.draw(np.ascontiguousarray(im), t - t0)
        flash = {"02": .18, "05": .5, "12": .45}.get(s, 0) * math.exp(-(t - t0) * 13)
        if flash > .01:
            im = im + flash * np.array([.25, .60, 1.0], np.float32)
        im = np.clip(im * (1 - .85 * ss(ALL - .25, ALL, t)), 0, 1); im = np.ascontiguousarray(im.astype(np.float32)); self.C.draw(im, t)
        return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)


def sound(voices, out):
    tr = np.zeros(int((ALL + .3) * A.SR)); S = START; p = lambda s, d, n, g: A.play(tr, S[s] + d, n, g)
    for a, b, n, g in ((0, S["04"], "clock", .06), (0, S["04"], "fire", .05), (S["04"], S["05"], "fire", .05), (S["05"], S["06"], "waves", .20), (S["06"], S["09"], "wind", .16), (S["07"], S["08"], "clock", .12), (S["09"], S["10"], "wind", .09), (S["09"], S["12"], "clock", .06), (S["11"], ALL, "fire", .10), (S["13"], ALL, "clock", .07)):
        A.bed(tr, a, b, n, g, fade=.12)
    for s, d, n, g in (("01", .0, "whoosh", .22), ("01", 1.9, "step_soft", .12), ("02", 0, "whoosh", .28), ("02", .12, "clink", .20), ("02", .42, "clink", .15), ("02", .7, "clink", .19), ("02", 1.05, "clink", .13), ("02", 1.4, "clink", .16), ("03", .35, "clink", .16), ("03", .9, "sparkle", .10),
                       ("04", .75, "blow", .30), ("04", 1.05, "sparkle", .20), ("05", .0, "sparkle", .14), ("05", .3, "gulls", .10), ("06", .0, "whoosh", .20), ("06", .1, "boom", .16), ("07", .0, "thud", .16), ("08", .0, "whoosh", .30), ("09", .0, "door", .34), ("09", .30, "thud", .24), ("09", .42, "clink", .16),
                       ("10", .0, "boom", .10), ("10", 1.0, "sparkle", .07), ("11", .25, "sparkle", .20), ("12", .0, "sparkle", .18), ("13", word_end() + .55, "draw", .36), ("13", word_end() + 1.25, "exhale", .24)):
        p(s, d, n, g)
    for i in range(6):
        p("08", .05 + .27 * i, "thud_snow", .30)
    p("08", .1, "heart", .22); p("08", .95, "heart", .26)
    for l, o in T["voice"]:
        x, r = sf.read(os.path.join(voices, l + ".wav")); x = A.resample(x, A.SR, r) if r != A.SR else x; i = int(o * A.SR); n = min(len(x), len(tr) - i); tr[i:i + n] += x[:n]
    A.write_wav(out, tr[: int(ALL * A.SR)])


def word_end():
    return T["words"][-1][2] - START["13"]


def main():
    F = Film(json.load(open(sys.argv[1]))); out = sys.argv[3]
    if len(sys.argv) > 4:
        r = [cv2.resize(F.picture(float(t)), (324, 576), interpolation=cv2.INTER_AREA) for t in sys.argv[5:]]; n = 9; r += [r[0] * 0] * (-len(r) % n); cv2.imwrite(out, np.vstack([np.hstack(r[i:i + n]) for i in range(0, len(r), n)])); return
    sound(sys.argv[2], out + ".wav")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", out + ".wav", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(int(ALL * FPS)):
        ff.stdin.write(F.picture(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main()
