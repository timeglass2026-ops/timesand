"""pictures with words for notes, letters, photographs, tickets ... drawn from text, so that no film needs its own drawing script

make(style, [lines], "file.jpg")      style: note, letter, card, ticket, bill, list, calendar, photo, sign, map
python pics/lap.py                    draws the ones the films ask for (gyart.py calls make for every "text" in a film)"""
import math
import os
import sys

import cv2
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 1200, 760
src = open(os.path.join(HERE, "cetli.py")).read().split("\na = paper(1)")[0]; exec(compile(src, os.path.join(HERE, "cetli.py"), "exec"))
INKB, PENCIL = (32, 44, 92), (52, 50, 54)
T = {k: skia.Typeface.MakeFromFile(os.path.join(HERE, "..", "fonts", v)) for k, v in dict(hand="CaveatBrush-Regular.ttf", deco="Limelight-Regular.ttf", slab="AlfaSlabOne-Regular.ttf", serif="PlayfairDisplay-Black.ttf", sans="Poppins-Bold.ttf", patua="PatuaOne-Regular.ttf").items()}


def fit(s, tf, size, w):
    f = skia.Font(tf, size); m = f.measureText(s); return size if m <= w else size * w / m


def plain(seed, col=(238, 228, 204), edge=.22):
    r = np.random.default_rng(seed); a = np.full((H, W, 3), col, np.float32); n = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 70); n /= np.abs(n).max(); yy, xx = np.mgrid[0:H, 0:W]; e = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)); k = np.exp(-e / 70.0) * edge - n * .045; a *= (1 - k[..., None] * np.array([.6, .9, 1.4])); a += (r.normal(0, 1, (H, W)) * 2.4)[..., None]; return np.clip(a, 0, 255).astype(np.uint8)


def ink(img, s, x, y, size, tf, col, seed=0, wear=.12, track=0):
    """printed or stamped words, a little worn"""
    def d(c, p):
        f = skia.Font(T[tf], size); w = f.measureText(s) + track * (len(s) - 1); X = x - w / 2
        for ch in s:
            c.drawString(ch, X, y, f, p); X += f.measureText(ch) + track
    q = skia.Surface(W, H); c = q.getCanvas(); d(c, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF)); m = q.toarray()[..., 3].astype(np.float32) / 255; r = np.random.default_rng(seed + 9); g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.1); g = (g - g.min()) / (g.max() - g.min()); m *= np.clip((g - wear) * 6, .55, 1); return (img * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]).astype(np.uint8)


def hand(img, s, y, size, col, seed, x=W / 2, w=1040, tilt=2.4):
    size = fit(s, T["hand"], size, w); return crayon(img, word(s, x, y, size, seed, tilt, 4), col, seed + 3)


def frame(img, m, t, col, r=18):
    q = skia.Surface(W, H); q.getCanvas().drawRoundRect(skia.Rect.MakeXYWH(m, m, W - 2 * m, H - 2 * m), r, r, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF, Style=skia.Paint.kStroke_Style, StrokeWidth=t)); k = q.toarray()[..., 3:4].astype(np.float32) / 255; return (img * (1 - k) + np.array(col, np.float32) * k).astype(np.uint8)


def person(img, x, foot, h, look, turn_=0):
    """a figure of ours as an old photograph sees it: egg head, dark suit or dress"""
    q = skia.Surface(W, H); c = q.getCanvas(); P = lambda col: skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*col)); suit, hair_, kind = look; r = h * .155; top = foot - h; c.drawRoundRect(skia.Rect.MakeLTRB(x - h * .15, top + r * 1.9, x + h * .15, foot - h * .22), h * .08, h * .08, P(suit))
    if kind in ("lady", "girl"):
        p = skia.Path(); p.moveTo(x - h * .10, top + h * .45); p.lineTo(x + h * .10, top + h * .45); p.lineTo(x + h * .22, foot - h * .10); p.lineTo(x - h * .22, foot - h * .10); p.close(); c.drawPath(p, P(suit))
    [c.drawRoundRect(skia.Rect.MakeLTRB(x + s * h * .075 - h * .045, foot - h * .30, x + s * h * .075 + h * .045, foot), h * .03, h * .03, P(tuple(int(v * .8) for v in suit))) for s in (-1, 1)]; c.drawOval(skia.Rect.MakeLTRB(x - r * .95, top, x + r * .95, top + r * 2.15), P((236, 226, 206)))
    [c.drawOval(skia.Rect.MakeXYWH(x + s * r * .34 - r * .09, top + r * .95, r * .18, r * .28), P((30, 24, 22))) for s in (-1, 1)]; m = skia.Path(); m.addArc(skia.Rect.MakeXYWH(x - r * .36, top + r * 1.15, r * .72, r * .52), 20, 140); q_ = P((60, 34, 28)); q_.setStyle(skia.Paint.kStroke_Style); q_.setStrokeWidth(max(2, r * .07)); c.drawPath(m, q_)
    if kind == "cap":
        c.drawRoundRect(skia.Rect.MakeLTRB(x - r * 1.05, top - r * .10, x + r * 1.05, top + r * .55), r * .4, r * .4, P(hair_))
    elif kind == "beard":
        b = skia.Path(); b.addArc(skia.Rect.MakeLTRB(x - r * .97, top + r * .3, x + r * .97, top + r * 2.35), 12, 156); b.close(); c.drawPath(b, P(hair_)); c.drawRoundRect(skia.Rect.MakeLTRB(x - r * 1.05, top - r * .10, x + r * 1.05, top + r * .55), r * .4, r * .4, P((44, 40, 42)))
    else:
        b = skia.Path(); b.addArc(skia.Rect.MakeLTRB(x - r * 1.04, top - r * .12, x + r * 1.04, top + r * 1.9), 178, 184); b.close(); c.drawPath(b, P(hair_))
        if kind in ("lady", "girl"):
            [c.drawOval(skia.Rect.MakeXYWH(x + s * r * 1.0 - r * .24, top + r * .6, r * .48, r * 1.1), P(hair_)) for s in (-1, 1)]
    a = q.toarray(); k = a[..., 3:4].astype(np.float32) / 255; return (img * (1 - k) + a[..., 2::-1].astype(np.float32) * k).astype(np.uint8)


WHO = dict(man=((52, 48, 56), (40, 34, 32), "man"), grandpa=((44, 42, 52), (62, 46, 40), "beard"), old=((44, 42, 52), (196, 190, 182), "beard"), boy=((120, 34, 34), (60, 54, 56), "cap"), lady=((140, 44, 66), (74, 40, 26), "lady"), wife=((150, 96, 32), (98, 70, 50), "lady"), girl=((176, 112, 34), (88, 48, 28), "girl"), soldier=((86, 92, 58), (72, 78, 50), "cap"), oldlady=((96, 28, 40), (190, 184, 176), "lady"))


def photo(names, seed=1, place="house", year=None):
    """an old colour print with a white border: who stands where"""
    r = np.random.default_rng(seed); a = np.full((H, W, 3), 244, np.float32); x0, y0, x1, y1 = 54, 46, W - 54, H - (120 if year else 70); yy = np.linspace(0, 1, y1 - y0)[:, None, None]; top, low = dict(house=((206, 176, 126), (150, 128, 78)), sea=((224, 178, 128), (98, 124, 124)), snow=((168, 178, 190), (222, 222, 218)), room=((122, 84, 58), (74, 46, 32)))[place]; a[y0:y1, x0:x1] = np.array(top) * (1 - yy) + np.array(low) * yy; a = np.clip(a, 0, 255).astype(np.uint8); hz = int(lerp_(y0, y1, .66)); a[hz:y1, x0:x1] = np.array(dict(house=(112, 116, 62), sea=(84, 120, 126), snow=(232, 230, 224), room=(66, 40, 28))[place])
    if place in ("house", "snow"):
        cv2.rectangle(a, (x0 + 90, hz - 250), (x0 + 560, hz + 6), (226, 214, 190), -1); cv2.fillPoly(a, [np.array([[x0 + 50, hz - 240], [x0 + 325, hz - 400], [x0 + 600, hz - 240]])], (96, 62, 48) if place == "house" else (238, 238, 236)); [cv2.rectangle(a, (x0 + 140 + i * 250, hz - 190), (x0 + 220 + i * 250, hz - 90), (112, 128, 134), -1) for i in (0, 1)]; cv2.rectangle(a, (x0 + 285, hz - 150), (x0 + 362, hz + 4), (140, 40, 32), -1)
    a[:, :, :] = cv2.GaussianBlur(a, (0, 0), 3.2); n = len(names)
    for i, nm in enumerate(names):
        a = person(a, W / 2 + (i - (n - 1) / 2) * min(300, 760 / max(1, n)), y1 - 26, (430 if nm not in ("boy", "girl") else 300) * (y1 - y0) / 590, WHO[nm])
    q = a[y0:y1, x0:x1].astype(np.float32); g = q.mean(2, keepdims=True); q = (q * .62 + g * .38) * np.array([1.06, .98, .80]) + np.array([14, 8, 0]); q += r.normal(0, 5, q.shape[:2])[..., None]; out = np.full((H, W, 3), (240, 234, 218), np.uint8); out[y0:y1, x0:x1] = np.clip(q, 0, 255); return hand(out, year, H - 38, 84, INKB, seed + 5) if year else out


def lerp_(a, b, u):
    return a + (b - a) * u


def make(style, rows, out, seed=1, **kw):
    """rows: the words, top to bottom (photo: the people in it)"""
    rows = [rows] if isinstance(rows, str) else list(rows); n = len(rows); Y = lambda i, size, k=.80: H / 2 + (i - (n - 1) / 2) * size * k + size * .30
    if style in ("note", "crayon"):
        size = {1: 370, 2: 270, 3: 200}.get(n, 150); a = paper(seed)
        for i, s in enumerate(rows):
            a = hand(a, s, Y(i, size), size, kw.get("col", RED if i == 0 else INKB), seed + 10 * i)
    elif style == "letter":
        a = plain(seed); size = 150 if n < 5 else 116
        for i, s in enumerate(rows):
            a = hand(a, s, Y(i, size, .92), size, INKB, seed + 10 * i, tilt=1.4)
    elif style == "list":
        a = paper(seed); size = min(150, 620 / n)
        for i, s in enumerate(rows):
            a = hand(a, s, 60 + (i + .75) * (H - 100) / n, size, PENCIL, seed + 10 * i, tilt=1.2)
    elif style == "card":
        a = frame(plain(seed, (246, 238, 218), .10), 34, 5, (170, 122, 44)); size = {1: 230, 2: 170}.get(n, 128)
        for i, s in enumerate(rows):
            a = ink(a, s, W / 2, Y(i, size, 1.02), fit(s, T["serif"], size, 1000), "serif", (44, 30, 24), seed + i)
    elif style == "ticket":
        a = frame(plain(seed, (226, 178, 92), .16), 40, 9, (120, 28, 22), 6)
        for x in (150, W - 150):
            [cv2.circle(a, (x, y), 9, (70, 44, 26), -1) for y in range(70, H - 40, 46)]
        a = ink(a, "ADMIT ONE", W / 2, 180, 96, "slab", (120, 28, 22), seed, track=8); s = rows[0]; a = ink(a, s, W / 2, 460, fit(s, T["slab"], 250, 760), "slab", (40, 26, 22), seed + 1)
        if n > 1:
            a = ink(a, rows[1], W / 2, 640, fit(rows[1], T["sans"], 92, 760), "sans", (120, 28, 22), seed + 2, track=4)
    elif style in ("bill", "receipt"):
        a = plain(seed, (244, 240, 228), .12); a = ink(a, rows[0], W / 2, 170, fit(rows[0], T["slab"], 118, 1000), "slab", (36, 34, 40), seed); cv2.line(a, (90, 220), (W - 90, 220), (90, 86, 84), 5)
        for i, s in enumerate(rows[1:]):
            last = i == n - 2; size = 168 if last else 84; a = ink(a, s, W / 2, 330 + i * 104 + (70 if last else 0), fit(s, T["sans"], size, 1000), "sans", (170, 30, 24) if last else (52, 48, 50), seed + i + 1)
    elif style == "calendar":
        a = plain(seed, (248, 244, 234), .08); a[:210] = (170, 34, 28); a = ink(a, rows[0], W / 2, 158, fit(rows[0], T["sans"], 130, 1000), "sans", (250, 240, 220), seed, 0, 10); a = ink(a, rows[1], W / 2, 610, fit(rows[1], T["slab"], 420, 1000), "slab", (34, 30, 32), seed + 1, 0)
    elif style == "sign":
        a = frame(plain(seed, kw.get("bg", (28, 62, 48)), .14), 30, 9, (226, 190, 110), 26); size = {1: 330, 2: 230}.get(n, 160)
        for i, s in enumerate(rows):
            a = ink(a, s, W / 2, Y(i, size, .98), fit(s, T["slab"], size, 1040), "slab", (244, 226, 180), seed + i, .10)
    elif style == "photo":
        a = photo(rows, seed, kw.get("place", "house"), kw.get("year"))
    else:
        raise ValueError("picture style %r: use note, letter, list, card, ticket, bill, calendar, sign or photo" % style)
    cv2.imwrite(out, a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 86]); return out


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[3:], sys.argv[2])
