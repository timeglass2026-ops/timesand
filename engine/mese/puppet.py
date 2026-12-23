"""Grandpa as a film puppet: the owner's drawing taken apart (room and body, sleeve, hand with the cigar) and moved on
springs. Head with real volume, a talking mouth under the moustache, elbow and wrist, breathing, simulated smoke.
Puppet(big, small) prepares the layers; frame(t, pose, cam) draws one picture; act() turns key poses into spring motion."""
import math

import cv2
import numpy as np

from .living import H, W, poly, ss

HAND = [(679, 478), (682, 465), (692, 460), (716, 458), (727, 451), (745, 444), (765, 445), (782, 454), (792, 457), (806, 458), (817, 472), (815, 486), (830, 507), (846, 512), (859, 529), (882, 570), (906, 607), (912, 611), (925, 610),
        (945, 616), (963, 633), (972, 655), (970, 668), (960, 684), (935, 694), (905, 712), (884, 722), (868, 718), (850, 690), (847, 675), (855, 667), (830, 665), (805, 648), (785, 614), (774, 602), (762, 592), (750, 596), (745, 612), (742, 626),
        (730, 635), (715, 627), (706, 607), (705, 580), (713, 560), (720, 553), (708, 545), (690, 545), (671, 540), (665, 528), (674, 513), (690, 500), (698, 493), (687, 490), (680, 485)]
SLEEVE = [(866, 718), (905, 700), (940, 690), (972, 668), (984, 670), (1012, 700), (1047, 737), (1082, 769), (1102, 798), (1132, 828), (1142, 850), (1149, 880), (1142, 920), (1080, 930), (1010, 925), (960, 865), (900, 803), (880, 793), (875, 770), (876, 748), (870, 735)]
ELBOW, WRIST, TIP = (1108, 872), (905, 690), (797, 473)
HEAD = [(375, 380), (375, 300), (430, 215), (560, 172), (640, 180), (760, 240), (815, 310), (790, 365), (770, 440), (745, 500), (700, 560), (640, 590), (540, 600), (440, 560), (385, 470), (380, 400)]


def plate(big):
    """the drawing without the raised arm: what it hid is grown from his other half"""
    n = big.shape[0]; K = n / 1254

    def pm(p, b=1.2):
        m = np.zeros((n // 2, n // 2), np.uint8); cv2.fillPoly(m, [(np.array(p, np.float32) * K / 2).astype(np.int32)], 255, cv2.LINE_AA)
        return cv2.GaussianBlur(cv2.resize(m, (n, n)).astype(np.float32) / 255, (0, 0), b * K / 2)
    hand, sleeve = pm(HAND), pm(SLEEVE); el = np.ones((13, 13), np.uint8)
    A = np.maximum(cv2.dilate(hand, el), cv2.dilate(sleeve, el))
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x, y = xx / K, yy / K; im = big.astype(np.float32)
    rm = lambda X, Y: cv2.remap(im, X * K, Y * K, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ax = 1240 + 50 * np.clip((x - 715) / 150, 0, 1)
    coat = rm(ax - x, y); face = rm(650 - (x - 650) / (0.52 - 0.10 * np.clip((x - 690) / 50, 0, 1)), y)
    wall = np.zeros_like(im) + np.array([4, 10, 21], np.float32)
    sky = pm([(700, 380), (1000, 380), (1000, 541), (690, 541)], 2.0)[..., None]; coat = coat * (1 - sky) + wall * sky
    cuff = pm([(905, 815), (960, 800), (1050, 860), (1060, 940), (960, 945), (890, 860)], 9)[..., None]; coat = coat * (1 - cuff) + np.array([6, 6, 8], np.float32) * cuff
    fm = pm([(600, 380), (768, 345), (768, 400), (760, 440), (747, 478), (726, 518), (695, 552), (655, 580), (600, 580)], 1.5)[..., None]
    fill = coat * (1 - fm) + face * fm
    wideA = cv2.GaussianBlur(cv2.dilate(hand, np.ones((8 * int(K) + 1,) * 2, np.uint8)), (0, 0), 5 * K); inner = pm([(664, 452), (775, 425), (775, 600), (650, 600), (652, 500)], 6)
    soft = np.maximum(A, wideA * inner)[..., None]
    return im * (1 - soft) + fill * soft, hand, sleeve


def curl(P, t, waves):
    v = np.zeros_like(P)
    for kx, ky, w, ph, a in waves:
        c = np.cos(kx * P[:, 0] + ky * P[:, 1] + w * t + ph) * a
        v[:, 0] += c * ky; v[:, 1] -= c * kx
    return v


class Smoke:
    """many thousand specks carried by a swirling draught; they line up into veils and threads like the drawn smoke"""
    X0, Y0, X1, Y1, S = 330, -40, 1254, 640, 1.4

    def __init__(self, fps=60, seed=2):
        r = np.random.default_rng(seed); self.r, self.fps = r, fps; self.P = np.zeros((0, 2), np.float32); self.age = np.zeros(0, np.float32); self.kind = np.zeros(0, np.float32); self.V = np.zeros((0, 2), np.float32); self.O = np.zeros((0, 2), np.float32)
        self.waves = []
        for L, a in ((420, 26), (300, 26), (210, 27), (150, 26), (105, 23), (76, 18), (54, 13), (38, 8)):
            for _ in range(3):
                an = r.uniform(0, 6.283); k = 6.283 / (L * r.uniform(0.85, 1.2)); self.waves.append((k * math.cos(an), k * math.sin(an), r.uniform(-1.9, 1.9), r.uniform(0, 6.283), a / k / 1.7))

    def step(self, t, tip, rate=1.0, mouth=None, blow=0.0, direc=(0.75, -0.25)):
        dt = 1 / self.fps; r = self.r; n = int(1100 * rate)
        add = []
        if n:                                                   # two thin sheets leave the ember
            u = r.random(n).astype(np.float32); s = r.integers(0, 5, n)
            p = np.stack([tip[0] - 10 + 20 * u * (1 - 0.12 * s) + 2 * s, tip[1] - 6 + 5 * np.sin(u * 3.1 + 2 * s) - 2 * s], 1) + r.normal(0, 0.35, (n, 2)); add.append((p, np.zeros((n, 2)), np.zeros(n), np.stack([s * 137.0 + 46 * u, s * 211.0 + 14 * u], 1)))
        if blow > 0 and mouth is not None:
            m = int(1500 * blow); u = r.random(m); d = np.array(direc) / np.hypot(*direc); q = np.array([-d[1], d[0]])
            sp = (90 + 260 * r.random(m) ** 0.7 * (1 - (2 * u - 1) ** 2 * 0.5)) * (0.4 + 0.6 * blow); v = d[None] * sp[:, None] + q[None] * ((u - 0.5) * 150)[:, None]
            add.append((np.array(mouth)[None] + q[None] * ((u - 0.5) * 12)[:, None] + r.normal(0, 0.8, (m, 2)) + v * (r.random(m) * dt)[:, None], v, np.ones(m), r.normal(0, 24, (m, 2)) + np.stack([90 * u, 40 * u], 1)))
        for p, v, k, o in add:
            self.O = np.vstack([self.O, o]).astype(np.float32)
            self.P = np.vstack([self.P, p]).astype(np.float32); self.V = np.vstack([self.V, v]).astype(np.float32); self.age = np.concatenate([self.age, np.zeros(len(p), np.float32)]); self.kind = np.concatenate([self.kind, k]).astype(np.float32)
        gr = np.clip(self.age / np.where(self.kind > 0, 0.5, 1.1), 0, 1)[:, None] ** 0.8
        up = np.stack([np.full(len(self.P), 13.0), np.full(len(self.P), -92.0)], 1) * (0.55 + 0.45 * (1 - self.kind[:, None]))
        self.V *= math.exp(-dt * 2.6)
        self.P += ((up + curl(self.P + self.O, t, self.waves) * (0.22 + 0.88 * gr)) + self.V).astype(np.float32) * dt; self.age += dt
        k = (self.age < 5.2) & (self.P[:, 1] > self.Y0); self.P, self.V, self.O, self.age, self.kind = self.P[k], self.V[k], self.O[k], self.age[k], self.kind[k]

    def image(self):
        """density as uint8, square root scale, picture coordinates (X0, Y0) .. at S pixels per unit"""
        S = self.S; w, h = int((self.X1 - self.X0) * S), int((self.Y1 - self.Y0) * S); out = np.zeros((h, w), np.float32)
        x, y = (self.P[:, 0] - self.X0) * S, (self.P[:, 1] - self.Y0) * S; a = self.age
        fade = np.clip(1 - a / 5.2, 0, 1) ** 1.2 * np.clip(a / 0.05, 0.3, 1) * np.where(self.kind > 0, 1.25 * np.clip(1.15 - a / 2.6, 0, 1), 0.30 + 0.70 * np.clip(a / 0.9, 0, 1))
        for lo, hi, sg, kd in ((0, 0.8, 0.9, 0), (0.8, 2.2, 1.25, 0), (2.2, 9, 2.1, 0), (0, 0.5, 3.0, 1), (0.5, 9, 5.0, 1)):
            m = (self.kind == kd) & (a >= lo) & (a < hi) & (x > 1) & (y > 1) & (x < w - 2) & (y < h - 2)
            if m.any():
                xi, yi = x[m].astype(np.int64), y[m].astype(np.int64); fx, fy = x[m] - xi, y[m] - yi; b = np.zeros(w * h, np.float64)
                for ox, oy, q in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
                    b += np.bincount((yi + oy) * w + xi + ox, q * fade[m], w * h)
                out += cv2.GaussianBlur(b.reshape(h, w).astype(np.float32), (0, 0), sg)
        return (np.sqrt(np.clip(out * 0.16, 0, 1)) * 255).astype(np.uint8)


def act(keys, T, fps, f=1.6, z=0.8, sub=8):
    """key poses [(t, value), ...] -> values per frame of a spring that chases them (it leads in, overshoots, settles)"""
    y = float(keys[0][1]); v = 0.0; w = 2 * math.pi * f; out = []; dt = 1 / fps / sub
    for i in range(int(T * fps) + 1):
        out.append(y)
        for k in range(sub):
            t = (i + k / sub) / fps; g = keys[0][1]
            for (a, p), (b, q) in zip(keys, keys[1:]):
                if t >= b:
                    g = q
                elif t >= a:
                    g = p + (q - p) * ss(a, b, t); break
            v += (w * w * (g - y) - 2 * z * w * v) * dt; y += v * dt
    return np.array(out, np.float32)


class Puppet:
    def __init__(self, big, small):
        self.k = K = big.shape[0] / small.shape[0]; n = 1254; S = (n, n); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); self.n = n
        P, hand, sleeve = plate(big)
        g = cv2.resize(P, S, interpolation=cv2.INTER_AREA)
        zone = poly(S, [(765, 500), (740, 430), (720, 330), (690, 160), (680, 0), (1175, 0), (1150, 260), (1060, 420), (1040, 535), (900, 541), (765, 541)], 9)
        hat = poly(S, HEAD, 0); hat = cv2.GaussianBlur(cv2.dilate(hat, np.ones((9, 9))), (0, 0), 3); lion = poly(S, [(1050, 240), (1254, 200), (1254, 620), (1080, 620)], 14); zone = zone * (1 - hat) * (1 - lion)
        bg = cv2.GaussianBlur(cv2.erode(g, np.ones((45, 45))), (0, 0), 26); Z = cv2.resize(zone, (big.shape[1], big.shape[0]))[..., None]; B = cv2.resize(bg, (big.shape[1], big.shape[0])) + 2.0
        P = P * (1 - Z) + np.minimum(P, B) * Z
        self.big = np.clip(P, 0, 255).astype(np.uint8)
        im = big.astype(np.float32); gap = cv2.resize(poly(S, [(702, 528), (720, 523), (800, 534), (770, 540), (730, 549), (712, 556)], 1.5), (big.shape[1], big.shape[0]))[..., None]
        self.hand = self._crop(im * (1 - gap) + np.array([4, 5, 10], np.float32) * gap, hand, 640, 420, 1000, 740); self.sleeve = self._crop(im, sleeve, 840, 640, 1170, 950)
        head = poly(S, HEAD, 0); self.head_w = cv2.GaussianBlur(cv2.dilate(head, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (49, 49))), (0, 0), 8)
        q = 1 - ((xx - 590) / 235) ** 2 - ((yy - 385) / 240) ** 2; vol = np.sqrt(np.clip(q, 0, 1))
        vol = vol * 0.85 + 0.42 * np.exp(-((xx - 645) / 34) ** 2 - ((yy - 422) / 30) ** 2) + 0.16 * np.exp(-((xx - 630) / 130) ** 4 - ((yy - 375) / 55) ** 4); self.vol = cv2.GaussianBlur(vol, (0, 0), 7)
        body = poly(S, [(140, 1000), (150, 800), (300, 620), (520, 540), (740, 560), (1000, 660), (1150, 900), (1150, 1110), (140, 1110)], 18)
        chair = poly(S, [(105, 1115), (105, 640), (180, 560), (420, 535), (860, 535), (1090, 560), (1150, 650), (1254, 920), (1254, 1115)], 14)
        table = np.clip((yy - 1085) / 60, 0, 1); glass = poly(S, [(0, 610), (60, 615), (75, 730), (140, 800), (140, 1160), (0, 1165)], 9) + poly(S, [(243, 955), (445, 955), (440, 1165), (250, 1165)], 9) + poly(S, [(810, 1065), (1120, 1065), (1120, 1175), (810, 1175)], 9)
        d = np.zeros(S, np.float32); hd = cv2.GaussianBlur(head, (0, 0), 14)
        for m, v in ((chair, 0.42), (body, 0.60), (hd, 0.74), (table, 1.0), (np.clip(glass, 0, 1), 1.12)):
            d = d * (1 - m) + v * m
        self.depth = d; self.body_w = body * np.clip((1000 - yy) / 380, 0, 1); self.lean_w = cv2.GaussianBlur(np.maximum(body * np.clip((1010 - yy) / 300, 0, 1), self.head_w), (0, 0), 16)
        self.knee = poly(S, [(330, 850), (430, 835), (500, 900), (510, 1010), (440, 1020), (345, 960)], 9)
        self.shirt = poly(S, [(500, 560), (740, 560), (770, 700), (660, 830), (520, 700)], 14)

    def _crop(self, im, m, x0, y0, x1, y1):
        k = self.k; s = (slice(int(y0 * k), int(y1 * k)), slice(int(x0 * k), int(x1 * k)))
        return np.dstack([im[s] / 255 * m[s][..., None], m[s]]).astype(np.float32), x0, y0

    def elbow_tf(self, p):
        """picture point of the arm at rest -> its place in this pose: (sleeve matrix, hand matrix), 2x3"""
        def rot(a, c, sx=0.0, sy=0.0):
            a = math.radians(a); co, si = math.cos(a), math.sin(a); return np.array([[co, -si, c[0] - co * c[0] + si * c[1] + sx], [si, co, c[1] - si * c[0] - co * c[1] + sy], [0, 0, 1]])
        A = rot(p.get("arm", 0), ELBOW, p.get("ax", 0), p.get("ay", 0)); return A, A @ rot(p.get("wrist", 0), WRIST)

    def tip(self, p):
        q = self.elbow_tf(p)[1] @ np.array([*TIP, 1.0]); return q[0], q[1]

    def mouth(self, p):
        return 668 + p.get("turn", 0) * 0.9 + p.get("hx", 0), 463 + p.get("nod", 0) * 0.9

    def frame(self, t, p, cx, cy, w, px=0.0, py=0.0, smoke=None, ember=1.0, lamp=1.0, over=None):
        """p: arm, wrist (degrees), ax, ay, turn, nod (pixels at the nose), tilt (degrees), hx, hy, jaw 0..1, breath, lean, tap"""
        s = w / W; X0, Y0 = np.meshgrid(cx + (np.arange(W, dtype=np.float32) - W / 2) * s, cy + (np.arange(H, dtype=np.float32) - H / 2) * s)
        sm = lambda m, a, b: cv2.remap(m, a, b, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        g = p.get; X, Y = X0, Y0; tl, br, ln = math.radians(g("tilt", 0)), g("breath", 0), g("lean", 0)
        for _ in range(4):
            dp = sm(self.depth, X, Y) - 0.6; hw = sm(self.head_w, X, Y); vo = sm(self.vol, X, Y); bw = sm(self.body_w, X, Y); lw = sm(self.lean_w, X, Y); kn = sm(self.knee, X, Y); sh = sm(self.shirt, X, Y)
            dx = px * dp + hw * (g("hx", 0) + g("turn", 0) * (0.18 + 0.82 * vo) - math.sin(tl) * (Y - 585)) + lw * ln * (X - 620) * 0.10 + sh * g("turn", 0) * 0.10
            dy = py * dp + hw * (g("hy", 0) + g("nod", 0) * (0.25 + 0.75 * vo) + math.sin(tl) * (X - 600)) - br * (0.7 * bw + 0.55 * hw) + lw * ln * ((Y - 1010) * 0.10 + 14) + kn * g("tap", 0) * np.clip((X - 335) / 120, 0, 1.4)
            X, Y = X0 - dx, Y0 - dy
        # the mouth: the jaw drops, the lips part along the drawn line
        jaw = max(0.0, g("jaw", 0)); inside = None
        if jaw > 0.01:
            u = (X - 648) / 50; q = np.clip(1 - u * u, 0, 1) ** 0.75; op = 17 * jaw * q; line = 460.5 - 2.5 * u * u; d = Y - line
            wide = np.exp(-np.abs((X - 640) / 100) ** 3.5); fall = np.clip((612 - Y) / 95, 0, 1); drop = fall * (op + (17 * jaw * wide - op) * np.clip(d / 36, 0, 1))
            a = np.clip(d / 0.8 + 0.5, 0, 1) * np.clip((op - d) / 0.8 + 0.5, 0, 1) * (op > 0.8); inside = (a, np.clip((d - op * 0.55) / 1.5, 0, 1) * (np.abs(u) < 0.62) * np.clip((op - 7) / 7, 0, 1), np.clip((op * 0.20 - d) / 0.9, 0, 1) * (np.abs(u) < 0.66) * (op > 6))
            Y = np.where(d > 0, np.maximum(line + 0.6, Y - np.minimum(drop, np.maximum(d, 0))), Y)
        k = self.k; o = (k - 1) / 2; im = cv2.remap(self.big, (X * k + o).astype(np.float32), (Y * k + o).astype(np.float32), cv2.INTER_AREA if s * k > 1.5 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
        if inside is not None:
            a, tg, te = (q.astype(np.float32)[..., None] for q in inside); c = np.array([0.030, 0.022, 0.085], np.float32) * (1 - tg) + np.array([0.08, 0.08, 0.27], np.float32) * tg; c = c * (1 - te) + np.array([0.27, 0.42, 0.60], np.float32) * te; im = im * (1 - a) + c * a
        # smoke behind the hand
        dpa = 0.80 - 0.6; ox, oy = px * dpa, py * dpa
        if smoke is not None:
            a = cv2.remap(smoke, ((X0 - ox - Smoke.X0) * Smoke.S).astype(np.float32), ((Y0 - oy - Smoke.Y0) * Smoke.S).astype(np.float32), cv2.INTER_CUBIC).astype(np.float32) / 255
            a = (a ** 1.7)[..., None]; tip = self.tip(p); near = np.exp(-(((X0 - tip[0]) / 90) ** 2 + ((Y0 - tip[1]) / 90) ** 2))[..., None]
            c = np.array([0.48, 0.58, 0.80], np.float32) * (1 - near) + np.array([0.32, 0.52, 0.86], np.float32) * near; im = 1 - (1 - np.clip(im, 0, 1)) * (1 - np.clip(a * c, 0, 1))
        tx, ty = self.tip(p); r2 = ((X0 - ox - tx) ** 2 + (Y0 - oy - ty) ** 2)
        im += (np.exp(-r2 / 80 ** 2)[..., None] * (0.35 + 0.65 * (ember - 1)) * np.array([0.012, 0.07, 0.26], np.float32))
        # the arm: sleeve, then hand and cigar
        lx = ln * 0.10 * 0.8; bx = X0 - ox; by = Y0 - oy + br * 0.35; bx = bx - lx * (bx - 620); by = by - lx * (by - 1010) - ln * 11
        for (lay, x0, y0), M in zip((self.sleeve, self.hand), self.elbow_tf(p)):
            I = np.linalg.inv(M); mx = ((I[0, 0] * bx + I[0, 1] * by + I[0, 2] - x0) * k + o).astype(np.float32); my = ((I[1, 0] * bx + I[1, 1] * by + I[1, 2] - y0) * k + o).astype(np.float32)
            if s * k > 1.6:
                q = cv2.remap(cv2.GaussianBlur(lay, (0, 0), 0.42 * s * k), mx, my, cv2.INTER_LINEAR)
            else:
                q = cv2.remap(lay, mx, my, cv2.INTER_LINEAR)
            im = im * (1 - q[..., 3:]) + q[..., :3]
        e = np.exp(-r2 / 17 ** 2)[..., None]; im = im * (1 + (ember - 1) * 0.9 * e) + e * max(0, ember - 1) * np.array([0.0, 0.10, 0.25], np.float32)
        l = np.exp(-(((X0 - 60) / 260) ** 2 + ((Y0 - 330) / 240) ** 2))[..., None]; im = im * (1 + (lamp - 1) * l)
        if over is not None:
            im = over(im, X0, Y0)
        b = cv2.resize(np.clip(im - 0.55, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA); im = im + 0.35 * cv2.resize(cv2.GaussianBlur(b, (0, 0), 14), (W, H))
        return np.ascontiguousarray(np.clip(im, 0, 1).astype(np.float32))
