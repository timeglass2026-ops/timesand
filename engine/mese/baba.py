"""Drawn figures as puppets: a picture is cut into parts, every part is a fine net that bends with its bones.

Units are the pixels of the 576x1024 still. A Part keeps its drawing untouched; only its net moves, so the ink stays sharp and
the movement is as smooth as the frame rate. Movement comes from real people (felvetel.py) and from the voice."""
import ctypes as ct
import hashlib
import math
import os
import subprocess
import tempfile

import cv2
import numpy as np
import skia

SW, SH = 576, 1024
W, H = 1080, 1920


def ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def bell(V, c, rx, ry, p=2.0):
    """1 in the middle of an ellipse, softly 0 at its edge"""
    return np.clip(1 - np.abs((V[:, 0] - c[0]) / rx) ** p - np.abs((V[:, 1] - c[1]) / ry) ** p, 0, 1)


# ------------------------------------------------------------------ cutting
def clean(m, grow=1.0, soft=0.8, close=9, keep=1):
    """a raw mask -> one solid piece without holes, 0..1"""
    b = (m > 0).astype(np.uint8); b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close))); b = cv2.morphologyEx(b, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, l, s, _ = cv2.connectedComponentsWithStats(b); o = np.argsort(-s[1:, 4])[:keep] + 1 if n > 1 else []; b = np.isin(l, o).astype(np.uint8)
    c, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); b = np.zeros_like(b); cv2.drawContours(b, c, -1, 1, -1)
    d = cv2.distanceTransform(b, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - b, cv2.DIST_L2, 5); return np.clip((cv2.GaussianBlur(d, (0, 0), 1.2) + grow) / soft + 0.5, 0, 1).astype(np.float32)


def area(*pts, soft=0.0):
    m = np.zeros((SH, SW), np.float32); cv2.fillPoly(m, [np.array(pts, np.float32).round().astype(np.int32)], 1.0, cv2.LINE_AA); return cv2.GaussianBlur(m, (0, 0), soft) if soft else m


def fill(big, hole, r=5):
    """paint over a hole (still-size mask) of the big picture from its edges"""
    k = big.shape[1] / SW; s = cv2.resize(big, (SW, SH), interpolation=cv2.INTER_AREA); m = (hole > 0.02).astype(np.uint8); q = cv2.inpaint(s, cv2.dilate(m, np.ones((3, 3), np.uint8)), r, cv2.INPAINT_TELEA)
    a = cv2.resize(cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 0.8), (big.shape[1], big.shape[0]))[..., None]; return (big * (1 - a) + cv2.resize(q, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_CUBIC) * a).astype(np.uint8)


CANVAS = []; LIB = []


def net():
    """the net painter (halo.c), compiled on first use"""
    if not LIB:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "halo.c"); so = os.path.join(tempfile.gettempdir(), f"halo-{hashlib.md5(open(src, 'rb').read()).hexdigest()[:10]}.so")
        if not os.path.exists(so):
            subprocess.run(["cc", "-O3", "-march=native", "-fno-math-errno", "-fopenmp", "-shared", "-fPIC", src, "-o", so + ".part", "-lm"], check=True); os.replace(so + ".part", so)
        LIB.append(ct.CDLL(so))
    return LIB[0]


def one(mask, level=0.5):
    """only the largest piece of a mask (stray specks go)"""
    n, l, st, _ = cv2.connectedComponentsWithStats((mask > level).astype(np.uint8)); return mask if n < 2 else mask * cv2.dilate((l == 1 + st[1:, 4].argmax()).astype(np.uint8), np.ones((5, 5)))


class Part:
    def __init__(self, big, mask, cell=7, blur=0):
        """big: BGR picture (any size, 9:16), mask: still-size 0..1 (None = everything)"""
        k = self.k = big.shape[1] / SW; mask = np.ones((SH, SW), np.float32) if mask is None else mask; ys, xs = np.nonzero(mask > 0.004); x0, y0, x1, y1 = max(0, xs.min() - 2), max(0, ys.min() - 2), min(SW, xs.max() + 3), min(SH, ys.max() + 3)
        c = big[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)]; m = cv2.resize(mask, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_CUBIC)[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)].clip(0, 1); rgba = np.dstack([c[..., ::-1] * m[..., None], m * 255]).round().clip(0, 255).astype(np.uint8)
        self.size = (x1 - x0) * k, (y1 - y0) * k; self.levels = [np.ascontiguousarray(rgba)]
        while min(self.levels[-1].shape[:2]) > 8 and len(self.levels) < 4:
            q = self.levels[-1]; self.levels.append(cv2.resize(q, (q.shape[1] // 2, q.shape[0] // 2), interpolation=cv2.INTER_AREA))
        nx, ny = max(2, int((x1 - x0) / cell) + 1), max(2, int((y1 - y0) / cell) + 1); X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); self.V = np.stack([X.ravel(), Y.ravel()], 1).astype(np.float64); self.uv = (self.V - [x0, y0]) * k
        q = []
        for j in range(ny - 1):
            for i in range(nx - 1):
                a, b, c0, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1; u0, v0 = self.V[a], self.V[d]
                if mask[int(u0[1]):int(v0[1]) + 2, int(u0[0]):int(v0[0]) + 2].max(initial=0) > 0.004:
                    q += [a, b, c0, b, d, c0]
        self.idx = np.array(q, np.int32); self.tex = self.uv.astype(np.float32); L = self.levels; self.c = ((ct.c_void_p * len(L))(*[l.ctypes.data for l in L]), (ct.c_int * len(L))(*[l.shape[1] for l in L]), (ct.c_int * len(L))(*[l.shape[0] for l in L]), (ct.c_float * len(L))(*[l.shape[1] / L[0].shape[1] for l in L]))

    def draw(self, cv, V, alpha=1.0, add=False):
        """V: the net's points on the screen"""
        if alpha > 0.003:
            V = np.ascontiguousarray(V, np.float64); t = self.idx.reshape(-1, 3); area = lambda P: np.abs((P[t[:, 1], 0] - P[t[:, 0], 0]) * (P[t[:, 2], 1] - P[t[:, 0], 1]) - (P[t[:, 1], 1] - P[t[:, 0], 1]) * (P[t[:, 2], 0] - P[t[:, 0], 0])).sum()
            lod = 0.5 * math.log2(max(area(self.uv), 1e-6) / max(area(V), 1e-6)) - 0.15; a = CANVAS[-1]; net().net(a.ctypes.data_as(ct.c_void_p), a.shape[1], a.shape[0], V.ctypes.data_as(ct.c_void_p), self.tex.ctypes.data_as(ct.c_void_p), self.idx.ctypes.data_as(ct.c_void_p), len(t), *self.c, len(self.levels), ct.c_float(lod), ct.c_float(min(1.0, alpha)), int(add))


# ------------------------------------------------------------------ bending
def rot(V, c, deg, w=1.0, s=1.0, dx=0.0, dy=0.0):
    """turn (and size, and shift) about c, weight w per point"""
    a = np.radians(deg) * np.asarray(w); q = V - c; z = 1 + (s - 1) * np.asarray(w); co, si = np.cos(a) * z, np.sin(a) * z
    return np.stack([c[0] + co * q[:, 0] - si * q[:, 1] + dx * np.asarray(w), c[1] + si * q[:, 0] + co * q[:, 1] + dy * np.asarray(w)], 1)


def limb(V, A, B, soft=26, wide=0.0):
    """a limb drawn along the joints A (rest) bent onto the joints B: every bone turns and shortens (seen from the front a
    bone gets short when it points at us), the joints stay round. A, B: (n, 2) lists of joints"""
    A, B = np.asarray(A, float), np.asarray(B, float); n = len(A) - 1; out = np.zeros_like(V); tot = np.zeros(len(V)); d = []
    for i in range(n):
        a, b = A[i], A[i + 1]; u = b - a; L = np.hypot(*u); u = u / L; q = V - a; s = q @ u; d.append((s, L))
    for i in range(n):                                        # every point follows the bones it lies near, softly shared at the joints
        s, L = d[i]; e = V - A[i] - np.clip(s, 0, L)[:, None] * ((A[i + 1] - A[i]) / L); w = 1 / ((e ** 2).sum(1) + (soft * .55) ** 2) ** 2.5
        a, b = A[i], A[i + 1]; u = (b - a) / L; p = np.array([-u[1], u[0]]); a2, b2 = B[i], B[i + 1]; L2 = np.hypot(*(b2 - a2)); u2 = (b2 - a2) / max(L2, 1e-6); p2 = np.array([-u2[1], u2[0]]); k = L2 / L; q = V - a; al, ac = q @ u, q @ p
        # beyond its two ends a bone keeps the drawing's own length, only the bone itself is shortened
        al = np.where(al < 0, al, np.where(al > L, L2 + (al - L), al * k)); out += w[:, None] * (a2 + al[:, None] * u2 + ac[:, None] * p2 * (1 + wide)); tot += w
    return out / tot[:, None]


def reach(S, W0, a, b, side):
    """the elbow of an arm from S to W0 with bones a and b; side +1 / -1: which way it points"""
    d = np.asarray(W0, float) - S; L = min(np.hypot(*d), (a + b) * 0.999); u = d / max(np.hypot(*d), 1e-6); x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(0.0, a * a - x * x)); return np.asarray(S) + u * x + np.array([-u[1], u[0]]) * h * side


class Head:
    """a drawn head with volume: it nods, turns and tilts, blinks, looks, lifts its brows and talks"""

    def __init__(self, c, r, neck, nose, eyes=(), brows=(), mouth=None, chin=None, eye=(26, 26)):
        """c, r: centre and radii of the skull; neck: the point it turns on; nose: its tip; eyes: centres; eye: radii;
        brows: centres; mouth: (x, upper lip y, lower lip y, half width); chin: y of the chin"""
        self.c, self.r, self.neck, self.nose, self.eyes, self.brows, self.m, self.chin, self.eye = map(lambda q: np.asarray(q, float) if q is not None else None, (c, r, neck, nose, eyes, brows, mouth, chin, eye))

    def face(self, V, p):
        """p: jaw (1 = as drawn, 0 = shut, 2 = wide), width (1 = as drawn), blink 0..1, gx, gy (look, px), brow (px up), worry (px, inner ends up), smile (px)"""
        g = p.get; V = V.copy(); D = np.zeros_like(V)
        for i, e in enumerate(self.eyes):
            k = bell(V, e, self.eye[0] * 0.95, self.eye[1] * 0.95) ** 0.8; D[:, 0] += k * g("gx", 0); D[:, 1] += k * g("gy", 0)
        for i, e in enumerate(self.brows):
            s = 1 if e[0] < self.c[0] else -1; b = bell(V, e, self.eye[0] * 1.7, self.eye[1] * 0.95); u = np.clip((V[:, 0] - e[0]) / (self.eye[0] * 1.3) * s, -1, 1); D[:, 1] -= b * (g("brow", 0) + g("worry", 0) * u); D[:, 0] -= b * s * g("frown", 0)
        if self.m is not None:
            x, a, b, w = self.m; h = b - a; j = g("jaw", 1.0); u = (V[:, 0] - x) / w; side = np.exp(-np.abs(u / 1.9) ** 3); y = V[:, 1]
            inside = np.clip((y - a) / h, 0, 1); drop = h * (j - 1); low = np.where(y <= b, inside, 1 - ss(self.chin, self.chin + 46, y) * 0.0); arch = np.clip(1 - (u / 1.05) ** 2, 0, 1) ** 0.6
            jawl = np.where(y <= b, inside * drop * arch, drop * (arch + (1 - arch) * np.clip((y - b) / max(8.0, self.chin - b), 0, 1) * 0.8)); D[:, 1] += jawl * side * (y > a) * 1.0
            k = bell(V, (x, (a + b) / 2), w * 2.0, h * 1.7); D[:, 0] += k * (V[:, 0] - x) * (g("width", 1.0) - 1); D[:, 1] -= k * np.clip(np.abs(u), 0, 1) ** 2 * g("smile", 0)
        return V + D

    def lids(self, cv, blink, to, skin, ink=(18, 14, 16), line=3.0):
        """the upper lids come down over the eyes; to: still points -> screen, skin: the lid's colour (r, g, b)"""
        if blink < 0.02:
            return
        rx, ry = self.eye[0] * 1.06, self.eye[1] * 1.10; a = np.linspace(0, math.pi, 25)
        for e in self.eyes:
            y = 1 - 1.72 * blink; up = np.stack([e[0] - rx * np.cos(a), e[1] - ry * np.sin(a)], 1); lo = np.stack([e[0] + rx * np.cos(a), e[1] - ry * y * np.sin(a) * 1.0 + 0 * a], 1); lo = lo if y > 0 else np.stack([lo[:, 0], e[1] - ry * y * np.sin(a) ** .8], 1)
            U, L = to(up), to(lo); p = skia.Path(); p.addPoly([skia.Point(*map(float, q)) for q in np.vstack([U, L])], True); cv.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(*skin)))
            q = skia.Path(); q.addPoly([skia.Point(*map(float, z)) for z in L], False); w = line * np.hypot(*(U[0] - U[-1])) / (2 * rx); cv.drawPath(q, skia.Paint(AntiAlias=True, Color=skia.Color(*ink), Style=skia.Paint.kStroke_Style, StrokeWidth=float(w), StrokeCap=skia.Paint.kRound_Cap))

    def depth(self, V):
        q = 1 - ((V[:, 0] - self.c[0]) / self.r[0]) ** 2 - ((V[:, 1] - self.c[1]) / self.r[1]) ** 2; z = np.sqrt(np.clip(q, 0, 1)); n = np.exp(-(((V[:, 0] - self.nose[0]) / (self.r[0] * .16)) ** 2 + ((V[:, 1] - self.nose[1]) / (self.r[1] * .14)) ** 2)); return z * self.r[0] * 0.92 + n * self.r[0] * 0.20

    def turn(self, V, p):
        """p: yaw, pitch, roll (degrees, + = to the picture's right, down, clockwise), hx, hy (px), size"""
        g = p.get; z = self.depth(V); yw, pt = math.radians(g("yaw", 0)), math.radians(g("pitch", 0)); c = self.c
        x, y = V[:, 0] - c[0], V[:, 1] - c[1]; x2 = x * math.cos(yw) + z * math.sin(yw); z2 = z * math.cos(yw) - x * math.sin(yw) * 0.6; y2 = y * math.cos(pt) + z2 * math.sin(pt); per = 1 + (z2 - z) / (self.r[0] * 7)
        Q = np.stack([c[0] + x2 * per, c[1] + y2 * per], 1); return rot(Q, self.neck, g("roll", 0), 1.0, g("size", 1.0), g("hx", 0), g("hy", 0))


# ------------------------------------------------------------------ the voice moves the face
def spring(x, fps=60, f=5.0, z=0.7):
    """a signal chased by a spring: soft starts, a touch of overshoot"""
    w = 2 * math.pi * f; y, v = float(x[0]), 0.0; o = []; n = 4; dt = 1 / fps / n
    for g in x:
        for _ in range(n):
            v += (w * w * (g - y) - 2 * z * w * v) * dt; y += v * dt
        o.append(y)
    return np.array(o)


def blinks(n, fps=60, seed=1, first=0.8, every=2.6):
    """lids: shut in 4 frames, open in 8, at living intervals"""
    r = np.random.default_rng(seed); o = np.zeros(n); t = first
    while t * fps < n + 20:
        for i in range(n):
            d = i / fps - t; o[i] = max(o[i], ss(-0.07, 0, d) * (1 - ss(0.03, 0.17, d)))
        t += every * r.uniform(0.5, 1.5)
    return o


def darts(n, fps=60, seed=2, size=1.0):
    """the eyes jump from point to point and rest there: (n, 2)"""
    r = np.random.default_rng(seed); o = np.zeros((n, 2)); t = 0; cur = np.zeros(2)
    while t < n:
        k = int(fps * r.uniform(0.5, 1.4)); new = r.normal(0, 1, 2) * [1, .45] * size if r.random() < .65 else np.zeros(2)
        for i in range(t, min(n, t + k)):
            o[i] = cur + (new - cur) * ss(0, 3, i - t)
        cur = new; t += k
    return o


# ------------------------------------------------------------------ the camera
class View:
    """x, y: the still's point in the middle of the picture; zoom 1 = the whole still"""

    def __init__(self, x=SW / 2, y=SH / 2, zoom=1.0, roll=0.0):
        self.x, self.y, self.z, self.a = x, y, zoom, math.radians(roll)

    def __call__(self, V, depth=1.0):
        """depth: 0 = far away (hardly moves), 1 = the figure, 2 = close to the lens"""
        k = W / SW * (1 + (self.z - 1) * (0.55 + 0.45 * depth)); x = V[:, 0] - (SW / 2 + (self.x - SW / 2) * (0.45 + 0.55 * depth)); y = V[:, 1] - (SH / 2 + (self.y - SH / 2) * (0.45 + 0.55 * depth)); c, s = math.cos(self.a), math.sin(self.a); return np.stack([W / 2 + k * (c * x - s * y), H / 2 + k * (s * x + c * y)], 1)


def canvas():
    a = np.zeros((H, W, 4), np.uint8); CANVAS[:] = [a]; s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a, W * 4); return a, s
