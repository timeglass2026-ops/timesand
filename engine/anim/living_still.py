"""anim.living_still: one drawn still that lives. The drawing itself is never redrawn: soft-edged regions of it bend about
their own joints (head, jaw, hand, chest), near things slide over far ones when the camera moves, and real smoke, embers
and lamp light are laid over it. Used for Grandpa in the owner's own ink-and-amber drawing (2026-12-24).

  s = Still(picture, bones=[Bone(...)], depth=[(polygon, soft, value)], head=Ball(...), mouth=Mouth(...))
  s.frame(t, pose, cam)      -> float BGR picture 1080 x 1920; pose = {bone: (degrees, dx, dy)}, "jaw", "turn", "nod"
All points are pixels of the still.
"""
import math

import cv2
import numpy as np

W, H = 1080, 1920


def ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def spring(keys, T, fps=60, f=1.5, z=0.8, sub=8):
    """key poses [(t, value)] -> value per frame of a spring that chases them"""
    y, v, w, out, dt = float(keys[0][1]), 0.0, 2 * math.pi * f, [], 1 / fps / sub
    for i in range(int(T * fps) + 2):
        out.append(y)
        for k in range(sub):
            t = (i + k / sub) / fps
            g = keys[0][1]
            for (a, p), (b, q) in zip(keys, keys[1:]):
                if t >= b:
                    g = q
                elif t >= a:
                    g = p + (q - p) * float(ss(a, b, t))
                    break
            v += (w * w * (g - y) - 2 * z * w * v) * dt
            y += v * dt
    return np.array(out, np.float32)


class Bone:
    def __init__(self, name, poly, pivot, soft=14):
        self.name, self.poly, self.pivot, self.soft = name, poly, pivot, soft


class Ball:
    """the head as a ball: it turns and nods with volume; nose = the point that sticks out"""

    def __init__(self, poly, neck, c, r, nose, soft=9):
        self.poly, self.neck, self.c, self.r, self.nose, self.soft = poly, neck, c, r, nose, soft


class Mouth:
    """the drawn line of the lips: middle x, y, half width, slope, bow; chin = how far down the jaw carries"""

    def __init__(self, x, y, half, chin, slope=0.0, bow=0.0, drop=12, teeth=True):
        self.x, self.y, self.half, self.chin, self.slope, self.bow, self.drop, self.teeth = x, y, half, chin, slope, bow, drop, teeth


class Layer:
    """a cut-out piece in front of the rest: it moves freely, what it hid is filled from the edges.
    mask: still-size 0/1; pivot: the point it turns on; bones: bends inside the piece itself"""

    def __init__(self, name, mask, pivot, depth=1.0, grow=2, bones=()):
        self.name, self.mask, self.pivot, self.depth, self.grow, self.bones = name, mask, pivot, depth, grow, list(bones)


class Still:
    def __init__(self, img, bones=(), depth=(), head=None, mouth=None, lamps=(), alt=None, scale=None, layers=()):
        """img: the enlarged drawing, scale: its size / the still's size; alt: {name: another drawing of the same place}"""
        self.k = k = float(scale)
        self.h, self.w = int(round(img.shape[0] / k)), int(round(img.shape[1] / k))
        self.img, self.alt, self.lamps, self.mouth, self.head = img, alt or {}, lamps, mouth, head
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.layers = []
        for l in layers:
            m = cv2.dilate(l.mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * l.grow + 1,) * 2))
            size = (img.shape[1], img.shape[0])
            a = np.clip((cv2.GaussianBlur(cv2.resize(m.astype(np.float32), size, interpolation=cv2.INTER_CUBIC), (0, 0), k * .7) - .5) * 2.2 + .5, 0, 1)
            rgba = np.dstack([self.img.astype(np.float32) / 255 * a[..., None], a]).astype(np.float32)
            hole = cv2.dilate(m, np.ones((9, 9), np.uint8))
            small = cv2.inpaint(cv2.resize(self.img, (self.w, self.h), interpolation=cv2.INTER_AREA), hole, 5, cv2.INPAINT_TELEA)
            z = cv2.resize(cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.0), size)[..., None]
            self.img = (self.img * (1 - z) + cv2.resize(small, size, interpolation=cv2.INTER_CUBIC) * z).astype(np.uint8)
            self.layers.insert(0, (l, rgba, [(b, self._poly(b.poly, b.soft)) for b in l.bones]))
        self.bones = [(b, self._poly(b.poly, b.soft)) for b in bones]
        d = np.full((self.h, self.w), .10, np.float32)
        for p, soft, v in depth:
            m = self._poly(p, soft)
            d = d * (1 - m) + v * m
        self.depth = d
        if head:
            self.head_w = self._poly(head.poly, head.soft, grow=10)
            q = 1 - ((xx - head.c[0]) / head.r[0]) ** 2 - ((yy - head.c[1]) / head.r[1]) ** 2
            v = np.sqrt(np.clip(q, 0, 1)) * .85 + .35 * np.exp(-((xx - head.nose[0]) / (head.r[0] * .16)) ** 2 - ((yy - head.nose[1]) / (head.r[1] * .14)) ** 2)
            self.vol = cv2.GaussianBlur(v, (0, 0), 6)

    def _poly(self, p, soft, grow=0):
        m = np.zeros((self.h, self.w), np.float32)
        cv2.fillPoly(m, [np.array(p, np.float32).round().astype(np.int32)], 1.0, cv2.LINE_AA)
        if grow:
            m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2))
        return cv2.GaussianBlur(m, (0, 0), soft) if soft else m

    def screen(self, cam):
        cx, cy, w = cam[:3]
        s = w / W
        x, y = np.meshgrid((np.arange(W, dtype=np.float32) - W / 2) * s, (np.arange(H, dtype=np.float32) - H / 2) * s)
        a = math.radians(cam[5] if len(cam) > 5 else 0)
        c, q = math.cos(a), math.sin(a)
        return cx + c * x - q * y, cy + q * x + c * y

    def frame(self, t, p, cam, blend=None):
        """cam: centre x, y, width in still pixels, parallax x, y (pixels between far and near), roll"""
        X0, Y0 = self.screen(cam)
        px, py = (cam[3], cam[4]) if len(cam) > 4 else (0, 0)
        sm = lambda m, a, b: cv2.remap(m, a.astype(np.float32), b.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        full = X0, Y0
        X0, Y0 = X0[::2, ::2], Y0[::2, ::2]                                    # the bend is smooth: half size is enough
        X, Y = X0, Y0
        hd = self.head
        for _ in range(4):
            dp = sm(self.depth, X, Y) - .55
            dx, dy = px * dp, py * dp
            for b, m in self.bones:
                r, bx, by = p.get(b.name, (0, 0, 0))
                w = sm(m, X, Y)
                a = math.radians(r)
                co, si = math.cos(a) - 1, math.sin(a)
                u, v = X - b.pivot[0], Y - b.pivot[1]
                dx = dx + w * (bx + co * u - si * v)
                dy = dy + w * (by + si * u + co * v)
            if hd:
                w, vo = sm(self.head_w, X, Y), sm(self.vol, X, Y)
                a = math.radians(p.get("tilt", 0))
                u, v = X - hd.neck[0], Y - hd.neck[1]
                dx = dx + w * (p.get("hx", 0) + p.get("turn", 0) * (.18 + .82 * vo) + (math.cos(a) - 1) * u - math.sin(a) * v)
                dy = dy + w * (p.get("hy", 0) + p.get("nod", 0) * (.25 + .75 * vo) + math.sin(a) * u + (math.cos(a) - 1) * v)
            X, Y = X0 - dx, Y0 - dy
        if not hasattr(self, "up"):
            self.up = np.meshgrid(np.arange(W, dtype=np.float32) / 2, np.arange(H, dtype=np.float32) / 2)
        big = lambda d: cv2.remap(np.broadcast_to(d, (H // 2, W // 2)).astype(np.float32), *self.up, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        X0, Y0 = full
        X, Y = X0 - big(dx), Y0 - big(dy)
        self.at = X, Y
        jaw, inside = max(0.0, p.get("jaw", 0)), None
        m = self.mouth
        if m and jaw > .01:                                                    # the jaw drops, the lips part along the drawn line
            u = (X - m.x) / m.half
            q = np.clip(1 - u * u, 0, 1) ** .75
            op = m.drop * jaw * q
            line = m.y + m.slope * (X - m.x) - m.bow * u * u
            d = Y - line
            wide = np.exp(-np.abs((X - m.x) / (2.0 * m.half)) ** 3.5)
            fall = np.clip((m.chin - Y) / (.62 * (m.chin - m.y)), 0, 1)
            drop = fall * (op + (m.drop * jaw * wide - op) * np.clip(d / (2 * m.drop), 0, 1))
            a = np.clip(d / .8 + .5, 0, 1) * np.clip((op - d) / .8 + .5, 0, 1) * (op > .7)
            te = np.clip((op * .28 - d) / .9, 0, 1) * (np.abs(u) < .66) * (op > .38 * m.drop) if m.teeth else 0 * a
            inside = a, te
            Y = np.where(d > 0, np.maximum(line + .6, Y - np.minimum(drop, np.maximum(d, 0))), Y)
        k, o = self.k, (self.k - 1) / 2
        s = cam[2] / W * k
        mx, my = (X * k + o).astype(np.float32), (Y * k + o).astype(np.float32)
        grab = lambda im: cv2.remap(im, mx, my, cv2.INTER_AREA if s > 1.5 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
        im = grab(self.img)
        for n, v in (blend or {}).items():                                     # e.g. the same face with closed eyes
            if v > .003:
                im = im * (1 - v) + grab(self.alt[n]) * v
        if inside is not None:
            a, te = (np.asarray(q, np.float32)[..., None] for q in inside)
            c = np.array([.035, .025, .085], np.float32) * (1 - te) + np.array([.30, .46, .64], np.float32) * te
            im = im * (1 - a) + c * a
        for (lx, ly, r, f) in self.lamps:                                      # living light
            g = np.exp(-((X0 - lx) ** 2 + (Y0 - ly) ** 2) / (r * r))[..., None]
            im = im * (1 + g * f * (.6 * math.sin(t * 6.1 + lx) + .4 * math.sin(t * 15.3)))
        return im

    def over(self, im, p, cam):
        """the cut-out pieces, over the picture and whatever lies behind them (smoke)"""
        X0, Y0 = self.screen(cam)
        px, py = (cam[3], cam[4]) if len(cam) > 4 else (0, 0)
        k, o = self.k, (self.k - 1) / 2
        for l, rgba, bones in self.layers:
            r, bx, by = p.get(l.name, (0, 0, 0))
            d, a = l.depth - .55, math.radians(-r)
            x, y = X0 - px * d - bx - l.pivot[0], Y0 - py * d - by - l.pivot[1]
            X, Y = math.cos(a) * x - math.sin(a) * y + l.pivot[0], math.sin(a) * x + math.cos(a) * y + l.pivot[1]
            U, V = X, Y
            for _ in range(5 if bones else 0):
                dx = dy = 0
                for b, m in bones:
                    r, bx, by = p.get(b.name, (0, 0, 0))
                    w = cv2.remap(m, U.astype(np.float32), V.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    a = math.radians(r)
                    u, v = U - b.pivot[0], V - b.pivot[1]
                    dx = dx + w * (bx + (math.cos(a) - 1) * u - math.sin(a) * v)
                    dy = dy + w * (by + math.sin(a) * u + (math.cos(a) - 1) * v)
                U, V = X - dx, Y - dy
            q = cv2.remap(rgba, (U * k + o).astype(np.float32), (V * k + o).astype(np.float32), cv2.INTER_AREA if cam[2] / W * k > 1.5 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            im = im * (1 - q[..., 3:]) + q[..., :3]
        return im

    def to_screen(self, cam, x, y, depth=.55):
        s = cam[2] / W
        px, py = (cam[3], cam[4]) if len(cam) > 4 else (0, 0)
        return (x + px * (depth - .55) - cam[0]) / s + W / 2, (y + py * (depth - .55) - cam[1]) / s + H / 2


class Wisp:
    """smoke of many thousand specks (mese/puppet.Smoke) in the pixels of any still: tip(t) -> x, y"""

    def __init__(self, cls, tip, size=1.0, seed=2, fps=60):
        self.s, self.tip, self.k, self.fps = cls(fps, seed=seed), tip, size, fps
        self.ox, self.oy = 797, 473                                            # where the ember is in the simulation's own space

    def run(self, n, warm=240, blow=None, rate=1.0):
        t0 = self.tip(0)
        for i in range(-warm, n):
            x, y = self.tip(max(0, i) / self.fps)
            b = blow(i / self.fps) if blow and i >= 0 else (0.0, None, (1, 0))
            m = None if b[1] is None else ((b[1][0] - t0[0]) / self.k + self.ox, (b[1][1] - t0[1]) / self.k + self.oy)
            self.s.step(i / self.fps + 10, ((x - t0[0]) / self.k + self.ox, (y - t0[1]) / self.k + self.oy), rate, m, b[0], b[2])
            if i >= 0:
                yield self.s.image()

    def lay(self, im, dens, X0, Y0, t, warm=1.0, a=1.0):
        t0, S = self.tip(0), self.s
        mx, my = ((X0 - t0[0]) / self.k + self.ox - S.X0) * S.S, ((Y0 - t0[1]) / self.k + self.oy - S.Y0) * S.S
        q = cv2.remap(dens, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC).astype(np.float32) / 255
        q = (np.clip(q, 0, 1) ** 1.7)[..., None] * a
        x, y = self.tip(t)
        near = np.exp(-(((X0 - x) / (90 * self.k)) ** 2 + ((Y0 - y) / (90 * self.k)) ** 2))[..., None] * warm
        c = np.array([.48, .58, .80], np.float32) * (1 - near) + np.array([.32, .52, .86], np.float32) * near
        return 1 - (1 - np.clip(im, 0, 1)) * (1 - np.clip(q * c, 0, 1))


def finish(im, t):
    b = cv2.resize(np.clip(im - .55, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    im = im + .35 * cv2.resize(cv2.GaussianBlur(b, (0, 0), 14), (W, H))
    return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)
