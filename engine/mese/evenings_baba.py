"""The shots of "The man who sold his evenings" as puppets on their own pictures.
python3 -m mese.evenings_baba SHOT OUT.mp4            the shot, 60 frames a second, without captions
python3 -m mese.evenings_baba SHOT OUT.png t t t ...  a strip of moments"""
import glob
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
import skia
import soundfile as sf

from .baba import H, SH, SW, W, Head, Part, View, area, bell, blinks, canvas, clean, darts, fill, limb, reach, rot, spring, ss, one
from .felvetel import Take, smooth
from .timing import mouth

HERE = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(os.path.join(HERE, "evenings.json"))); FPS = 60
PIC, MASK, TAKE, VOICE = (os.environ.get(k, d) for k, d in (("MESE_PIC", "/tmp/p"), ("MESE_MASK", "/tmp/p"), ("MESE_TAKE", "/tmp/mc"), ("MESE_VOICE", "/tmp/w/hang")))
START = {s: T["shots"][s]["start"] for s in T["order"]}; DUR = {s: T["shots"][s]["dur"] for s in T["order"]}


def pic(n):
    return cv2.imread(f"{PIC}/{n}.png")


def take(name, at, n, speed=1.0, smooth_=2.0):
    """n frames of a real person's movement from second `at`: head angles, chest lean and shift, wrists (all start from their own middle)"""
    m = Take(glob.glob(f"{TAKE}/{name}*.glb")[0]); i = np.clip((at + np.arange(n) / FPS * speed) * FPS, 0, m.n - 1.001); a = i.astype(int); f = i - a
    q = lambda v: v[a] * (1 - f).reshape(-1, *[1] * (v.ndim - 1)) + v[a + 1] * f.reshape(-1, *[1] * (v.ndim - 1)); F = m.flat(); h = q(m.head(smooth_)); o = dict(yaw=h[:, 0], pitch=h[:, 1], roll=-h[:, 2])
    neck, hip = smooth(F["lowerneck"], smooth_), smooth(F["root"], smooth_); o["lean"] = q(np.degrees(np.arctan2(neck[:, 0] - hip[:, 0], hip[:, 1] - neck[:, 1]))); o["bow"] = q(np.degrees(np.arctan2(neck[:, 2] - hip[:, 2], hip[:, 1] - neck[:, 1])))
    s = smooth(F["lhumerus"] - F["rhumerus"], smooth_); o["shoulders"] = q(np.degrees(np.arctan2(s[:, 1], s[:, 0]))); o["twist"] = q(np.degrees(np.arctan2(-s[:, 2], s[:, 0])))
    for w in "lr":
        o["hand_" + w] = q(smooth(F[w + "wrist"] - F["lowerneck"], smooth_))
    return {k: v - np.median(v, 0) for k, v in o.items()}


def talk(shot, n, line, lift=1.0):
    """jaw and width of the mouth for every frame from the voice"""
    x, sr = sf.read(f"{VOICE}/{line}.wav"); t0 = dict(T["voice"])[line] - START[shot]; o = np.array([mouth(x, sr, i / FPS - t0 + 0.03) for i in range(n)]); return np.clip(spring(o[:, 0], f=9, z=.75), 0, 1.15) * lift, np.clip(spring(o[:, 1], f=6, z=.8), 0, 1)


def word(shot, w, k=0):
    """second in the shot when a word is said"""
    return [a for q, a, b, *_ in T["words"] if q.strip(".,!?").lower() == w and START[shot] - .01 <= a < START[shot] + DUR[shot]][k] - START[shot]


class Snow:
    def __init__(self, n, box, seed=1, size=(1.0, 3.2), wind=-18, fall=70):
        r = np.random.default_rng(seed); self.q = r.random((n, 6)); self.b, self.s, self.w, self.f = box, size, wind, fall

    def draw(self, cv, t, view, depth=0.4, alpha=.9):
        x0, y0, x1, y1 = self.b; z = self.q[:, 2]; k = .5 + z; y = y0 + (self.q[:, 1] * (y1 - y0) + self.f * k * t) % (y1 - y0); x = x0 + (self.q[:, 0] * (x1 - x0) + self.w * k * t + 9 * np.sin(t * (1 + 2 * self.q[:, 3]) + 6.28 * self.q[:, 4])) % (x1 - x0)
        P = view(np.stack([x, y], 1), depth); g = view.z * W / SW
        for (a, b), c in zip(P, z):
            r = (self.s[0] + (self.s[1] - self.s[0]) * c ** 2) * g; cv.drawCircle(float(a), float(b), float(r), skia.Paint(AntiAlias=True, Color4f=skia.Color4f(.93, .96, 1, alpha * (.45 + .55 * c)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, float(r * .25))))


OPEN09 = (293, 402, 446, 34)


class S09:
    """he falls on the counter and begs"""

    def __init__(self):
        big = pic("s09_1"); M = np.load(f"{MASK}/m09.npz"); self.n = n = int(round(DUR["09"] * FPS)) + 1; counter = np.zeros((SH, SW), np.float32); counter[821:] = 1
        head = np.maximum(clean(M["head"], 2.0), area((160, 170), (225, 112), (290, 101), (350, 110), (405, 150), (425, 230), (425, 300), (405, 330), (170, 330), (155, 240)) * clean(M["head"], 3.0)); al, ar = clean(M["armL"], 2.0), clean(M["armR"], 2.0)
        al = np.maximum(al, area((112, 470), (150, 470), (165, 560), (158, 640), (160, 690), (160, 800), (90, 800), (85, 650), (103, 560))); ar = np.maximum(ar, area((425, 480), (462, 460), (478, 545), (490, 650), (498, 800), (418, 800), (415, 660), (418, 560)))
        man = np.maximum.reduce([clean(M["man"], 2.0), head, al, ar]); man = np.maximum(man, area((170, 740), (415, 740), (415, 835), (170, 835))); body = np.clip(man * (1 - counter), 0, 1); hands = np.maximum(al, ar)
        plate = pic("s09_ures") if os.path.exists(f"{PIC}/s09_ures.png") else fill(big, cv2.dilate(man, np.ones((9, 9))))
        self.plate = Part(plate, None, 24); self.counter = Part(plate, counter, 24)
        under = area((186, 395), (398, 395), (392, 470), (300, 512), (196, 470)); neck = big.copy(); k = big.shape[1] / SW
        t = fill(big, np.clip(head * 1.0, 0, 1)); m = cv2.resize(under, (big.shape[1], big.shape[0]))[..., None]; col = np.array([150, 175, 205]) * .45; t = (t * (1 - m) + col * m).astype(np.uint8)
        t = fill(t, np.clip(al * area((60, 560), (150, 560), (152, 830), (60, 830)) + ar * area((430, 560), (510, 560), (510, 830), (430, 830)), 0, 1)) if False else t
        self.body = Part(t, np.clip(np.maximum(body, under), 0, 1), 8); self.arm = [Part(big, al, 7), Part(big, ar, 7)]; self.head_p = Part(big, head, 6)
        self.J = [np.array([(128, 480), (112, 650), (118, 805), (108, 868)], float), np.array([(448, 480), (466, 650), (460, 805), (480, 868)], float)]
        self.head = Head((290, 300), (150, 205), (290, 470), (293, 372), [(235, 322), (343, 322)], [(233, 283), (343, 283)], (293, 404, 428, 32), 497, (32, 30)); self.open_p = Part(pic('s09_szaj_1'), head * area((222, 380), (260, 372), (293, 380), (326, 372), (364, 380), (366, 440), (345, 485), (293, 496), (241, 485), (220, 440), soft=6), 5) if os.path.exists(f'{PIC}/s09_szaj_1.png') else None; self.open = Head((290, 300), (150, 205), (290, 470), (293, 372), [(235, 322), (343, 322)], [(233, 283), (343, 283)], OPEN09, 497, (32, 30)); self.shut_p = Part(pic('s09_szem_1'), head * area((190, 285), (392, 285), (392, 370), (190, 370), soft=8), 5)
        m = take("19_08", 4.0, n, 1.0); jaw, wide = talk("09", n, "06"); self.jaw, self.wide = jaw, wide; self.m = m
        a, e = word("09", "anything"), word("09", "evening"); t = np.arange(n) / FPS; self.t = t; self.snow = Snow(110, (60, 60, 520, 860), size=(1.2, 4.2), wind=-60, fall=120)
        hit = lambda c, w=.10: np.exp(-np.clip(t - c, 0, 9) / .16) * (t >= c) * np.cos((t - c) * 26) ; self.push = spring(ss(-.2, .15, t) * 1.0 + .55 * ss(a - .15, a + .2, t) + .5 * ss(e - .2, e + .1, t), f=2.2, z=.62)
        self.slam = spring(np.where((t > e - .26) & (t < e - .02), 1.0, 0.0), f=7, z=.8); self.shock = hit(e + .02) + .8 * hit(.10); self.blink = blinks(n, seed=4, first=1.05, every=1.5); self.gaze = darts(n, seed=5, size=2.2); self.plead = ss(a - .2, a + .3, t)

    def door(self, v):
        p = skia.Path(); p.addPoly([skia.Point(*map(float, q)) for q in v(np.array([(72., 92), (500, 92), (500, 104), (334, 192), (334, 820), (72, 820)]), .35)], True); return p

    def camera(self, t):
        u = t / DUR["09"]; i = min(int(t * FPS), self.n - 1); s = self.shock[i]; return View(288 + 2 * math.sin(t * 1.3) + 1.5 * s, 512 - 62 * u + 3.0 * s, 1.03 + .15 * ss(0, 1, u), .25 * math.sin(t * 1.1) + .15 * s)

    def draw(self, cv, t):
        i = min(int(round(t * FPS)), self.n - 1); m = {k: v[i] for k, v in self.m.items()}; v = self.camera(t); P = self.push[i]; br = math.sin(t * 2 * math.pi * .75)                       # out of breath
        self.plate.draw(cv, v(self.plate.V, .35)); cv.save(); cv.clipPath(self.door(v)); self.snow.draw(cv, t, v, .45); cv.restore()
        hip = np.array([290., 900.]); lean = .55 * m["lean"] + .5 * math.sin(t * 1.9); up = -7 * (P - 1) - 2.2 * br; size = 1 + .030 * (P - 1) + .004 * br; tw = .5 * m["twist"]

        def trunk(V):
            Q = rot(V, hip, lean, 1.0, size); y = ss(820, 430, V[:, 1]); Q[:, 1] += (up - 4 * self.shock[i]) * y; Q[:, 0] += tw * .55 * np.sqrt(np.clip(1 - ((V[:, 0] - 290) / 190) ** 2, 0, 1)) * y; Q[:, 1] += (.35 * m["shoulders"]) * (V[:, 0] - 290) / 60 * y
            ch = np.exp(-((V[:, 0] - 290) / 120) ** 2 - ((V[:, 1] - 620) / 110) ** 2); Q[:, 0] += ch * (V[:, 0] - 290) * .012 * br; return Q
        self.body.draw(cv, v(trunk(self.body.V))); self.counter.draw(cv, v(self.counter.V, 1.0))
        for k, (part, J) in enumerate(zip(self.arm, self.J)):
            S = trunk(J[:1])[0]; Wr, F = J[2].copy(), J[3].copy()
            if k == 1:
                Wr += [8 * self.slam[i], -58 * self.slam[i]]; F += [12 * self.slam[i], -70 * self.slam[i]]
            else:
                Wr += [0, -4 * self.slam[i]]
            a, b = np.hypot(*(J[1] - J[0])), np.hypot(*(J[2] - J[1])); d = np.hypot(*(Wr - S)); z = d / np.hypot(*(J[2] - J[0])); side = 1 if k == 0 else -1
            E = S + (Wr - S) * a / (a + b); out = np.hypot(*(J[1] - (J[0] + (J[2] - J[0]) * a / (a + b)))) + max(0, 1 - z) * 95; E = E + np.array([-side * out, 0])
            part.draw(cv, v(limb(part.V, J, [S, E, Wr, F]), 1.0))
        j = self.jaw[i]; face = dict(jaw=.22 + 1.55 * j, width=1.10 - .30 * self.wide[i] + .06 * j, blink=self.blink[i], gx=self.gaze[i, 0], gy=self.gaze[i, 1], brow=3 * self.plead[i] + 5 * j * .5, worry=2.5 + 3.5 * self.plead[i], smile=-2)
        base = trunk(self.head.neck[None])[0] - self.head.neck
        pose = dict(yaw=np.clip(1.15 * m["yaw"], -17, 17), pitch=np.clip(.8 * m["pitch"], -12, 12) - 4 * (P - 1) + 3.0 * j, roll=np.clip(.75 * m["roll"], -8, 8) + .5 * lean, hx=base[0], hy=base[1] - 2 * j, size=size + .035 * (P - 1))
        V = self.head_p.V; Q = self.head.turn(self.head.face(V, face), pose); wig = bell(V, (150, 400), 40, 60) + bell(V, (425, 380), 40, 60); vel = (self.m["yaw"][i] - self.m["yaw"][max(0, i - 6)]); Q[:, 0] -= wig * vel * 1.5
        self.head_p.draw(cv, v(Q, 1.12))
        if self.open_p:
            self.open_p.draw(cv, v(self.head.turn(self.open.face(self.open_p.V, dict(face, jaw=.25 + .85 * j, smile=0)), pose), 1.12), ss(.10, .28, j))
        self.shut_p.draw(cv, v(self.head.turn(self.head.face(self.shut_p.V, dict(face, gx=0, gy=0)), pose), 1.12), self.blink[i])


# ------------------------------------------------------------------ shared by the shots
def glow(cv, p, r, c, a):
    """a soft light at screen point p"""
    if a > 0.004:
        cv.drawCircle(float(p[0]), float(p[1]), float(r), skia.Paint(BlendMode=skia.BlendMode.kPlus, Shader=skia.GradientShader.MakeRadial(skia.Point(float(p[0]), float(p[1])), float(r), [skia.Color4f(*c, a).toColor(), skia.Color4f(*c, a * .35).toColor(), skia.Color4f(*c, 0).toColor()], [0, .4, 1])))


def wash(cv, c, a, mode=skia.BlendMode.kSrcOver):
    if a > 0.003:
        cv.drawPaint(skia.Paint(Color4f=skia.Color4f(*c, float(a)), BlendMode=mode))


def flame(V, base, h, t, seed=0.0, k=1.0):
    """a drawn flame licks: base = wick, h = its height; the points above the wick sway and stretch"""
    u = np.clip((base[1] - V[:, 1]) / h, 0, 1.3); w = np.exp(-((V[:, 0] - base[0]) / (h * .55)) ** 4); n = lambda f, p: math.sin(t * f + p + seed); Q = V.copy()
    Q[:, 0] += w * u ** 1.4 * h * k * (.10 * n(7.1, 0) + .07 * n(12.7, 1.3) + .04 * n(23.0, 2.1) * u); Q[:, 1] -= w * u * h * k * (.10 * n(9.3, .7) + .07 * n(17.1, 2.9)); return Q


class Fig:
    """a figure: trunk on its hip, head on the trunk"""

    def __init__(self, hip, top, half, cx):
        self.hip, self.top, self.half, self.cx = np.array(hip, float), top, half, cx

    def trunk(self, V, lean=0.0, up=0.0, dx=0.0, size=1.0, twist=0.0, sh=0.0, breath=0.0, pin=None):
        """lean: degrees; up, dx: px at the shoulders; twist: px the chest turns; sh: slope of the shoulders; breath 0..1"""
        Q = rot(V, self.hip, lean, 1.0, size); y = ss(self.hip[1] - 60, self.top, V[:, 1]); x = V[:, 0] - self.cx; Q[:, 0] += dx * y + twist * np.sqrt(np.clip(1 - (x / self.half) ** 2, 0, 1)) * y; Q[:, 1] += up * y + sh * x / self.half * y
        c = np.exp(-(x / (self.half * .7)) ** 2 - ((V[:, 1] - (self.top * .55 + self.hip[1] * .45)) / (abs(self.hip[1] - self.top) * .28)) ** 2); Q[:, 0] += c * x * .016 * breath; Q[:, 1] -= y * 2.4 * breath
        return Q if pin is None else Q + (V - Q) * pin[:, None]


class Shot:
    def __init__(self, name):
        self.name = name; self.dur = DUR[name]; self.n = int(round(self.dur * FPS)) + 1; self.t = np.arange(self.n) / FPS; self.setup()

    def i(self, t):
        return min(int(round(t * FPS)), self.n - 1)

    def plate_of(self, still, hole):
        p = f"{still[:3]}_ures"; self.plate = Part(pic(p) if os.path.exists(f"{PIC}/{p}.png") else fill(pic(still), cv2.dilate(hole, np.ones((9, 9)))), None, 24)


def headpose(m, i, ky=1.0, kp=.8, kr=.8, lim=16):
    c = lambda v: lim * math.tanh(v / lim); return dict(yaw=c(ky * m["yaw"][i]), pitch=c(kp * m["pitch"][i]) * .8, roll=c(kr * m["roll"][i]) * .6)


class S01(Shot):
    """the shop: the merchant works on his customer"""

    def setup(self):
        big = pic("s01_3"); M = np.load(f"{MASK}/ms01_3.npz"); back, bh, mh, hand = (clean(M[k], 2.0) for k in ("back", "backhead", "merhead", "hand")); coat = area((226, 436), (266, 402), (300, 380), (360, 380), (384, 402), (458, 441), (484, 500), (534, 560), (536, 640), (524, 664), (226, 664), (215, 560))
        counter = np.zeros((SH, SW), np.float32); counter[664:] = 1; self.plate_of("s01_3", np.maximum.reduce([back, bh, mh, coat])); pl = pic("s01_ures") if os.path.exists(f"{PIC}/s01_ures.png") else fill(big, cv2.dilate(np.maximum(back, bh), np.ones((9, 9)))); self.counter = Part(pl, counter, 24)
        t = fill(big, np.maximum(mh, 0) * area((230, 300), (420, 300), (420, 450), (230, 450))); t = fill(t, cv2.dilate(np.maximum(back, bh), np.ones((7, 7))) * area((200, 420), (262, 420), (262, 664), (200, 664))); self.coat = Part(t, coat, 8); self.mh = Part(big, mh, 6); self.hand = Part(big, hand, 6)
        self.bh = Part(big, bh, 8); b2 = fill(big, bh * area((0, 340), (260, 340), (260, 668), (0, 668))); self.back = Part(b2, np.maximum(back * (1 - area((0, 330), (260, 330), (260, 668), (50, 668), (0, 740))), area((60, 640), (200, 640), (200, 720), (50, 720)) * back), 9)
        self.F = Fig((330, 900), 440, 150, 325); self.B = Fig((190, 1250), 760, 260, 180); self.head = Head((317, 330), (82, 130), (322, 440), (316, 362), mouth=(320, 389, 398, 32), chin=440); self.bhead = Head((130, 480), (115, 140), (140, 680), (130, 480))
        self.m = take("19_08", 5.2, self.n); self.b = take("18_08", 3.0, self.n); t = self.t; self.bend = spring(1.25 * ss(.25, .75, t) - .5 * ss(1.15, 1.5, t) + .75 * ss(1.75, 2.2, t), f=1.7, z=.6); self.tap = np.maximum(0, np.sin((t - .3) * 2 * np.pi * 3.2)) ** 2 * (t < 1.0) * (t > .1)

    def draw(self, cv, t):
        i = self.i(t); u = ss(0, 1, t / self.dur); v = View(296 + 22 * u, 520 - 70 * u, 1.02 + .26 * u, .4 * math.sin(t * .9)); m, b = self.m, self.b; self.plate.draw(cv, v(self.plate.V, .3)); d = self.bend[i]; br = math.sin(t * 2.1)
        for k, (x, y) in enumerate(((60, 300), (150, 180), (310, 60), (470, 60), (510, 180), (500, 290), (440, 420))):
            glow(cv, v(np.array([[x, y + 10.]]), .3)[0], 150, (1, .55, .15), .05 + .05 * math.sin(t * (2 + .4 * k) + k))
        q = dict(lean=-1.3 * d + .5 * m["lean"][i], up=26 * d + .8 * br, dx=-26 * d + .7 * m["twist"][i], size=1 + .05 * d, twist=.4 * m["twist"][i], sh=.5 * m["shoulders"][i], breath=br); H0 = self.F.trunk(self.head.neck[None], **q)[0] - self.head.neck
        pin = bell(self.coat.V, (490, 650), 60, 70) ** .6; self.coat.draw(cv, v(self.F.trunk(self.coat.V, pin=pin, **q), .75)); self.counter.draw(cv, v(self.counter.V, .75)); Q = self.hand.V.copy(); Q[:, 1] -= self.tap[i] * 5 * ss(490, 430, Q[:, 0]); self.hand.draw(cv, v(Q, .75))
        p = headpose(m, i, 1.5, 1.0, 1.2, 18); p.update(yaw=p["yaw"] - 7 * d, pitch=p["pitch"] + 7 * d, roll=p["roll"] - 4 * d, hx=H0[0], hy=H0[1], size=1 + .05 * d); self.mh.draw(cv, v(self.head.turn(self.head.face(self.mh.V, dict(jaw=1 + .5 * d, smile=3 * d)), p), .80))
        q = dict(lean=.35 * b["lean"][i] + .6 * math.sin(t * 1.1), up=.8 * math.sin(t * 1.7), breath=math.sin(t * 1.7), twist=.5 * b["twist"][i]); H1 = self.B.trunk(self.bhead.neck[None], **q)[0] - self.bhead.neck; self.back.draw(cv, v(self.B.trunk(self.back.V, **q), 1.5))
        p = headpose(b, i, .8, .5, .7, 10); p.update(hx=H1[0], hy=H1[1], pitch=p["pitch"] - 3 * d, yaw=p["yaw"] + 3 * d); self.bh.draw(cv, v(self.bhead.turn(self.bh.V, p), 1.5))


class S07(Shot):
    """alone at the long table"""

    def setup(self):
        big = pic("s07b_7"); M = np.load(f"{MASK}/ms07b_7.npz"); candle = np.maximum(clean(M["candle"], 2.0), area((262, 700), (312, 700), (312, 905), (262, 905))); fist, hand = clean(M["fist"], 1.0), clean(M["hand"], 1.0); head = clean(M["head"], 1.5) * (1 - fist)
        head = np.maximum(head, area((180, 330), (200, 280), (240, 250), (285, 243), (335, 252), (372, 290), (385, 340), (380, 420), (190, 420)) * clean(M["head"], 8.0)); man = np.maximum.reduce([clean(M["man"], 1.5), head, area((100, 555), (200, 505), (370, 505), (440, 520), (478, 560), (500, 700), (522, 750), (520, 784), (60, 784), (60, 720), (95, 640))])
        table = np.zeros((SH, SW), np.float32); table[784:] = 1; self.plate_of("s07b_7", np.maximum(man, candle)); body = man * (1 - table) * (1 - cv2.dilate(head, np.ones((9, 9))) * (1 - area((205, 560), (370, 560), (370, 640), (205, 640)))); t = fill(big, np.maximum(head * area((185, 440), (380, 440), (380, 610), (185, 610)), candle)); self.body = Part(t, np.maximum(body, 0), 8); self.head_p = Part(big, head, 6); self.fist = Part(big, fist, 6)
        fore = area((345, 745), (520, 735), (524, 800), (400, 838), (340, 850), (290, 875), (290, 755)); self.arm = Part(fill(big, area((262, 700), (300, 700), (300, 905), (262, 905))), np.maximum(hand, fore * man), 8) if True else None; self.elbow = Part(big, area((60, 740), (150, 740), (150, 805), (70, 805)) * man, 8)
        self.table = Part(pic("s07_ures") if os.path.exists(f"{PIC}/s07_ures.png") else fill(big, cv2.dilate(np.maximum(hand, candle), np.ones((9, 9)))), table, 24); self.candle = Part(big, candle, 5)
        self.eyes_p = Part(pic('s07_szem_1'), head * (1 - cv2.dilate(fist, np.ones((5, 5)))) * area((200, 400), (375, 400), (378, 500), (330, 520), (240, 520), (205, 490), soft=8), 5)
        self.F = Fig((290, 1000), 540, 200, 290); self.head = Head((290, 400), (100, 160), (290, 600), (287, 510), mouth=(290, 545, 549, 30), chin=590); self.m = take("13_04", 9.0, self.n, .7, 5); self.sigh = spring(ss(.1, .75, self.t) - 1.7 * ss(.75, 1.3, self.t), f=1.6, z=.9)

    def draw(self, cv, t):
        i = self.i(t); u = t / self.dur; v = View(290, 560 - 30 * u, 1.24 - .15 * u); m = self.m; s = self.sigh[i]; fl = 1 + .10 * math.sin(t * 11) + .07 * math.sin(t * 23.7); self.plate.draw(cv, v(self.plate.V, .25))
        q = dict(up=-5 * s, breath=1.5 * s, lean=.3 * m["lean"][i], sh=1.2 * s); self.body.draw(cv, v(self.F.trunk(self.body.V, **q))); self.table.draw(cv, v(self.table.V, 1.0)); self.arm.draw(cv, v(self.arm.V + [0, -.6 * s])); H0 = self.F.trunk(self.head.neck[None], **q)[0] - self.head.neck
        p = headpose(m, i, .35, .3, .4, 7); p.update(pitch=p["pitch"] - 5 * s + 1.5, roll=p["roll"] - 1.8 + 1.2 * s, hx=H0[0], hy=H0[1]); up = ss(.55, .57, t) * (1 - ss(1.18, 1.20, t)); p['pitch'] -= 4 * ss(.4, .8, t) * (1 - ss(1.0, 1.4, t)); f = lambda V: v(self.head.turn(V, p), 1.05); self.head_p.draw(cv, f(self.head_p.V)); self.eyes_p.draw(cv, f(self.eyes_p.V), up); self.fist.draw(cv, v(self.F.trunk(self.fist.V, **q) + [0, 1.2 - 1.5 * s], 1.05))
        self.candle.draw(cv, v(flame(self.candle.V, (287, 797), 80, t, 0, .8), 1.15)); c = v(np.array([[287., 765]]), 1.15)[0]; glow(cv, c, 420, (1, .50, .14), .20 * fl); glow(cv, c, 130, (1, .75, .35), .18 * fl)


class S08(Shot):
    """he runs back through the snow"""

    def setup(self):
        big = pic("s08b_1"); M = np.load(f"{MASK}/ms08b_1.npz"); g = {k: one(clean(M[k], 2.0)) for k in M}; man = np.maximum.reduce(list(g.values())); self.plate_of("s08b_1", man)
        aL = area((160, 420), (150, 520), (138, 560), (140, 610), (60, 610), (60, 540), (90, 440), (120, 410)) * man; aR = area((432, 420), (432, 500), (446, 560), (430, 600), (460, 625), (515, 610), (515, 500), (480, 430)) * man; self.aL, self.aR = Part(big, np.maximum(g["armL"], aL), 6), Part(big, aR, 6)
        lL = area((196, 640), (290, 640), (296, 760), (312, 890), (325, 960), (240, 960), (225, 780)) * man; lR = area((288, 640), (380, 640), (384, 780), (355, 855), (300, 850), (300, 760), (290, 705)) * man; self.lL, self.lR = Part(big, lL, 6), Part(big, lR, 6)
        t = fill(big, g["head"] * area((170, 380), (420, 380), (420, 485), (170, 485))); body = np.maximum(man * (1 - np.maximum(aL, aR) * (1 - area((135, 400), (185, 400), (185, 480), (135, 480))) * (1 - area((405, 400), (445, 400), (445, 480), (405, 480)))) * area((100, 380), (490, 380), (490, 700), (376, 655), (300, 700), (190, 655), (100, 700)), area((230, 380), (350, 380), (360, 470), (230, 470))); self.body = Part(t, body, 7); self.head_p = Part(big, g["head"], 6)
        self.F = Fig((290, 700), 430, 130, 290); self.head = Head((292, 280), (118, 180), (290, 455), (294, 365), [(242, 320), (345, 319)], [(235, 273), (350, 273)], (294, 398, 430, 30), 470, (17, 24)); self.snow = Snow(260, (-40, -40, 616, 1064), 3, (1.2, 5.5), -30, 120)
        k = Take(glob.glob(f"{TAKE}/127_08*.glb")[0] if glob.glob(f"{TAKE}/127_08*.glb") else glob.glob(f"{TAKE}/127_03*.glb")[0]); self.jaw = 1 + .35 * np.sin(self.t * 2 * np.pi * 2.9); self.blink = blinks(self.n, seed=8, first=.9); self.cad = 2.9

    def draw(self, cv, t):
        i = self.i(t); u = t / self.dur; cy = self.cad / 2 * t; ph = 2 * math.pi * cy; s, c = math.sin(ph), math.cos(ph); bob = .5 + .5 * math.cos(4 * math.pi * (cy - .42)); v = View(290 + 3 * s, 512 + 5 * bob, 1.0 + .02 * u + .20 * u * u, .5 * s); z = 1.45 - .40 * u; van = np.array([290., 770.]); far = View(*(van + (np.array([290., 512 + 5 * bob]) - van) / z), z, .3 * s)
        self.plate.draw(cv, far(self.plate.V, 1.0)); self.snow.draw(cv, t, View(290, 512, 1 + .5 * u), .6); J = lambda *a: np.array(a, float); size = .86 + .16 * u; O = np.array([290., 940.]); w = lambda V, d=1.0: v(O + (V - O) * size + [0, -24 * bob], d)
        q = dict(lean=1.6 * s, up=0, twist=9 * s, sh=7 * s, breath=0); hipx = 6 * s

        def key(x, *v_):                                        # a smooth closed curve through (moment, value) pairs
            k = np.array([p for p in v_]); x = x % 1.0; T = np.concatenate([k[-2:, 0] - 1, k[:, 0], k[:2, 0] + 1]); Y = np.concatenate([k[-2:, 1], k[:, 1], k[:2, 1]]); j = int(np.searchsorted(T, x, "right")) - 1; h = T[j + 1] - T[j]; e = (x - T[j]) / h; m0 = (Y[j + 1] - Y[j - 1]) / (T[j + 1] - T[j - 1]) * h; m1 = (Y[j + 2] - Y[j]) / (T[j + 2] - T[j]) * h
            return (2 * e ** 3 - 3 * e ** 2 + 1) * Y[j] + (e ** 3 - 2 * e ** 2 + e) * m0 + (3 * e ** 2 - 2 * e ** 3) * Y[j + 1] + (e ** 3 - e ** 2) * m1

        def leg(part, A, side):                                 # one stride seen from the front: strike, stand, push off, heel up behind, knee drive, reach
            x = cy + (0 if side < 0 else .5); th = key(x, (0, 92), (.15, 97), (.35, 95), (.5, 84), (.7, 52), (.88, 68)); sh = key(x, (0, 104), (.15, 99), (.35, 88), (.5, 24), (.7, 50), (.88, 100)); ft = key(x, (0, 50), (.15, 46), (.35, 56), (.5, 44), (.7, 40), (.88, 40)); sp = key(x, (0, 0), (.35, -3), (.5, -9), (.7, 6), (.88, 3)); near = key(x, (0, .04), (.35, -.04), (.5, -.12), (.7, .14), (.88, .10))
            H0 = A[0] + [hipx, 0]; K = H0 + [side * (4 + sp), th]; Fo = K + [side * -(5 + sp), sh]; To = Fo + [side * 3, ft]; part.draw(cv, w(limb(part.V, A, [H0, K, Fo, To], 24, near), 1.0))
        Ls = (self.lL, J((240, 690), (262, 785), (278, 885), (280, 940)), -1), (self.lR, J((335, 690), (342, 755), (335, 800), (330, 845)), 1)
        for g in sorted(Ls, key=lambda g: math.cos(2 * math.pi * (cy + (0 if g[2] < 0 else .5) - .78))):
            leg(*g)
        V = self.body.V; Q = self.F.trunk(V, **q); tail = ss(600, 680, V[:, 1]) * ss(60, 130, np.abs(V[:, 0] - 290)); Q[:, 1] -= tail * (16 * abs(s) + 7 * math.sin(2 * ph - 1)); Q[:, 0] += tail * np.sign(V[:, 0] - 290) * (10 * bob + 4 * math.sin(2 * ph)); self.body.draw(cv, w(Q))
        for part, A, side in ((self.aL, J((150, 445), (108, 515), (100, 560), (102, 600)), -1), (self.aR, J((432, 445), (478, 510), (470, 565), (466, 605)), 1)):
            a = ph + (0 if side > 0 else math.pi) + .9; f, b = max(0.0, math.sin(a)), max(0.0, -math.sin(a)); S = self.F.trunk(A[:1], **q)[0]; E = S + (A[1] - A[0]) * [1 + .25 * b, 1 - .20 * b - .12 * f]; W0 = E + (A[2] - A[1]) + [-side * 62 * f + side * 6 * b, -78 * f + 14 * b]; G = W0 + (W0 - E) / np.hypot(*(W0 - E)) * 40; part.draw(cv, w(limb(part.V, A, [S, E, W0, G], 20, .22 * f), 1.05))
        H0 = self.F.trunk(self.head.neck[None], **q)[0] - self.head.neck; p = dict(yaw=-5 * s, pitch=4 * math.cos(2 * ph) - 2, roll=2.6 * math.sin(ph - .5), hx=H0[0], hy=H0[1] + 5 * math.cos(2 * ph + .8)); face = dict(jaw=self.jaw[i], brow=2, worry=2); f = lambda V: w(self.head.turn(self.head.face(V, face), p), 1.08); self.head_p.draw(cv, f(self.head_p.V)); self.head.lids(cv, self.blink[i], f, (254, 231, 200))
        for k in range(2):                                      # breath in the cold
            a = (t * self.cad / 2 + k * .5) % 1.0; b = w(np.array([[296 + 70 * a * (1 if k else -1), 430. - 40 * a]]), 1.1)[0]; cv.drawCircle(float(b[0]), float(b[1]), 30 + 110 * a, skia.Paint(AntiAlias=True, Color4f=skia.Color4f(.8, .88, 1, .16 * (1 - a) ** 1.5), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26 + 20 * a)))
        r = np.random.default_rng(int(t * self.cad)); a = (t * self.cad) % 1.0                                                           # snow kicked up at every step
        for k in range(26):
            x, vy, vx, z = r.random(4); q2 = w(np.array([[285 + (x - .5) * 90 + (vx - .5) * 330 * a, 960 - (60 + 210 * vy) * a + 330 * a * a]]), 1.0)[0]; cv.drawCircle(float(q2[0]), float(q2[1]), (3 + 9 * z) * (1 - .5 * a), skia.Paint(AntiAlias=True, Color4f=skia.Color4f(.90, .94, 1, .9 * (1 - a))))
        self.snow.draw(cv, t * 1.6 + 3, View(290, 512, 1.4 + 1.2 * u), 1.5, .8)


class S10(Shot):
    """Sir... I only buy."""

    def setup(self):
        big = pic("s10_2"); M = np.load(f"{MASK}/ms10_2.npz"); man, hand = clean(M["man"], 1.5), clean(M["hand"], 1.5); hat = area((160, 98), (175, 72), (220, 55), (290, 47), (350, 55), (400, 80), (422, 102), (412, 160), (402, 230), (402, 300), (172, 300), (174, 210), (160, 140)); head = np.maximum(clean(M["head"], 1.5), hat * man)
        jar = area((388, 500), (520, 490), (535, 620), (400, 660), (388, 600)); head = head * (1 - hand); self.plate_of("s10_2", man); cheek = fill(big, hand * area((360, 480), (470, 480), (470, 700), (360, 700))); hm = np.maximum(head, area((380, 480), (425, 470), (415, 560), (372, 620), (350, 640)) * hand)
        self.head_p = Part(cheek, hm, 6); arm = np.maximum(hand, area((430, 740), (525, 735), (576, 790), (576, 1024), (440, 1024), (420, 860)) * man); self.arm = Part(big, arm, 7)
        coll = area((165, 580), (380, 560), (372, 700), (296, 700), (180, 640)); t = fill(big, head * area((140, 560), (400, 560), (400, 700), (140, 700))); t = fill(t, hand); body = np.maximum(man * (1 - head) * (1 - hat), 0); self.body = Part(t, np.maximum(body, coll), 9)
        self.open_p = Part(pic('s10_szaj_1'), hm * area((205, 548), (240, 540), (285, 534), (330, 540), (365, 550), (352, 600), (330, 640), (240, 640), (215, 600), soft=7), 5); self.open = Head((290, 430), (160, 230), (292, 690), (290, 495), brows=[(215, 392), (355, 395)], mouth=(284, 551, 594, 44), chin=645, eye=(42, 30))
        self.F = Fig((290, 1300), 620, 290, 290); self.head = Head((290, 430), (160, 230), (292, 690), (290, 495), brows=[(215, 392), (355, 395)], mouth=(286, 561, 568, 62), chin=640, eye=(42, 30)); self.m = take("18_08", 10.2, self.n, .9, 4); jaw, wide = talk("10", self.n, "07"); self.jaw, self.wide = jaw, wide; b = word("10", "buy"); self.nod = spring(ss(b - .18, b + .05, self.t) - ss(b + .3, b + .8, self.t), f=2.0, z=.7); self.low = spring(ss(.9, 1.6, self.t), f=1.1, z=.85); self.no = np.sin((self.t - 1.15) * 2 * np.pi * 1.35) * ss(1.1, 1.35, self.t) * (1 - ss(b - .1, b + .1, self.t))

    def draw(self, cv, t):
        i = self.i(t); u = ss(0, 1, t / self.dur); v = View(300 - 8 * u, 500 + 25 * u, 1.04 + .12 * u); m = self.m; br = math.sin(t * 1.9); self.plate.draw(cv, v(self.plate.V, .3)); d, lo = self.nod[i], self.low[i]
        q = dict(lean=.35 * m["lean"][i], up=.9 * br + 5 * d, breath=br, twist=.5 * m["twist"][i], sh=.7 * m["shoulders"][i], size=1 + .012 * d); self.body.draw(cv, v(self.F.trunk(self.body.V, **q))); H0 = self.F.trunk(self.head.neck[None], **q)[0] - self.head.neck; j = self.jaw[i]
        p = headpose(m, i, .8, .5, .7, 12); p.update(yaw=p["yaw"] + 5 - 8 * lo + 6 * self.no[i], pitch=p["pitch"] + 6 * d - 1.5 * j, roll=p["roll"] - 2.2 * d + 1.5 * self.no[i], hx=H0[0], hy=H0[1]); face = dict(jaw=1 + 1.5 * j, width=1 - .22 * self.wide[i], brow=5 * d + 3 * j, frown=2 * lo, smile=3 + 4 * ss(2.0, 2.5, t)); self.head_p.draw(cv, v(self.head.turn(self.head.face(self.head_p.V, face), p), 1.06)); self.open_p.draw(cv, v(self.head.turn(self.open.face(self.open_p.V, {**face, 'jaw': .22 + .95 * j, 'smile': 0}), p), 1.06), ss(.06, .22, j))
        E = np.array([530., 1010.]); A = self.arm.V; Q = rot(A, E, 1.3 * math.sin(t * 1.5) + .4 * m["lean"][i] + 5.5 * lo, 1.0); Q[:, 1] += 1.2 * br + 20 * lo; Q = rot(Q, rot(np.array([[480., 760.]]), E, 5.5 * lo)[0], 2.2 * math.sin(t * 1.5 + 1), ss(830, 700, A[:, 1])); self.arm.draw(cv, v(Q, 1.18)); L = v(rot(np.array([[458., 590.]]), E, 5.5 * lo) + [0, 20 * lo], 1.18)[0]; g = 1 + .12 * math.sin(t * 5.3) + .08 * math.sin(t * 9.1); glow(cv, L, 330, (1, .62, .16), .16 * g); glow(cv, L, 110, (1, .85, .45), .22 * g)
        r = np.random.default_rng(4)
        for k in range(16):                                     # the evening swirls in the jar
            a, b, c, d2 = r.random(4); an = t * (1.4 + 2 * a) + 6.28 * b; P = L + np.array([math.cos(an) * 78 * (.4 + .6 * c), math.sin(an * .7 + 6 * d2) * 80]); glow(cv, P, 9 + 8 * d2, (1, .92, .6), .55 * (.5 + .5 * math.sin(t * 6 + 9 * a)))


class S12(Shot):
    """the boy and the last evening"""

    def setup(self):
        big = pic("s12_1"); M = np.load(f"{MASK}/ms12_1.npz"); g = {k: one(clean(M[k], 1.5)) for k in M}; hair = area((130, 420), (95, 400), (60, 395), (75, 335), (40, 330), (100, 270), (62, 268), (120, 220), (160, 160), (220, 135), (275, 108), (360, 120), (440, 170), (510, 245), (490, 270), (525, 330), (505, 345), (522, 398), (480, 430)) * clean(M["kid"], 3.0); head = np.maximum(g["head"], hair)
        kid = np.maximum.reduce([g["kid"], head, area((128, 900), (450, 900), (450, 1024), (140, 1024))]); self.plate_of("s12_1", kid); t = fill(big, np.maximum.reduce([head * area((130, 560), (460, 560), (460, 640), (130, 640))])); t = fill(t, np.maximum.reduce([cv2.dilate(g["glass"], np.ones((25, 25))), g["armL"] * area((150, 740), (260, 740), (260, 880), (150, 880)), g["armR"] * area((320, 740), (420, 740), (420, 880), (320, 880))])); self.body = Part(t, np.maximum(kid * (1 - head), area((200, 570), (380, 570), (380, 660), (200, 660))), 8)
        self.head_p = Part(big, head, 6); self.aL, self.aR = Part(big, g["armL"], 6), Part(big, g["armR"], 6); self.glass = Part(big, np.maximum(g["glass"], area((228, 640), (350, 640), (345, 740), (300, 765), (345, 850), (362, 895), (215, 895), (232, 850), (280, 765), (232, 740))), 6)
        self.joy_p = Part(pic('s12_szaj_2'), head * area((140, 335), (460, 335), (455, 590), (290, 602), (150, 590), soft=9), 6); self.laugh = Head((290, 390), (180, 220), (290, 600), (290, 490), [(212, 444), (374, 444)], [(210, 362), (374, 362)], (294, 522, 580, 58), 612, (36, 42))
        self.F = Fig((290, 1200), 660, 170, 290); self.head = Head((290, 390), (180, 220), (290, 600), (290, 490), [(212, 444), (374, 444)], [(210, 362), (374, 362)], (300, 548, 571, 30), 602, (36, 42)); self.m = take("19_08", 11.0, self.n, .8, 4); self.lift = spring(ss(.25, .8, self.t), f=1.5, z=.65); self.joy = spring(ss(.5, .85, self.t), f=2.4, z=.65); self.blink = ss(.44, .55, self.t); self.gl = spring(ss(.56, .75, self.t) * (.62 + .30 * np.sin((self.t - .56) * 2 * np.pi * 4.6) * np.exp(-(self.t - .56).clip(0) * .9)), f=6, z=.8)

    def draw(self, cv, t):
        i = self.i(t); u = ss(0, 1, t / self.dur); v = View(290, 520 - 30 * u, 1.02 + .12 * u); m = self.m; L, joy = self.lift[i], self.joy[i]; br = math.sin(t * 3); self.plate.draw(cv, v(self.plate.V, .3)); q = dict(lean=.4 * m["lean"][i], up=-7 * joy + .8 * br, breath=br, twist=.4 * m["twist"][i], sh=.5 * m["shoulders"][i]); T_ = lambda V: self.F.trunk(V, **q)
        self.body.draw(cv, v(T_(self.body.V))); d = np.array([1.5 * math.sin(t * 2), -26 * L - 6 * joy]); C = np.array([290., 780.]); a = 2.5 * math.sin(t * 1.7) + 5 * (L - ss(.25, .8, t))
        for part, J in ((self.aL, np.array([(125, 670), (75, 835), (165, 830), (215, 790)], float)), (self.aR, np.array([(455, 670), (505, 835), (415, 830), (365, 790)], float))):
            H1 = rot(J[2:], C, a) + d; S = T_(J[:1])[0]; part.draw(cv, v(limb(part.V, J, [S, J[1] + d * [0, .55] + [(-1 if J[1][0] < 290 else 1) * 9 * L, 0], *H1], 26), 1.1))
        G = lambda V: v(rot(V, C, a) + d, 1.12); self.glass.draw(cv, G(self.glass.V))
        H0 = T_(self.head.neck[None])[0] - self.head.neck; p = headpose(m, i, .8, .5, .8, 11); p.update(pitch=p["pitch"] + 6 - 11 * joy, roll=p["roll"] + 3.0 * joy, hx=H0[0], hy=H0[1]); on = ss(.555, .575, t); face = dict(jaw=.55 + .9 * joy, width=1 + .3 * joy, brow=7 * joy * (1 - on), gy=5 * (1 - joy)); lf = dict(jaw=.25 + self.gl[i], brow=4 * self.gl[i]); f = lambda V: v(self.head.turn(self.head.face(V, face) * (1 - on) + self.laugh.face(V, lf) * on, p), 1.06); self.head_p.draw(cv, f(self.head_p.V)); self.head.lids(cv, self.blink[i] * (on < 1), f, (252, 228, 200), line=4); self.joy_p.draw(cv, f(self.joy_p.V), on)
        g = (.6 + .6 * joy) * (1 + .08 * math.sin(t * 7)); K = G(np.array([[290., 715.]]))[0]; glow(cv, K, 560, (1, .60, .18), .20 * g); glow(cv, K, 170, (1, .85, .45), .30 * g); r = np.random.default_rng(6)
        for k in range(34):                                     # sparks of the evening rise from the glass
            a1, b, c, e = r.random(4); w = (t * (.35 + .5 * a1) + b) % 1.0; P = K + np.array([(c - .5) * 260 * (.4 + w) + 26 * math.sin(6 * w + 9 * e), 60 - 760 * w * (.5 + .5 * a1)]); glow(cv, P, 6 + 9 * e, (1, .82, .4), .9 * joy * math.sin(math.pi * w))


class S02(Shot):
    """he laughs in the rain of money"""

    def setup(self):
        big = pic("s02_csukott_1"); M = np.load(f"{MASK}/ms02_csukott_1.npz"); g = {k: one(clean(M[k], 1.5)) for k in M}; arms = np.maximum(g["armL"], g["armR"]); man = np.maximum.reduce([g["man"], g["head"], arms]); self.plate_of("s02_csukott_1", man)
        t = fill(big, np.maximum(g["head"] * area((190, 440), (420, 440), (420, 560), (190, 560)), cv2.dilate(arms, np.ones((7, 7))))); self.body = Part(t, np.maximum(man * (1 - g["head"]) * (1 - arms), area((225, 480), (365, 480), (372, 560), (385, 650), (400, 800), (420, 940), (450, 1024), (170, 1024), (200, 900), (240, 700), (225, 560))), 8); self.hp = Part(big, g["head"], 6); self.aL, self.aR = Part(big, g["armL"], 6), Part(big, g["armR"], 6)
        self.face_p = Part(pic("s02_2"), g["head"] * area((212, 395), (392, 395), (385, 470), (350, 530), (250, 530), (222, 470), soft=6), 5); self.F_ = Fig((300, 1150), 560, 190, 300); self.head = Head((303, 370), (100, 140), (303, 540), (302, 405), brows=[(255, 345), (350, 345)], mouth=(303, 436, 474, 32), chin=535, eye=(28, 26)); self.m = take("13_14", 1.2, self.n, .9, 3)
        t = self.t; self.ha = np.sin(t * 2 * np.pi * 4.4) * np.exp(-((t % .95) - .05).clip(0) * 1.2); self.up = spring(ss(-.1, .2, t) - .55 * ss(.55, .8, t) + .65 * ss(.95, 1.2, t), f=2.4, z=.55)

    def draw(self, cv, t):
        i = self.i(t); u = ss(0, 1, t / self.dur); v = View(300, 505 - 15 * u, 1.02 + .10 * u, .5 * math.sin(t * 1.7)); m, h, up = self.m, self.ha[i], self.up[i]; self.plate.draw(cv, v(self.plate.V, .3))
        q = dict(lean=.6 * m["lean"][i] + .8 * math.sin(t * 2.3), up=-5 * h - 6 * up, breath=.8 * h, sh=.6 * m["shoulders"][i], twist=.5 * m["twist"][i]); T_ = lambda V: self.F_.trunk(V, **q); self.body.draw(cv, v(T_(self.body.V)))
        for part, E, W0, s, ph in ((self.aL, np.array([95., 712]), np.array([112., 600]), 1, 0), (self.aR, np.array([500., 712]), np.array([485., 600]), -1, .8)):
            V = part.V; D = T_(E[None])[0] - E; a = s * (-9 * up + 3 + 4 * math.sin(t * 4.2 + ph)); Q = rot(V, E, a, ss(735, 640, V[:, 1])); Wr = rot(W0[None], E, a)[0]; Q = rot(Q, Wr, s * (-10 * up + 5 + 7 * math.sin(t * 4.2 + ph - .9)), ss(610, 565, V[:, 1])); part.draw(cv, v(Q + D + [0, -10 * up * 0], 1.12))
        H0 = T_(self.head.neck[None])[0] - self.head.neck; p = headpose(m, i, .8, .5, .8, 11); p.update(pitch=p["pitch"] - 5 * up - 2 * h, roll=p["roll"] + 3 * math.sin(t * 2.9), hx=H0[0], hy=H0[1]); face = dict(jaw=.92 + .22 * h, brow=2 + 2 * h, smile=0); f = lambda V: v(self.head.turn(self.head.face(V, face), p), 1.06); self.hp.draw(cv, f(self.hp.V)); self.face_p.draw(cv, f(self.face_p.V))


class S03(Shot):
    """the jar with the evening changes hands"""

    def setup(self):
        big = pic("s03_3"); M = np.load(f"{MASK}/ms03_3.npz"); g = {k: one(clean(M[k], 2.0)) for k in M}; things = np.maximum.reduce([g["jar"], g["handL"], g["handR"], area((262, 575), (322, 575), (328, 690), (258, 690))]); mb = np.maximum(g["man"], g["manhead"]); rb = np.maximum(g["mer"], g["merhead"]); self.plate_of("s03_3", np.maximum.reduce([mb, rb, things]))
        t = fill(big, np.maximum(g["manhead"] * area((60, 420), (240, 420), (240, 500), (60, 500)), g["merhead"] * area((350, 440), (520, 440), (520, 540), (350, 540))))
        self.mb = Part(t, np.maximum(mb * (1 - g["manhead"]), area((95, 430), (170, 430), (185, 480), (80, 480))), 8); self.rb = Part(t, np.maximum(rb * (1 - g["merhead"]), area((395, 440), (510, 440), (520, 490), (390, 490))), 8); self.mh, self.rh = Part(big, g["manhead"], 6), Part(big, g["merhead"], 6); self.jar = Part(big, things, 6)
        self.sad = Part(pic("s03_nez_1"), g["manhead"] * area((120, 285), (235, 285), (240, 395), (190, 400), (120, 395), soft=8), 5); self.FM, self.FR = Fig((130, 1050), 470, 150, 130), Fig((470, 1050), 470, 150, 470); self.HM, self.HR = Head((140, 340), (110, 130), (130, 455), (225, 365)), Head((420, 390), (100, 120), (460, 470), (345, 390))
        self.a, self.b = take("18_08", 8.0, self.n, .8, 4), take("19_08", 9.0, self.n, .8, 4); t = self.t; self.pull = spring(.30 * ss(.25, .5, t) - .25 * ss(.55, .8, t) + .95 * ss(.95, 1.45, t), f=2.2, z=.62); self.glee = spring(ss(1.0, 1.3, t), f=2.5, z=.6)

    def draw(self, cv, t):
        i = self.i(t); u = ss(0, 1, t / self.dur); v = View(290, 520 + 25 * u, 1.05 + .17 * u, .3 * math.sin(t * .9)); self.plate.draw(cv, v(self.plate.V, .3)); d = 34 * self.pull[i]; gl = self.glee[i]; a, b = self.a, self.b; br = math.sin(t * 2.2); bob = 2.5 * math.sin(t * 2.6)
        def body(V, F, m, side, **q):
            Q = F.trunk(V, breath=br, sh=.3 * m["shoulders"][i], **q); w = ss(0, 1, ((V[:, 0] - 90) / 120 if side < 0 else (500 - V[:, 0]) / 130)) * np.exp(-((V[:, 1] - 670) / 95) ** 4); return Q * (1 - w[:, None]) + (V + [d, bob]) * w[:, None]
        qm = dict(lean=.35 * a["lean"][i] + 1.6 * self.pull[i], up=4 * self.pull[i]); qr = dict(lean=.35 * b["lean"][i] + 1.0 * self.pull[i], up=-3 * gl)
        self.mb.draw(cv, v(body(self.mb.V, self.FM, a, -1, **qm))); self.rb.draw(cv, v(body(self.rb.V, self.FR, b, 1, **qr))); self.jar.draw(cv, v(self.jar.V + [d, bob], 1.05))
        H = self.FM.trunk(self.HM.neck[None], **qm)[0] - self.HM.neck; p = headpose(a, i, .25, .2, .4, 7); p.update(roll=p["roll"] + 3.0 * self.pull[i] + 5 * ss(1.1, 1.8, t), hx=H[0], hy=H[1]); f = lambda V: v(self.HM.turn(V, p), 1.05); self.mh.draw(cv, f(self.mh.V)); self.sad.draw(cv, f(self.sad.V), ss(1.15, 1.17, t))
        H = self.FR.trunk(self.HR.neck[None], **qr)[0] - self.HR.neck; p = headpose(b, i, .25, .2, .5, 7); p.update(roll=p["roll"] - 3 * self.pull[i] + 2.2 * gl * math.sin(t * 2 * math.pi * 3.4) * math.exp(-max(0, t - 1.2)), hx=H[0], hy=H[1]); self.rh.draw(cv, v(self.HR.turn(self.rh.V, p), 1.05))
        L = v(np.array([[292. + d, 612 + bob]]), 1.05)[0]; k = 1 + .12 * math.sin(t * 5.3) + .08 * math.sin(t * 9.1); glow(cv, L, 430, (1, .60, .16), .20 * k); glow(cv, L, 120, (1, .85, .45), .28 * k); r = np.random.default_rng(4)
        for k in range(14):
            a1, b1, c, e = r.random(4); an = t * (1.4 + 2 * a1) + 6.28 * b1; glow(cv, L + np.array([math.cos(an) * 60 * (.3 + .7 * c), math.sin(an * .7 + 6 * e) * 55]), 8 + 7 * e, (1, .92, .6), .55 * (.5 + .5 * math.sin(t * 6 + 9 * a1)))


class S04(Shot):
    """the birthday: she claps, then the light of the candles is drawn into the jar"""
    F = [(247.5, 547), (282, 547), (311, 546), (353.5, 546)]

    def setup(self):
        big = pic("s04_12"); M = np.load(f"{MASK}/ms04_12.npz"); g = {k: one(clean(M[k], 1.5)) for k in M}; fl = np.maximum.reduce([area((x - 9, y + 1), (x - 8, y - 12), (x, y - 33), (x + 8, y - 12), (x + 9, y + 1), soft=1.2) for x, y in self.F]); aL, aR = g["armL"], g["armR"]; head = g["head"] * (1 - cv2.dilate(np.maximum(aL, aR), np.ones((5, 5)))); head = np.maximum(head, g["head"] * area((130, 200), (430, 200), (425, 470), (380, 510), (290, 530), (200, 510), (140, 460)))
        clear = fill(big, cv2.dilate(fl, np.ones((9, 9)))); shirt = np.maximum(g["shirt"], area((175, 600), (185, 555), (215, 520), (250, 500), (340, 500), (375, 520), (395, 560), (400, 620), (175, 620))); wick = np.maximum.reduce([area((x - 7, y - 2), (x + 7, y - 2), (x + 7, 615), (x - 7, 615), soft=1.0) for x, y in self.F])
        front = np.maximum.reduce([wick, g["cake"] * area((160, 580), (400, 580), (400, 720), (160, 720)), area((180, 700), (180, 612), (192, 600), (225, 590), (262, 586), (370, 588), (430, 589), (468, 600), (478, 622), (478, 660), (520, 700)), g["jar"], area((0, 668), (576, 668), (576, 1024), (0, 1024))]); self.plate_of("s04_12", np.maximum.reduce([g["girl"], head, aL, aR, shirt, front]))
        neck = fill(clear, np.maximum.reduce([head, cv2.dilate(wick, np.ones((7, 7))), cv2.dilate(aL, np.ones((7, 7))), cv2.dilate(aR, np.ones((7, 7)))])); self.shirt = Part(neck, shirt, 8); self.front = Part(clear, front, 12); self.fl = [Part(big, area((x - 9, y + 1), (x - 8, y - 12), (x, y - 33), (x + 8, y - 12), (x + 9, y + 1), soft=1.2), 3) for x, y in self.F]; self.aL, self.aR = Part(big, aL, 6), Part(big, aR, 6)
        t2 = fill(big, np.maximum(aL, aR) * g["head"]) if False else big; self.hp = Part(t2, head, 6); self.op = Part(pic("s04_szem_2"), head * area((175, 315), (410, 315), (412, 460), (370, 500), (290, 512), (210, 500), (172, 455), soft=8), 6)
        self.G = Fig((290, 760), 510, 130, 290); self.head = Head((290, 370), (150, 165), (290, 505), (302, 395), mouth=(296, 424, 470, 38), chin=505); self.om = Head((290, 370), (150, 165), (290, 505), (302, 395), [(240, 367), (357, 363)], [(235, 320), (355, 318)], (302, 443, 455, 18), 505, (30, 34)); self.m = take("13_14", 2.2, self.n, .8, 4)
        t = self.t; self.awe = spring(ss(.92, 1.15, t), f=2.6, z=.65); self.clap = np.maximum(0, np.sin((t - .02) * 2 * np.pi * 3.1)) * (1 - ss(.75, .95, t)); self.clap = spring(self.clap, f=7, z=.9); self.fill_ = ss(1.0, 1.75, t)

    def draw(self, cv, t):
        i = self.i(t); u = ss(0, 1, t / self.dur); v = View(290 + 20 * u, 500 + 60 * u, 1.04 + .14 * u); m = self.m; aw = self.awe[i]; c = self.clap[i]; hop = -8 * c; out = ss(.85, 1.25, t); self.plate.draw(cv, v(self.plate.V, .3)); wash(cv, (.0, .0, .02), .45 * out)
        lamp = 1 - .25 * out; q = dict(lean=.35 * m["lean"][i], up=hop - 3 * aw, breath=math.sin(t * 3)); self.shirt.draw(cv, v(self.G.trunk(self.shirt.V, **q))); H = self.G.trunk(self.head.neck[None], **q)[0] - self.head.neck
        p = headpose(m, i, .6, .4, .8, 9); p.update(roll=p["roll"] + 3 * math.sin(t * 2 * math.pi * 1.55) * (1 - aw), pitch=p["pitch"] - 3 * c * (1 - aw) + 8 * aw, hx=H[0], hy=H[1] + 5 * aw); on = ss(1.0, 1.02, t); fa = dict(jaw=.80 + .30 * math.sin(t * 2 * math.pi * 3.1) ** 2 - .5 * ss(.85, 1.0, t)); fo = dict(gy=4 * ss(1.1, 1.3, t), brow=6 * aw, jaw=1 + .6 * aw)
        f = lambda V: v(self.head.turn(self.head.face(V, fa) * (1 - on) + self.om.face(V, fo) * on, p), 1.03); self.hp.draw(cv, f(self.hp.V)); self.op.draw(cv, f(self.op.V), on)
        for part, E, W0, s in ((self.aL, np.array([165., 606]), np.array([150., 545]), 1), (self.aR, np.array([415., 606]), np.array([430., 545]), -1)):
            Q = rot(part.V, E, s * (20 * c - 5 + 10 * aw), ss(608, 560, part.V[:, 1])); W1 = rot(W0[None], E, s * (20 * c - 5 + 10 * aw))[0]; Q = rot(Q, W1, s * (9 * c - 6 * aw + 2.5 * math.sin(t * 5)), ss(555, 520, part.V[:, 1])); part.draw(cv, v(Q + [0, hop * .6], 1.08))
        self.front.draw(cv, v(self.front.V, 1.15)); J = np.array([360., 800.]); mouth = np.array([362., 612.])
        for k, (part, (x, y)) in enumerate(zip(self.fl, self.F)):  # each flame leans, lets go of its wick and is drawn into the jar
            a = ss(0, 1, (t - .80 - .07 * k) / .42); Q = flame(part.V, (x, y), 33, t, k * 1.7, 1.2)
            if a < 1:
                B = np.array([x, y - 12.]); C = np.array([(x + mouth[0]) / 2, 470. - 12 * k]); P = (1 - a) ** 2 * B + 2 * a * (1 - a) * C + a * a * mouth; g = 1 - .45 * a; part.draw(cv, v((Q - B) * [g, g * (1 + 1.1 * math.sin(math.pi * a))] + P, 1.15)); L = v(P[None], 1.15)[0]; glow(cv, L, 150, (1, .60, .2), .22 * (1 + .2 * math.sin(t * 13 + k))); glow(cv, L, 46, (1, .9, .6), .35)
        fi = self.fill_[i]; k = 1 + .10 * math.sin(t * 5.3) + .06 * math.sin(t * 9.1); L = v(J[None], 1.15)[0]; glow(cv, L, 900, (1, .55, .14), .42 * fi * k); glow(cv, L, 420, (1, .70, .24), .75 * fi * k); glow(cv, L, 230, (1, .88, .50), .70 * fi * k); r = np.random.default_rng(9)
        for n in range(44):
            a1, b1, c1, e = r.random(4); w = ss(0, .25, t - .95 - .6 * a1); an = t * (1.2 + 2 * a1) + 6.28 * b1; P = np.array([360 + math.cos(an) * 105 * (.2 + .8 * c1), 805 + math.sin(an * .8 + 6 * e) * 110]); glow(cv, v(P[None], 1.15)[0], 9 + 12 * e, (1, .90, .55), .7 * w * (.5 + .5 * math.sin(t * 6 + 9 * a1)))


class S05(Shot):
    """the summer by the sea"""
    F = [(182, 731), (209, 731), (240, 732), (279, 730), (309, 742)]

    def setup(self):
        big = pic("s05_1"); M = np.load(f"{MASK}/ms05_1.npz"); g = {k: one(clean(M[k], 1.5)) for k in M}; g["woman"] = np.maximum(g["woman"], area((350, 640), (400, 560), (500, 600), (525, 700), (505, 800), (400, 805)) * clean(M["woman"], 5)); self.plate_of("s05_1", np.maximum.reduce(list(g.values()))); feather = lambda m: cv2.GaussianBlur(m, (0, 0), 1.0)
        fl = np.maximum.reduce([area((x - 6, y + 1), (x - 5, y - 12), (x, y - 38), (x + 5, y - 12), (x + 6, y + 1), soft=1.0) for x, y in self.F[:4]]); clear = fill(big, cv2.dilate(fl, np.ones((7, 7)))); t = fill(clear, np.maximum(g["girlhead"] * area((60, 610), (300, 610), (300, 720), (60, 720)), g["womanhead"] * area((330, 440), (420, 440), (420, 520), (330, 520))))
        self.gb = Part(t, np.maximum(g["girl"] * (1 - g["girlhead"]), area((135, 640), (225, 640), (235, 680), (125, 680))), 8); self.wb = Part(t, np.maximum(g["woman"] * (1 - g["womanhead"] * area((280, 240), (440, 240), (440, 500), (280, 500))), area((385, 470), (440, 470), (445, 510), (380, 510))), 8); self.gh, self.wh = Part(big, g["girlhead"], 6), Part(big, g["womanhead"], 6)
        front = np.maximum.reduce([g["cake"], g["jar"], area((70, 860), (120, 800), (120, 770), (350, 770), (355, 800), (400, 850), (380, 890), (240, 920), (110, 900))]) * (1 - .0); hands = g["girl"] * area((140, 720), (225, 720), (225, 785), (140, 785)); self.front = Part(clear, front * (1 - hands), 14); self.hold = Part(clear, np.maximum(hands, area((290, 700), (375, 690), (375, 775), (290, 775)) * np.maximum(g["woman"], g["cake"])), 10); self.fl = [Part(big, area((x - 6, y + 1), (x - 5, y - 12), (x, y - 38), (x + 5, y - 12), (x + 6, y + 1), soft=1.0), 3) for x, y in self.F[:4]]
        z = pic("s05_szem_1"); self.gl = Part(z, g["girlhead"] * area((108, 535), (278, 535), (276, 640), (190, 672), (112, 640), soft=5), 5); self.wl = Part(z, g["womanhead"] * area((300, 325), (450, 325), (450, 420), (400, 462), (312, 430), soft=5), 5)
        self.G, self.W = Fig((150, 850), 660, 110, 180), Fig((430, 800), 510, 110, 430); self.HG, self.HW = Head((185, 570), (90, 105), (185, 675), (215, 600), mouth=(200, 622, 650, 26), chin=672), Head((390, 390), (75, 110), (420, 490), (365, 405)); self.a, self.b = take("13_14", 3.4, self.n, .8, 4), take("18_08", 6.0, self.n, .8, 4)
        t = self.t; self.sold = ss(1.15, 1.75, t); self.sway = spring(np.sin(t * 2.1) + .5 * np.sin(t * 3.7), f=1.2, z=.5)

    def draw(self, cv, t):
        i = self.i(t); u = t / self.dur; v = View(290 - 14 * u, 540 + 20 * u, 1.15 - .10 * u); a, b = self.a, self.b; V = self.plate.V.copy(); sea = ss(368, 385, V[:, 1]) * (1 - ss(470, 520, V[:, 1])); V[:, 1] += sea * (3.2 * np.sin(V[:, 0] * .03 + V[:, 1] * .09 - t * 3.2) + 5 * ss(420, 480, V[:, 1]) * math.sin(t * 2.4)); V[:, 0] += sea * 2.5 * np.sin(V[:, 1] * .16 + t * 2.7); self.plate.draw(cv, v(V, .35)); r = np.random.default_rng(2)
        for k in range(26):                                     # the sun glitters on the water
            x, y, c, e = r.random(4); glow(cv, v(np.array([[130 + 320 * x, 378 + 78 * y]]), .35)[0], 12 + 16 * e, (1, .85, .45), .7 * max(0, math.sin(t * (4 + 5 * c) + 6.3 * e)) ** 3)
        for k, (x0, y0, z) in enumerate(((90, 250, 1.0), (150, 215, .7), (455, 170, .8))):
            c = v(np.array([[x0 + 48 * t * z, y0 - 14 * t]]), .3)[0]; w = 46 * z; fl = math.sin(t * 9 + k * 2); q = skia.Path(); q.moveTo(float(c[0] - w), float(c[1] - .55 * w * fl)); q.quadTo(float(c[0] - .45 * w), float(c[1] - .5 * w), float(c[0]), float(c[1])); q.quadTo(float(c[0] + .45 * w), float(c[1] - .5 * w), float(c[0] + w), float(c[1] - .55 * w * fl)); cv.drawPath(q, skia.Paint(AntiAlias=True, Color=skia.Color(24, 14, 12), Style=skia.Paint.kStroke_Style, StrokeWidth=9 * z, StrokeCap=skia.Paint.kRound_Cap))
        br = math.sin(t * 2.3); qw = dict(lean=.35 * b["lean"][i] - .8 * math.sin(t * 1.6), breath=br); hw = bell(self.wb.V, (330, 745), 70, 70) ** .7; Q = self.W.trunk(self.wb.V, pin=hw, **qw); hair = ss(460, 700, self.wb.V[:, 1]) * ss(445, 500, self.wb.V[:, 0]) * (self.wb.V[:, 1] < 700); Q[:, 0] += 7 * self.sway[i] * hair; self.wb.draw(cv, v(Q, .95)); H = self.W.trunk(self.HW.neck[None], **qw)[0] - self.HW.neck
        p = headpose(b, i, .55, .4, .7, 9); p.update(roll=p["roll"] + 2.5 * math.sin(t * 2.6), hx=H[0], hy=H[1]); hr = ss(420, 640, self.wh.V[:, 1]); lw = ss(.34, .36, t) * (1 - ss(1.29, 1.31, t)); f = lambda V: v(self.HW.turn(V, p), .97); P = f(self.wh.V); K = v(self.wh.V + [0, 0], .97); w = hr[:, None]; P = P * (1 - w) + (K + [22 * self.sway[i], 0]) * w; self.wh.draw(cv, P); self.wl.draw(cv, f(self.wl.V), lw)
        hop = -7 * abs(math.sin(t * 2 * math.pi * 1.5)); qg = dict(lean=.4 * a["lean"][i], up=hop, breath=br); hg = np.maximum(bell(self.gb.V, (180, 765), 60, 50), bell(self.gb.V, (285, 735), 50, 50)) ** .6; self.gb.draw(cv, v(self.G.trunk(self.gb.V, pin=hg, **qg), 1.05)); H = self.G.trunk(self.HG.neck[None], **qg)[0] - self.HG.neck
        p = headpose(a, i, .7, .5, .8, 11); p.update(roll=p["roll"] + 5 * math.sin(t * 2 * math.pi * .75 * 2), hx=H[0], hy=H[1]); lg = ss(.16, .18, t) * (1 - ss(1.09, 1.11, t)); f = lambda V: v(self.HG.turn(self.HG.face(V, dict(jaw=1 + .25 * math.sin(t * 13) * (1 - lg))), p), 1.07); V = self.gh.V; Q = V.copy(); pig = bell(V, (78, 640), 40, 60) + bell(V, (290, 630), 40, 60); Q[:, 0] -= pig * 9 * math.cos(t * 2 * math.pi * 1.5); Q[:, 1] -= pig * hop * .8; self.gh.draw(cv, f(Q)); self.gl.draw(cv, f(self.gl.V), lg)
        self.front.draw(cv, v(self.front.V, 1.1)); self.hold.draw(cv, v(self.hold.V, 1.1))
        for k, (part, c) in enumerate(zip(self.fl, self.F)):
            part.draw(cv, v(flame(part.V, c, 36, t, 1.3 * k, 1.4), 1.1)); glow(cv, v(np.array([[c[0], c[1] - 14.]]), 1.1)[0], 70, (1, .8, .45), .22)
        so = self.sold[i]; L = v(np.array([[465., 850.]]), 1.1)[0]; S = v(np.array([[288., 330.]]), .3)[0]; wash(cv, (.05, .05, .16), .42 * so)          # the summer runs into the jar
        for k in range(40):
            x, y, c, e = r.random(4); a1 = np.clip((t - 1.0 - .45 * x) / .5, 0, 1)
            if 0 < a1 < 1:
                B = S + np.array([(y - .5) * 900, (c - .5) * 420]); C = (B + L) / 2 + np.array([260 * (e - .3), -260]); P = (1 - a1) ** 2 * B + 2 * a1 * (1 - a1) * C + a1 * a1 * L; glow(cv, P, 16 + 18 * e, (1, .80, .38), .9)
        glow(cv, L, 430, (1, .62, .18), .42 * so); glow(cv, L, 170, (1, .88, .5), .60 * so)


class S06(Shot):
    """the mansion: he walks home and the lights go out"""

    def setup(self):
        big = pic("s06_1"); me = area((274, 500), (302, 500), (304, 550), (272, 550)); clear = fill(big, me * 1.0) if False else fill(big, area((277, 503), (300, 503), (303, 556), (274, 556), soft=1.5)); self.plate = Part(clear, None, 16); S = cv2.resize(clear, (SW, SH), interpolation=cv2.INTER_AREA); h = cv2.cvtColor(S, cv2.COLOR_BGR2HSV); yl = ((h[..., 0] > 12) & (h[..., 0] < 34) & (h[..., 1] > 110) & (h[..., 2] > 120)).astype(np.uint8); yl[:190] = 0; yl[540:] = 0
        yl = cv2.morphologyEx(yl, cv2.MORPH_CLOSE, np.ones((5, 5))); n, l, st, ce = cv2.connectedComponentsWithStats(yl); self.win = []; dark = (clear.astype(np.float32) * [.26, .15, .10]).clip(0, 255).astype(np.uint8); dark[..., 0] = np.maximum(dark[..., 0], (clear[..., 2] * .13).astype(np.uint8)); r = np.random.default_rng(5); q = [k for k in range(1, n) if st[k, 4] > 30]; order = r.permutation(len(q))
        for o, k in zip(order, q):
            if abs(ce[k][0] - 288) < 22 and ce[k][1] > 400:
                continue                                        # the light over the door stays
            self.win.append((Part(dark, cv2.GaussianBlur(cv2.dilate((l == k).astype(np.float32), np.ones((5, 5))), (0, 0), .8), 12), .45 + 1.25 * o / len(q), ce[k]))
        T = Take(glob.glob(f"{TAKE}/02_01*.glb")[0]); self.w = T.flat(180.0); self.k0 = 40; self.snow = [Snow(150, (-60, -60, 636, 1084), 3, (.8, 2.2), -18, 60), Snow(70, (-60, -60, 636, 1084), 5, (2.5, 5.5), -45, 130)]

    def draw(self, cv, t):
        i = self.i(t); u = t / self.dur; v = View(288, 470 + 40 * (1 - u), 1.22 - .19 * ss(0, 1, u) if False else 1.02 + .20 * ss(0, 1, u)); V = self.plate.V.copy(); c = 1 - ss(110, 165, V[:, 1]); V[:, 0] += 9 * t * c * np.sign(288 - V[:, 0]) * np.clip(np.abs(V[:, 0] - 288) / 90 - .4, 0, 1) * -1; tr = np.maximum(ss(110, 40, V[:, 0]), ss(470, 540, V[:, 0])) * ss(980, 420, V[:, 1]) * ss(330, 420, V[:, 1]); V[:, 0] += tr * 3 * np.sin(t * 1.9 + V[:, 1] * .006); self.plate.draw(cv, v(V, .6))
        for part, at, ce in self.win:
            part.draw(cv, v(part.V, .6), ss(0, .05, t - at) - .45 * ss(0, .03, t - at - .07) * (1 - ss(.03, .06, t - at - .07)))
        glow(cv, v(np.array([[288., 528.]]), .6)[0], 95, (1, .80, .40), .55)
        for m in range(2):
            glow(cv, v(np.array([[288., 75.]]), .6)[0], (260, 620)[m], (.62, .74, 1), (.16, .10)[m])
        y0 = 770 - 95 * u; hgt = 112 * (y0 - 330) / 370; k = self.k0 + i; g = self.w; ref = hgt / 1.72; foot = max(g["lfoot"][k][1], g["rfoot"][k][1], g["ltoes_end"][k][1], g["rtoes_end"][k][1]); J = {n: np.array([288 + g[n][k][0] * ref, y0 + (g[n][k][1] - foot) * ref]) for n in g}; S = lambda *p: v(np.array(p, float), .8)
        a = S(J["root"], J["root"] + [0, 1])[:, 1]; px = a[1] - a[0]; ink = lambda w, col=(10, 11, 18): skia.Paint(AntiAlias=True, Color=skia.Color(*col), Style=skia.Paint.kStroke_Style, StrokeWidth=float(w * ref * px), StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)

        def line(w, *n, col=(10, 11, 18)):
            q = skia.Path(); q.addPoly([skia.Point(*map(float, p)) for p in S(*[J[m] if isinstance(m, str) else m for m in n])], False); cv.drawPath(q, ink(w, col))
        sh = S((288 - .16 * ref, y0), (288 + .16 * ref, y0), (300 + .5 * ref, y0 + 1.7 * ref), (300 - .1 * ref, y0 + 1.7 * ref)); q = skia.Path(); q.addPoly([skia.Point(*map(float, p)) for p in sh], True); cv.drawPath(q, skia.Paint(AntiAlias=True, Color4f=skia.Color4f(.04, .06, .16, .55), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5)))
        for rim in (1, 0):                                      # moonlit edge first, then the ink
            e, col = (.045, (150, 175, 225)) if rim else (0, (10, 11, 18)); line(.15 + e, "lfemur", "ltibia", "lfoot", "ltoes_end", col=col); line(.15 + e, "rfemur", "rtibia", "rfoot", "rtoes_end", col=col); line(.12 + e, "lhumerus", "lradius", "lwrist", col=col); line(.12 + e, "rhumerus", "rradius", "rwrist", col=col); up = (J["lowerneck"] - J["root"]); b = skia.Path(); sw = (J["lfoot"][0] - J["rfoot"][0]) * .12
            P = [J["lhumerus"] + [0, -.05 * ref], J["rhumerus"] + [0, -.05 * ref], J["rfemur"] + [(.07 if J["rfemur"][0] > J["root"][0] else -.07) * ref + sw, .26 * ref], J["lfemur"] + [(.07 if J["lfemur"][0] > J["root"][0] else -.07) * ref + sw, .26 * ref]]; b.addPoly([skia.Point(*map(float, p)) for p in S(*P)], True); cv.drawPath(b, skia.Paint(AntiAlias=True, Color=skia.Color(*col))); cv.drawPath(b, ink(.09 + e, col)); h = S(J["head"] + [0, -.02 * ref])[0]; cv.drawCircle(float(h[0]), float(h[1]), float((.145 + e / 2) * ref * px), skia.Paint(AntiAlias=True, Color=skia.Color(*col)))
        for s, d, z in zip(self.snow, (.8, 1.6), (1.0, .8)):
            s.draw(cv, t, View(288, 512, 1 + .25 * u), d, z) if z < 1 else s.draw(cv, t, v, d)


SHOTS = {"01": S01, "02": S02, "03": S03, "04": S04, "05": S05, "06": S06, "07": S07, "08": S08, "09": S09, "10": S10, "12": S12}



def render(shot, out, times=None):
    s = SHOTS[shot]() if shot == "09" else SHOTS[shot](shot); a, surf = canvas(); cv = surf.getCanvas(); r = []; ff = None
    if times is None:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE); times = np.arange(int(round(DUR[shot] * FPS))) / FPS
    for t in times:
        cv.clear(skia.ColorBLACK); s.draw(cv, float(t)); surf.flushAndSubmit()
        if ff:
            ff.stdin.write(a.tobytes())
        else:
            r.append(cv2.resize(a[..., 2::-1], (360, 640), interpolation=cv2.INTER_AREA))
    if ff:
        ff.stdin.close(); ff.wait()
    else:
        cv2.imwrite(out, np.hstack(r))


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]] or None)
