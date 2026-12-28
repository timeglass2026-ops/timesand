"""film3d.things: everything a person can hold, give away or put down.

make(kind, **options) -> Thing(o, gap, off, two, size, sound)
o = the object (origin at its bottom unless said otherwise, front to -y), gap = half the distance of two hands, two = held with both hands,
off = from the hand to the origin when one hand carries it, size = (half width, half depth, height) for the camera and the checks."""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

import city
import den
import home
import lake
import props
import yard
from base import *

PICS = yard.PICS


class Thing:
    def __init__(self, o, gap=.12, off=(0, 0, 0), two=True, size=(.12, .08, .2), sound="paper", flat_=False, extra=None):
        self.o, self.gap, self.off, self.two, self.size, self.sound, self.flat, self.extra = o, gap, Vector(off), two, size, sound, flat_, extra or {}


def plate(name, file, w, h, back=None, thick=.006, col=(.80, .74, .60), parent=None, bend=.0):
    """a flat piece with a picture on its front (-y) and perhaps another one on its back; origin in its middle"""
    r = empty(name, parent); q = Mesh(); q.box((0, 0, 0), (w, thick, h), flat("edge%.2f" % col[0], col, .8)); q.obj(name + "body", r, min(.004, thick * .4), 2)
    for s, f in ((-1, file), (1, back)):
        if f:
            g = yard.grid(name + "face", lambda u, v: ((u - .5) * (w - .004) * -s, s * (thick / 2 + .0012), (v - .5) * (h - .004)), 2, 2, yard.pic_mat(f), r)
    return r


def _paper(kind, pic=None, back=None, k=1.0, **o):
    w = dict(note=.20, letter=.27, card=.23, ticket=.21, bill=.27, list=.24, photo=.25, calendar=.27, sign=.46).get(kind, .22) * k; h = w * .633; return Thing(plate(kind, pic or "later.jpg", w, h, back, .0045 if kind != "sign" else .022), w / 2 + .012, (0, 0, h * .42), True, (w / 2, .01, h / 2), "paper", True)


def _frame(pic="later.jpg", k=1.0, col=None, **o):
    w, h = .30 * k, .19 * k; r = plate("photoframe", pic, w, h, None, .012); q = Mesh(); g = den.gold("framegold2", (.95, .60, .20), .30) if col is None else city.wood("framewood", col, 1.0, .3); [q.box(c, s, g) for c, s in (((0, -.004, h / 2 + .012), (w + .062, .024, .032)), ((0, -.004, -h / 2 - .012), (w + .062, .024, .032)), ((w / 2 + .012, -.004, 0), (.032, .024, h + .03)), ((-w / 2 - .012, -.004, 0), (.032, .024, h + .03)))]; q.obj("frame", r, .006, 2); return Thing(r, w / 2 + .035, (0, 0, h * .4), True, (w / 2 + .03, .02, h / 2 + .03), "wood", True)


def _jar(pic="dad.jpg", full=1.0, k=1.0, old=False, **o):
    r, lid = yard.jar(None, full, True, k, old); return Thing(r, .118 * k, (0, 0, -.12), True, (.09 * k, .09 * k, .25 * k), "glass", extra=dict(lid=lid))


def _box(kind="gift", k=1.0, col=(.46, .030, .030), ribbon=(.95, .62, .20), pic=None, **o):
    r = empty(kind); q = Mesh(); W, D, H = (.27 * k, .20 * k, .17 * k) if kind != "shoebox" else (.33 * k, .19 * k, .12 * k); m = flat("boxcol%.3f%.3f" % col[:2], col, .5) if kind != "cardboard" else city.stone("cardboard", (.40, .26, .14), 2.0, .05); q.box((0, 0, H / 2), (W, D, H), m); q.obj("box", r, .005, 2); l = empty("lid", r, (0, 0, H)); q = Mesh(); q.box((0, 0, .004), (W + .012, D + .012, .034 if kind != "cardboard" else .006), m); rb = flat("ribbon%.2f" % ribbon[0], ribbon, .35, 0, Coat_Weight=.4)
    if kind == "gift":
        q.box((0, 0, .008), (.036, D + .016, .036), rb); q.box((0, 0, .008), (W + .016, .036, .036), rb); b = Mesh(); [b.box((0, s * (D / 2 + .001), H / 2), (.036, .004, H), rb) for s in (-1, 1)]; [b.box((s * (W / 2 + .001), 0, H / 2), (.004, .036, H), rb) for s in (-1, 1)]; b.obj("bands", r)
        for s in (-1, 1):
            q.pipe([Vector((s * x, 0, .030 + z)) for x, z in ((0, 0), (.045, .045), (.085, .050), (.090, .020), (.045, .006), (0, 0))], .011, rb, 8)
        q.ball((0, 0, .034), (.018, .018, .016), rb, 12, 8)
    q.obj("lidmesh", l, .004, 2)
    if pic:
        g = yard.grid("boxlabel", lambda u, v: ((u - .5) * W * .8, -D / 2 - .0015, H * .5 + (v - .5) * W * .8 * .633 * .8), 2, 2, yard.pic_mat(pic), r)
    return Thing(r, W / 2 + .018, (0, 0, -H - .03), True, (W / 2, D / 2, H + .06), "wood", extra=dict(lid=l))


def _book(k=1.0, col=(.20, .035, .030), pic=None, **o):
    r = empty("book"); q = Mesh(); w, h, d = .20 * k, .27 * k, .045 * k; lb = flat("bookcover%.3f" % col[0], col, .45, 0, Coat_Weight=.3); q.box((0, 0, 0), (w, d, h), lb); q.obj("cover", r, .006, 2); q = Mesh(); q.box((.006 * k, 0, 0), (w - .006, d - .012, h + .001 - .014), props.paper_mat("bookpages", (.80, .74, .60))); q.obj("pages", r); g = Mesh(); gm = den.gold("bookgold"); [g.box((0, -d / 2 - .001, z), (w * .72, .002, .006), gm) for z in (h * .38, -h * .38)]; g.obj("lines", r)
    if pic:
        yard.grid("booktitle", lambda u, v: ((u - .5) * w * .82, -d / 2 - .002, (v - .5) * w * .82 * .633), 2, 2, yard.pic_mat(pic), r)
    return Thing(r, w / 2 + .02, (0, 0, .10), True, (w / 2, d / 2, h / 2), "paper", True)


def _ball(k=1.0, **o):
    return Thing(yard.ball(.115 * k), .118 * k, (0, 0, -.10), True, (.115 * k, .115 * k, .115 * k), "thud", extra=dict(centre=True))


def _baseball(**o):
    r = empty("baseball"); q = Mesh(); q.ball((0, 0, 0), (.040, .040, .040), flat("balleather", (.80, .76, .66), .6), 24, 16); rd = flat("stitch", (.55, .04, .04), .6)
    for s in (-1, 1):
        q.pipe([Vector((s * .020 + s * .013 * math.cos(2 * a), .0365 * math.cos(a), .0365 * math.sin(a))) for a in [2 * math.pi * i / 24 for i in range(25)]], .0022, rd, 5)
    q.obj("ball", r, ink=.005); return Thing(r, .045, (0, 0, -.045), False, (.04, .04, .04), "thud", extra=dict(centre=True))


def _glove(col=(.26, .11, .045), **o):
    r = empty("glove"); q = Mesh(); m = den.leather("gloveleather", col); q.ball((0, 0, .02), (.115, .055, .120), m, 26, 16); [q.ball((x, -.004, .13 + .012 * (1 - abs(i - 1.5))), (.030, .036, .070), m, 14, 10) for i, x in enumerate((-.072, -.024, .024, .072))]; q.ball((.115, -.02, .04), (.034, .036, .072), m, 14, 10); q.obj("glove", r, ink=.006); return Thing(r, .12, (0, 0, .0), False, (.12, .06, .15), "thud", extra=dict(centre=True))


def _cup(col=(.80, .76, .68), steam=True, **o):
    r = empty("cup"); q = Mesh(); m = flat("mug%.2f%.2f" % col[:2], col, .22, 0, Coat_Weight=.7); q.lathe([(.001, .004), (.040, .004), (.046, .012), (.048, .100), (.044, .100), (.042, .016), (.001, .014)], m, 32); q.pipe([Vector((.046 + .034 * math.sin(math.pi * i / 8), 0, .082 - .060 * i / 8)) for i in range(9)], .007, m, 8); q.obj("mug", r, ink=.004); q = Mesh(); q.lathe([(.001, .086), (.0435, .086)], flat("coffee", (.030, .012, .005), .08), 24); q.obj("coffee", r); return Thing(r, .055, (0, -.02, -.055), False, (.05, .05, .10), "clink")


def _phone(on=True, **o):
    """a phone of today: the cold light on a face"""
    r = empty("phone"); q = Mesh(); q.box((0, 0, 0), (.082, .010, .165), flat("phonebody", (.012, .012, .015), .2, .5)); q.obj("phone", r, .008, 3); q = Mesh(); q.box((0, -.0058, 0), (.074, .001, .152), glow("phonescreen", (.42, .66, 1.0), 4.0 if on else .02)); q.obj("screen", r); return Thing(r, .05, (0, -.012, .02), False, (.05, .01, .08), "click", True)


def _dial(**o):
    r = empty("dialphone"); blk = flat("bakelite", (.010, .010, .012), .14, 0, Coat_Weight=1.0); q = Mesh(); q.box((0, 0, .045), (.20, .19, .09), blk, None, .62); br = den.gold("dialbrass"); q.cyl((0, -.072, .058), (0, -.052, .096), .060, blk, 28); q.cyl((0, -.079, .062), (0, -.074, .071), .052, br, 28); [q.box((s * .045, .01, .105), (.02, .05, .04), blk) for s in (-1, 1)]; q.obj("phone", r, .010, 3); return Thing(r, .11, (0, 0, -.05), True, (.10, .10, .13), "bell")


def _handset(**o):
    r = empty("handset"); blk = flat("bakelite", (.010, .010, .012), .14, 0, Coat_Weight=1.0); q = Mesh(); q.pipe([(0, .030 - .040 * math.sin(math.pi * i / 10), -.085 + .17 * i / 10) for i in range(11)], .0125, blk, 12); [q.cyl((0, .022, z), (0, .055, z), .029, blk, 20) for z in (-.085, .085)]; q.obj("handset", r); return Thing(r, .02, (.035, -.01, 0), False, (.03, .03, .1), "click", extra=dict(centre=True, spin=1.75))


def _key(pic=None, k=2.2, **o):
    r = empty("keyroot"); x = props.key(r, None, k); return Thing(r, .03, (0, -.035, -.02), False, (.03 * k, .01, .05 * k), "keys", True)


def _watch(k=1.0, **o):
    """a pocket watch on its chain; the hands move"""
    r = empty("watch"); g = den.gold("watchgold", (1.0, .60, .18), .20); q = Mesh(); R = .060 * k; F_ = Matrix.Rotation(math.pi / 2, 4, "X"); q.lathe([(.001, -.012), (R * .8, -.012), (R, -.004), (R, .006), (R * .93, .011), (R * .90, .006)], g, 48, F_); q.lathe([(.001, .0062), (R * .91, .0062)], flat("watchface", (.86, .82, .70), .4), 48, F_); q.lathe([(R * .16, 0), (R * .16, .02)], g, 16, Matrix.Translation((0, 0, R)))
    q.pipe([Vector((R * .20 * math.cos(a), 0, R * 1.42 + R * .20 * math.sin(a))) for a in [2 * math.pi * i / 16 for i in range(17)]], .0035 * k, g, 8); bk = flat("watchink", (.02, .018, .02), .5); [q.box((R * .76 * math.sin(a), -.0066, R * .76 * math.cos(a)), (.0045 * k, .001, .012 * k), bk, Matrix.Translation((R * .76 * math.sin(a), -.0066, R * .76 * math.cos(a))) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((-R * .76 * math.sin(a), .0066, -R * .76 * math.cos(a)))) for a in [math.pi * i / 6 for i in range(12)]]; q.obj("watchbody", r, ink=.004); hs = []
    for L, w in ((R * .48, .006 * k), (R * .70, .004 * k)):
        h = empty("watchhand", r, (0, -.0078, 0)); q = Mesh(); q.box((0, 0, L / 2), (w, .0012, L), bk); q.obj("h", h); hs.append(h)
    return Thing(r, .05, (0, -.03, .035), False, (R, .02, R * 1.6), "tick", True, extra=dict(hands=hs))


def _flowers(kind="roses", k=1.0, **o):
    r = empty("flowers"); q = Mesh(); gr = flat("stem", (.045, .12, .035), .7); cols = dict(roses=((.55, .015, .025), (.42, .010, .02)), wild=((.75, .52, .05), (.70, .66, .58), (.36, .14, .48)), white=((.82, .78, .70), (.78, .72, .60)))[kind]
    for i in range(15):
        a, d = i * 2.4, .080 * (i / 15) ** .5 * k; x, y = d * math.cos(a), d * math.sin(a); z = (.30 + .03 * math.sin(i * 1.7) - d * .5) * k; q.pipe([Vector((x * .15, y * .15, 0)), Vector((x * .4, y * .4, z * .55)), Vector((x, y, z))], .0045 * k, gr, 6); m = flat("petal%s%d" % (kind, i % len(cols)), cols[i % len(cols)], .55, 0, Sheen_Weight=.5); q.ball((x, y, z + .012 * k), (.026 * k, .026 * k, .022 * k), m, 12, 8); [q.ball((x + .017 * k * math.cos(b), y + .017 * k * math.sin(b), z + .006 * k), (.017 * k, .017 * k, .018 * k), m, 8, 6) for b in (0, 2.1, 4.2)]
    q.lathe([(.020 * k, 0), (.034 * k, .10 * k), (.098 * k, .255 * k)], props.paper_mat("wrap", (.72, .62, .46)), 20); q.obj("bouquet", r, ink=.003); return Thing(r, .05, (0, -.02, -.12), False, (.10 * k, .10 * k, .34 * k), "leaves")


def _suitcase(col=(.20, .085, .035), k=1.0, **o):
    r = empty("suitcase"); q = Mesh(); m = den.leather("case%.2f" % col[0], col); br = den.gold("casebrass"); W, D, H = .46 * k, .17 * k, .32 * k; q.box((0, 0, H / 2), (W, D, H), m); q.obj("case", r, .022, 3, ink=.006); q = Mesh(); [q.box((s * W * .30, 0, H / 2), (.034, D + .008, H + .008), flat("strap", (.08, .032, .014), .5)) for s in (-1, 1)]; [q.box((s * (W / 2 - .02), t * (D / 2 - .012), z), (.052, .036, .052), br) for s in (-1, 1) for t in (-1, 1) for z in (.022, H - .022)]; q.pipe([Vector((x, 0, H + z)) for x, z in ((-.075, 0), (-.065, .038), (.065, .038), (.075, 0))], .010, flat("strap", (.08, .032, .014), .5), 8); q.obj("fittings", r, .004, 2); return Thing(r, .10, (0, 0, -H - .055), False, (W / 2, D / 2, H + .05), "thud")


def _hat(kind="cap", **o):
    if kind == "straw":
        return Thing(lake.straw_hat(), .20, (0, 0, .0), True, (.24, .24, .16), "leaves")
    return Thing(lake.flat_cap(), .19, (0, 0, .0), True, (.20, .22, .13), "leaves")


def _cake(candles=5, words=None, **o):
    r = empty("cake"); q = Mesh(); cr = flat("cream", (.84, .76, .64), .5, 0, Subsurface_Weight=.2); pk = flat("icing", (.62, .10, .10), .4); q.lathe([(.001, .012), (.150, .012), (.155, .02), (.155, .115), (.146, .128), (.001, .128)], cr, 44); [q.ball((.140 * math.cos(a), .140 * math.sin(a), .130), (.017, .017, .015), pk, 10, 8) for a in [2 * math.pi * i / 18 for i in range(18)]]; q.lathe([(.001, 0), (.19, 0), (.20, .012), (.001, .012)], flat("cakeplate", (.75, .72, .68), .2), 40); q.obj("cake", r, ink=.004); fl = []
    for i in range(candles):
        a = 2 * math.pi * i / max(1, candles) + .4; x, y = (.080 * math.cos(a), .080 * math.sin(a)) if candles > 1 else (0, 0); q = Mesh(); q.cyl((x, y, .128), (x, y, .200), .0062, flat("candle%d" % (i % 3), ((.70, .12, .12), (.12, .30, .52), (.80, .60, .12))[i % 3], .5), 10); q.obj("candle", r); f = Mesh(); f.lathe([(.001, 0), (.0085, .012), (.0045, .032), (.0005, .042)], glow("candleflame", (1, .56, .16), 22), 12); c = f.obj("cakeflame", r); c.location = (x, y, .202); c.visible_shadow = False; fl.append(c)
    return Thing(r, .20, (0, 0, -.01), True, (.20, .20, .25), "clink", extra=dict(flames=fl))


def _bear(col=(.36, .185, .080), k=1.0, **o):
    r = empty("bear"); q = Mesh(); m = city.stone("teddy", col, 9.0, .6, rough=(.9, 1.0)); lt = flat("teddylight", (.62, .44, .26), .9); b = lambda c, s, mm=m: q.ball([v * k for v in c], [v * k for v in s], mm, 20, 14); b((0, 0, .105), (.075, .062, .085)); b((0, -.004, .235), (.066, .060, .060)); b((0, -.055, .222), (.030, .024, .024), lt); [b((s * .050, .002, .287), (.024, .014, .024)) for s in (-1, 1)]; [b((s * .088, -.018, .130), (.030, .030, .055)) for s in (-1, 1)]; [b((s * .052, -.062, .035), (.034, .058, .034)) for s in (-1, 1)]; [b((s * .052, -.116, .038), (.026, .008, .026), lt) for s in (-1, 1)]; q.obj("bear", r, ink=.005)
    e = Mesh(); bk = flat("beareye", (.01, .008, .008), .1); [e.ball((s * .024 * k, -.056 * k, .250 * k), (.0075 * k,) * 3, bk, 10, 8) for s in (-1, 1)]; e.ball((0, -.079 * k, .230 * k), (.010 * k, .007 * k, .007 * k), bk, 10, 8); e.obj("eyes", r); return Thing(r, .085 * k, (0, -.03, -.13), True, (.09 * k, .09 * k, .30 * k), "leaves")


def _radio(**o):
    r = empty("radio"); wd = city.wood("radiowood", (.17, .070, .028), 1.4, .25); q = Mesh(); q.box((0, 0, .13), (.40, .18, .26), wd); q.obj("case", r, .035, 4, ink=.005); q = Mesh(); q.box((-.07, -.092, .14), (.20, .006, .17), city.stone("grille", (.42, .30, .16), 14.0, .3)); q.box((.115, -.092, .18), (.10, .006, .09), glow("dialglow", (1.0, .62, .22), 2.6)); g = den.gold("radioknob"); [q.cyl((.085 + .06 * i, -.092, .075), (.085 + .06 * i, -.118, .075), .017, g, 18) for i in (0, 1)]; q.obj("front", r, .003); return Thing(r, .21, (0, 0, -.12), True, (.20, .09, .26), "radio")


def _recorder(**o):
    """a small tape recorder; its reels turn"""
    r = empty("recorder"); q = Mesh(); q.box((0, 0, .035), (.30, .22, .07), flat("tapebody", (.11, .10, .10), .35, .3)); q.obj("body", r, .010, 3, ink=.004); rl = []
    for s in (-1, 1):
        h = empty("reel", r, (s * .072, .025, .074)); q = Mesh(); q.lathe([(.001, 0), (.056, 0), (.056, .006), (.001, .006)], flat("tape", (.06, .030, .020), .3), 30); [q.box((.026 * math.cos(a), .026 * math.sin(a), .008), (.040, .010, .004), flat("reelmetal", (.62, .60, .56), .25, 1.0), Matrix.Translation((.026 * math.cos(a), .026 * math.sin(a), .008)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((-.026 * math.cos(a), -.026 * math.sin(a), -.008))) for a in (0, 2.09, 4.19)]; q.obj("reelmesh", h); rl.append(h)
    q = Mesh(); [q.box((-.09 + i * .045, -.082, .076), (.036, .028, .014), flat("tapekey%d" % (i == 4), (.50, .04, .03) if i == 4 else (.60, .58, .52), .4)) for i in range(5)]; q.obj("keys", r, .003); return Thing(r, .16, (0, 0, -.04), True, (.15, .11, .09), "click", extra=dict(reels=rl))


def _umbrella(col=(.36, .020, .025), **o):
    r = empty("umbrella"); q = Mesh(); m = flat("umbrella%.2f" % col[0], col, .5, 0, Sheen_Weight=.3); n = 8; rings = []
    for j in range(7):
        u = j / 6; R = .56 * math.sin(u * 1.35) / math.sin(1.35); z = .86 - .26 * (1 - math.cos(u * 1.35)) / (1 - math.cos(1.35)); rings.append([((R - .035 * u ** 3 * (.5 - .5 * math.cos(n * a))) * math.cos(a), (R - .035 * u ** 3 * (.5 - .5 * math.cos(n * a))) * math.sin(a), z - .02 * u * (.5 - .5 * math.cos(n * a))) for a in [2 * math.pi * i / 48 for i in range(48)]])
    q.loft(rings, m, True, False); o_ = q.obj("canopy", r); s = o_.modifiers.new("t", "SOLIDIFY"); s.thickness = .006; q = Mesh(); q.cyl((0, 0, -.02), (0, 0, .92), .008, flat("umbstick", (.10, .045, .02), .4), 10); q.pipe([Vector((0, y, z)) for y, z in ((0, -.02), (0, -.06), (-.02, -.085), (-.045, -.075), (-.05, -.05))], .010, flat("umbstick", (.10, .045, .02), .4), 8); q.obj("stick", r); return Thing(r, .02, (0, 0, -.02), False, (.3, .3, .9), "leaves", extra=dict(up=True))


def _medal(**o):
    r = empty("medal"); q = Mesh(); g = den.gold("medalgold", (1.0, .60, .18), .22); F_ = Matrix.Rotation(math.pi / 2, 4, "X"); q.lathe([(.001, 0), (.040, 0), (.043, .004), (.040, .009), (.001, .009)], g, 40, F_); pts = [((.030 if i % 2 == 0 else .013) * math.sin(math.pi * i / 5), -.011, (.030 if i % 2 == 0 else .013) * math.cos(math.pi * i / 5)) for i in range(10)]; q.add([(0, -.014, 0)] + pts, [(0, i + 1, (i + 1) % 10 + 1) for i in range(10)], g); [q.box((x, 0, .085), (.017, .004, .090), flat("medalband%d" % i, c, .7)) for i, (x, c) in enumerate(((-.017, (.45, .02, .03)), (0, (.80, .76, .68)), (.017, (.03, .06, .26))))]; q.obj("medal", r, ink=.003); return Thing(r, .03, (0, -.03, .02), False, (.045, .01, .13), "clink", True)


def _tool(kind="wrench", **o):
    r = empty(kind); q = Mesh(); st = flat("steel", (.42, .42, .44), .28, 1.0); wd = city.wood("toolwood", (.32, .16, .06), 2.0, .4, 2)
    if kind == "wrench":
        q.box((0, 0, .11), (.026, .010, .20), st); q.lathe([(.013, -.007), (.030, -.007), (.030, .007), (.013, .007)], st, 20, Matrix.Translation((0, 0, .0)) @ Matrix.Rotation(math.pi / 2, 4, "X")); [q.box((s * .022, 0, .235), (.018, .014, .050), st) for s in (-1, 1)]; q.box((0, 0, .213), (.058, .013, .020), st)
    elif kind == "hammer":
        q.cyl((0, 0, 0), (0, 0, .28), .013, wd, 12); q.box((0, 0, .285), (.115, .032, .034), st)
    else:                                                                      # a brush
        q.cyl((0, 0, 0), (0, 0, .14), .010, wd, 12); q.box((0, 0, .155), (.044, .016, .030), st); q.box((0, 0, .195), (.042, .012, .052), flat("bristle", (.62, .06, .05), .9))
    q.obj(kind, r, .003, 2, ink=.003); return Thing(r, .03, (0, 0, -.06), False, (.05, .02, .28), "metal")


def _money(n=6, **o):
    import film as F
    return Thing(F.fan(n), .06, (0, -.02, .02), False, (.12, .02, .12), "paper", True)


def _twenty(**o):
    r = empty("twentyroot"); b = home.twenty(r); b.rotation_euler = (math.pi / 2, 0, 0); return Thing(r, .07, (0, -.03, .03), False, (.08, .01, .04), "paper", True)


def _whisky(**o):
    return Thing(den.tumbler(), .05, (0, -.03, -.055), False, (.05, .05, .09), "clink")


def _plane(k=1.0, col=(.50, .035, .030), **o):
    """a toy aeroplane of tin"""
    r = empty("plane"); q = Mesh(); m = flat("planered", col, .3, 0, Coat_Weight=.6); y = flat("planecream", (.80, .70, .50), .4); q.loft([[(x * k, .032 * w * math.cos(a) * k, (.036 * w * math.sin(a) + z) * k) for a in [2 * math.pi * i / 16 for i in range(16)]] for x, w, z in ((-.17, .25, .02), (-.08, .75, .005), (.02, 1.0, 0), (.10, .95, 0), (.14, .6, 0))], m); [q.box((.045 * k, 0, z * k), (.075 * k, .40 * k, .008 * k), y) for z in (-.022, .062)]; [q.cyl((.045 * k, s * .14 * k, -.02 * k), (.045 * k, s * .14 * k, .06 * k), .004 * k, m, 6) for s in (-1, 1)]; q.box((-.15 * k, 0, .022 * k), (.045 * k, .13 * k, .006 * k), y); q.box((-.155 * k, 0, .050 * k), (.045 * k, .006 * k, .060 * k), m); q.obj("plane", r, .002, 1, ink=.003); p = empty("propeller", r, (.150 * k, 0, 0)); q = Mesh(); q.box((0, 0, 0), (.006 * k, .020 * k, .15 * k), y); q.obj("blade", p); return Thing(r, .08, (0, 0, -.02), False, (.17 * k, .2 * k, .08 * k), "click", extra=dict(centre=True, prop=p))


def _lantern(power=16, **o):
    r = yard.barn_lamp(1.1, power); return Thing(r, .05, (0, 0, -.34), False, (.10, .10, .34), "clink")


def _baby(col=(.62, .70, .76), **o):
    r = empty("baby"); q = Mesh(); w = city.stone("blanket%.2f" % col[0], col, 3.0, .12, rough=(.9, 1.0)); q.loft([[(x, .082 * k_ * math.cos(a), .082 * k_ * math.sin(a)) for a in [2 * math.pi * i / 22 for i in range(22)]] for x, k_ in ((-.17, .30), (-.13, .75), (-.03, 1.0), (.07, 1.02), (.12, .95), (.15, .92))], w); q.obj("wrap", r, ink=.005); q = Mesh(); sk = MATS.get("skin") or flat("skin2", (.90, .85, .78), .48); q.ball((.155, -.022, .012), (.068, .066, .072), sk, 24, 16); q.obj("babyhead", r, ink=.005); e = Mesh(); bk = flat("babylid", (.05, .03, .03), .5); [e.pipe([Vector((.155 + s * .026 + d, -.086 + abs(d) * .3, .022 - .006 * (1 - (d / .011) ** 2))) for d in (-.011, -.005, 0, .005, .011)], .0022, bk, 6) for s in (-1, 1)]; e.obj("lids", r); return Thing(r, .10, (0, 0, -.02), True, (.20, .09, .09), "leaves", extra=dict(centre=True))


def _plate(food="dinner", **o):
    """a plate of food that still steams"""
    r = empty("plate"); q = Mesh(); q.lathe([(.001, .010), (.075, .010), (.125, .022), (.128, .026), (.122, .026), (.074, .015), (.001, .015)], flat("china", (.82, .79, .72), .15, 0, Coat_Weight=.8), 44); q.lathe([(.108, .0235), (.114, .0250)], flat("chinaline", (.40, .05, .05), .3), 44)
    if food == "dinner":
        q.ball((-.022, .010, .030), (.052, .040, .020), city.stone("meat", (.20, .075, .030), 9.0, .4, rough=(.35, .6)), 20, 12); [q.ball((.050 + .014 * math.cos(i * 1.9), -.012 + .016 * math.sin(i * 1.9), .028 + .006 * (i % 3)), (.0085,) * 3, flat("peas", (.10, .24, .035), .4), 10, 8) for i in range(12)]; q.ball((.022, .052, .032), (.040, .028, .020), flat("mash", (.74, .62, .36), .7), 16, 10)
    elif food == "pie":
        q.box((0, 0, .040), (.11, .085, .045), city.stone("crust", (.46, .24, .085), 7.0, .4)); q.box((0, -.044, .036), (.10, .004, .024), flat("cherry", (.42, .018, .022), .25, 0, Coat_Weight=.6))
    q.obj("plate", r, ink=.003); return Thing(r, .13, (0, 0, .0), True, (.13, .13, .06), "clink")


def _popcorn(**o):
    r = empty("popcorn"); q = Mesh()
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12; q.loft([[((.055 + .025 * u) * math.cos(a), (.055 + .025 * u) * math.sin(a), .20 * u) for a in (a0, (a0 + a1) / 2, a1)] for u in (0, 1)], flat("popstripe%d" % (i % 2), ((.60, .025, .03), (.84, .80, .72))[i % 2], .6), False, False)
    q.cyl((0, 0, 0), (0, 0, .004), .055, flat("popstripe1", (.84, .80, .72), .6), 24); m = flat("popcorn", (.88, .74, .42), .8); [q.ball((.062 * (rnd(i, 1) ** .5) * math.cos(i * 2.4), .062 * (rnd(i, 1) ** .5) * math.sin(i * 2.4), .198 + .030 * rnd(i, 2)), (.017, .015, .014), m, 8, 6) for i in range(40)]; q.obj("popcorn", r, ink=.003); return Thing(r, .085, (0, 0, -.10), True, (.085, .085, .24), "leaves")


def _ring(k=1.6, **o):
    """a ring in its open box"""
    r = empty("ringbox"); q = Mesh(); v = flat("ringvelvet", (.10, .012, .030), .85, 0, Sheen_Weight=.6); g = den.gold("ringgold", (1.0, .60, .18), .18); q.box((0, 0, .018 * k), (.060 * k, .055 * k, .036 * k), v); q.box((0, .030 * k, .062 * k), (.060 * k, .016 * k, .055 * k), v); q.obj("ringbox", r, .006, 3, ink=.003); q = Mesh(); R = .0125 * k; q.pipe([Vector((R * math.cos(a), 0, .050 * k + R * math.sin(a))) for a in [2 * math.pi * i / 24 for i in range(25)]], .0022 * k, g, 8)
    q.lathe([(.001, -.006 * k), (.006 * k, .0), (.0045 * k, .003 * k), (.001, .003 * k)], glow("diamond", (.86, .93, 1.0), 2.6), 8, Matrix.Translation((0, 0, .069 * k))); q.obj("ring", r); return Thing(r, .045 * k, (0, -.01, -.02), False, (.03 * k, .03 * k, .09 * k), "coin")


def _bat(**o):
    r = empty("bat"); q = Mesh(); q.lathe([(.001, 0), (.024, .002), (.024, .012), (.014, .022), (.013, .22), (.020, .42), (.032, .60), (.034, .74), (.026, .80), (.001, .815)], city.wood("batwood", (.40, .21, .085), 1.6, .3, 2), 24); q.obj("bat", r, ink=.004); return Thing(r, .05, (0, -.02, -.10), False, (.04, .04, .82), "wood")


def _cane(**o):
    r = empty("caneroot"); before = set(bpy.data.objects); den.cane((0, 0, 0)); [setattr(x, "parent", r) for x in set(bpy.data.objects) - before if x.parent is None and x is not r]; return Thing(r, .05, (0, -.01, -.86), False, (.06, .06, .9), "wood")


def _guitar(**o):
    r = empty("guitar"); q = Mesh(); wd = city.wood("guitarwood", (.42, .17, .045), 1.0, .2); dk = city.wood("guitarneck", (.08, .035, .018), 1.0, .3); pr = [(-.24, .14), (-.18, .165), (-.10, .160), (-.02, .115), (.05, .112), (.12, .130), (.18, .115), (.21, .06)]
    q.loft([[(x * s, y, z + .24) for z, x in pr for s in (1,)] + [(-x, y, z + .24) for z, x in pr[::-1]] for y in (-.045, .045)], wd, True, True); q.cyl((0, -.046, .25), (0, -.050, .25), .045, flat("hole", (.01, .008, .006), .9), 28); q.box((0, -.040, .64), (.048, .024, .42), dk); q.box((0, -.038, .89), (.066, .020, .12), dk); [q.cyl((-.016 + .0064 * i, -.056, .13), (-.016 + .0064 * i, -.055, .84), .0010, flat("steel", (.42, .42, .44), .28, 1.0), 5) for i in range(6)]
    q.obj("guitar", r, .004, 2, ink=.005); return Thing(r, .20, (0, 0, -.30), True, (.17, .06, .95), "wood")


def _blanket(col=(.36, .05, .045), w=1.5, d=1.1, **o):
    """a checked blanket on the ground"""
    r = empty("blanketroot"); q = Mesh()
    for i in range(10):
        for j in range(8):
            c = tuple(lerp(a, b, ((i % 2) + (j % 2)) / 2) for a, b in zip(col, (.72, .66, .54))); q.box((-w / 2 + (i + .5) * w / 10, -d / 2 + (j + .5) * d / 8, .010), (w / 10, d / 8, .014), flat("check%d" % ((i % 2) + (j % 2)), c, .95))
    q.obj("blanket", r); return Thing(r, .2, (0, 0, 0), True, (w / 2, d / 2, .03), "cloth")


def _tv(on=True, k=1, **o):
    r = empty("tvroot"); x = home.telly(k, 1.0 if on else 0.0); x = x if hasattr(x, "location") else None
    if x is not None:
        x.parent = r; x.location = (0, 0, 0)
    return Thing(r, .25, (0, 0, 0), True, (.32, .25, .6), "click")


KINDS = dict(jar=_jar, gift=lambda **o: _box("gift", **o), cardboard=lambda **o: _box("cardboard", **o), shoebox=lambda **o: _box("shoebox", **{"col": (.30, .16, .09), **o}), book=_book, frame=_frame, ball=_ball, baseball=_baseball, glove=_glove, cup=_cup, phone=_phone, dialphone=_dial, handset=_handset, key=_key, watch=_watch, flowers=_flowers, suitcase=_suitcase, hat=_hat, cake=_cake, bear=_bear, radio=_radio, recorder=_recorder, umbrella=_umbrella, medal=_medal, plate=_plate, popcorn=_popcorn, ring=_ring, bat=_bat, cane=_cane, guitar=_guitar, blanket=_blanket, tv=_tv, wrench=lambda **o: _tool("wrench"), hammer=lambda **o: _tool("hammer"), brush=lambda **o: _tool("brush"), money=_money, twenty=_twenty, whisky=_whisky, plane=_plane, lantern=_lantern, baby=_baby, lion=lambda k=.5, **o: Thing(den.lion(k), .10, (0, 0, -.05), True, (.12, .2, .4 * k), "metal"), can=lambda **o: Thing(props.coffee_can(), .075, (0, 0, -.09), True, (.07, .07, .17), "coin"), lunchbox=lambda **o: _suitcase((.035, .070, .095), .55), **{k: (lambda k: lambda **o: _paper(k, **o))(k) for k in ("note", "letter", "card", "ticket", "bill", "list", "photo", "calendar", "sign")})


def make(kind, **o):
    if kind not in KINDS:
        raise ValueError("thing %r: use one of %s" % (kind, ", ".join(sorted(KINDS))))
    t = KINDS[kind](**o); t.kind = kind; return t
