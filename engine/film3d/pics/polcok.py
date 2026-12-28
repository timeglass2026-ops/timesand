"""draws pics/shelves.jpg: the back wall of a small-town shop, 4 m x 3.1 m, tiles sideways"""
import os
import numpy as np, skia, cv2
rg = np.random.default_rng(12); S = 512; W, H = 4 * S, int(3.1 * S)
s = skia.Surface(W, H); c = s.getCanvas(); c.clear(0xFF2A1408); sh = lambda x0, y0, x1, y1, a, b: skia.GradientShader.MakeLinear([(x0, y0), (x1, y1)], [a, b])
COL = [(150, 34, 26), (176, 102, 30), (38, 78, 58), (206, 184, 142), (40, 56, 104), (128, 70, 34), (196, 150, 70), (92, 30, 40), (90, 110, 96)]
def P(c_, a=255):
    return skia.Paint(AntiAlias=True, Color=skia.Color(*[int(max(0, min(255, v))) for v in c_], a))
def body(x, y, w, h, col, r=3, round_=True):
    """a thing lit from the upper middle: dark edges, soft highlight"""
    R = skia.Rect.MakeXYWH(x, y, w, h); c.drawRoundRect(R, r, r, P(col))
    if round_:
        p = skia.Paint(AntiAlias=True); p.setShader(skia.GradientShader.MakeLinear([(x, 0), (x + w, 0)], [0x99000000, 0x00000000, 0x44FFFFFF, 0x00000000, 0xAA000000], [0, .28, .42, .6, 1])); c.drawRoundRect(R, r, r, p)
    else:
        p = skia.Paint(AntiAlias=True); p.setShader(sh(x, y, x + w * .4, y + h, 0x22FFFFFF, 0x77000000)); c.drawRoundRect(R, r, r, p)
def shadow(x, y, w):
    p = P((0, 0, 0), 150); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6)); c.drawRect(skia.Rect.MakeXYWH(x - 4, y - 8, w + 12, 12), p)
def can(x, y, k=1.0):
    w, h = 56 * k, 70 * k; col = COL[rg.integers(9)]; shadow(x, y, w); body(x, y - h, w, h, (150, 146, 138)); body(x, y - h * .84, w, h * .68, col); body(x, y - h * .62, w, h * .26, (222, 206, 170)); body(x - 1, y - h - 3, w + 2, 6, (190, 184, 174), 2); return w
def jar(x, y):
    w, h = 40 + rg.integers(16), 60 + rg.integers(24); shadow(x, y, w); col = [(150, 50, 24), (170, 120, 40), (90, 100, 50), (120, 30, 40)][rg.integers(4)]; body(x, y - h, w, h, col, 9); body(x + 4, y - h - 9, w - 8, 14, (170, 130, 60), 3); c.drawRect(skia.Rect.MakeXYWH(x + 6, y - h * .62, w - 12, h * .30), P((226, 212, 180))); return w
def bottle(x, y):
    w, h = 24 + rg.integers(8), 100 + rg.integers(26); shadow(x, y, w); col = [(44, 66, 40), (96, 46, 18), (60, 70, 80)][rg.integers(3)]; body(x, y - h * .66, w, h * .66, col, 6); body(x + w * .32, y - h, w * .36, h * .40, col, 3); c.drawRect(skia.Rect.MakeXYWH(x + 2, y - h * .48, w - 4, h * .24), P((216, 196, 150))); return w
def box(x, y):
    w, h = 44 + rg.integers(60), 60 + rg.integers(64); shadow(x, y, w); col = COL[rg.integers(9)]; body(x, y - h, w, h, col, 2, False); c.drawRect(skia.Rect.MakeXYWH(x + w * .16, y - h * .74, w * .68, h * .30), P([min(255, v * .5 + 130) for v in col])); c.drawRect(skia.Rect.MakeXYWH(x + w * .24, y - h * .62, w * .52, 4), P((50, 30, 20))); return w
def books(x, y):
    x0 = x
    for _ in range(5 + rg.integers(6)):
        w, h = 10 + rg.integers(12), 72 + rg.integers(40); body(x, y - h, w, h, COL[rg.integers(9)], 1); c.drawRect(skia.Rect.MakeXYWH(x + 2, y - h * .82, w - 4, 3), P((210, 170, 90))); x += w + 1
    return x - x0
rows = [int(H - z * S) for z in (.10, .55, 1.0, 1.45, 1.9, 2.35)]
for y in rows:
    p = skia.Paint(); p.setShader(sh(0, y - 220, 0, y, 0xFF160A04, 0xFF4A2712)); c.drawRect(skia.Rect.MakeXYWH(0, y - 214, W, 214), p)
    x = 6
    while x < W - 70:
        k = rg.random()
        if k < .10:
            x += 26 + rg.integers(40); continue
        q = rg.integers(5); w = [can, jar, bottle, box, books][q](x, y); x += w + 5 + rg.integers(8)
    if y < 1200:
        pass
    p = skia.Paint(); p.setShader(sh(0, y, 0, y + 20, 0xFF9A5A2C, 0xFF3A1C0C)); c.drawRect(skia.Rect.MakeXYWH(0, y, W, 18), p); p = P((0, 0, 0), 120); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10)); c.drawRect(skia.Rect.MakeXYWH(0, y + 18, W, 22), p)
for x in range(0, W, W // 4):
    p = skia.Paint(); p.setShader(sh(x, 0, x + 26, 0, 0xFF6E3C1C, 0xFF2C1408)); c.drawRect(skia.Rect.MakeXYWH(x, 0, 24, H), p)
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType))[..., :3]
a = cv2.GaussianBlur(a, (0, 0), .8); cv2.imwrite(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shelves.jpg"), a, [cv2.IMWRITE_JPEG_QUALITY, 90]); print(a.shape)
