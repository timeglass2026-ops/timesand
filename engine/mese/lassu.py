"""One shot played the way Grandpa plays his: slow, one thought and one move at a time, every move led by the words and held.

python3 -m mese.lassu OUT.mp4 | python3 -m mese.lassu OUT.png t t t"""
import math
import subprocess
import sys

import cv2
import numpy as np
import skia
import soundfile as sf

from . import evenings_baba as E
from .baba import H, SH, SW, W, Head, Part, View, area, canvas, clean, fill, rot, ss
from .evenings_film import A, Captions
from .puppet import Smoke, act
from .timing import mouth

FPS = 60
D = 7.6
CUT = .67                                                       # in the voice: between "Sir..." and "I only buy."
SIR, BUY = 2.05, 3.55                                           # when the two halves are said
WORDS = [["Sir...", SIR, SIR + .58, "07"], ["I", BUY + .10, BUY + .30, "07"], ["only", BUY + .30, BUY + .69, "07"], ["buy.", BUY + .69, BUY + 1.21, "07"]]


class Mist(Smoke):
    X0, Y0, X1, Y1, S = 60, -120, 620, 560, 1.9


class Slow:
    def __init__(self):
        big = E.pic("s10_2"); M = np.load(f"{E.MASK}/ms10_2.npz"); man, hand = clean(M["man"], 1.5), clean(M["hand"], 1.5); hat = area((160, 98), (175, 72), (220, 55), (290, 47), (350, 55), (400, 80), (422, 102), (412, 160), (402, 230), (402, 300), (172, 300), (174, 210), (160, 140)); head = np.maximum(clean(M["head"], 1.5), hat * man) * (1 - hand)
        cheek = fill(big, hand * area((360, 480), (470, 480), (470, 700), (360, 700))); hm = np.maximum(head, area((380, 480), (425, 470), (415, 560), (372, 620), (350, 640)) * hand); arm = np.maximum(hand, area((430, 740), (525, 735), (576, 790), (576, 1024), (440, 1024), (420, 860)) * man)
        coll = area((165, 580), (380, 560), (372, 700), (296, 700), (180, 640)); t = fill(big, head * area((140, 560), (400, 560), (400, 700), (140, 700))); t = fill(t, hand); body = np.maximum(man * (1 - head) * (1 - hat), 0)
        self.plate = Part(E.pic("s10_ures"), None, 24); self.head_p, self.arm, self.body = Part(cheek, hm, 6), Part(big, arm, 7), Part(t, np.maximum(body, coll), 9)
        self.open_p = Part(E.pic("s10_szaj_1"), hm * area((205, 548), (240, 540), (285, 534), (330, 540), (365, 550), (352, 600), (330, 640), (240, 640), (215, 600), soft=7), 5); h = lambda m: Head((290, 430), (160, 230), (292, 690), (290, 495), brows=[(215, 392), (355, 395)], mouth=m, chin=645, eye=(42, 30)); self.head, self.open = h((286, 561, 568, 62)), h((284, 551, 594, 44)); self.F = E.Fig((290, 1300), 620, 290, 290)
        jar = E.pic("s04_12"); m = clean(np.load(f"{E.MASK}/ms04_12.npz")["jar"], 1.5); self.near = Part(cv2.GaussianBlur(jar, (0, 0), 16), cv2.GaussianBlur(m, (0, 0), 5), 16)
        c = lambda f, z, *k: act(list(k), D + .1, FPS, f, z); S, B = SIR, BUY + .69
        # he admires the jar -> turns to us -> "Sir..." -> waits -> leans in -> "I only BUY" -> sits back, looks at his evening again
        self.k = dict(yaw=c(.95, .85, (0, 13), (S - .55, 13), (S + .05, -5), (B - .75, -4), (B - .1, -9), (B + 1.25, -8), (B + 2.05, 11), (D, 12)),
                      pitch=c(1.15, .75, (0, 7), (S - .55, 6), (S - .1, -6), (S + .25, 3), (S + .9, 0), (B - .15, -3), (B + .15, 8), (B + .9, 4), (B + 1.3, 4), (B + 2.1, -5), (D, -6)),
                      roll=c(.9, .85, (0, 3.5), (S - .5, 3.5), (S + .2, -1.5), (B - .2, -1), (B + .25, -4.5), (B + 1.3, -4), (B + 2.2, 3), (D, 3.4)),
                      lean=c(.8, .9, (0, 0), (S + .3, 0), (B - .7, .1), (B + .1, 1), (B + 1.2, .9), (B + 2.2, -.25), (D, -.3)),
                      up=c(.8, .85, (0, -34), (1.35, 12), (S + .2, 10), (B - .5, 8), (B + .2, -22), (B + 1.3, -20), (B + 2.2, 16), (D, 18)), tip=c(1.0, .7, (0, -4), (1.2, 3), (S + .2, 1), (B - .1, 0), (B + .2, 7), (B + 1.3, 6), (B + 2.2, -3), (D, -4)),
                      brow=c(1.6, .8, (0, 0), (S - .3, 0), (S, 6), (S + .8, 2), (B - .1, 1), (B + .1, 9), (B + .9, 3), (D, 1)), smile=c(1.0, .9, (0, 2), (S + .6, 2), (S + 1.1, 5), (B + .5, 4), (B + 1.1, 11), (D, 10)))
        x, sr = sf.read(f"{E.VOICE}/07.wav"); n = int(D * FPS) + 2; o = np.zeros((n, 2)); self.voice = (x, sr)
        for i in range(n):
            t = i / FPS + .03; q = t - SIR if t < BUY else t - BUY + CUT
            if (t < SIR + CUT and q >= 0) or (t >= BUY and q < len(x) / sr):
                o[i] = mouth(x, sr, q)
        self.jaw, self.wide = (cv2.GaussianBlur(o[:, k:k + 1].astype(np.float32), (1, 0), sigmaX=.01, sigmaY=s)[:, 0] for k, s in ((0, 2.0), (1, 4.0)))
        talk = ((o[:, 0] > .02).astype(np.float32)); talk = cv2.dilate(talk[:, None], np.ones((11, 1)))[:, 0]; self.talk = cv2.blur(talk[:, None], (1, 3))[:, 0]
        self.mist = Mist(FPS, seed=7); self.at = -300; self.last = None

    def g(self, k, t):
        q = np.clip(t, 0, D) * FPS; i = int(q); v = self.k[k]; j = min(i + 1, len(v) - 1); i = min(i, len(v) - 1); return float(v[i] + (v[j] - v[i]) * (q - i))

    def trunk(self, V, t):
        l = self.g("lean", t - .07); br = math.sin(t * 1.7); return self.F.trunk(V, lean=-1.5 * l + .25 * math.sin(t * .8), up=1.6 * br + 13 * l, breath=1.1 * br, twist=.55 * self.g("yaw", t - .12), sh=.35 * self.g("roll", t - .10), size=1 + .045 * l)

    def pose(self, V, t):
        d = self.trunk(self.head.neck[None], t)[0] - self.head.neck; j = float(self.jaw[min(int(max(t, 0) * FPS), len(self.jaw) - 1)]); l = self.g("lean", t)
        return self.head.turn(V, dict(yaw=self.g("yaw", t) + 1.0 * math.sin(t * .9 + 1), pitch=self.g("pitch", t) + 1.8 * j + .5 * math.sin(t * 1.7 - .5), roll=self.g("roll", t) + .35 * math.sin(t * 1.3), hx=d[0], hy=d[1] + 6 * l, size=1 + .055 * l))

    def turned(self, V, F, t):
        """the head, with the tall hat and the beard a little behind it"""
        top, low = ss(330, 60, V[:, 1])[:, None], ss(585, 690, V[:, 1])[:, None]; a = self.pose(F, t); return a * (1 - top - low) + self.pose(F, t - .085) * top + self.pose(F, t - .06) * low

    def hand(self, V, t):
        e = np.array([530., 1010.]); up, tip = self.g("up", t), self.g("tip", t) + .8 * math.sin(t * 1.1); l = self.g("lean", t - .07); Q = rot(V, e, .16 * -up * .35 - 1.2 * l); w = ss(1010, 800, V[:, 1]); Q[:, 1] -= up * w; Q[:, 1] += 1.3 * math.sin(t * 1.7 - .6); c = np.array([480., 770.]) + [0, -up]; return rot(Q, c, tip, ss(830, 690, V[:, 1]))

    def camera(self, t):
        u = ss(-.4, 2.7, t); p = ss(BUY - .1, BUY + 1.2, t) - ss(BUY + 2.0, D + .4, t); return View(372 - 74 * u - 8 * p + 26 * math.sin(t * .42) * u, 446 + 62 * u - 14 * p, 1.62 - .52 * u + .13 * p, .35 * math.sin(t * .5))

    def tick(self, t):
        while self.at <= round(t * FPS):
            s = self.at / FPS; q = self.hand(np.array([[458., 503.]]), max(0, s))[0]; self.mist.step(s + 10, q, .62 + .35 * self.g("smile", max(0, s)) / 11); self.at += 1

    def draw(self, cv, t):
        i = min(int(round(t * FPS)), len(self.jaw) - 1); v = self.camera(t); self.plate.draw(cv, v(self.plate.V, .28)); self.body.draw(cv, v(self.trunk(self.body.V, t)))
        j = float(self.jaw[i]); on = float(self.talk[i]); f = dict(jaw=1, width=1 - .20 * float(self.wide[i]), brow=self.g("brow", t) + 2 * j, smile=self.g("smile", t)); V = self.head_p.V; self.head_p.draw(cv, v(self.turned(V, self.head.face(V, f), t), 1.06))
        V = self.open_p.V; self.open_p.draw(cv, v(self.turned(V, self.open.face(V, {**f, "jaw": .05 + 1.0 * min(1.1, 1.25 * j), "smile": .4 * f["smile"]}), t), 1.06), on)
        L = v(self.hand(np.array([[458., 590.]]), t), 1.18)[0]; g = 1 + .09 * math.sin(t * 2.1) + .05 * math.sin(t * 5.3); E.glow(cv, L, 560, (1, .56, .14), .20 * g); self.arm.draw(cv, v(self.hand(self.arm.V, t), 1.18)); E.glow(cv, L, 300, (1, .62, .16), .16 * g); E.glow(cv, L, 105, (1, .85, .45), .22 * g)
        self.tick(t); m = self.mist.image().astype(np.float32) / 255; m = m * m * .95; rgba = (np.dstack([m, m * .70, m * .30, m * 0]) * 255).clip(0, 255).astype(np.uint8); rgba[..., 3] = rgba[..., 0]; im = skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType); M = self.mist; a, b = v(np.array([[M.X0, M.Y0], [M.X1, M.Y0]], float), 1.18); z = np.hypot(*(b - a)) / rgba.shape[1]
        cv.save(); cv.translate(float(a[0]), float(a[1])); cv.rotate(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))); cv.scale(float(z), float(z)); cv.drawImage(im, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(BlendMode=skia.BlendMode.kPlus)); cv.restore()
        r = np.random.default_rng(4)
        for k in range(18):                                     # the evening turns slowly in the jar
            a, b, c, d = r.random(4); an = t * (.5 + .7 * a) + 6.28 * b; P = L + np.array([math.cos(an) * 80 * (.3 + .7 * c), math.sin(an * .7 + 6 * d) * 82]); E.glow(cv, P, 8 + 8 * d, (1, .92, .6), .5 * (.5 + .5 * math.sin(t * 2.4 + 9 * a)))
        q = (self.near.V - [360, 800]) * .62 + [18, 985]; q = v(q, 2.1); self.near.draw(cv, q, .96); c = v(np.array([[18., 1000.]]), 2.1)[0]; E.glow(cv, c, 420, (1, .50, .12), .34 * g); E.glow(cv, c, 190, (1, .70, .28), .40 * g)


def main():
    out = sys.argv[1]; s = Slow(); a, surf = canvas(); cv = surf.getCanvas(); C = Captions(WORDS, y=.775); y, x = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((x - W / 2) / W, (y - H * .47) / H * 1.25); vig = (1 - .50 * np.clip((r - .34) / .42, 0, 1) ** 1.4)[..., None]

    def picture(t):
        cv.clear(skia.ColorBLACK); s.draw(cv, t); surf.flushAndSubmit(); im = a[..., 2::-1].astype(np.float32) / 255 * vig; b = cv2.resize(np.clip(im - .62, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA); im = im + .32 * cv2.resize(cv2.GaussianBlur(b, (0, 0), 14), (W, H)); im = np.ascontiguousarray(np.clip(im * ss(-.05, .25, t) * (1 - ss(D - .3, D, t)), 0, 1).astype(np.float32)); C.draw(im, t); return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)
    if len(sys.argv) > 2:
        cv2.imwrite(out, np.hstack([cv2.resize(picture(float(t)), (360, 640), interpolation=cv2.INTER_AREA) for t in sys.argv[2:]])); return
    tr = np.zeros(int((D + .3) * A.SR)); A.bed(tr, 0, D, "fire", .10, fade=.3); A.bed(tr, 0, D, "clock", .05, fade=.3); v, sr = s.voice; v = A.resample(v, A.SR, sr) if sr != A.SR else v; k = int(CUT * A.SR); w = np.linspace(1, 0, 400)
    for part, at in ((v[:k].copy(), SIR), (v[k:].copy(), BUY)):
        part[:400] *= w[::-1] if at == BUY else 1; part[-400:] *= w; i = int(at * A.SR); tr[i:i + len(part)] += part
    A.play(tr, .15, "sparkle", .10); A.play(tr, BUY + 2.6, "sparkle", .09); A.write_wav(out + ".wav", tr[:int(D * A.SR)])
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", out + ".wav", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(int(D * FPS)):
        ff.stdin.write(picture(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main()
