"""Storybook captions: Berkshire Swash, cream letters with an ink contour, the spoken word lights up in gold and swells."""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(__file__), "..", "fonts", "BerkshireSwash-Regular.ttf")
CREAM, GOLD, INK = (252, 238, 214), (255, 182, 62), (12, 6, 4)


def chunks(words, most=3, chars=15):
    """[(word, t0, t1, line)] -> groups that are read at one glance"""
    out, cur = [], []
    for w in words:
        if cur and (cur[-1][3] != w[3] or len(cur) >= most or sum(len(q[0]) + 1 for q in cur) + len(w[0]) > chars or cur[-1][0][-1] in ".!?"):
            out.append(cur); cur = []
        cur.append(w)
    return out + ([cur] if cur else [])


class Captions:
    def __init__(self, words, size=118, y=0.70, W=1080, H=1920):
        self.g = chunks(words); self.W, self.H, self.y, self.size = W, H, y, size; self.cache = {}

    def _word(self, w, col, size):
        key = (w, col, size)
        if key not in self.cache:
            f = ImageFont.truetype(FONT, size); b = f.getbbox(w, stroke_width=size // 10); p = 30
            im = Image.new("RGBA", (b[2] - b[0] + 2 * p, int(size * 1.7) + 2 * p), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            d.text((p - b[0], p), w, font=f, fill=(*INK, 255), stroke_width=size // 10, stroke_fill=(*INK, 255))
            a = np.zeros((*im.size[::-1], 4), np.float32); a[..., :3] = INK; a[..., 3] = cv2.GaussianBlur(np.asarray(im)[..., 3].astype(np.float32), (0, 0), 9) * 0.75
            m = Image.new("L", im.size, 0); ImageDraw.Draw(m).text((p - b[0], p), w, font=f, fill=255); m = np.asarray(m).astype(np.float32) / 255
            g = np.linspace(1.10, 0.84, m.shape[0])[:, None, None]; fill = np.clip(np.array(col, np.float32) * g, 0, 255)
            i = np.asarray(im).astype(np.float32); al = i[..., 3:] / 255
            rgb = a[..., :3] * (1 - al) + i[..., :3] * al; rgb = rgb * (1 - m[..., None]) + fill * m[..., None]; al = np.maximum(al, a[..., 3:] / 255)
            self.cache[key] = (rgb / 255, al, f.getlength(w), p)
        return self.cache[key]

    def draw(self, im, t):
        """im: float BGR 0..1, changed in place"""
        for n, c in enumerate(self.g):
            end = self.g[n + 1][0][1] if n + 1 < len(self.g) else c[-1][2] + 0.6
            if c[0][1] - 0.04 <= t < min(end - 0.04, c[-1][2] + 0.55):
                break
        else:
            return im
        size = self.size; f = ImageFont.truetype(FONT, size); sp = size * 0.26
        rows = [[]]
        for w in c:
            if rows[-1] and sum(f.getlength(q[0]) + sp for q in rows[-1]) + f.getlength(w[0]) > self.W * 0.80:
                rows.append([])
            rows[-1].append(w)
        for j, r in enumerate(rows):
            tw = sum(f.getlength(q[0]) for q in r) + sp * (len(r) - 1); x = (self.W - tw) / 2; y = self.H * self.y + (j - (len(rows) - 1) / 2) * size * 1.12
            for w, a, b, _ in r:
                on = a - 0.04 <= t; now = on and t < b + 0.05; adv = f.getlength(w)
                if on:
                    u = min(1.0, (t - a + 0.04) / 0.16); k = 0.72 + 0.28 * u + 0.16 * np.sin(np.pi * u) + (0.05 if now else 0)
                    rgb, al, _, p = self._word(w, GOLD if now else CREAM, size)
                    h, ww = al.shape[:2]; q = (max(2, int(ww * k)), max(2, int(h * k))); R = cv2.resize(rgb, q, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR); A = cv2.resize(al, q)[..., None] * min(1, u * 2)
                    x0, y0 = int(x + adv / 2 - q[0] / 2), int(y - q[1] / 2); a0, b0 = max(0, x0), max(0, y0); a1, b1 = min(self.W, x0 + q[0]), min(self.H, y0 + q[1])
                    if a1 > a0 and b1 > b0:
                        s = (slice(b0 - y0, b1 - y0), slice(a0 - x0, a1 - x0)); z = im[b0:b1, a0:a1]; z[:] = z * (1 - A[s]) + R[s][..., ::-1] * A[s]
                x += adv + sp
        return im
