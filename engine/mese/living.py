"""A painted still brought to life: depth, camera moves, head and jaw, breathing, drifting smoke, ember and lamp light.
Everything is one smooth displacement of the picture, so its lines stay exactly as they were drawn."""
import json
import math

import cv2
import numpy as np

W, H = 1080, 1920


def ss(a, b, t):
    u = min(1.0, max(0.0, (t - a) / max(1e-6, b - a)))
    return u * u * (3 - 2 * u)


def poly(shape, pts, blur):
    m = np.zeros(shape, np.float32); cv2.fillPoly(m, [np.array(pts, np.int32)], 1.0)
    return cv2.GaussianBlur(m, (0, 0), blur) if blur else m


class Living:
    """src: the picture at k times its own size; every coordinate below is in the picture's own pixels (1254 square)"""

    def __init__(self, big, small):
        self.big = big; self.k = big.shape[0] / small.shape[0]; n = small.shape[0]; self.n = n; S = (n, n)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        head = poly(S, [(375, 380), (375, 300), (430, 215), (560, 172), (640, 180), (760, 240), (815, 310), (790, 365), (770, 440), (775, 500), (700, 560), (640, 590), (540, 600), (440, 560), (385, 470), (380, 400)], 0)
        head = cv2.GaussianBlur(cv2.dilate(head, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (53, 53))), (0, 0), 8)      # past the contour, into the dark
        hand = poly(S, [(660, 455), (820, 440), (840, 500), (910, 600), (985, 640), (1010, 720), (860, 740), (760, 640), (690, 640), (660, 540)], 16)
        arm = poly(S, [(850, 650), (1000, 640), (1160, 900), (1100, 960), (900, 800)], 40)
        body = poly(S, [(140, 1000), (150, 800), (300, 620), (520, 540), (740, 560), (1000, 680), (1150, 900), (1150, 1110), (140, 1110)], 18)
        chair = poly(S, [(105, 1115), (105, 640), (180, 560), (420, 535), (860, 535), (1090, 560), (1150, 650), (1254, 920), (1254, 1115)], 14)
        table = np.clip((yy - 1085) / 60, 0, 1); glass = poly(S, [(0, 610), (60, 615), (75, 730), (140, 800), (140, 1160), (0, 1165)], 9) + poly(S, [(243, 955), (445, 955), (440, 1165), (250, 1165)], 9) + poly(S, [(810, 1065), (1120, 1065), (1120, 1175), (810, 1175)], 9)
        d = np.zeros(S, np.float32)
        for m, v in ((chair, 0.42), (body, 0.60), (arm, 0.74), (head, 0.80), (hand, 0.92), (table, 1.0), (np.clip(glass, 0, 1), 1.12)):
            d = d * (1 - m) + v * m
        self.depth = d
        follow = np.clip(head + hand * np.clip((900 - xx) / 200, 0, 1), 0, 1); f2 = arm * np.clip((1000 - yy) / 330, 0, 1)
        self.head_w = cv2.GaussianBlur(np.maximum(follow, f2 * 0.75), (0, 0), 10)
        self.xx, self.yy = xx, yy
        self.body_w = body * np.clip((980 - yy) / 330, 0, 1)
        # the jaw: everything under the mouth line, down to the tip of the beard
        line = 462 + 0.02 * (xx - 640)
        across = np.exp(-((xx - 628) / 62) ** 4); below = np.clip((yy - line) / 3.0, 0, 1) * np.clip((600 - yy) / 75, 0, 1)
        self.jaw_w = across * below * (1 - np.clip(hand * 1.4, 0, 1)) * np.clip((690 - xx) / 20, 0, 1)
        # smoke: what is brighter than the dark wall, over the cigar
        zone = poly(S, [(780, 470), (720, 330), (690, 160), (680, 0), (1175, 0), (1150, 260), (1010, 420), (985, 540), (900, 520), (822, 488)], 12)
        hat = poly(S, [(375, 380), (430, 215), (560, 172), (640, 180), (760, 240), (806, 300), (806, 365), (640, 420)], 3)
        zone *= 1 - hat
        g = small.astype(np.float32) / 255
        bg = cv2.GaussianBlur(cv2.erode(g, np.ones((41, 41))), (0, 0), 24)
        sm = np.clip(g - bg - 0.010, 0, 1) * zone[..., None]
        self.zone = zone; self.bg = bg
        self.smoke = np.dstack([sm]); self.noise = [cv2.GaussianBlur(np.random.default_rng(s).normal(0, 1, S).astype(np.float32), (0, 0), 42) for s in range(4)]
        self.noise = [q / q.std() for q in self.noise]
        self.clean = (g * (1 - zone[..., None]) + np.minimum(g, bg + 0.010) * zone[..., None])

    def frame(self, t, cx, cy, w, px=0.0, py=0.0, nod=0.0, tilt=0.0, turn=0.0, jaw=0.0, breath=0.0, ember=1.0, lamp=1.0, focus=None):
        """cx, cy, w: centre and width of the view (picture pixels); px, py: camera shift that makes the parallax"""
        s = w / W; gx = cx + (np.arange(W, dtype=np.float32) - W / 2) * s; gy = cy + (np.arange(H, dtype=np.float32) - H / 2) * s
        X, Y = np.meshgrid(gx, gy)
        samp = lambda m, a, b: cv2.remap(m, a, b, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        X0, Y0 = X, Y
        for _ in range(3):                                      # follow the displacement back to its source
            dp = samp(self.depth, X, Y) - 0.6; hw = samp(self.head_w, X, Y); bw = samp(self.body_w, X, Y); jw = samp(self.jaw_w, X, Y)
            a = math.radians(tilt) * hw; rx, ry = X - 600, Y - 600
            X = X0 - px * dp - (-a * ry) - turn * hw * (1 - ((Y - 380) / 420) ** 2 * 0.4)
            Y = Y0 - py * dp - (a * rx) - nod * hw + breath * (0.6 * bw + 0.8 * hw) - jaw * jw
        k = self.k
        im = cv2.remap(self.big, X * k + (k - 1) / 2, Y * k + (k - 1) / 2, cv2.INTER_AREA if s * k > 1.5 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
        z = samp(self.zone, X, Y)[..., None]
        if z.max() > 0.01:                                      # the smoke drifts up through two overlapping phases
            sm = np.zeros_like(im); P = 3.2
            for q in (0.0, 0.5):
                u = (t / P + q) % 1.0; wt = 1 - abs(2 * u - 1); y_ = samp(self.zone * 0 + self.yy, X, Y); rise = np.clip((500 - y_) / 260, 0.0, 1.0) ** 0.6
                sh = (u - 0.5) * 70 * rise
                wx = samp(self.noise[0], X * 0.9 + 10, np.clip(Y + 60 * t % 400, 0, 1253)) * 7 * rise * (0.4 + u); wy = samp(self.noise[1], np.clip(X + 30, 0, 1253), np.clip(Y + 40 * t % 400, 0, 1253)) * 6 * rise
                sm += wt * samp(self.smoke, X + wx, Y + sh + wy)
            im = im * (1 - z) + samp(self.clean, X, Y) * z + sm * (0.95 + 0.10 * math.sin(t * 1.7))
        e = np.exp(-(((X - 797) / 26) ** 2 + ((Y - 478) / 26) ** 2))[..., None]; gl = np.exp(-(((X - 797) / 95) ** 2 + ((Y - 478) / 95) ** 2))[..., None]
        im = im * (1 + (ember - 1) * e) + (ember - 1) * gl * np.array([0.01, 0.045, 0.16], np.float32)
        l = np.exp(-(((X - 60) / 260) ** 2 + ((Y - 330) / 240) ** 2))[..., None]
        im = im * (1 + (lamp - 1) * l)
        sm = cv2.resize(np.clip(im - 0.55, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA); im += 0.35 * cv2.resize(cv2.GaussianBlur(sm, (0, 0), 14), (W, H))
        return np.clip(im, 0, 1)
