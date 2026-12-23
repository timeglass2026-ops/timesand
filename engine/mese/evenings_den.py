"""Grandpa's own two shots of "The man who sold his evenings" (11 and 13): the puppet of the owner's drawing, with the
rendered hourglass (o11) and the kid from behind (o13) laid over it.

python3 -m mese.evenings_den PICTURE_BIG PICTURE VOICE_DIR OVERLAY_DIR OUT.mp4 11|13|test11|test13 [seconds ...]"""
import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import soundfile as sf

from .puppet import H, W, Puppet, Smoke, act, ss
from .timing import mouth

FPS = 60
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "evenings.json")))
START, _t = {}, 0.0
for _s in T["order"]:
    START[_s] = _t; _t += T["shots"][_s]["dur"]
VOICE = dict(T["voice"])


def word(line, i, shot):
    return [w for w in T["words"] if w[3] == line][i][1] - START[shot]


def curves(shot):
    """key poses on the words -> spring motion"""
    D = T["shots"][shot]["dur"]; A = lambda f, z, *k: act(list(k), D + 0.1, FPS, f, z)
    if shot == "11":
        hid, one = word("08", 3, shot), word("08", 4, shot)
        return dict(arm=A(1.7, .72, (0, 13), (hid - .15, 14), (hid + .15, 9), (one + .4, 13), (D, 14)), ax=A(1.5, .75, (0, 16), (hid, 18), (D, 22)),
                    ay=A(1.5, .75, (0, 26), (hid, 34), (one + .3, 26), (D, 30)), wrist=A(2.2, .5, (0, -9), (hid - .1, -3), (hid + .3, -14), (D, -8)),
                    turn=A(1.5, .78, (0, 12), (.45, 14), (hid + .1, -8), (one + .4, -14), (D, -12)), nod=A(2.0, .66, (0, -3), (hid - .1, -5), (hid + .2, 7), (one + .3, 12), (D, 13)),
                    tilt=A(1.3, .75, (0, 2), (hid, -1), (one + .4, -3.4), (D, -3)), hx=A(1.2, .8, (0, 5), (one + .3, -7), (D, -7)), hy=A(1.2, .8, (0, 0), (one + .3, 6), (D, 6)),
                    lean=A(1.1, .85, (0, 0), (hid + .2, .28), (D, .34)), breath=A(1.0, .9, (0, 3), (.35, 5), (1.8, 0), (D, 1)), tap=A(5, .7, (0, 0), (D, 0)))
    you, kid = word("10", 5, shot), word("10", 6, shot)
    return dict(arm=A(1.7, .72, (0, 12), (you - .25, 15), (you + .05, 3.5), (kid + .45, 5), (kid + .75, 7), (kid + 1.45, -.3), (D, 0)),
                ax=A(1.5, .75, (0, 12), (you - .2, 16), (you + .05, -8), (kid + .55, 4), (kid + 1.45, 0), (D, 0)), ay=A(1.5, .75, (0, 26), (you - .2, 14), (you + .05, 34), (kid + .55, 28), (kid + 1.45, 0), (D, 0)),
                wrist=A(2.2, .5, (0, -8), (.5, -6), (you - .2, -14), (you + .08, 9), (kid + .5, -4), (kid + 1.1, 5), (kid + 1.5, 0), (D, 0)),
                turn=A(1.5, .78, (0, -9), (.9, 4), (you - .1, 6), (you + .2, 17), (kid + .7, 14), (kid + 1.5, 2), (D, 0)), nod=A(2.0, .66, (0, 4), (1.0, -3), (you - .1, -6), (you + .12, 8), (kid + .12, 2), (kid + .4, 7), (kid + 1.0, 2), (kid + 1.6, -5), (D, -9)),
                tilt=A(1.3, .75, (0, -2), (you - .1, -2), (you + .2, 3.4), (kid + .8, 2.4), (D, -1.6)), hx=A(1.2, .8, (0, -2), (you + .2, 8), (D, 0)), hy=A(1.2, .8, (0, 3), (you + .2, 3), (kid + 1.4, 0), (D, -5)),
                lean=A(1.1, .85, (0, .1), (you + .1, .62), (kid + .6, .45), (kid + 1.6, -.05), (D, -.16)), breath=A(1.0, .9, (0, 4), (kid, 0), (kid + 1.0, 3), (kid + 1.5, 1), (D, 8)), tap=A(5, .7, (0, 0), (D, 0)))


class Shot:
    def __init__(self, name, voices):
        self.name, self.D = name, T["shots"][name]["dur"]; self.N = round(self.D * FPS); self.A = curves(name)
        line = {"11": "08", "13": "10"}[name]; self.off = VOICE[line] - START[name]; x, sr = sf.read(os.path.join(voices, line + ".wav"))
        j = np.array([mouth(x, sr, i / FPS - self.off)[0] if 0 <= i / FPS - self.off < len(x) / sr else 0 for i in range(self.N + 1)], np.float32); self.J = cv2.GaussianBlur(j[None], (0, 0), 2.0)[0]
        self.kid = word("10", 6, "13")

    def pose(self, i):
        i = min(max(0, i), self.N); t = i / FPS + (3 if self.name == "13" else 0); p = {k: float(v[i]) for k, v in self.A.items()}; j = float(self.J[i])
        p["jaw"] = min(1.0, 1.35 * j); p["nod"] += 2.5 * j; p["breath"] += 1.4 * math.sin(t * 1.9); p["turn"] += 1.2 * math.sin(t * .9 + 1); p["tilt"] += .35 * math.sin(t * 1.3); p["wrist"] += .7 * math.sin(t * 1.7)
        return p

    def pull(self, t):                                         # the last draw on the cigar
        return ss(self.kid + 1.45, self.kid + 1.95, t) if self.name == "13" else 0.0

    def ember(self, t):
        return 1.08 + .16 * math.sin(t * 2.1) + .07 * math.sin(t * 9.3) + .04 * math.sin(t * 23) + 1.3 * self.pull(t)

    def cam(self, t):
        """centre x, y, width in picture units, parallax x, y"""
        if self.name == "11":
            u = ss(-.3, self.D + .5, t); return 606 - 26 * u, 640 - 6 * u, 700 - 62 * u, 34 - 60 * u, 16 - 10 * u
        a, b = word("10", 5, "13"), self.kid; u = ss(-.3, self.D + .6, t); v = ss(a - .15, a + .45, t) * (1 - ss(b + .7, b + 1.9, t))
        return 640 - 10 * u, 610 + 26 * u - 30 * v, 700 + 70 * u - 90 * v, 40 - 74 * u, 14 - 22 * u


class Gold:
    """sparks of the evening: they rise and turn round a point"""
    def __init__(self, n, seed=3):
        r = np.random.default_rng(seed); self.q = r.random((n, 6)).astype(np.float32)

    def draw(self, im, t, cx, cy, sx, sy, a):
        for q in self.q:
            u = (q[0] + t * (0.22 + 0.2 * q[1])) % 1; an = q[2] * 6.283 + t * (1.0 + q[3]); rad = 0.35 + 0.65 * q[4]
            x, y = cx + sx * rad * math.cos(an) * (0.6 + 0.5 * u), cy + sy * (0.55 - 1.5 * u) + 0.10 * sy * math.sin(an); r = 1.6 + 3.4 * q[5]
            k = a * math.sin(math.pi * u) * (0.6 + 0.4 * math.sin(t * 9 + q[2] * 40)); R = int(r * 4 + 2); x0, y0 = int(x) - R, int(y) - R
            if k > .02 and x0 > 0 and y0 > 0 and x0 + 2 * R < W and y0 + 2 * R < H:
                yy, xx = np.mgrid[0:2 * R, 0:2 * R]; d = ((xx + x0 - x) ** 2 + (yy + y0 - y) ** 2) / r ** 2
                im[y0:y0 + 2 * R, x0:x0 + 2 * R] += ((np.exp(-d) + .25 * np.exp(-d / 5)) * k)[..., None] * np.array([.28, .62, 1.0], np.float32)


def paste(im, rgba, cx, cy, h, blur=0.0):
    """rgba: uint8 with straight alpha; its height becomes h pixels, its centre (cx, cy)"""
    q = rgba.astype(np.float32) / 255; q[..., :3] *= q[..., 3:]; s = h / q.shape[0]; M = np.array([[s, 0, cx - s * q.shape[1] / 2], [0, s, cy - s * q.shape[0] / 2]], np.float32)
    if s < 1:
        q = cv2.GaussianBlur(q, (0, 0), 0.45 / s)
    o = cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_LINEAR if s < 1 else cv2.INTER_CUBIC)
    if blur:
        o = cv2.GaussianBlur(o, (0, 0), blur)
    return im * (1 - o[..., 3:].clip(0, 1)) + o[..., :3].clip(0, 1)


_G = {}


def frame(a):
    name, i, big, small, voices, over, tmp = a
    if not _G:
        cv2.setNumThreads(1); _G["p"] = Puppet(cv2.imread(big), cv2.imread(small)); _G["g"] = Gold(70)
    if name not in _G:
        _G[name] = Shot(name, voices)
    s = _G[name]; t = i / FPS; cx, cy, w, px, py = s.cam(t); k = W / w; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); lamp = 1 + .035 * math.sin(t * 6.1) + .02 * math.sin(t * 15)

    def glow(im, x, y, r, a):
        g = cv2.resize(np.exp(-((xx[::4, ::4] - x) ** 2 + (yy[::4, ::4] - y) ** 2) / (r * r)), (W, H))[..., None]; return im * (1 + a * g * np.array([.55, 1.1, 1.9], np.float32)) + a * g * np.array([.004, .020, .055], np.float32)

    def lay(im, X0, Y0):
        if name == "11":
            u = ss(.15, 1.45, t); hx = W / 2 + (372 - cx + px * .5) * k; hy = H / 2 + (1010 - 195 * u + 5 * math.sin(t * 2.2) - cy + py * .5) * k; h = 250 * k
            q = cv2.imread(f"{over}/hg_{i:04d}.png", -1); im = glow(im, hx, hy, 380 * k, 1.0 * u)
            im = paste(im, q, hx, hy, h); _G["g"].draw(im, t, hx, hy, 150 * k, 190 * k, u); return im
        u = ss(0, s.D, t); x, y = 300 + 40 * u, H - 250 - 24 * u; im = glow(im, x + 330, H - 330, 520, .55 * (1 + .1 * math.sin(t * 5))); _G["g"].draw(im, t + 4, x + 330, H - 420, 260, 420, .8)
        if "kid" not in _G:                                     # the drawn kid from behind, its colours taken down into the dark of the room
            q = cv2.imread(f"{over}/kid.png", -1).astype(np.float32); hot = np.clip((q[..., 2:3] - q[..., 0:1] - 70) / 70, 0, 1) * np.clip((q[..., 2:3] - 150) / 60, 0, 1)
            q[..., :3] = q[..., :3] * (np.array([.20, .25, .36], np.float32) * (1 - hot) + np.array([.45, .75, 1.0], np.float32) * hot); _G["kid"] = q.astype(np.uint8)
        q = _G["kid"]; h, w0 = q.shape[:2]; k0 = 1150 / h; k1 = word("10", 6, "13"); nod = 3.2 * ss(k1 + .15, k1 + .55, t) - 2.0 * ss(k1 + .6, k1 + 1.1, t) + .7 * math.sin(t * 1.4); tilt = -5 * ss(.6, 2.4, t) + .8 * math.sin(t * .9)
        X = (xx - x) / k0 + w0 / 2; Y = (yy - y) / k0 + h / 2 - 7 * math.sin(t * 1.8); hw = 1 - np.clip((Y - h * .52) / (h * .16), 0, 1); hw = hw * hw * (3 - 2 * hw); an = np.radians(tilt) * hw; dx, dy = X - w0 / 2, Y - h * .62
        X, Y = w0 / 2 + dx * np.cos(an) + dy * np.sin(an), h * .62 - dx * np.sin(an) + dy * np.cos(an) - nod * 6 * hw; o = cv2.remap(q, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT).astype(np.float32) / 255
        o[..., :3] *= o[..., 3:]; o = cv2.GaussianBlur(o, (0, 0), 1.6); return im * (1 - o[..., 3:]) + o[..., :3]
    im = _G["p"].frame(t, s.pose(i), cx, cy, w, px, py, smoke=cv2.imread(f"{tmp}/{name}_{i:04d}.png", 0), ember=s.ember(t), lamp=lamp, over=lay)
    return cv2.imencode(".png", (im * 255 + .5).astype(np.uint8), [16, 1])[1].tobytes()


def smoke(name, voices, tmp):
    cv2.setNumThreads(1); s = Shot(name, voices); q = Puppet.__new__(Puppet); S = Smoke(FPS, seed=5 if name == "11" else 2)
    for i in range(-300, s.N):
        p = s.pose(i); S.step(i / FPS + 10, q.tip(p), .75 + .5 * s.pull(i / FPS), q.mouth(p), 0.0)
        if i >= 0:
            cv2.imwrite(f"{tmp}/{name}_{i:04d}.png", S.image())


def main():
    big, small, voices, over, out, what = sys.argv[1:7]; name = what[-2:]; tmp = os.path.join(tempfile.gettempdir(), "mese_smoke"); os.makedirs(tmp, exist_ok=True); N = Shot(name, voices).N
    if not os.path.exists(f"{tmp}/{name}_{N - 1:04d}.png"):
        smoke(name, voices, tmp)
    todo = [min(N - 1, int(float(x) * FPS)) for x in sys.argv[7:]] if what.startswith("test") else range(N); jobs = [(name, i, big, small, voices, over, tmp) for i in todo]
    with ProcessPoolExecutor(4) as e:
        if what.startswith("test"):
            r = [cv2.resize(cv2.imdecode(np.frombuffer(b, np.uint8), 1), (450, 800), interpolation=cv2.INTER_AREA) for b in e.map(frame, jobs)]; cv2.imwrite(out, np.hstack(r)); return
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for b in e.map(frame, jobs, chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close(); ff.wait()                                 # only when the workers, which hold copies of the pipe, are gone


if __name__ == "__main__":
    main()
