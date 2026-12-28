"""film3d.furn: walls, windows and furniture for any room. Every piece stands on the floor at (0, 0), its front looks to -y;
put(piece, (x, y), degrees) sets it down. Colours are plain (r, g, b) numbers from 0 to 1, wood tones have names."""
import math
import os

from mathutils import Matrix, Quaternion, Vector

import city
import den
import diner
import town
import yard
from base import *
from city import light

TONE = dict(dark=(.055, .024, .012), walnut=(.115, .046, .020), oak=(.21, .105, .045), pine=(.34, .19, .085), grey=(.17, .145, .12), red=(.24, .040, .028), green=(.050, .115, .070), teal=(.045, .150, .155), blue=(.060, .105, .200), cream=(.62, .54, .40), white=(.66, .63, .56), yellow=(.52, .34, .08), rose=(.44, .20, .19))


def wood(tone="walnut", k=1.1, rough=.32, along=0):
    return city.wood("fw_%s_%d" % (tone if isinstance(tone, str) else "%.2f%.2f" % tone[:2], along), TONE.get(tone, tone) if isinstance(tone, str) else tone, k, rough, along)


def paint(c, rough=.55, coat=.12):
    c = TONE.get(c, c) if isinstance(c, str) else c; return flat("paint%.3f_%.3f_%.3f" % tuple(c), c, rough, 0, Coat_Weight=coat)


def plaster(c, k=.7, bump=.05):
    return city.stone("plaster%.3f_%.3f" % (c[0], c[2]), c, k, bump)


def put(o, at, deg=0.0, k=None):
    o.location = (at[0], at[1], at[2] if len(at) > 2 else o.location.z); o.rotation_euler = (0, 0, math.radians(deg))
    if k:
        o.scale = (k,) * 3
    return o


# ------------------------------------------------------------------ the room itself
def wall_with_holes(q, a0, a1, h, holes, place, m, th=.12):
    """a wall from a0 to a1 (along its own axis) with openings (centre, height of the centre, width, height); place(a, z, da, dz) -> centre, size"""
    xs = sorted({a0, a1, *[v for x, z, w, hh in holes for v in (x - w / 2, x + w / 2)]})
    for x0, x1 in zip(xs, xs[1:]):
        z = 0.0
        for c, zc, w, hh in sorted((o for o in holes if o[0] - o[2] / 2 < (x0 + x1) / 2 < o[0] + o[2] / 2), key=lambda o: o[1]):
            if zc - hh / 2 > z + .001:
                q.box(*place((x0 + x1) / 2, (z + zc - hh / 2) / 2, x1 - x0, zc - hh / 2 - z), m)
            z = zc + hh / 2
        if z < h - .001:
            q.box(*place((x0 + x1) / 2, (z + h) / 2, x1 - x0, h - z), m)


def floor_of(kind, x0, x1, y0, y1, tone="oak"):
    q = Mesh()
    if kind == "wood":
        m = wood(tone, .9, .34, 1); w = .165; n = int((x1 - x0) / w) + 1
        for i in range(n):
            q.box((x0 + (i + .5) * w, (y0 + y1) / 2, -.02), (w - .005, y1 - y0, .04), m)
        return q.obj("floor", None, .002)
    m = dict(tile=lambda: diner.checker("ftile%s" % (tone,), (.62, .57, .46), TONE.get(tone, (.02, .02, .02)), 2.6), lino=lambda: city.stone("lino%s" % (tone,), TONE.get(tone, (.4, .4, .4)), .8, .03, rough=(.16, .34)), concrete=lambda: city.stone("fconcrete", (.23, .22, .21), 1.1, .16, rough=(.45, .8)), carpet=lambda: city.stone("carpet%s" % (tone,), TONE.get(tone, (.3, .04, .03)), 14.0, .5, rough=(.95, 1.0)), slabs=lambda: city.stone("fslabs", (.30, .27, .23), 1.0, .3, (1.6, 1.6)))[kind]()
    q.box(((x0 + x1) / 2, (y0 + y1) / 2, -.02), (x1 - x0, y1 - y0, .04), m); return q.obj("floor")


def window(at, w, h, side="back", trim="white", curtain=None, bars=(1, 1), depth=.12, blinds=False):
    """frame, cross bars, sill and curtains of an opening in a wall; at = its middle on the inner face of the wall"""
    r = empty("window", None, at, (0, 0, {"back": 0, "left": math.pi / 2, "right": -math.pi / 2}[side])); q = Mesh(); m = paint(trim, .45, .3)
    for s in (-1, 1):
        q.box((s * (w / 2 + .03), -.012, 0), (.075, .05, h + .16), m); q.box((0, -.012, s * (h / 2 + .03)), (w + .13, .05, .075), m); q.box((s * (w / 2 - .02), depth * .55, 0), (.04, .05, h), m); q.box((0, depth * .55, s * (h / 2 - .02)), (w, .05, .04), m)
    [q.box((-w / 2 + w * (i + 1) / (bars[0] + 1), depth * .55, 0), (.026, .035, h), m) for i in range(bars[0])]; [q.box((0, depth * .55, -h / 2 + h * (i + 1) / (bars[1] + 1)), (w, .035, .026), m) for i in range(bars[1])]
    q.box((0, -.060, -h / 2 - .045), (w + .26, .16, .035), m); q.obj("winframe", r, .006, 2)
    if curtain:
        cu = Mesh(); cm = city.stone("curtain%.2f%.2f" % tuple(curtain[:2]), curtain, 5.0, .15, rough=(.85, 1.0)); rd = Mesh(); rd.cyl((-w * .80, -.13, h / 2 + .17), (w * .80, -.13, h / 2 + .17), .013, den.gold("rodbrass", (.75, .47, .16), .3), 12); [rd.ball((s * w * .80, -.13, h / 2 + .17), (.026,) * 3, den.gold("rodbrass"), 12, 8) for s in (-1, 1)]; rd.obj("rod", r)
        for s in (-1, 1):
            rows = []
            for j in range(9):
                v = j / 8; z = h / 2 + .16 - (h + .34) * v; pin = 1 - .42 * math.sin(math.pi * min(1, v * 1.15)) ** 2; rows.append([(s * (w * .78 - (w * .40 * pin) * i / 26), -.13 + .030 * math.sin(i * 1.55) * (.6 + .5 * v), z) for i in range(27)])
            cu.loft(rows, cm, False, False)
        cu.obj("curtain", r)
    if blinds:
        b = Mesh(); bm = paint((.60, .55, .44), .6); k = int(h / .055)
        for i in range(k):
            b.box((0, .010, h / 2 - .03 - i * .055), (w - .05, .036, .004), bm, Matrix.Translation((0, .010, h / 2 - .03 - i * .055)) @ Matrix.Rotation(.55, 4, "X") @ Matrix.Translation((0, -.010, -(h / 2 - .03 - i * .055))))
        b.obj("blinds", r)
    return r


def shell(w=4.8, back=2.0, front=-4.4, h=2.75, wall=(.36, .23, .17), floor="wood", tone="oak", trim="white", wins=(), left=(), right=(), wains=None, paper=None, beams=0, curtain=None, bars=(1, 1), ceiling=(.20, .165, .13), blinds=False, sides=True):
    """a room without its front wall. wins = openings of the back wall (x, z, width, height), left / right = openings of the side walls (y, z, width, height)"""
    import home
    q = Mesh(); m = paper if paper is not None and not isinstance(paper, int) else home.paper(paper) if paper is not None else plaster(wall); cy = (front + back) / 2; L = back - front
    wall_with_holes(q, -w / 2, w / 2, h, wins, lambda a, z, da, dz: ((a, back + .06, z), (da, .12, dz)), m)
    if sides:
        for s, ho in ((-1, left), (1, right)):
            wall_with_holes(q, front, back, h, ho, lambda a, z, da, dz, s=s: ((s * (w / 2 + .06), a, z), (.12, da, dz)), m)
    q.obj("walls"); floor_of(floor, -w / 2, w / 2, front, back, tone); t = Mesh(); tm = paint(trim, .45, .3)
    if ceiling:
        c = Mesh(); c.box((0, cy, h + .05), (w + .24, L + .24, .1), plaster(ceiling, .6, .03)); c.obj("ceiling")
        [t.box((0, front + L * (i + .5) / beams, h - .08), (w, .15, .16), wood("dark", 1.0, .5, 0)) for i in range(beams)]
    t.box((0, back - .012, .07), (w, .03, .14), tm); t.box((0, back - .02, h - .05), (w, .06, .10), tm)
    if sides:
        [t.box((s * (w / 2 - .012), cy, .07), (.03, L, .14), tm) for s in (-1, 1)]; [t.box((s * (w / 2 - .02), cy, h - .05), (.06, L, .10), tm) for s in (-1, 1)]
    if wains:                                                                    # boards up to the hip
        wm, H = paint(wains, .4, .4) if wains not in ("dark", "walnut", "oak", "pine") else wood(wains, 1.0, .35, 2), .98; ho = lambda a: [o for o in a if o[1] - o[3] / 2 < H]; wall_with_holes(t, -w / 2, w / 2, H, [(x, z, ww, hh) for x, z, ww, hh in ho(wins)], lambda a, z, da, dz: ((a, back - .012, z), (da, .024, dz)), wm)
        k = int(w / .32); [t.box((-w / 2 + w * i / k, back - .030, H / 2), (.045, .016, H), wm) for i in range(k + 1) if not any(abs(-w / 2 + w * i / k - x) < ww / 2 for x, z, ww, hh in ho(wins))]; t.box((0, back - .034, H + .015), (w, .07, .04), wm) if not ho(wins) else None
        if sides:
            for s, a in ((-1, left), (1, right)):
                if not ho(a):
                    t.box((s * (w / 2 - .012), cy, H / 2), (.024, L, H), wm); k = int(L / .32); [t.box((s * (w / 2 - .030), front + L * i / k, H / 2), (.016, .045, H), wm) for i in range(k + 1)]; t.box((s * (w / 2 - .034), cy, H + .015), (.07, L, .04), wm)
    t.obj("trim", None, .005, 2); out = []
    for x, z, ww, hh in wins:
        if z - hh / 2 > .05:
            window((x, back, z), ww, hh, "back", trim, curtain, bars, .12, blinds)
        out.append((Vector((x, back, z)), Vector((0, -1, 0)), ww, hh))
    for s, a in (("left", left), ("right", right)):
        for y, z, ww, hh in a:
            if z - hh / 2 > .05:
                window((-w / 2 if s == "left" else w / 2, y, z), ww, hh, s, trim, curtain, bars, .12, blinds)
            out.append((Vector((-w / 2 if s == "left" else w / 2, y, z)), Vector((1 if s == "left" else -1, 0, 0)), ww, hh))
    return out


def door(tone="walnut", w=.92, h=2.08, glass=False, knob=1, number=None, open_=0.0):
    """a door with its frame; stands in front of a wall, or in an opening"""
    r = empty("door"); q = Mesh(); fr = paint("white" if tone != "white" else "cream", .45, .3); [q.box((s * (w / 2 + .05), .0, h / 2), (.10, .10, h), fr) for s in (-1, 1)]; q.box((0, 0, h + .05), (w + .20, .10, .10), fr); q.obj("doorframe", r, .008, 2); lf = empty("leaf", r, (-knob * w / 2, -.01, 0), (0, 0, -knob * open_)); d = Mesh(); m = wood(tone, 1.0, .3, 2) if tone in ("dark", "walnut", "oak", "pine") else paint(tone, .4, .3); X = knob * w / 2
    d.box((X, 0, h / 2), (w - .01, .045, h - .01), m); [d.box((X + sx * w * .225, -.026, zc), (w * .33, .018, hh), m) for sx in (-1, 1) for zc, hh in (((h * .24, h * .32),) if glass else ((h * .24, h * .32), (h * .70, h * .42)))]
    if glass:
        g = flat("doorglass", (.30, .24, .15), .1, 0, Emission_Color=(1, .74, .42, 1), Emission_Strength=.6); d.box((X, -.026, h * .70), (w * .74, .010, h * .42), g)
    d.obj("doorleaf", lf, .010, 2); k = Mesh(); k.ball((X + knob * (w / 2 - .075), -.070, h * .48), (.033,) * 3, den.gold("knobbrass", (.85, .52, .17), .25), 16, 10); k.cyl((X + knob * (w / 2 - .075), -.02, h * .48), (X + knob * (w / 2 - .075), -.06, h * .48), .012, den.gold("knobbrass"), 10); k.obj("knob", lf)
    if number:
        text(str(number), .17, den.gold("numbrass", (.95, .60, .20), .25), .012, lf, (X, -.036, h * .82), font=town.F("AlfaSlabOne-Regular.ttf"))
    return r


# ------------------------------------------------------------------ furniture
def table(w=1.3, d=.75, h=.76, tone="walnut", cloth=None, round_=False):
    r = empty("table"); q = Mesh(); m = wood(tone, 1.1, .28, 0)
    if round_:
        q.lathe([(.001, h - .045), (w / 2 - .02, h - .045), (w / 2, h - .030), (w / 2, h - .010), (w / 2 - .012, h), (.001, h)], m, 44); q.lathe([(.26, 0), (.24, .035), (.055, .08), (.045, .30), (.070, h * .55), (.040, h * .8), (.13, h - .045)], m, 28)
    else:
        q.box((0, 0, h - .022), (w, d, .044), m); q.box((0, 0, h - .085), (w - .12, d - .12, .085), m); [q.lathe([(.022, 0), (.030, .03), (.020, .07), (.036, h * .45), (.026, h * .62), (.040, h * .74), (.040, h - .05)], m, 16, Matrix.Translation((sx * (w / 2 - .08), sy * (d / 2 - .08), 0))) for sx in (-1, 1) for sy in (-1, 1)]
    q.obj("tablebody", r, .008, 2)
    if cloth:
        c = Mesh(); cm = city.stone("cloth%.2f" % cloth[0], cloth, 7.0, .08, rough=(.8, 1.0)); R = w / 2 + .012 if round_ else None; rows = []
        for j, (o, z) in enumerate(((-.02, h + .006), (.012, h + .002), (.022, h - .05), (.030, h - .16), (.040, h - .27))):
            if round_:
                rows.append([((R + o + (.022 * math.sin(i * 9 * 2 * math.pi / 72) if j > 1 else 0) * j / 3) * math.cos(2 * math.pi * i / 72), (R + o + (.022 * math.sin(i * 9 * 2 * math.pi / 72) if j > 1 else 0) * j / 3) * math.sin(2 * math.pi * i / 72), z) for i in range(72)])
            else:
                pts = []
                for i in range(80):
                    u = i / 80 * 4; e, f = int(u), u % 1; a, b = w / 2 + .01 + o, d / 2 + .01 + o; p = ((lerp(-a, a, f), -b), (a, lerp(-b, b, f)), (lerp(a, -a, f), b), (-a, lerp(b, -b, f)))[e]; k = .012 * math.sin(i * 1.7) * (j - 1) if j > 1 else 0; pts.append((p[0] * (1 + k), p[1] * (1 + k), z))
                rows.append(pts)
        c.loft(rows, cm, True, False); c.add(rows[0], [tuple(range(len(rows[0])))], cm); c.obj("cloth", r)
    return r


def chair(tone="walnut", seat=.46, pad=None, k=1.0):
    r = empty("chair"); q = Mesh(); m = wood(tone, 1.2, .32, 2); q.box((0, 0, seat - .02), (.44, .42, .04), m); [q.cyl((sx * .18, sy * .17, seat - .03), (sx * .20, sy * .19, 0), .019, m, 12, .015) for sx in (-1, 1) for sy in (-1, 1)]; [q.cyl((s * .185, .185, seat), (s * .195, .235, seat + .50), .018, m, 12) for s in (-1, 1)]; [q.box((0, .195 + .030 * j, seat + .16 + .15 * j), (.38, .020, .075), m) for j in range(3)]; q.cyl((-.19, 0, .20), (.19, 0, .20), .011, m, 10); q.obj("chairbody", r, .007, 2)
    if pad:
        p = Mesh(); p.box((0, 0, seat + .018), (.40, .38, .045), city.stone("pad%.2f" % pad[0], pad, 6, .1, rough=(.8, 1.0))); p.obj("pad", r, .02, 3)
    return r


def stool(h=.62, tone="red"):
    r = empty("stool"); q = Mesh(); ch = diner.CH(); q.lathe([(.17, 0), (.16, .02), (.03, .035), (.026, h - .08), (.10, h - .06)], ch, 28); q.lathe([(.001, h - .06), (.165, h - .06), (.178, h - .03), (.165, h), (.001, h + .008)], den.leather("stool%s" % tone, TONE[tone]), 32); q.obj("stoolbody", r); return r


def sofa(w=1.9, col=(.23, .060, .045), tufted=True, h=.44):
    r = empty("sofa"); q = Mesh(); m = city.stone("sofa%.2f%.2f" % tuple(col[:2]), col, 7.0, .14, rough=(.7, .95)); q.box((0, .05, .20), (w, .78, .26), m); q.box((0, .36, .62), (w - .10, .22, .62), m); [q.box((s * (w / 2 - .02), -.0, .38), (.20, .84, .50), m) for s in (-1, 1)]; n = max(1, round(w / .75)); [q.box((-w / 2 + .10 + (w - .20) * (i + .5) / n, -.03, h - .06), ((w - .20) / n - .012, .66, .17), m) for i in range(n)]; [q.box((-w / 2 + .10 + (w - .20) * (i + .5) / n, .25, h + .28), ((w - .20) / n - .015, .16, .46), m) for i in range(n)]; q.obj("sofabody", r, .055, 4); f = Mesh(); [f.cyl((sx * (w / 2 - .12), sy, 0), (sx * (w / 2 - .12), sy, .09), .022, wood("dark"), 12, .032) for sx in (-1, 1) for sy in (-.26, .34)]; f.obj("sofafeet", r); return r


def bed(w=1.02, L=2.0, h=.52, frame="walnut", cover=(.10, .20, .30), kind="home", person=False, foot=.72):
    """the head end is at +y. kind: home, brass, hospital; person: the blanket has room for somebody half sitting"""
    r = empty("bed"); q = Mesh(); sh = city.stone("sheet", (.74, .72, .66), 6.0, .06, rough=(.8, 1.0)); cv = city.stone("cover%.2f%.2f" % tuple(cover[:2]), cover, 6.0, .16, rough=(.85, 1.0)); q.box((0, 0, h - .09), (w, L, .20), sh); q.obj("mattress", r, .05, 4)
    b = Mesh(); y0, y1 = -L / 2 - .03, L / 2 + .03
    if kind == "home":
        m = wood(frame, 1.0, .3, 2); b.box((0, y1, .56), (w + .12, .06, 1.12), m); b.box((0, y0, foot / 2), (w + .12, .06, foot), m); [b.box((s * (w / 2 + .03), 0, .30), (.04, L, .18), m) for s in (-1, 1)]; [b.lathe([(.04, 0), (.04, z), (.055, z + .02), (.035, z + .05), (.05, z + .09), (.001, z + .13)], m, 18, Matrix.Translation((s * (w / 2 + .05), y, 0))) for s in (-1, 1) for y, z in ((y1, 1.12), (y0, foot))]
    else:
        m = den.gold("bedbrass", (.85, .52, .17), .25) if kind == "brass" else flat("hospitalwhite", (.62, .64, .62), .3, 0, Coat_Weight=.5)
        for y, z in ((y1, 1.15), (y0, .80)):
            b.pipe([(-w / 2 - .03, y, 0), (-w / 2 - .03, y, z - .10), (-w / 2 + .08, y, z), (w / 2 - .08, y, z), (w / 2 + .03, y, z - .10), (w / 2 + .03, y, 0)], .021, m, 12); [b.cyl((-w / 2 + w * (i + .5) / 6, y, h - .1), (-w / 2 + w * (i + .5) / 6, y, z), .010, m, 10) for i in range(6)]
        [b.box((s * (w / 2 + .01), 0, h - .20), (.03, L, .05), m) for s in (-1, 1)]
    b.obj("bedframe", r, .006, 2); p = Mesh(); p.ball((0, L / 2 - .27, h + .10 + (.10 if person else 0)), (w * .40, .22, .13), sh, 28, 16, Matrix.Translation((0, L / 2 - .27, h + .1)) @ Matrix.Rotation(-.75 if person else -.12, 4, "X") @ Matrix.Translation((0, -(L / 2 - .27), -(h + .1)))); p.obj("pillow", r); c = Mesh(); rows = []
    for j in range(25):
        v = j / 24; y = lerp(L * .16 if person else L * .20, -L / 2 - .015, v); hump = (.20 * min(1, max(0, v / .07)) * (1 - min(1, max(0, (v - .52) / .16)) ** 2 * (3 - 2 * min(1, max(0, (v - .52) / .16)))) + .08 * math.exp(-((v - .80) / .08) ** 2) + .07) if person else .0; rows.append([((w / 2 + .035) * x, y, h + .025 + hump * max(0, 1 - abs(x) ** 2.4) + .006 * math.sin(i * 1.3 + j * .7) - (.0 if abs(x) < .97 else .02)) for i in range(29) for x in [-1 + 2 * i / 28]])
    c.loft([[(-w / 2 - .045, q_[0][1], h - .24), *q_, (w / 2 + .045, q_[0][1], h - .24)] for q_ in rows], cv, False, False); c.obj("blanket", r); f = Mesh(); f.box((0, L * .17 if person else L * .21, h + .05 + (.10 if person else 0)), (w * .92, .16, .03), sh); f.obj("fold", r, .012, 3); return r


def shelf(w=1.0, h=2.0, d=.30, tone="walnut", fill="books", seed=1.0, rows=5):
    """fill: books, jars, boxes, tins, toys, empty"""
    r = empty("shelf"); q = Mesh(); m = wood(tone, 1.0, .35, 2); q.box((0, d / 2 - .01, h / 2), (w, .02, h), m); [q.box((s * (w / 2 - .015), 0, h / 2), (.03, d, h), m) for s in (-1, 1)]; [q.box((0, 0, .06 + (h - .08) * i / rows), (w - .04, d, .03), m) for i in range(rows + 1)]; q.obj("shelfbody", r, .006, 2); g = Mesh(); H = (h - .08) / rows
    pal = ((.24, .035, .030), (.050, .11, .075), (.055, .080, .17), (.42, .25, .07), (.50, .43, .32), (.10, .040, .022), (.30, .12, .045))
    for i in range(rows):
        z = .075 + H * i; x = -w / 2 + .05; j = 0
        while x < w / 2 - .06 and fill != "empty":
            u = rnd(j + i * 13, seed); v = rnd(j + i * 13, seed + 4); c = pal[int(v * 6.99)]; mm = flat("goods%d" % int(v * 6.99), c, .55, 0, Coat_Weight=.2)
            if fill == "books":
                bw = .022 + .030 * u; bh = H * (.60 + .28 * v); g.box((x + bw / 2, -.02, z + bh / 2), (bw, d * .62, bh), mm); x += bw + .002 + (.12 if u > .93 else 0)
            elif fill in ("jars", "tins"):
                R = .034 + .022 * u; bh = min(H * .72, .10 + .10 * v); g.lathe([(.001, 0), (R, 0), (R, bh), (R * .8, bh + .012), (.001, bh + .012)], mm if fill == "tins" else flat("jarred%d" % int(v * 6.99), tuple(min(1, a * 1.7 + .03) for a in c), .08, 0, Coat_Weight=1.0), 16, Matrix.Translation((x + R, -.02, z))); g.lathe([(R * .82, bh + .010), (R * .82, bh + .030), (.001, bh + .030)], den.gold("jarlid", (.70, .50, .24), .35), 16, Matrix.Translation((x + R, -.02, z))) if fill == "jars" else None; x += 2 * R + .018
            else:
                bw = .12 + .14 * u; bh = min(H * .74, .08 + .14 * v); g.box((x + bw / 2, -.01, z + bh / 2), (bw, d * .74, bh), mm if fill == "toys" else flat("carton%d" % int(v * 3), ((.36, .24, .13), (.42, .29, .16), (.30, .19, .10))[int(v * 2.99)], .85)); x += bw + .03
            j += 1
    g.obj("goods", r, .003, 1); return r


def stove(on=True):
    r = empty("stove"); q = Mesh(); m = paint((.60, .56, .46), .25, .8); ch = diner.CH(); bk = flat("iron", (.018, .018, .020), .5, .4); q.box((0, 0, .46), (.76, .62, .84), m); q.box((0, .27, 1.02), (.76, .07, .24), m); q.box((0, -.315, .42), (.60, .02, .46), m); q.obj("stovebody", r, .025, 4); q = Mesh(); q.box((0, -.329, .45), (.40, .012, .22), flat("ovenglass", (.03, .02, .02), .1, 0, Emission_Color=(1, .42, .10, 1), Emission_Strength=.9 if on else 0)); q.cyl((-.24, -.36, .62), (.24, -.36, .62), .012, ch, 12); [q.lathe([(.001, .885), (.085, .885), (.090, .895), (.030, .897), (.001, .897)], bk, 24, Matrix.Translation((x, y, 0))) for x in (-.19, .19) for y in (-.14, .13)]; [q.cyl((-.27 + .135 * i, -.31, .80), (-.27 + .135 * i, -.345, .80), .024, bk, 14) for i in range(5)]; q.obj("stoveparts", r, .003, 1); return r


def pot(k=1.0, col=(.45, .05, .035), lid=False):
    r = empty("pot"); q = Mesh(); m = flat("enamel%.2f" % col[0], col, .2, 0, Coat_Weight=.8); R = .125 * k; q.lathe([(.001, 0), (R * .94, 0), (R, .02), (R, .15 * k), (R + .010, .155 * k), (R - .012, .150 * k), (R - .014, .10 * k), (.001, .10 * k)], m, 32); [q.pipe([(s * R, -.03, .115 * k), (s * (R + .045), -.02, .12 * k), (s * (R + .045), .02, .12 * k), (s * R, .03, .115 * k)], .009, m, 8) for s in (-1, 1)]; q.obj("potbody", r); return r


def fridge(col=(.60, .56, .46)):
    r = empty("fridge"); q = Mesh(); m = paint(col, .22, .9); ch = diner.CH(); q.box((0, 0, .86), (.74, .64, 1.68), m); q.obj("fridgebody", r, .09, 5); q = Mesh(); q.box((0, -.325, .84), (.66, .03, 1.54), m); q.obj("fridgedoor", r, .015, 3); q = Mesh(); q.pipe([(-.26, -.35, 1.02), (-.26, -.40, 1.05), (-.26, -.40, 1.28), (-.26, -.35, 1.31)], .013, ch, 10); q.box((.0, -.345, 1.44), (.20, .010, .035), ch); q.obj("fridgeparts", r); return r


def counter(w=1.8, tone="green", top=(.52, .46, .36), sink=True, upper=True, h=.90):
    """kitchen cupboards with a worktop"""
    r = empty("counter"); q = Mesh(); m = paint(tone, .4, .3); k = max(1, round(w / .48)); q.box((0, .0, h / 2), (w, .56, h - .06), m); [q.box((-w / 2 + w * (i + .5) / k, -.288, h * .43), (w / k - .05, .02, h * .66), m) for i in range(k)]; [q.box((-w / 2 + w * (i + .5) / k, -.288, h * .86), (w / k - .05, .02, .11), m) for i in range(k)]; q.obj("counterbody", r, .008, 2); t = Mesh(); t.box((0, -.01, h - .02), (w + .03, .62, .045), city.stone("worktop", top, 1.6, .05, rough=(.12, .3))); t.obj("worktop", r, .010, 3); p = Mesh(); br = den.gold("pullbrass", (.8, .5, .17), .3); [p.ball((-w / 2 + w * (i + .5) / k + s * 0, -.312, z), (.016,) * 3, br, 12, 8) for i in range(k) for s, z in ((0, h * .86), (0, h * .68))]; p.obj("pulls", r)
    if sink:
        s = Mesh(); wh = flat("porcelain", (.72, .70, .64), .12, 0, Coat_Weight=1.0); s.box((0, -.02, h + .010), (.56, .42, .035), wh); s.box((0, -.02, h + .029), (.46, .32, .004), flat("sinkdark", (.22, .22, .21), .2)); s.obj("sink", r, .012, 3); f = Mesh(); ch = diner.CH(); f.pipe([(0, .20, h), (0, .20, h + .24), (0, .16, h + .30), (0, .06, h + .31), (0, .02, h + .27)], .013, ch, 12); [f.cyl((x, .20, h), (x, .20, h + .06), .018, ch, 12) for x in (-.09, .09)]; f.obj("tap", r)
    if upper:
        u = Mesh(); [u.box((-w / 2 + w * (i + .5) / k, .12, 1.86), (w / k - .02, .32, .66), m) for i in range(k) if not (sink and abs(-w / 2 + w * (i + .5) / k) < .40)]; [u.box((-w / 2 + w * (i + .5) / k, -.045, 1.86), (w / k - .09, .02, .56), m) for i in range(k) if not (sink and abs(-w / 2 + w * (i + .5) / k) < .40)]; u.obj("uppers", r, .008, 2)
    return r


def pendant(at, h=2.75, col="green", power=60, spot=True, k=1.0):
    """a lamp on a wire; at = where the bulb hangs"""
    r = empty("pendant", None, at); q = Mesh(); q.cyl((0, 0, .16 * k), (0, 0, h - at[2]), .005, flat("wire", (.02, .02, .02), .6), 6); q.lathe([(.030 * k, .19 * k), (.045 * k, .15 * k), (.20 * k, .02 * k), (.205 * k, .0)], paint(col, .3, .7), 36); q.obj("shadeout", r); q = Mesh(); q.lathe([(.198 * k, .002), (.044 * k, .140 * k)], glow("shadein", (1.0, .62, .30), 2.4), 36); o = q.obj("shadein", r); o.visible_shadow = False; b = Mesh(); b.ball((0, 0, .045 * k), (.032 * k,) * 3, glow("bulb", (1.0, .70, .40), 16), 16, 10); o = b.obj("bulb", r); o.visible_shadow = False
    if power:
        light("SPOT", (at[0], at[1], at[2] + .05), power, (1, .66, .36), .06, look=(at[0], at[1] + .01, 0), spot=118, blend=.7, name="lampcone")
    return r


def floor_lamp(at, col=(.62, .44, .22), power=22, h=1.62):
    r = empty("floorlamp", None, (at[0], at[1], 0)); q = Mesh(); br = flat("lampbrass", (.70, .42, .15), .3, 1.0); q.lathe([(.001, 0), (.15, 0), (.14, .02), (.016, .04), (.013, h - .22), (.001, h - .22)], br, 24); q.obj("foot", r); q = Mesh(); q.lathe([(.23, h - .30), (.15, h)], material("homeshade%.2f" % col[0], None, Base_Color=(*col, 1), Emission_Color=(1, .60, .26, 1), Emission_Strength=1.5, Roughness=.9), 36); o = q.obj("shade", r); o.visible_shadow = False; light("POINT", (at[0], at[1], h - .16), power, (1, .62, .32), .08, name="lamp"); return r


def table_lamp(at, power=12, col=(.10, .30, .22), k=1.0):
    r = empty("tablelamp", None, at); q = Mesh(); br = den.gold("tlbrass", (.80, .50, .18), .3); q.lathe([(.001, 0), (.075 * k, 0), (.070 * k, .015), (.018, .03), (.030, .12 * k), (.012, .20 * k), (.012, .27 * k)], br, 24); q.obj("tlfoot", r); q = Mesh(); q.lathe([(.135 * k, .22 * k), (.085 * k, .38 * k)], material("tlshade%.2f" % col[0], None, Base_Color=(*col, 1), Emission_Color=(1, .58, .24, 1), Emission_Strength=1.2, Roughness=.9), 32); o = q.obj("tlshade", r); o.visible_shadow = False; light("POINT", Vector(at) + Vector((0, 0, .30 * k)), power, (1, .60, .30), .05, name="lamp"); return r


def wall_clock(at, k=1.0, time=(10, 10), tone="walnut"):
    r = empty("wallclock", None, at); q = Mesh(); q.cyl((0, .0, 0), (0, -.045, 0), .17 * k, wood(tone), 40); q.cyl((0, -.045, 0), (0, -.050, 0), .145 * k, flat("clockface", (.80, .75, .62), .5), 40); bk = flat("clockink", (.02, .018, .02), .5)
    [q.box((math.sin(a) * .122 * k, -.052, math.cos(a) * .122 * k), (.008 * k, .003, .022 * k), bk, Matrix.Translation((math.sin(a) * .122 * k, 0, math.cos(a) * .122 * k)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((-math.sin(a) * .122 * k, 0, -math.cos(a) * .122 * k))) for a in [2 * math.pi * i / 12 for i in range(12)]]; q.obj("clockbody", r, .004, 2)
    h, m = time; hs = []
    for ang, L, w in (((h % 12 + m / 60) / 12, .075 * k, .013 * k), (m / 60, .112 * k, .008 * k)):
        e = empty("clockhand", r, (0, -.056, 0), (0, 2 * math.pi * ang, 0)); z = Mesh(); z.box((0, 0, L / 2 - .008), (w, .003, L), bk); z.obj("hand", e); hs.append(e)
    r["hands"] = 1; return r


def picture_frame(at, w=.36, h=.28, file=None, side="back", tone="walnut"):
    r = empty("wallpicture", None, at, (0, 0, {"back": 0, "left": math.pi / 2, "right": -math.pi / 2}[side])); q = Mesh(); m = wood(tone) if tone != "gold" else den.gold("framegold3", (.9, .55, .18), .32); [q.box(c, s, m) for c, s in (((0, -.018, h / 2), (w + .05, .036, .05)), ((0, -.018, -h / 2), (w + .05, .036, .05)), ((-w / 2, -.018, 0), (.05, .036, h)), ((w / 2, -.018, 0), (.05, .036, h)))]; q.obj("pframe", r, .008, 2)
    if file:
        yard.grid("ppic", lambda u, v: ((u - .5) * w, -.012, (v - .5) * h), 2, 2, yard.pic_mat(file), r)
    else:
        p = Mesh(); p.box((0, -.008, 0), (w, .006, h), flat("mount", (.72, .66, .54), .8)); p.ball((0, -.012, h * .12), (h * .14, .003, h * .16), flat("pface", (.40, .27, .18), .8), 14, 8); p.ball((0, -.012, -h * .18), (h * .25, .003, h * .18), flat("pbody", (.10, .09, .11), .8), 14, 8); p.obj("ppic", r)
    return r


def rug(at=(0, -.4), w=2.4, d=1.7, cols=((.10, .030, .026), (.30, .070, .050), (.42, .30, .17)), round_=False):
    r = empty("rug", None, (at[0], at[1], 0)); q = Mesh()
    for i, c in enumerate(cols):
        m = city.stone("rug%.2f%.2f" % tuple(c[:2]), c, 14, .4, rough=(.95, 1.0)); s = 1 - .13 * i
        q.lathe([(.001, .008 + .003 * i), (w / 2 * s, .008 + .003 * i), (w / 2 * s, 0)], m, 48) if round_ else q.box((0, 0, .006 + .003 * i), (w * s, d - w * (1 - s), .012), m)
    q.obj("rugbody", r, .003, 1); return r


def desk(w=1.2, d=.60, h=.76, tone="walnut", drawers=True):
    r = empty("desk"); q = Mesh(); m = wood(tone, 1.1, .28, 0); q.box((0, 0, h - .02), (w, d, .045), m); [q.box((s * (w / 2 - .19), .02, h / 2 - .02), (.36, d - .08, h - .05), m) for s in (-1, 1)]; q.box((0, d / 2 - .05, h * .62), (w - .4, .02, h * .5), m); [q.box((s * (w / 2 - .19), -d / 2 + .055, h * (.20 + .27 * i)), (.31, .02, h * .22), m) for s in (-1, 1) for i in range(3)]; q.obj("deskbody", r, .008, 2); p = Mesh(); [p.ball((s * (w / 2 - .19), -d / 2 + .030, h * (.20 + .27 * i)), (.014,) * 3, den.gold("pullbrass", (.8, .5, .17), .3), 10, 8) for s in (-1, 1) for i in range(3)]; p.obj("pulls", r); return r


def school_desk(tone="oak"):
    r = empty("schooldesk"); q = Mesh(); m = wood(tone, 1.2, .3, 0); ir = flat("castiron", (.03, .03, .034), .45, .5); q.box((0, -.10, .64), (.60, .42, .035), m); q.box((0, -.08, .57), (.54, .36, .10), m); q.box((0, .36, .38), (.44, .32, .03), m); q.box((0, .52, .62), (.44, .03, .34), m); q.obj("sdwood", r, .008, 2); q = Mesh(); [q.pipe([(s * .24, -.24, 0), (s * .24, -.10, .10), (s * .24, -.08, .56)], .014, ir, 8) for s in (-1, 1)]; [q.pipe([(s * .19, .50, 0), (s * .19, .36, .10), (s * .19, .36, .37)], .014, ir, 8) for s in (-1, 1)]; [q.cyl((s * .20, -.1, .10), (s * .20, .38, .10), .012, ir, 8) for s in (-1, 1)]; q.obj("sdiron", r); return r


def blackboard(at, w=1.9, h=1.0, words=(), size=.17):
    r = empty("blackboard", None, at); q = Mesh(); fr = wood("oak"); q.box((0, -.012, 0), (w, .024, h), city.stone("slate", (.026, .050, .038), 1.0, .04, rough=(.7, .9))); [q.box((0, -.022, s * h / 2), (w + .10, .045, .06), fr) for s in (-1, 1)]; [q.box((s * w / 2, -.022, 0), (.06, .045, h), fr) for s in (-1, 1)]; q.box((0, -.06, -h / 2 - .02), (w, .10, .02), fr); q.obj("board", r, .004, 2); ck = flat("chalk", (.80, .80, .74), .9, 0, Emission_Color=(.8, .8, .74, 1), Emission_Strength=.15)
    for i, s in enumerate(words):
        text(s, size, ck, .0015, r, (0, -.027, h / 2 - .10 - size * .9 - i * size * 1.28), font=town.F("CaveatBrush-Regular.ttf"), bevel=0)
    return r


def pew(w=1.8, tone="walnut"):
    r = empty("pew"); q = Mesh(); m = wood(tone, 1.0, .3, 0); q.box((0, 0, .43), (w, .40, .05), m); q.box((0, .21, .70), (w, .04, .55), m); [q.box((s * (w / 2 + .02), .04, .46), (.05, .50, .92), m) for s in (-1, 1)]; q.box((0, .20, .99), (w + .04, .09, .04), m); q.obj("pewbody", r, .010, 3); return r


def cinema_seat(col=(.40, .022, .024), number=None, down=True):
    """a folding velvet chair; down = its seat is down"""
    r = empty("cinemaseat"); q = Mesh(); v = city.stone("velvet%.2f" % col[0], col, 16.0, .25, rough=(.80, 1.0)); w = wood("dark", 1.0, .3, 2); q.box((0, .20, .72), (.50, .12, .66), v)
    q.box((0, -.04, .44), (.46, .46, .12), v) if down else q.box((0, .08, .62), (.46, .12, .44), v); q.obj("velvetparts", r, .040, 4); a = Mesh(); [a.box((s * .285, .02, .34), (.045, .42, .60), w) for s in (-1, 1)]; [a.box((s * .285, -.02, .655), (.075, .46, .04), w) for s in (-1, 1)]; a.box((0, .275, .76), (.52, .025, .66), w); a.obj("woodparts", r, .012, 3)
    if number is not None:
        text(str(number), .185, flat("seatgoldthread", (.95, .60, .18), .5, 0, Emission_Color=(1.0, .55, .16, 1), Emission_Strength=.10), .003, r, (0, .134, .885), (math.pi / 2, 0, 0), font=town.F("AlfaSlabOne-Regular.ttf"), bevel=.002)
        for y, rot, z in ((.292, math.pi, .92), (-.255, 0, .66)):
            b = Mesh(); X = 0 if rot else .285; b.cyl((X, y, z), (X, y + (.008 if rot else -.008), z), .042 if rot else .030, den.gold("seatbrass", (.95, .60, .20), .28), 24); b.obj("numplate", r); text(str(number), .055 if rot else .040, flat("numink", (.03, .015, .01), .5), .002, r, (X, y + (.010 if rot else -.010), z), (math.pi / 2, 0, rot), font=town.F("AlfaSlabOne-Regular.ttf"), bevel=0)
    return r


def curtain_wall(x0, x1, y, z1, z0=0.0, col=(.30, .016, .018), folds=.16, m=None):
    """a heavy curtain that hangs in folds"""
    q = Mesh(); m = m or city.stone("stagevelvet%.2f" % col[0], col, 12.0, .2, rough=(.75, 1.0)); n = max(24, int((x1 - x0) / .018)); q.loft([[(lerp(x0, x1, i / n), y + .055 * math.sin((lerp(x0, x1, i / n)) / folds * 2 * math.pi) + .02 * math.sin(lerp(x0, x1, i / n) * 9), z) for i in range(n + 1)] for z in (z1, (z0 + z1) / 2, z0)], m, False, False); return q.obj("stagecurtain")


def crates(at, deg=0, n=3, tone="pine"):
    r = empty("crates", None, (at[0], at[1], 0), (0, 0, math.radians(deg))); q = Mesh(); m = wood(tone, 1.4, .75, 0); d = wood("oak", 1.4, .75, 2)
    for i, (x, z, k) in enumerate(((0, 0, 1.0), (.62, 0, .85), (.10, .56, .80))[:n]):
        s = .54 * k; [q.box((x, 0, z + s * (j + .5) / 4), (s, s, s / 4 - .010), m) for j in range(4)]; [q.box((x + sx * (s / 2 - .02), sy * (s / 2 + .006), z + s / 2), (.055, .014, s), d) for sx in (-1, 1) for sy in (-1, 1)]
    q.obj("crate", r, .004, 1); return r


def barrel(tone="oak"):
    r = empty("barrel"); q = Mesh(); m = wood(tone, 1.2, .5, 2); q.lathe([(.001, .02), (.23, .02), (.25, .0), (.29, .25), (.30, .42), (.29, .60), (.25, .85), (.23, .83), (.001, .83)], m, 30); ir = flat("hoop", (.05, .045, .045), .4, .8); [q.lathe([(R + .004, z - .022), (R + .010, z), (R + .004, z + .022)], ir, 30) for R, z in ((.262, .10), (.292, .27), (.292, .58), (.262, .75))]; q.obj("barrelbody", r); return r


def workbench(w=1.9, tone="pine", tools=True):
    r = empty("workbench"); q = Mesh(); m = wood(tone, 1.3, .7, 0); q.box((0, 0, .82), (w, .62, .075), m); [q.box((x, y, .39), (.09, .09, .78), m) for x in (-w / 2 + .1, w / 2 - .1) for y in (-.22, .22)]; q.box((0, 0, .22), (w - .2, .5, .04), m); q.obj("benchbody", r, .008, 2)
    if tools:
        t = Mesh(); st = flat("steel", (.42, .43, .45), .3, .9); hd = paint("red", .4, .5); y = .56; t.box((0, y, 1.55), (w, .02, .80), wood("oak", 1.0, .6, 0))
        for i in range(6):
            x = -w / 2 + .20 + i * (w - .4) / 5; k = i % 3
            if k == 0:
                t.cyl((x, y - .03, 1.42), (x, y - .03, 1.68), .013, wood("oak"), 10); t.box((x, y - .035, 1.70), (.13, .035, .04), st)
            elif k == 1:
                t.pipe([(x, y - .03, 1.40), (x, y - .03, 1.66)], .012, st, 8); t.lathe([(.018, -.008), (.034, -.008), (.034, .008), (.018, .008)], st, 18, Matrix.Translation((x, y - .03, 1.69)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            else:
                t.cyl((x, y - .03, 1.60), (x, y - .03, 1.72), .020, hd, 12); t.cyl((x, y - .03, 1.60), (x, y - .03, 1.42), .006, st, 8)
        t.obj("tools", r, .002, 1)
    return r


def bench(w=1.5, tone="green", iron=True):
    """a park or platform bench"""
    r = empty("parkbench"); q = Mesh(); m = wood(tone, 1.2, .45, 0); [q.box((0, -.16 + .095 * i, .45), (w, .080, .035), m) for i in range(5)]; [q.box((0, .27 + .025 * i, .56 + .115 * i), (w, .030, .085), m) for i in range(4)]; q.obj("slats", r, .008, 2); q = Mesh(); ir = flat("castiron", (.03, .03, .034), .45, .5)
    for s in (-1, 1):
        x = s * (w / 2 - .14); q.pipe([(x, -.22, 0), (x, -.17, .22), (x, -.20, .43), (x, .22, .43), (x, .27, .52), (x, .36, .96)], .021, ir, 10); q.pipe([(x, .20, .43), (x, .22, .20), (x, .30, 0)], .021, ir, 10); q.pipe([(x, -.18, .43), (x, -.21, .62), (x, -.10, .66), (x, .26, .66)], .016, ir, 10)
    q.obj("benchiron", r); return r


def piano(tone="dark"):
    r = empty("piano"); q = Mesh(); m = wood(tone, .9, .12, 2); q.box((0, .16, .62), (1.44, .30, 1.24), m); q.box((0, -.10, .68), (1.44, .36, .10), m); [q.box((s * .68, -.10, .36), (.08, .34, .64), m) for s in (-1, 1)]; q.box((0, .14, 1.255), (1.50, .38, .03), m); q.obj("pianobody", r, .012, 3); k = Mesh(); iv, bk = flat("ivory", (.78, .74, .64), .2, 0, Coat_Weight=.6), flat("ebony", (.012, .012, .014), .15, 0, Coat_Weight=.6); [k.box((-.62 + i * .0355, -.17, .745), (.033, .17, .022), iv) for i in range(36)]; [k.box((-.602 + i * .0355, -.135, .765), (.018, .10, .022), bk) for i in range(35) if i % 7 not in (2, 6)]; k.obj("keys", r, .002, 1); return r


def tree_xmas(n, h=1.9, seed=1.0, lights=60):
    """a Christmas tree; its bulbs twinkle"""
    r = empty("xmastree"); q = Mesh(); gr = [flat("fir%d" % i, c, .85) for i, c in enumerate(((.018, .062, .026), (.026, .085, .034), (.012, .044, .022)))]; q.cyl((0, 0, 0), (0, 0, .25), .045, wood("dark"), 12)
    for j in range(9):
        v = j / 8; z = .22 + (h - .42) * v; R = (.62 * (1 - v) + .09) * h / 1.9; k = 22 + int(18 * (1 - v))
        for i in range(k):
            a = 2 * math.pi * (i + .5 * (j % 2)) / k + rnd(i, seed + j) * .2; u = R * (.86 + .22 * rnd(i, seed + j + 9)); q.cyl((.03 * math.cos(a), .03 * math.sin(a), z + .20 * h / 1.9), (u * math.cos(a), u * math.sin(a), z), .036, gr[(i + j) % 3], 5, .006, False)
    q.obj("fir", r); g = Mesh(); cs = [flat("bauble%d" % i, c, .12, .3, Coat_Weight=1.0) for i, c in enumerate(((.50, .015, .015), (.80, .50, .10), (.04, .12, .34)))]
    for i in range(26):
        v = (i + .5) / 26; a = i * 2.4; R = (.60 * (1 - v) + .07) * h / 1.9; g.ball((R * math.cos(a), R * math.sin(a), .24 + (h - .45) * v), (.034,) * 3, cs[i % 3], 14, 10)
    g.obj("baubles", r); s = Mesh(); gl = glow("treestar", (1.0, .72, .25), 6.0); p = [((.13 if i % 2 == 0 else .055) * math.sin(math.pi * i / 5), (.13 if i % 2 == 0 else .055) * math.cos(math.pi * i / 5)) for i in range(10)]; s.loft([[(x, y, h + .06 + z) for x, z in p] for y in (-.018, .018)], gl, True, True, False); o = s.obj("star", r); o.visible_shadow = False
    for c, col in enumerate(((1.0, .50, .16), (1.0, .10, .06), (.20, .50, 1.0))):
        m = Mesh(); gm = glow("fairy%d" % c, col, 9.0)
        for i in range(c, lights, 3):
            v = (i + .5) / lights; a = i * 2.05; R = (.63 * (1 - v) + .08) * h / 1.9; m.ball((R * math.cos(a), R * math.sin(a), .23 + (h - .42) * v), (.013,) * 3, gm, 8, 6)
        o = m.obj("fairylights%d" % c, r); o.visible_shadow = False
    return r


def plant(k=1.0, kind="leaf"):
    r = empty("plant"); q = Mesh(); q.lathe([(.001, 0), (.10 * k, 0), (.135 * k, .20 * k), (.145 * k, .20 * k), (.14 * k, .23 * k), (.12 * k, .22 * k), (.001, .20 * k)], paint((.36, .13, .07), .7), 26); gr = [flat("leafg%d" % i, c, .5, 0, Coat_Weight=.2) for i, c in enumerate(((.035, .11, .030), (.055, .16, .045)))]
    for i in range(15):
        a = i * 2.4; L = (.26 + .22 * rnd(i, 3)) * k; up = .5 + .5 * rnd(i, 4); p = [Vector((math.cos(a) * L * u * .8, math.sin(a) * L * u * .8, .20 * k + L * (u * 1.5 * up - .7 * u * u))) for u in [j / 6 for j in range(7)]]; sd = Vector((-math.sin(a), math.cos(a), 0)); q.loft([[tuple(c - sd * w), tuple(c + Vector((0, 0, .012))), tuple(c + sd * w)] for c, w in zip(p, [k * v for v in (.006, .022, .034, .036, .028, .015, .001)])], gr[i % 2], False, False)
    q.obj("plantbody", r); return r


def barber_chair(col="red"):
    r = empty("barberchair"); ch = diner.CH(); q = Mesh(); q.lathe([(.30, 0), (.29, .03), (.08, .05), (.07, .34), (.12, .38)], ch, 32); [q.pipe([(s * .31, .16, .46), (s * .31, -.16, .70), (s * .31, .14, .72)], .022, ch, 10) for s in (-1, 1)]; q.pipe([(-.16, -.26, .42), (-.16, -.50, .16), (.16, -.50, .16), (.16, -.26, .42)], .016, ch, 10); q.obj("barberiron", r); v = Mesh(); m = den.leather("barber%s" % col, TONE[col]); v.box((0, -.02, .48), (.54, .52, .14), m); v.box((0, .27, .86), (.50, .12, .66), m); v.box((0, .27, 1.28), (.26, .10, .18), m); v.obj("barberpads", r, .045, 4); return r


def mirror(at, w=.8, h=1.0, tone="oak", side="back"):
    r = empty("mirror", None, at, (0, 0, {"back": 0, "left": math.pi / 2, "right": -math.pi / 2}[side])); q = Mesh(); q.box((0, -.01, 0), (w, .02, h), flat("mirrorglass", (.55, .58, .58), .03, 1.0)); m = wood(tone); [q.box((0, -.02, s * h / 2), (w + .08, .045, .07), m) for s in (-1, 1)]; [q.box((s * w / 2, -.02, 0), (.07, .045, h), m) for s in (-1, 1)]; q.obj("mirrorbody", r, .006, 2); return r


def post(at, h=3.0, tone="white", r_=.085, cap=True):
    r = empty("post", None, (at[0], at[1], at[2] if len(at) > 2 else 0)); q = Mesh(); m = paint(tone, .5, .2); q.box((0, 0, h / 2), (r_ * 2, r_ * 2, h), m); [q.box((0, 0, z), (r_ * 2 + .07, r_ * 2 + .07, .08), m) for z in (.04, h - .04)] if cap else None; q.obj("postbody", r, .008, 2); return r


def rocking_chair(tone="oak"):
    r = chair(tone, .44, (.26, .05, .04)); q = Mesh(); m = wood(tone, 1.2, .32, 1); [q.pipe([(s * .20, -.42 + .86 * i / 12, .035 + .16 * (abs(i - 6) / 6) ** 2.2 - .02) for i in range(13)], .017, m, 10) for s in (-1, 1)]; [q.pipe([(s * .235, .20, .66), (s * .245, -.18, .66), (s * .20, -.18, .44)], .015, m, 10) for s in (-1, 1)]; q.obj("rockers", r); return r


def boxes_pile(at, seed=1.0, n=5, deg=0):
    """moving cartons, one on the other"""
    r = empty("cartons", None, (at[0], at[1], 0), (0, 0, math.radians(deg))); m = city.stone("cardboard", (.40, .26, .14), 3.0, .10, rough=(.85, 1.0)); tp = flat("tape", (.55, .40, .20), .35); x, z = 0.0, 0.0
    for i in range(n):
        w, d, h = .40 + .16 * rnd(i, seed), .36 + .08 * rnd(i, seed + 1), .28 + .12 * rnd(i, seed + 2)
        if z > .75:
            x += .52; z = 0.0
        q = Mesh(); q.box((0, 0, h / 2), (w, d, h), m); q.box((0, 0, h / 2), (.055, d + .004, h + .004), tp); o = q.obj("carton", r, .006, 2); o.location = (x + .05 * (rnd(i, seed + 3) - .5), .04 * (rnd(i, seed + 4) - .5), z); o.rotation_euler = (0, 0, .30 * (rnd(i, seed + 5) - .5)); z += h
    return r
