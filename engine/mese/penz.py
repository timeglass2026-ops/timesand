"""Money rain in the drawn style: notes and coins that turn in the air, near ones large and soft."""
import math

import cv2
import numpy as np


def _note():
    W, H = 420, 184; im = np.zeros((H, W, 4), np.uint8); cv2.rectangle(im, (0, 0), (W - 1, H - 1), (14, 18, 12, 255), -1); cv2.rectangle(im, (11, 11), (W - 12, H - 12), (112, 160, 116, 255), -1)
    cv2.fillPoly(im, [np.array([(11, H - 12), (W - 12, H - 12), (W - 12, 60), (300, 120)], np.int32)], (84, 128, 88, 255)); cv2.rectangle(im, (24, 24), (W - 25, H - 25), (40, 70, 44, 255), 4)
    cv2.ellipse(im, (W // 2, H // 2), (62, 56), 0, 0, 360, (24, 40, 26, 255), -1); cv2.ellipse(im, (W // 2, H // 2), (54, 48), 0, 0, 360, (150, 198, 152, 255), -1)
    cv2.putText(im, "$", (W // 2 - 26, H // 2 + 28), cv2.FONT_HERSHEY_DUPLEX, 2.6, (24, 40, 26, 255), 8, cv2.LINE_AA)
    for x, y in ((38, 68), (W - 86, H - 36)):
        cv2.putText(im, "100", (x, y), cv2.FONT_HERSHEY_DUPLEX, .95, (24, 40, 26, 255), 3, cv2.LINE_AA)
    return im


def _coin():
    n = 160; im = np.zeros((n, n, 4), np.uint8); c = (n // 2, n // 2); cv2.circle(im, c, 78, (8, 22, 34, 255), -1, cv2.LINE_AA); cv2.circle(im, c, 68, (50, 178, 245, 255), -1, cv2.LINE_AA); cv2.ellipse(im, c, (68, 68), 0, 20, 160, (24, 118, 196, 255), 14, cv2.LINE_AA)
    cv2.circle(im, c, 50, (16, 70, 120, 255), 5, cv2.LINE_AA); cv2.putText(im, "$", (n // 2 - 23, n // 2 + 24), cv2.FONT_HERSHEY_DUPLEX, 2.2, (12, 50, 88, 255), 7, cv2.LINE_AA); cv2.ellipse(im, c, (60, 60), 0, 200, 260, (190, 240, 255, 255), 6, cv2.LINE_AA); return im


class Rain:
    def __init__(self, seed=7, notes=34, coins=26):
        r = np.random.default_rng(seed); self.n, self.c = _note(), _coin(); self.q = sorted([(float(r.uniform(.45, 1.0) if r.random() < .82 else r.uniform(1.5, 2.1)), k < notes, *map(float, r.random(8))) for k in range(notes + coins)])

    def draw(self, im, t):
        """im: float BGR 0..1; t: seconds in the shot"""
        H, W = im.shape[:2]
        for z, note, x, y0, a, b, c, d, e, f in self.q:
            v = (520 if note else 900) * z ** .7 * (.8 + .4 * d); y = (y0 * 2400 + v * (t + 1)) % 2400 - 240; px = x * (W + 200) - 100 + (70 * math.sin(t * (2 + 2 * e) + a * 6.3) if note else 0) * z
            ry, rx, rz = t * (2.5 + 4 * b) * (1 if c > .5 else -1) + a * 6.3, t * (3 + 5 * c) + b * 6.3, (f - .5) * 2.4 + .5 * math.sin(t * 3 + d * 6)
            s = self.n if note else self.c; h, w = s.shape[:2]; k = z * (.42 if note else .40); P = np.array([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], np.float32) * k
            A = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]]); B = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]]); C = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]]); n = A @ B @ C
            Q = P @ n.T; g = 900 / (900 + Q[:, 2]); q = np.stack([px + Q[:, 0] * g, y + Q[:, 1] * g], 1).astype(np.float32); x0, y1 = np.floor(q.min(0)).astype(int) - 8; x2, y3 = np.ceil(q.max(0)).astype(int) + 8; X0, Y0, X1, Y1 = max(0, x0), max(0, y1), min(W, x2), min(H, y3)
            if X1 - X0 < 4 or Y1 - Y0 < 4 or cv2.contourArea(q) < 60:
                continue
            M = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), q - np.float32([X0, Y0])); o = cv2.warpPerspective(s, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_AREA).astype(np.float32) / 255; o[..., :3] *= o[..., 3:] * (.62 + .5 * abs(n[2, 2])) * (.8 if z > 1.2 else 1)
            sig = 7.0 if z > 1.2 else .6
            if z > 1.2:
                o = cv2.GaussianBlur(o, (0, 0), sig)
            o = cv2.blur(o, (1, max(1, int(v / 60 * .5) | 1))); im[Y0:Y1, X0:X1] = im[Y0:Y1, X0:X1] * (1 - o[..., 3:]) + o[..., :3]
        return im
