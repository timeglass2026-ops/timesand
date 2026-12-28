"""draws the two sides of the girl's notes: pics/later.jpg (LATER in red crayon) and pics/kupon.jpg (GOOD FOR ONE AFTERNOON WITH DAD)"""
import math
import os

import cv2
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 1200, 760
FT = skia.Typeface.MakeFromFile(os.path.join(HERE, "..", "fonts", "CaveatBrush-Regular.ttf"))
RED, BLUE, YEL, GREEN, BROWN = (196, 34, 28), (28, 62, 150), (238, 172, 24), (62, 132, 52), (92, 52, 28)


def paper(seed):
    """old lined exercise paper, a little brown at the edges, folded once"""
    r = np.random.default_rng(seed); a = np.full((H, W, 3), (240, 229, 200), np.float32); n = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 60); n /= np.abs(n).max(); f = r.normal(0, 1, (H, W)).astype(np.float32) * 2.2
    yy, xx = np.mgrid[0:H, 0:W]; e = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)); k = np.exp(-e / 60.0) * .28 - n * .05; a *= (1 - k[..., None] * np.array([.6, .9, 1.5])); a += f[..., None]
    for y in range(110, H, 92):
        a[y:y + 3] = a[y:y + 3] * .75 + np.array([120, 150, 190]) * .25
    a[:, W // 2 - 2:W // 2 + 2] *= .90; a[:, W // 2 + 2:W // 2 + 10] *= 1.03; return np.clip(a, 0, 255).astype(np.uint8)


def crayon(img, draw, col, seed):
    """whatever draw(canvas, paint) draws, in wax: grainy, stronger at the edge"""
    s = skia.Surface(W, H); c = s.getCanvas(); p = skia.Paint(AntiAlias=True, Color=0xFFFFFFFF); draw(c, p); m = s.toarray()[..., 3].astype(np.float32) / 255; r = np.random.default_rng(seed)
    g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.6); g = (g - g.min()) / (g.max() - g.min()); k = m * np.clip((g - .30) * 5.0, .35, 1.0) * .93; return (img * (1 - k[..., None]) + np.array(col, np.float32) * k[..., None]).astype(np.uint8)


def word(txt, x, y, size, seed, tilt=3.0, gap=4):
    def d(c, p):
        r = np.random.default_rng(seed); f = skia.Font(FT, size); X = x - (f.measureText(txt) + gap * (len(txt) - 1)) / 2; p.setStyle(skia.Paint.kStrokeAndFill_Style); p.setStrokeWidth(size * .035)
        for ch in txt:
            w = f.measureText(ch); c.save(); c.translate(X + w / 2, y + r.uniform(-.03, .03) * size); c.rotate(r.uniform(-tilt, tilt)); c.drawString(ch, -w / 2, 0, f, p); c.restore(); X += w + gap
    return d


def lines(ps, w):
    def d(c, p):
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
        for q in ps:
            t = skia.Path(); t.moveTo(*q[0]); [t.lineTo(*v) for v in q[1:]]; c.drawPath(t, p)
    return d


def ring(x, y, r, n=22, seed=1, k=.04):
    g = np.random.default_rng(seed); return [(x + r * (1 + g.uniform(-k, k)) * math.cos(2 * math.pi * i / n), y + r * (1 + g.uniform(-k, k)) * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def person(x, y, h, seed, tail=False):
    """a child's drawing of a person: head, body, arms, legs"""
    r = h * .19; q = [ring(x, y - h + r, r, 16, seed), [(x, y - h + 2 * r), (x, y - h * .32)], [(x, y - h * .32), (x - h * .13, y)], [(x, y - h * .32), (x + h * .13, y)]]
    if tail:
        q += [[(x - r, y - h + r), (x - r * 1.9, y - h + r * 2.0)], [(x + r, y - h + r), (x + r * 1.9, y - h + r * 2.0)]]
    return q


a = paper(1); a = crayon(a, word("LATER", W / 2, 500, 390, 4, 5, 16), RED, 2); a = crayon(a, lines([[(170, 600), (420, 588), (760, 604), (1030, 584)]], 15), RED, 3); cv2.imwrite(os.path.join(HERE, "later.jpg"), a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
b = paper(2); b = crayon(b, word("GOOD FOR", 470, 175, 150, 6), BLUE, 4); b = crayon(b, word("ONE AFTERNOON", W / 2, 320, 150, 7), BLUE, 5); b = crayon(b, word("WITH DAD", W / 2, 465, 150, 8), BLUE, 6)
sun = [ring(980, 120, 52, 24, 3)] + [[(980 + 70 * math.cos(t), 120 + 70 * math.sin(t)), (980 + 104 * math.cos(t), 120 + 104 * math.sin(t))] for t in [2 * math.pi * i / 10 + .2 for i in range(10)]]; b = crayon(b, lines(sun, 12), YEL, 7)
b = crayon(b, lines(person(545, 712, 215, 5) + [[(545, 590), (610, 640)], [(545, 590), (488, 640)], [(500, 513), (590, 513)]], 10), BROWN, 8); b = crayon(b, lines(person(672, 712, 135, 6, True) + [[(672, 640), (610, 640)], [(672, 640), (718, 606)]], 9), RED, 9)
b = crayon(b, lines([ring(748, 580, 26, 16, 8), ring(748, 580, 15, 12, 9), ring(748, 580, 6, 8, 9)], 10), RED, 10); b = crayon(b, lines([[(330, 720), (560, 714), (760, 722), (900, 716)]] + [[(350 + i * 44, 718), (360 + i * 44, 690)] for i in range(12) if not 3 < i < 8], 8), GREEN, 11)
# the label of the jar
d = cv2.resize(paper(3)[:, 100:1100], (W, H)); d[:, :, :] = np.clip(d.astype(np.float32) * 1.03, 0, 255).astype(np.uint8); d = crayon(d, word("DAD", W / 2, 540, 520, 9, 4, 30), RED, 12); d = crayon(d, lines([[(150, 650), (460, 634), (800, 652), (1060, 630)]], 18), BLUE, 13); cv2.imwrite(os.path.join(HERE, "dad.jpg"), d[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(os.path.join(HERE, "kupon.jpg"), b[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); cv2.imwrite("/tmp/f2/cetli.jpg", np.vstack([a, b, d])[::2, ::2, ::-1])
