"""film3d.town: an American small-town Main Street. The road runs along x; side A stands at y = 0 and looks to -y, side B faces it.
Brick and clapboard shops with awnings and signs, a double yellow line, globe lamps, wires, maples, wooded hills at the end."""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

import cars
import city
import props
from base import Mesh, Nodes, animate, clamp, curve, empty, flat, glow, lerp, link, material, noise, prop, rnd, text
from city import light

WALK, HALF = 4.4, 4.9                                                          # pavement, half of the road
MID = -WALK - .2 - HALF                                                        # y of the yellow line
FARY = 2 * MID                                                                 # where side B stands
CURB = .16
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
F = lambda k: os.path.join(FONTS, k)


# ------------------------------------------------------------------ materials
def clapboard(name, col):
    def build(n, bs):
        g = n("ShaderNodeNewGeometry"); p = n("ShaderNodeSeparateXYZ", Vector=g.outputs["Position"]); f = n.math("FRACT", n.math("DIVIDE", p.outputs[2], .125)); q = n("ShaderNodeTexNoise", Vector=g.outputs["Position"], Scale=2.0, Detail=7, Roughness=.7); s = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=g.outputs["Position"], Scale=(1.5, 1.5, 22)).outputs[0], Scale=2.0, Detail=4)
        c = n.mix(n.ramp(q, [(.35, 0), (.70, 1)]), (*col, 1), (*[v * .74 for v in col], 1)); c = n.mix(n.math("MULTIPLY", n.ramp(s, [(.55, 0), (.70, 1)]), .35), c, (*[v * .5 for v in col], 1)); c = n.mix(n.ramp(f, [(.0, .80), (.10, 0)]), c, (*[v * .20 for v in col], 1))
        ao = n("ShaderNodeAmbientOcclusion", Distance=.5); ao.samples = 8; c = n.mix(n.ramp(ao.outputs[1], [(.25, .7), (.85, 0)]), c, (*[v * .15 for v in col], 1)) if city.AO else c
        n.put(bs, "Base Color", c); n.put(bs, "Roughness", .72); n.put(bs, "Normal", n("ShaderNodeBump", Height=n.math("SUBTRACT", 1.0, f), Strength=.8, Distance=.02).outputs[0])
    return material(name, build)


def paving(name="paving"):
    """red brick pavement with worn, damp patches"""
    def build(n, bs):
        P = n("ShaderNodeNewGeometry").outputs["Position"]; t = n("ShaderNodeTexBrick", Vector=P, Color1=(.165, .062, .042, 1), Color2=(.098, .036, .028, 1), Mortar=(.040, .032, .030, 1), Scale=1.0, Mortar_Size=.006, Mortar_Smooth=.3, Bias=0.0, Brick_Width=.215, Row_Height=.107); t.offset = .5
        a = n("ShaderNodeTexNoise", Vector=P, Scale=.7, Detail=6, Roughness=.62); f = n("ShaderNodeTexNoise", Vector=P, Scale=30, Detail=4); w = n.ramp(a, [(.50, 0), (.62, 1)]); c = n.mix(n.ramp(a, [(.3, .35), (.6, 0)]), t.outputs[0], (.055, .030, .026, 1)); c = n.mix(n.math("MULTIPLY", w, .5), c, (.030, .014, .012, 1))
        ao = n("ShaderNodeAmbientOcclusion", Distance=.45); ao.samples = 8; c = n.mix(n.ramp(ao.outputs[1], [(.2, .85), (.85, 0)]), c, (.008, .005, .005, 1)) if city.AO else c
        n.put(bs, "Base Color", c); n.put(bs, "Roughness", n.math("SUBTRACT", .78, n.math("MULTIPLY", w, .52))); n.put(bs, "Normal", n("ShaderNodeBump", Height=n.math("ADD", n.math("SUBTRACT", 1.0, t.outputs[1]), n.math("MULTIPLY", f, .4)), Strength=.5, Distance=.008).outputs[0])
    return material(name, build)


def road(name="mainroad", wet=1.0):
    """old asphalt: long cracks, patches, a worn double yellow line, puddles that hold the lamps"""
    def build(n, bs):
        P = n("ShaderNodeNewGeometry").outputs["Position"]; p = n("ShaderNodeSeparateXYZ", Vector=P); y = n.math("SUBTRACT", p.outputs[1], MID)
        f = n("ShaderNodeTexNoise", Vector=P, Scale=75, Detail=3, Roughness=.8); a = n("ShaderNodeTexNoise", Vector=P, Scale=.40, Detail=6, Roughness=.6); st = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=P, Scale=(.10, 1.5, 1)).outputs[0], Scale=1.3, Detail=5)
        c = n.mix(n.ramp(f, [(.35, 0), (.75, 1)]), (.020, .021, .025, 1), (.062, .062, .068, 1)); c = n.mix(n.ramp(st, [(.40, .55), (.62, 0)]), c, (.013, .013, .016, 1))
        # cracks: cell borders pushed about by noise
        wn = n("ShaderNodeTexNoise", Vector=P, Scale=1.4, Detail=5, Roughness=.65); sc = n("ShaderNodeVectorMath", operation="SCALE"); n.put(sc, 0, wn.outputs[1]); n.put(sc, 3, 1.1); wv = n("ShaderNodeVectorMath", operation="ADD"); n.put(wv, 0, P); n.put(wv, 1, sc.outputs[0]); v = n("ShaderNodeTexVoronoi", Vector=wv.outputs[0], Scale=.36); v.feature = "DISTANCE_TO_EDGE"
        crack = n.math("MULTIPLY", n.ramp(v.outputs[0], [(.004, 1), (.011, 0)]), n.ramp(a, [(.36, .25), (.46, 1)])); c = n.mix(crack, c, (.004, .004, .005, 1))
        worn = n.ramp(n("ShaderNodeTexNoise", Vector=P, Scale=9, Detail=6, Roughness=.75), [(.36, 0), (.50, 1)])
        d = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ABSOLUTE", y), .13)); yl = n.math("MULTIPLY", n.math("LESS_THAN", d, .055), n.math("ADD", .25, n.math("MULTIPLY", worn, .70))); c = n.mix(n.math("MULTIPLY", yl, n.math("SUBTRACT", 1.0, crack)), c, (.62, .29, .025, 1))
        e = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ABSOLUTE", y), HALF - 2.35)); wl = n.math("MULTIPLY", n.math("LESS_THAN", e, .045), n.math("MULTIPLY", worn, .55)); c = n.mix(wl, c, (.40, .40, .40, 1))
        w = n.math("MULTIPLY", n.ramp(a, [(.50, 0), (.64, 1)]), wet); c = n.mix(n.math("MULTIPLY", w, .55), c, (.008, .008, .010, 1))
        ao = n("ShaderNodeAmbientOcclusion", Distance=.6); ao.samples = 8; c = n.mix(n.ramp(ao.outputs[1], [(.25, .8), (.9, 0)]), c, (.002, .002, .003, 1)) if city.AO else c
        n.put(bs, "Base Color", c); n.put(bs, "Specular IOR Level", .6); r = n.math("SUBTRACT", n.math("ADD", .52, n.math("MULTIPLY", st, .18)), n.math("MULTIPLY", w, .44)); n.put(bs, "Roughness", n.math("MAXIMUM", r, .09))
        n.put(bs, "Normal", n("ShaderNodeBump", Height=n.math("SUBTRACT", n.math("MULTIPLY", f, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", w, .9))), n.math("MULTIPLY", crack, 1.5)), Strength=.42, Distance=.01).outputs[0])
    return material(name, build)


def shop_room(name="shoproom"):
    """the lit inside of a shop: "lit" turns it on"""
    def build(n, bs):
        at = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="lit").outputs[2]; uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"]); z = uv.outputs[2]; q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=1.1, Detail=2)
        p = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Object"]); u = n("ShaderNodeCombineXYZ", X=n.math("DIVIDE", n.math("ADD", n.math("ADD", p.outputs[0], p.outputs[1]), 40.0), 4.0), Y=n.math("DIVIDE", p.outputs[2], 3.1))
        t = n("ShaderNodeTexImage", Vector=u.outputs[0]); t.image = bpy.data.images.load(os.path.join(os.path.dirname(FONTS), "pics", "shelves.jpg"), check_existing=True)      # drawn by pics/polcok.py
        k = n.math("MULTIPLY", n.ramp(z, [(0, .30), (.35, .62), (.75, 1.0), (1.0, .8)]), n.ramp(q, [(.3, .60), (.7, 1.0)])); c = n.mix(1.0, t.outputs[0], (1.0, .70, .42, 1), "MULTIPLY"); c = n.mix(n.ramp(z, [(.60, 0), (1.0, .10)]), c, (1.0, .50, .18, 1)); n.put(bs, "Base Color", n.mix(1.0, t.outputs[0], (.5, .5, .5, 1), "MULTIPLY")); n.put(bs, "Emission Color", c); n.put(bs, "Emission Strength", n.math("MULTIPLY", n.math("MULTIPLY", k, 3.8), at)); n.put(bs, "Roughness", .8)
    return material(name, build)


def flat_room():
    """a lit flat upstairs, bright enough from the side too"""
    def build(n, bs):
        at = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="lit").outputs[2]; z = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"]).outputs[2]; q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=1.6, Detail=1)
        k = n.math("MULTIPLY", n.ramp(z, [(0, .22), (.62, .95), (.80, 1.0), (1.0, .55)]), n.ramp(q, [(.35, .55), (.65, 1.0)])); n.put(bs, "Base Color", (.05, .035, .03, 1)); n.put(bs, "Emission Color", n.mix(k, (1.0, .30, .06, 1), (1.0, .56, .21, 1))); n.put(bs, "Emission Strength", n.math("MULTIPLY", n.math("MULTIPLY", k, 2.3), at)); n.put(bs, "Roughness", .8)
    return material("flatroom", build)


def blind(name="blind", col=(.52, .43, .29)):
    """cloth that glows when there is light behind it"""
    def build(n, bs):
        at = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="lit").outputs[2]; n.put(bs, "Base Color", (*col, 1)); n.put(bs, "Roughness", .88); n.put(bs, "Emission Color", (1.0, .47, .15, 1)); n.put(bs, "Emission Strength", n.math("MULTIPLY", at, .62))
    return material(name, build)


WARES = dict(HARDWARE=("can", "lantern", "bucket", "can", "toolbox", "rope", "can"), BAKERY=("loaf", "round", "cake", "loaf", "stand", "round"), BOOKS=("books", "pile", "books", "pile"), DINER=("stand", "pot", "cups", "stand", "pot"), MARKET=("crate", "bottle", "crate", "jar", "bottle", "crate"))
WIDE = dict(can=.18, lantern=.18, bucket=.24, toolbox=.36, rope=.30, loaf=.28, round=.24, cake=.24, stand=.26, books=.34, pile=.26, pot=.22, cups=.22, crate=.34, bottle=.11, jar=.13)
TINT = ((.42, .045, .035), (.55, .30, .06), (.05, .17, .12), (.62, .54, .40), (.08, .12, .28), (.36, .16, .07))


def ware_kind(shop, seed):
    k = WARES.get(shop, ("bottle", "jar", "books", "can", "jar", "bottle")); return k[int(rnd(seed, 1) * len(k)) % len(k)]


def ware_w(shop, seed):
    return WIDE[ware_kind(shop, seed)]


def ware(q, shop, x, y, z, seed):
    """one real thing in a shop window, standing at x, y, z; returns its width"""
    k = ware_kind(shop, seed); c = TINT[int(rnd(seed, 2) * 6) % 6]; c2 = TINT[int(rnd(seed, 3) * 6) % 6]; T = Matrix.Translation((x, y, z)); h = .85 + .35 * rnd(seed, 4); M = city.mats(); M["black"] = flat("blackware", (.012, .011, .012), .35, 0, Coat_Weight=.5); st = flat("tin", (.70, .68, .64), .22, 1.0); m = flat("ware%.3f" % c[0], c, .42, 0, Coat_Weight=.3); cr = flat("warelabel", (.72, .64, .48), .6); bread = city.stone("crust", (.42, .19, .055), 7, .35)
    if k == "can":
        for j in range(1 + int(rnd(seed, 5) * 2.4)):
            Z = Matrix.Translation((x + .012 * (j % 2), y, z + j * .185)); q.lathe([(.001, 0), (.078, 0), (.080, .010), (.080, .165), (.083, .172), (.083, .180), (.070, .178), (.001, .176)], st, 24, Z); q.lathe([(.0812, .022), (.0812, .150)], m, 24, Z); q.lathe([(.0818, .060), (.0818, .112)], cr, 24, Z)
    elif k == "lantern":
        q.lathe([(.001, 0), (.070, 0), (.074, .03), (.050, .055), (.045, .065)], m, 20, T); q.lathe([(.045, .065), (.058, .11), (.040, .165)], glow("lampglass", (1.0, .55, .20), 2.6), 20, T); q.lathe([(.045, .165), (.052, .175), (.030, .215), (.016, .235), (.001, .236)], m, 20, T); a = [(x + .072 * math.cos(t), y, z + .19 + .13 * math.sin(t)) for t in [math.pi * i / 12 for i in range(13)]]; q.pipe(a, .004, M["iron"], 6); [q.cyl((x + s * .070, y, z + .02), (x + s * .070, y, z + .20), .006, M["iron"], 6) for s in (-1, 1)]
    elif k == "bucket":
        q.lathe([(.001, 0), (.075, 0), (.108, .19), (.114, .195), (.108, .20), (.100, .19), (.072, .015), (.001, .015)], st, 26, T); q.pipe([(x + .108 * math.cos(t), y - .02, z + .19 + .10 * math.sin(t)) for t in [math.pi * i / 12 for i in range(13)]], .004, M["iron"], 6)
    elif k == "toolbox":
        q.box((x, y, z + .075), (.32, .17, .15), m); q.box((x, y, z + .165), (.32, .11, .05), m); q.pipe([(x - .07, y, z + .19), (x - .06, y, z + .235), (x + .06, y, z + .235), (x + .07, y, z + .19)], .010, M["iron"], 8); q.box((x, y - .088, z + .13), (.05, .012, .05), st)
    elif k == "rope":
        rp = city.stone("rope", (.42, .30, .15), 20, .6)
        for j in range(5):
            q.pipe([(x + (.105 - .004 * j) * math.cos(t), y + (.105 - .004 * j) * math.sin(t), z + .018 + j * .032) for t in [2 * math.pi * i / 20 for i in range(21)]], .017, rp, 7)
    elif k == "loaf":
        [q.ball((x + (j - .5) * .02, y + (j - .5) * .11, z + .055 + .0 * j), (.13, .055, .060), bread, 18, 10) for j in range(2)]; [q.ball((x + (i - 1) * .065, y - .055, z + .102), (.012, .040, .012), flat("crumb", (.70, .48, .24), .8), 8, 6) for i in range(3)]
    elif k == "round":
        q.ball((x, y, z + .06), (.115, .11, .075), bread, 20, 12); [q.box((x + d, y, z + .131), (.10 if d == 0 else .012, .012 if d == 0 else .10, .006), flat("crumb", (.70, .48, .24), .8)) for d in (0, .001)]
    elif k in ("stand", "cake"):
        q.lathe([(.001, 0), (.060, 0), (.050, .012), (.014, .03), (.014, .115), (.115, .125), (.118, .132), (.001, .132)], flat("china", (.70, .66, .58), .25, 0, Coat_Weight=.5), 28, T); Z = Matrix.Translation((x, y, z + .132))
        if k == "cake":
            q.lathe([(.001, 0), (.092, 0), (.094, .09), (.085, .104), (.001, .106)], flat("icing%.2f" % c[0], (.72, .56, .50) if rnd(seed, 6) > .5 else (.13, .050, .025), .5), 28, Z); [q.ball((x + .070 * math.cos(t), y + .070 * math.sin(t), z + .245), (.014, .014, .014), flat("cherry", (.42, .010, .012), .2), 8, 6) for t in [2 * math.pi * i / 8 for i in range(8)]]
        else:
            q.lathe([(.001, 0), (.080, 0), (.102, .035), (.096, .045), (.001, .058)], bread, 28, Z)
    elif k == "books":
        X = x - .16; j = 0
        while X < x + .15:
            t = .022 + .022 * rnd(seed + j, 5); H = .17 + .09 * rnd(seed + j, 6); cc = TINT[int(rnd(seed + j, 7) * 6) % 6]; q.box((X + t / 2, y, z + H / 2), (t - .002, .15, H), flat("ware%.3f" % cc[0], cc, .42, 0, Coat_Weight=.3)); q.box((X + t / 2, y - .0005, z + H * .8), (t - .001, .152, .006), M["brass"]); X += t; j += 1
    elif k == "pile":
        Z = 0.0
        for j in range(3 + int(rnd(seed, 8) * 3)):
            t = .028 + .020 * rnd(seed + j, 5); cc = TINT[int(rnd(seed + j, 9) * 6) % 6]; R = Matrix.Translation((x, y, z + Z + t / 2)) @ Matrix.Rotation((rnd(seed + j, 3) - .5) * .5, 4, "Z"); q.box((0, 0, 0), (.21, .15, t), flat("ware%.3f" % cc[0], cc, .42, 0, Coat_Weight=.3), R); q.box((.004, .004, 0), (.208, .150, t * .72), cr, R); Z += t
    elif k == "pot":
        q.lathe([(.001, 0), (.085, 0), (.088, .02), (.070, .15), (.052, .18), (.056, .19), (.001, .215)], st, 26, T); q.ball((x, y, z + .225), (.014, .014, .014), M["black"], 10, 6); q.cyl((x - .075, y, z + .08), (x - .125, y, z + .165), .014, st, 10, .009); q.pipe([(x + .06, y, z + .16), (x + .115, y, z + .15), (x + .118, y, z + .06), (x + .08, y, z + .04)], .009, M["black"], 8)
    elif k == "cups":
        for i in range(2):
            for j in range(3):
                q.lathe([(.001, .003), (.026, .003), (.040, .058), (.036, .058), (.024, .010), (.001, .010)], flat("china", (.70, .66, .58), .25, 0, Coat_Weight=.5), 20, Matrix.Translation((x + (i - .5) * .10, y, z + j * .045)))
    elif k == "crate":
        wd = city.wood("cratewood", (.30, .17, .075), 1.4, .6, 0); [q.box((x, y + s * .11, z + .03 + j * .055), (.32, .012, .045), wd) for s in (-1, 1) for j in range(2)]; [q.box((x + s * .155, y, z + .055), (.012, .22, .11), wd) for s in (-1, 1)]; fc = ((.45, .030, .020), (.62, .24, .02), (.22, .30, .04), (.55, .40, .04))[int(rnd(seed, 6) * 4) % 4]; fm = flat("fruit%.2f" % fc[0], fc, .35, 0, Coat_Weight=.2, Subsurface_Weight=.1); [q.ball((x - .115 + .058 * i + .012 * (j % 2), y - .07 + .060 * j, z + .115 + .018 * rnd(i * 3 + j, seed)), (.036, .036, .034), fm, 12, 8) for i in range(5) for j in range(3)]
    elif k == "bottle":
        g = flat("bottle%.2f" % c2[0], [v * .45 for v in c2], .12, 0, Coat_Weight=.8); q.lathe([(.001, 0), (.036, 0), (.038, .01), (.038, .15 * h), (.014, .20 * h), (.013, .26 * h), (.001, .262 * h)], g, 18, T); q.lathe([(.0386, .035), (.0386, .110)], cr, 18, T); q.lathe([(.016, .25 * h), (.016, .27 * h), (.001, .271 * h)], M["brass"], 12, T)
    elif k == "jar":
        q.lathe([(.001, 0), (.048, 0), (.052, .012), (.052, .115), (.044, .13)], flat("jam%.2f" % c[0], [v * .8 for v in c], .12, 0, Coat_Weight=.8), 20, T); q.lathe([(.048, .13), (.048, .155), (.001, .157)], M["brass"], 20, T); q.lathe([(.0527, .035), (.0527, .090)], cr, 20, T)
    return WIDE[k]


class Shop:
    """one building in its own space: front at y = 0, looking to -y, x from the middle"""

    def __init__(self, spec, x, side="A"):
        s = dict(w=7.0, floors=1, wall="brick", col=((.17, .055, .035), (.10, .034, .026)), win="arch", sign="SHOP", font="Limelight-Regular.ttf", scol=(.030, .075, .055), tcol=(.90, .72, .40), awning=((.34, .025, .022), (.72, .66, .54)), top="cornice", door="mid", num=None, lit=1.0, uplit=(), trim=(.46, .37, .28), hang=None, detail=True, flag=False, base=(.030, .055, .045)); s.update(spec); self.s = s
        self.root = r = empty("shop", None, (x, 0 if side == "A" else FARY, 0), (0, 0, 0 if side == "A" else math.pi)); self.x, self.side, self.W = x, side, s["w"]; M = self.M = city.mats(); self.windows, self.cloth = [], {}; W = s["w"]; G, FH = 3.75, 3.05
        c = s["col"]; nm = "%s_%.3f_%.3f_%.3f" % (s["wall"], *c[0]); self.wall = city.brick("b" + nm, *c) if s["wall"] == "brick" else clapboard("c" + nm, c[0]) if s["wall"] == "wood" else city.stone("s" + nm, c[0], .8, .3); self.trim = city.stone("t%.2f%.2f" % s["trim"][:2], s["trim"], 1.3, .2); self.basec = flat("shopbase%.3f%.3f%.3f" % s["base"], s["base"], .42, 0, Coat_Weight=.3)
        self.H = H = G + s["floors"] * FH + .75; self.G = G; tr = Mesh(); wl = Mesh(); N = max(2, int(round(W / 2.0))); self.cols = [(-W / 2 + (i + .5) * W / N) for i in range(N)]; ww, wh = min(1.12, W / N * .56), 1.72; holes = []
        for f in range(s["floors"]):
            z = G + f * FH + .78
            holes += [(cx - ww / 2, cx + ww / 2, z, z + wh, f, i) for i, cx in enumerate(self.cols)]
        zs = sorted({G, H} | {h[2] for h in holes} | {h[3] for h in holes})
        for z0, z1 in zip(zs, zs[1:]):
            row = sorted(h for h in holes if h[2] <= z0 + 1e-6 and h[3] >= z1 - 1e-6); a = -W / 2
            for h in row + [(W / 2, W / 2, 0, 0)]:
                if h[0] - a > 1e-6:
                    wl.box(((a + h[0]) / 2, .15, (z0 + z1) / 2), (h[0] - a, .30, z1 - z0), self.wall)
                a = h[1]
        wl.box((-W / 2 + .12, 4.5, H / 2), (.24, 8.6, H), self.wall); wl.box((W / 2 - .12, 4.5, H / 2), (.24, 8.6, H), self.wall)
        for h in holes:
            self._window(tr, wl, (h[0] + h[1]) / 2, h[2], ww, wh, h[4], h[5])
        self._top(tr, wl); self._front(tr); wl.obj("wall", r); tr.obj("trim", r, .010 if s["detail"] else 0, 2)
        if s["hang"]:
            self._hang(s["hang"])

    def _window(self, tr, wl, x, z, w, h, f, i):
        s, M, r = self.s, self.M, self.root; arch = s["win"] == "arch"; lit = 1.0 if (f, i) in s["uplit"] else 0.0
        if arch:                                                               # round head: bricks fill the corners, a ring of stone over it
            R = w / 2; zc = z + h - R; K = 14
            for k in range(K):
                a0, a1 = math.pi * k / K, math.pi * (k + 1) / K; p, q = (x + R * math.cos(a0), zc + R * math.sin(a0)), (x + R * math.cos(a1), zc + R * math.sin(a1)); wl.add([(p[0], 0, p[1]), (p[0], 0, z + h + .001), (q[0], 0, z + h + .001), (q[0], 0, q[1])], [(0, 1, 2, 3)], self.wall); wl.add([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], .2, q[1]), (p[0], .2, p[1])], [(0, 1, 2, 3)], self.wall)
                o = R + .17; P, Q = (x + o * math.cos(a0), zc + o * math.sin(a0)), (x + o * math.cos(a1), zc + o * math.sin(a1)); d = -.05; tr.add([(p[0], d, p[1]), (P[0], d, P[1]), (Q[0], d, Q[1]), (q[0], d, q[1])], [(0, 1, 2, 3)], self.trim); tr.add([(P[0], d, P[1]), (P[0], .0, P[1]), (Q[0], 0, Q[1]), (Q[0], d, Q[1])], [(0, 1, 2, 3)], self.trim); tr.add([(p[0], d, p[1]), (q[0], d, q[1]), (q[0], .03, q[1]), (p[0], .03, p[1])], [(0, 1, 2, 3)], self.trim)
            tr.box((x, -.05, z + h + .10), (.17, .14, .27), self.trim, taper=1.25)
        else:
            tr.box((x, -.045, z + h + .11), (w + .34, .13, .22), self.trim); tr.box((x, -.065, z + h + .24), (w + .44, .19, .05), self.trim)
            if s["wall"] == "wood":
                for k in (-1, 1):
                    tr.box((x + k * (w / 2 + .06), -.03, z + h / 2), (.12, .08, h), self.trim)
        tr.box((x, -.06, z - .06), (w + .26, .20, .11), self.trim); fr = Mesh(); cr = flat("sash%.2f" % s["trim"][0], (.55, .50, .42) if s["wall"] != "brick" else (.40, .35, .28), .5)
        for k in (-1, 1):
            fr.box((x + k * (w / 2 - .035), .13, z + h / 2), (.07, .08, h), cr)
        for zz in (z + .035, z + h * .5, z + h - .035):
            fr.box((x, .13, zz), (w, .08, .065), cr)
        fr.box((x, .14, z + h / 2), (.026, .04, h), cr); fr.obj("sash", r); g = Mesh(); g.add([(x - w / 2, .15, z), (x + w / 2, .15, z), (x + w / 2, .15, z + h), (x - w / 2, .15, z + h)], [(0, 1, 2, 3)], M["glass"]); g.obj("pane", r)
        q = Mesh(); d = 1.2; q.add([(x - w * .9, d, z - .5), (x + w * .9, d, z - .5), (x + w * .9, d, z + h + .1), (x - w * .9, d, z + h + .1)], [(0, 1, 2, 3)], flat_room())
        for k in (-1, 1):
            q.add([(x + k * w * .9, d, z - .5), (x + k * w * .58, .30, z - .5), (x + k * w * .58, .30, z + h + .1), (x + k * w * .9, d, z + h + .1)], [(0, 1, 2, 3)], flat_room())
        o = q.obj("room", r); o["lit"] = lit; o["hue"] = .1 * rnd(self.x + i, f); o.visible_shadow = False; self.windows.append((o, f, i, (x, z, w, h)))
        k = rnd(self.x * 1.3 + i * 3.1, f + 2); b = Mesh()
        if k < .55:                                                            # a pulled-down blind
            hh = h * (.25 + .40 * rnd(self.x + i, f + 7)); b.box((x, .20, z + h - hh / 2), (w - .10, .012, hh), blind()); b.box((x, .19, z + h - hh), (w - .10, .03, .03), blind()); pass
        elif k < .9:
            for kk in (-1, 1):
                a, c = x + kk * w * .5, x + kk * w * .22; b.loft([[(lerp(a, c, j / 12), .22 + .028 * math.sin(j * 2.1), zz) for j in range(13)] for zz in (z + h, z + .02)], blind("litcurtain", (.50, .42, .33)), False, False)
        if b.v:
            c = b.obj("blind", r); c["lit"] = lit; self.cloth[(f, i)] = c

    def _top(self, tr, wl):
        s, W, H = self.s, self.W, self.H; M = self.M; dk = self.trim if s["top"] != "dark" else M["frame"]
        if s["top"] == "gable":                                                # a pitched roof with its gable to the street
            R = W * .42; wl.add([(-W / 2, 0, H - .02), (W / 2, 0, H - .02), (0, 0, H + R)], [(0, 1, 2)], self.wall); rf = city.stone("shingle", (.060, .050, .048), 2.5, .7)
            for k in (-1, 1):
                n = Vector((k * R, 0, W / 2)).normalized() * .12; a, b = Vector((k * (W / 2 + .30), -.35, H - .30 * R / (W / 2))), Vector((0, -.35, H + R)); q = Vector((0, 9, 0)); v = [a, b, b + q, a + q]; v += [p + n for p in v]; tr.add([tuple(p) for p in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4)], rf); d = (b - a); tr.add([tuple(p) for p in (a + Vector((0, -.03, -.16)), b + Vector((0, -.03, -.16)), b + Vector((0, -.03, .10)), a + Vector((0, -.03, .10)))], [(0, 1, 2, 3)], self.trim)
            self._window(tr, wl, 0, H + .25, .80, 1.10, 9, 0) if False else None; tr.box((0, -.03, H + R * .42), (.75, .06, .95), self.trim); tr.box((0, -.05, H + R * .42), (.55, .05, .75), flat("attic", (.012, .012, .02), .1)); return
        z = H; prof = ((.09, .15), (.20, .12), (.36, .15), (.50, .10)); base = z - .52
        for d, h in prof:
            tr.box((0, -d / 2 + .05, base + h / 2), (W, d + .1, h), dk); base += h
        n = int(W / .55)
        for i in range(n):
            tr.box((-W / 2 + (i + .5) * W / n, -.14, z - .43), (.11, .26, .22), dk)
        tr.box((0, .1, z - .85), (W, .14, .07), dk)
        for i in range(int(W / .26)):                                          # a toothed band of bricks
            tr.box((-W / 2 + (i + .5) * .26, -.03, z - .70), (.12, .06, .10), self.wall)
        wl.box((0, 4.6, z - .1), (W, 9, .1), M["roof"])
        if s["top"] == "crown":
            K = 16; R = 1.15; wl.box((0, .12, z + .18), (2.9, .26, .5), self.wall); wl.lathe([(.001, -.12), (R, -.12), (R, .14), (.001, .14)], self.wall, 40, Matrix.Translation((0, .12, z + .2)) @ Matrix.Rotation(math.pi / 2, 4, "X")); tr.lathe([(R - .02, .10), (R + .12, .10), (R + .12, .30), (R - .02, .30)], self.trim, 40, Matrix.Translation((0, .21, z + .2)) @ Matrix.Rotation(math.pi / 2, 4, "X")); tr.lathe([(.001, .16), (.42, .16)], self.trim, 30, Matrix.Translation((0, .02, z + .52)) @ Matrix.Rotation(math.pi / 2, 4, "X"))

    def _front(self, tr):
        """shop windows, a door set back, name board, awning"""
        s, W, G, M, r = self.s, self.W, self.G, self.M, self.root; B = self.basec; q = Mesh(); E = W / 2; side_door = 1.55 if s["num"] == 25 else 0.0; L, R_ = -E + .26, E - .26 - side_door
        for x in ([-E + .13, E - .13] + ([R_ + .06] if side_door else [])):
            q.box((x, -.06, G / 2 - .15), (.26, .34, G - .3), B); q.box((x, -.09, .14), (.32, .42, .28), B); q.box((x, -.09, 2.86), (.32, .42, .12), B)
        dw = 1.06; dx = dict(mid=(L + R_) / 2, left=L + .9, right=R_ - .9)[s["door"]]; self.shop_door = dx; panes = [(L, dx - dw / 2 - .08), (dx + dw / 2 + .08, R_)]
        g = Mesh(); z0, z1, zt = .56, 2.32, 2.92
        for a, b in panes:
            if b - a < .3:
                continue
            w = b - a; q.box(((a + b) / 2, .05, z0 / 2), (w, .16, z0), B); q.box(((a + b) / 2, -.05, z0), (w, .22, .07), B)
            for k in range(max(1, int(w / .8))):
                n = max(1, int(w / .8)); q.box((a + (k + .5) * w / n, -.045, z0 / 2), (w / n - .16, .03, z0 - .2), B)
            for zz in (z1, zt):
                q.box(((a + b) / 2, .05, zz), (w, .12, .07), B)
            n = max(1, round(w / 1.25))
            for k in range(1, n):
                q.box((a + k * w / n, .05, (z0 + zt) / 2), (.05, .10, zt - z0), B)
            for k in range(1, int(w / .32)):
                q.box((a + k * w / int(w / .32), .05, (z1 + zt) / 2), (.022, .06, zt - z1), B)
            g.add([(a, .06, z0), (b, .06, z0), (b, .06, zt), (a, .06, zt)], [(0, 1, 2, 3)], M["glass"])
        # the recessed door
        dm = city.wood("sdoor%.2f" % s["scol"][0], s["scol"] if max(s["scol"]) > .05 else (.16, .03, .02)); q.box((dx, .62, 1.12), (.92, .06, 2.20), dm); q.box((dx, .62, 2.6), (dw, .08, .62), B); q.box((dx, .62, 2.27), (dw, .10, .08), B)
        for k in (-1, 1):
            q.box((dx + k * (dw / 2 + .02), .33, zt / 2), (.05, .62, zt), B)
        d = Mesh(); d.add([(dx - .33, .585, .95), (dx + .33, .585, .95), (dx + .33, .585, 2.05), (dx - .33, .585, 2.05)], [(0, 1, 2, 3)], shop_room()); o = d.obj("dglass", r); o["lit"] = s["lit"] * .8; q.cyl((dx + .38, .57, .98), (dx + .38, .50, .98), .018, M["brass"], 10); q.box((dx, .56, .20), (.70, .02, .22), M["brass"]); q.box((dx, .2, .03), (dw, .9, .06), M["step"])
        q.box((0, .02, G - .42), (W, .16, .74), flat("board%.3f%.3f" % s["scol"][:2], [v * .55 for v in s["scol"]], .82, 0, Specular_IOR_Level=.15)); q.box((0, -.10, G - .02), (W, .38, .10), B); q.box((0, -.05, G - .81), (W, .26, .07), B); g.obj("shopglass", r); q.obj("front", r, .008 if s["detail"] else 0, 2)
        if s["sign"]:
            t = text(s["sign"], min(.52, 1.35 * (W - .8) / max(4, len(s["sign"])) / .82), flat("signgold%.2f" % s["tcol"][0], s["tcol"], .35, .5, Emission_Color=(*s["tcol"], 1), Emission_Strength=.35), .022, r, (-side_door * 0, -.075, G - .43), font=F(s["font"]), bevel=.006)
        # inside: walls, shelves with goods, lamps
        rm = Mesh(); D = 3.0; I = shop_room(); rm.add([(L, D, 0), (R_, D, 0), (R_, D, 3.1), (L, D, 3.1)], [(0, 1, 2, 3)], I); rm.add([(L, D, 0), (L, .3, 0), (L, .3, 3.1), (L, D, 3.1)], [(0, 1, 2, 3)], I); rm.add([(R_, D, 0), (R_, .3, 0), (R_, .3, 3.1), (R_, D, 3.1)], [(0, 1, 2, 3)], I); rm.add([(L, D, .02), (R_, D, .02), (R_, .12, .02), (L, .12, .02)], [(0, 1, 2, 3)], city.wood("shopfloor", (.14, .070, .035))); rm.add([(L, D, 3.1), (R_, D, 3.1), (R_, .12, 3.1), (L, .12, 3.1)], [(3, 2, 1, 0)], flat("shopceil", (.35, .26, .18), .9)); self.room = rm.obj("shoproom", r); self.room["lit"] = float(s["lit"]); self.room.visible_shadow = False
        if s["detail"]:
            it = Mesh(); sh = city.wood("shelfw", (.16, .075, .035), 1.0, .42, 0)
            for a, b in panes:
                w = b - a
                if w < .5:
                    continue
                it.box(((a + b) / 2, .42, z0 + .02), (w, .60, .04), sh); x, k = a + .16, 0
                while x < b - .14:
                    x += ware(it, s["sign"], x, .34 + .10 * (k % 2), z0 + .04, k * 7.3 + self.x) * .5; k += 1; x += .09 + ware_w(s["sign"], k * 7.3 + self.x) * .5
            it.obj("goods", r); lm = Mesh()
            for k in range(max(2, int((R_ - L) / 1.8))):
                x = L + (k + .5) * (R_ - L) / max(2, int((R_ - L) / 1.8)); lm.ball((x, 1.2, 2.48), (.13, .13, .12), glow("shoplamp", (1, .60, .26), 6.0), 16, 10); lm.cyl((x, 1.2, 2.6), (x, 1.2, 3.1), .012, M["iron"], 6)
            o = lm.obj("shoplamps", r); o.visible_shadow = False
            if not s["lit"]:
                o.hide_render = True
            self.lamps = o
        if s["awning"]:
            a, b = s["awning"]; ma, mb = [material("awn%.3f%.3f%.3f" % c, None, Base_Color=(*c, 1), Roughness=.85, Sheen_Weight=.3, Subsurface_Weight=.12) for c in (a, b)]; w = Mesh(); A0, A1 = L - .1, R_ + .1; n = max(6, int((A1 - A0) / .26)); y0, z0_, y1, z1_ = -.10, 3.02, -1.28, 2.42
            for k in range(n):
                x0, x1 = A0 + (A1 - A0) * k / n, A0 + (A1 - A0) * (k + 1) / n; m = ma if k % 2 == 0 else mb; rr = []
                for j in range(7):
                    v = j / 6; rr.append([(x0, lerp(y0, y1, v), lerp(z0_, z1_, v) - .05 * math.sin(math.pi * v)), (x1, lerp(y0, y1, v), lerp(z0_, z1_, v) - .05 * math.sin(math.pi * v))])
                w.loft(rr, m, False, False); v = [(x0, y1, z1_), (x1, y1, z1_)] + [(lerp(x1, x0, j / 6), y1 - .004, z1_ - .15 - .055 * math.sin(math.pi * j / 6)) for j in range(7)]; w.add(v, [tuple(range(len(v)))], m)
            for x in (A0, A1):
                w.add([(x, y0, z0_), (x, y1, z1_), (x, y0, z1_)], [(0, 1, 2)], ma)
            o = w.obj("awning", r); k = o.modifiers.new("t", "SOLIDIFY"); k.thickness = .008; f = Mesh()
            for x in (A0 + .02, A1 - .02):
                f.cyl((x, -.05, 2.42), (x, y1, z1_ - .02), .013, M["iron"], 8)
            f.cyl((A0, y1, z1_ - .01), (A1, y1, z1_ - .01), .013, M["iron"], 8); f.obj("awnrod", r)
        if side_door:
            self._flat_door(E - .13 - side_door / 2 + .02)
        if s["flag"]:
            fl = den_flag(1.25); fl.parent = r; fl.location = (E - .9, -1.0, 4.7); fl.rotation_euler = (0, math.radians(28), math.radians(-90))

    def _flat_door(self, x):
        """the door to the flats upstairs: number 25, two steps, a lantern, the landlord's letter box"""
        M, r = self.M, self.root; q = Mesh(); d = city.wood("flatdoor", (.17, .028, .020)); b = .32
        q.box((x, -.28, .08), (1.25, .95, .16), M["step"]); q.box((x, -.10, .24), (1.25, .58, .16), M["step"]); q.box((x, .16, b + 1.10), (.98, .07, 2.20), d); q.box((x, .14, b + 2.24), (1.10, .14, .09), self.basec); q.box((x, .16, b + 2.55), (1.02, .05, .52), d)
        for z in (.50,):
            q.box((x, .115, b + z), (.66, .03, .56), d)
        for k in (-1, 1):
            q.box((x + k * .52, .10, b + 1.2), (.08, .20, 2.5), self.basec)
        q.cyl((x - .37, .12, b + 1.0), (x - .37, .05, b + 1.0), .026, M["brass"], 14); q.box((x, .118, b + .11), (.84, .015, .16), M["brass"]); q.obj("flatdoor", r, .008, 2); g = Mesh(); g.add([(x - .32, .118, b + 1.0), (x + .32, .118, b + 1.0), (x + .32, .118, b + 1.98), (x - .32, .118, b + 1.98)], [(0, 1, 2, 3)], M["room"]); o = g.obj("flatpane", r); o["lit"] = .55; o["hue"] = 0.0
        text("25", .46, flat("gold", (1.0, .55, .12), .30, .85, Emission_Color=(1, .5, .12, 1), Emission_Strength=.25), .03, r, (x, .12, b + 2.54), font=F("Limelight-Regular.ttf"), bevel=.008); self.flat_x = self.x + x; self.flat_top = b


def den_flag(k=1.0):
    """a flag at rest on a slanted pole; x along the pole's cloth"""
    from den import flag
    return flag(1, 0, 0, 0, k)


NAMES = [
    # side A, from left to right as seen from the road; number 25 stands at x = 0
    dict(w=9.0, floors=2, sign="HOTEL", col=((.120, .045, .032), (.075, .028, .022)), win="flat", top="dark", awning=((.030, .060, .050), (.030, .060, .050)), uplit=((0, 1), (1, 3)), scol=(.05, .02, .018)),
    dict(w=8.0, floors=1, sign="BANK", wall="stone", col=((.42, .36, .28),) * 2, win="arch", awning=None, scol=(.30, .25, .19), tcol=(.10, .06, .02), base=(.36, .30, .23), font="PlayfairDisplay-Black.ttf"),
    dict(w=6.2, floors=1, num=21, sign="BARBER", wall="wood", col=((.30, .31, .31),) * 2, win="flat", top="gable", trim=(.62, .58, .50), awning=((.045, .075, .16), (.70, .66, .58)), scol=(.40, .030, .028), base=(.55, .50, .42), hang="BARBER", uplit=((0, 1),)),
    dict(w=7.0, floors=1, num=23, sign="BAKERY", col=((.30, .105, .045), (.19, .062, .030)), win="arch", top="crown", awning=((.62, .26, .035), (.76, .70, .56)), scol=(.055, .024, .014), hang="BAKERY", uplit=((0, 2),)),
    dict(w=8.6, floors=2, num=25, sign="DINER", col=((.21, .040, .030), (.125, .022, .020)), win="arch", awning=((.38, .022, .022), (.74, .68, .56)), scol=(.030, .070, .055), hang="DINER", uplit=((0, 0), (1, 2)), door="left"),
    dict(w=7.6, floors=1, num=27, sign="HARDWARE", wall="wood", col=((.55, .38, .14),) * 2, win="flat", trim=(.66, .60, .50), awning=((.030, .085, .050), (.030, .085, .050)), scol=(.050, .13, .080), base=(.60, .52, .40), font="PatuaOne-Regular.ttf", uplit=((0, 2),)),
    dict(w=6.6, floors=2, num=29, sign="BOOKS", col=((.135, .080, .052), (.085, .050, .036)), win="flat", awning=((.16, .032, .045), (.16, .032, .045)), scol=(.020, .030, .070), uplit=((1, 0),), base=(.025, .032, .060), hang="BOOKS"),
    dict(w=7.2, floors=1, num=31, sign="MARKET", wall="stone", col=((.50, .46, .39),) * 2, win="flat", awning=((.045, .16, .13), (.72, .68, .58)), scol=(.36, .035, .030), base=(.42, .38, .31), font="AlfaSlabOne-Regular.ttf"),
    dict(w=9.2, floors=2, sign="THEATER", col=((.19, .050, .038), (.115, .030, .024)), win="arch", top="crown", awning=None, scol=(.25, .018, .018), tcol=(1.0, .70, .30), uplit=((0, 1), (0, 2), (0, 3))),
    dict(w=7.0, floors=1, sign="PHARMACY", wall="wood", col=((.36, .42, .38),) * 2, win="flat", trim=(.60, .56, .48), scol=(.035, .11, .07), base=(.30, .34, .30), detail=False),
    dict(w=8.0, floors=2, sign="FURNITURE", col=((.24, .085, .042), (.15, .05, .03)), win="flat", scol=(.03, .03, .03), detail=False), dict(w=7.0, floors=1, sign="GARAGE", col=((.13, .06, .045), (.08, .038, .03)), win="flat", awning=None, detail=False), dict(w=7.6, floors=1, sign="FEED & SEED", wall="wood", col=((.42, .40, .35),) * 2, top="gable", win="flat", trim=(.6, .56, .5), awning=None, detail=False),
]
OTHER = [
    dict(w=8.4, floors=2, sign="MUSIC", col=((.20, .060, .040), (.12, .038, .028)), win="arch", awning=((.05, .05, .09), (.05, .05, .09)), uplit=((0, 1), (1, 2)), scol=(.03, .025, .05)),
    dict(w=7.4, floors=1, sign="CAFE", wall="wood", col=((.58, .53, .42),) * 2, win="flat", top="gable", trim=(.62, .58, .5), awning=((.40, .03, .03), (.74, .68, .56)), scol=(.055, .10, .085), base=(.50, .45, .36), hang="CAFE"),
    dict(w=7.0, floors=2, sign="TAILOR", col=((.150, .085, .055), (.095, .055, .040)), win="arch", scol=(.02, .05, .04), awning=((.035, .080, .060), (.035, .080, .060)), uplit=((0, 0),)),
    dict(w=8.0, floors=1, sign="FLOWERS", col=((.27, .090, .050), (.17, .055, .034)), win="arch", top="crown", awning=((.10, .24, .12), (.74, .70, .60)), scol=(.16, .04, .06)), dict(w=7.2, floors=1, sign="SHOES", wall="stone", col=((.40, .37, .33),) * 2, win="flat", awning=((.30, .16, .04), (.30, .16, .04)), scol=(.08, .035, .02), detail=False), dict(w=8.6, floors=2, sign="RECORDS", col=((.19, .046, .036), (.11, .028, .024)), win="flat", detail=False),
]


def hanging(sh, words):
    s, r = sh.s, sh.root; x = sh.W / 2 - .45; z = 4.35; q = Mesh(); ir = sh.M["iron"]; q.cyl((x, 0, z + .42), (x, -1.45, z + .42), .016, ir, 8); q.pipe([(x, 0, z + .95), (x, -.55, z + .72), (x, -1.2, z + .44)], .010, ir, 6); [q.cyl((x, y, z + .42), (x, y, z + .27), .007, ir, 6) for y in (-.35, -1.3)]; q.obj("bracket", r); b = Mesh(); b.box((x, -.82, z), (.05, 1.20, .52), flat("hangb%.2f" % s["scol"][0], [max(.03, v) for v in s["scol"]], .45)); b.box((x, -.82, z), (.062, 1.10, .012), flat("hangline", (.8, .6, .3), .4)) if False else None; b.obj("hang", r, .012, 2)
    for k in (-1, 1):
        text(words, min(.30, 1.55 / len(words)), flat("hangt", (.92, .74, .42), .4, .3, Emission_Color=(1, .7, .35, 1), Emission_Strength=.5), .006, r, (x + k * .034, -.82, z), (math.pi / 2, 0, k * math.pi / 2), F(s["font"]), .002)


Shop._hang = lambda self, words: hanging(self, words)


# ------------------------------------------------------------------ the street itself
def ground(M, x0=-60, x1=74, wet=1.0):
    pv = paving(); g = Mesh(); g.box(((x0 + x1) / 2, -WALK / 2 + .35, -.10), (x1 - x0, WALK + .7, .20), pv); g.box(((x0 + x1) / 2, FARY + WALK / 2 - .35, -.10), (x1 - x0, WALK + .7, .20), pv); g.obj("walk"); c = Mesh()
    for y in (-WALK - .10, FARY + WALK + .10):
        for i in range(int((x1 - x0) / 1.8)):
            c.box((x0 + (i + .5) * 1.8, y, -.08), (1.785, .24, .19), M["curb"])
    c.obj("curb", None, .02, 2); rd = road(wet=wet); r = Mesh(); y0, y1 = MID - HALF, MID + HALF; rings = []
    for i in range(60):
        x = lerp(x0, 210, i / 59); z = -CURB + 15.0 * smooth_(80, 205, x); rings.append([(x, y0, z), (x, y1, z)])
    r.loft([[b, a] for a, b in rings], rd, False, False); r.obj("road"); gr = city.stone("verge", (.085, .070, .030), .6, .7); v = Mesh()
    for a, b in ((y1, y1 + 60), (y0 - 60, y0)):
        v.loft([[(lerp(x1, 215, i / 30), b, -.2 + 17 * smooth_(80, 205, lerp(x1, 215, i / 30))), (lerp(x1, 215, i / 30), a, -.17 + 15 * smooth_(80, 205, lerp(x1, 215, i / 30)))] for i in range(31)], gr, False, False)
    v.obj("verge"); return rd


def smooth_(a, b, x):
    u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u)


def hills(col=((.075, .040, .020), (.026, .034, .018), (.100, .036, .014)), n=3400, haze=(.10, .085, .10), z=1.0, snow=False):
    """wooded hills round the end of the road: many round tree tops"""
    h = lambda x, y: (30 * math.exp(-((x - 230) / 62) ** 2) * (.72 + .28 * math.sin(y * .021 + 1)) + 12 * math.exp(-((abs(y - MID) - 85) / 40) ** 2) * smooth_(20, 110, x)) * z; m = city.stone("hillside", (.050, .036, .018) if not snow else (.42, .46, .54), .2, .4); g = Mesh(); rows = []
    for i in range(34):
        x = 66 + i * 6.2; rows.append([(x, MID - 170 + j * 8.7, h(x, MID - 170 + j * 8.7) - 1.0) for j in range(40)])
    g.loft(rows, m, False, False); g.obj("hill"); ms = [material("tops%d%d" % (k, snow), None, Base_Color=(*[lerp(v, w, .25) for v, w in zip(c, haze)], 1), Roughness=.95) for k, c in enumerate(col)]; t = Mesh()
    for i in range(n):
        x = 84 + 150 * rnd(i, 1); y = MID + (rnd(i, 2) - .5) * 300
        if abs(y - MID) < HALF + 5 + 2 * rnd(i, 8):
            continue
        s = 1.0 + 1.5 * rnd(i, 3) ** 2; m = ms[int(rnd(i, 4) * 3) % 3]; b = h(x, y) - 1
        if rnd(i, 5) > .25:
            t.ball((x, y, b + s * 1.1), (s, s, s * 1.15), m, 8, 5)
        else:
            t.cyl((x, y, b), (x, y, b + s * 2.7), s * .80, m, 8, .05, False)
    t.obj("woods")


CLEAR = None                                                                  # (x0, x1): our kerb without posts and meters, so that nothing stands before the actors


def globe_lamp(M, x, y, on=1.0, real=True, k=1.0):
    p = Mesh(); T = Matrix.Translation((x, y, 0)); p.lathe([(.19, 0), (.19, .10), (.13, .17), (.115, .62), (.075, .72), (.058, .84), (.048, 3.35), (.085, 3.42), (.06, 3.50), (.10, 3.58), (.13, 3.64), (.02, 3.66)], M["iron"], 18, T); p.obj("post"); g = Mesh(); g.ball((x, y, 3.86), (.225, .225, .235), glow("globe%.2f" % on, (1, .64, .30), 7.5 * on + .02), 26, 18); o = g.obj("globe"); o.visible_shadow = False; c = Mesh(); c.lathe([(.06, 4.08), (.05, 4.13), (.001, 4.22)], M["iron"], 14, T); c.obj("finial")
    if on and real:
        light("POINT", (x, y, 3.86), 260 * k * on, (1, .60, .28), .22, name="post"); light("SPOT", (x, y, 3.80), 520 * k * on, (1, .60, .28), .20, look=(x, y - .02, 0), spot=112, blend=.8, name="postcone")
    elif on:
        light("POINT", (x, y, 3.86), 150 * k * on, (1, .60, .28), .22, name="postfar", shadow=False)


def pole(xs, y=FARY + WALK - .55, z=8.4):
    """wooden poles and slack wires, along and over the road"""
    w = city.stone("polewood", (.085, .060, .045), 4, .7); ir = flat("wire", (.006, .006, .008), .6); p = Mesh(); u = Mesh(); off = (-.95, -.35, .35, .95)
    for x in xs:
        p.cyl((x, y, 0), (x, y, z + .5), .15, w, 12, .11); p.box((x, y, z), (.10, 2.2, .13), w); p.box((x, y, z - .8), (.09, 1.5, .11), w); [p.cyl((x, y + o, z + .06), (x, y + o, z + .19), .035, flat("insul", (.15, .30, .28), .2), 8) for o in off]

    def cat(a, b, s, r=.011):
        a, b = Vector(a), Vector(b); q = [a.lerp(b, i / 16) - Vector((0, 0, s * 4 * (i / 16) * (1 - i / 16))) for i in range(17)]
        for c, d in zip(q, q[1:]):
            u.cyl(c, d, r, ir, 5, cap=False)
    for a, b in zip(xs, xs[1:]):
        for i, o in enumerate(off):
            cat((a, y + o, z + .19), (b, y + o, z + .19), .55 + .12 * i)
        cat((a, y, z - .7), (b, y, z - .7), .8, .022)
    for i, x in enumerate(xs):
        cat((x, y + .3, z - .75), (x + (3.2 if i % 2 else -2.6), -.1, 6.4), .35)
        if i % 2 == 0:
            cat((x, y + .3, z - .2), (x + 5.5, -.1, 6.9), .5)
    p.obj("poles"); u.obj("wires")


def signal(x, red=True):
    """traffic lights hung over the crossing"""
    q = Mesh(); y = flat("sigyellow", (.42, .24, .02), .5); b = flat("sigblack", (.01, .01, .01), .5); ir = flat("wire", (.006, .006, .008), .6); q.cyl((x, -WALK, 6.2), (x, FARY + WALK, 6.2), .014, ir, 6)
    for i, yy in enumerate((MID + 2.2, MID - 2.2)):
        q.cyl((x, yy, 6.2), (x, yy, 5.85), .02, ir, 6); q.box((x, yy, 5.40), (.30, .32, .92), y)
        for k, c in enumerate(((1, .03, .02), (1, .5, .03), (.05, .9, .3))):
            z = 5.69 - k * .29; on = (k == 0) == red and k != 1; q.lathe([(.001, .165), (.105, .165)], glow("sig%d%d" % (k, on), c, 14 if on else .05), 18, Matrix.Translation((x, yy, z)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")); q.lathe([(.12, .15), (.12, .30)], b, 18, Matrix.Translation((x, yy, z)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))
    q.obj("signal")


def furniture(M, winter=False, tubs=None):
    """mailbox, hydrant, bench, meters, bins, flower tubs"""
    city.hydrant(-5.4, -WALK + .5); bl = flat("usblue", (.018, .055, .22), .35, 0, Coat_Weight=.4); q = Mesh(); X, Y = 8.3, -WALK + .60; q.loft([[(X - .28, Y + .25 * math.cos(a), .95 + .25 * max(0, math.sin(a)) if math.sin(a) >= 0 else .25) for a in [math.pi * i / 12 for i in range(13)] + [math.pi * 1.25, math.pi * 1.75]], [(X + .28, Y + .25 * math.cos(a), .95 + .25 * max(0, math.sin(a)) if math.sin(a) >= 0 else .25) for a in [math.pi * i / 12 for i in range(13)] + [math.pi * 1.25, math.pi * 1.75]]], bl, True, True, False); [q.box((X + a, Y + b, .12), (.05, .05, .26), bl) for a in (-.24, .24) for b in (-.2, .2)]; q.box((X, Y - .255, 1.0), (.42, .02, .10), flat("mailslot", (.01, .02, .07), .5)); q.obj("mailbox", None, .008); text("MAIL", .15, flat("mailw", (.8, .8, .8), .6), .001, None, (X, Y - .262, .72), font=F("Poppins-Black.ttf"), bevel=0)
    wd = city.wood("bench", (.10, .20, .12), 1.0, .5); b = Mesh()
    for bx in (-9.6, 13.2):
        for i in range(4):
            b.box((bx, -.75 - i * .11, .45), (1.6, .09, .035), wd)
        for i in range(3):
            b.box((bx, -.66 + .02 * i, .60 + i * .13), (1.6, .03, .10), wd)
        for s in (-1, 1):
            b.box((bx + s * .7, -.90, .22), (.05, .45, .44), M["iron"]); b.box((bx + s * .7, -.63, .60), (.05, .05, .60), M["iron"])
    for mx in range(-24, 34, 6):
        if CLEAR and CLEAR[0] < mx + .5 < CLEAR[1]:
            continue
        b.cyl((mx + .5, -WALK + .30, 0), (mx + .5, -WALK + .30, 1.05), .028, M["iron"], 10); b.ball((mx + .5, -WALK + .30, 1.18), (.085, .06, .13), flat("meter", (.20, .21, .23), .3, .8), 14, 10)
    for tx, ty in tubs or ((-2.9, -.65), (1.9, -.65), (10.6, -.7), (17.6, -.7), (-13, -.7)):
        b.lathe([(.18, 0), (.26, .40), (.28, .42), (.24, .42), (.23, .36), (.001, .36)], flat("tub", (.22, .10, .055), .8), 20, Matrix.Translation((tx, ty, 0)))
        if winter:                                                            # a small clipped bush
            for i in range(420):
                a, u = 6.28 * rnd(i + tx, 1), rnd(i, 2); h = 1 - u ** .6; r = .21 * (1 - .85 * h) * (.85 + .3 * rnd(i, 5)); c = Vector((tx + r * math.cos(a), ty + r * math.sin(a), .40 + .50 * h)); d = Vector((math.cos(a), math.sin(a), .5)) * .045; e = Vector((-math.sin(a), math.cos(a), .2 * (rnd(i, 6) - .5))) * .020; b.add([c - e, c + d * .4 - e * .3, c + d, c + e], [(0, 1, 2, 3)], flat("boxbush", (.018, .050, .022), .8))
            b.ball((tx, ty, .46), (.17, .17, .16), flat("boxbush", (.018, .050, .022), .8), 12, 8); b.ball((tx, ty, .62), (.10, .10, .16), flat("boxbush", (.018, .050, .022), .8), 12, 8); continue
        for i in range(26):
            a = 6.28 * rnd(i + tx, 1); r = .24 * rnd(i, 2) ** .5; b.ball((tx + r * math.cos(a), ty + r * math.sin(a), .44 + .14 * rnd(i, 3)), (.045, .045, .038), flat("flower%d" % (i % 4), ((.75, .20, .02), (.60, .03, .03), (.78, .52, .05), (.05, .12, .03))[i % 4], .8), 8, 6)
    b.obj("things")


def fallen(n=900, x0=-30, x1=60, seed=5.0):
    """leaves along the kerb and on the pavement"""
    q = Mesh(); ms = [flat("fl%d" % k, c, .85) for k, c in enumerate(((.42, .13, .015), (.30, .055, .012), (.46, .24, .03), (.16, .07, .02)))]
    for i in range(n):
        x = lerp(x0, x1, rnd(i, seed)); u = rnd(i, seed + 1); y = (-WALK - .35 - 1.6 * u ** 2.2) if i % 3 else (-.3 - 4.0 * u); y = y if i % 5 else FARY - y; z = (.012 if -WALK < y or y < FARY + WALK else -CURB + .012); s = .040 + .035 * rnd(i, 7); R = Matrix.Rotation(rnd(i, 8) * 6.28, 3, "Z") @ Matrix.Rotation((rnd(i, 9) - .5) * .7, 3, "X"); q.add([Vector((x, y, z + .012)) + R @ Vector(v) for v in ((-s, 0, 0), (-.2 * s, -.6 * s, 0), (s, 0, 0), (-.2 * s, .6 * s, 0))], [(0, 1, 2, 3)], ms[i % 4])
    q.obj("fallen")


def snow_all(amount, n=1, skip=("snow", "smoke", "skin", "cloth", "ink", "wire", "glass", "beard", "hair")):
    """snow on everything that looks up: ledges, awnings, roofs, cars, road; amount 0..1, or one value per frame.
    Call it before the figures are made."""
    vals = [amount] * n if isinstance(amount, (int, float)) else list(amount)
    for m in list(bpy.data.materials):
        if not m.use_nodes or any(k in m.name for k in skip):
            continue
        t = m.node_tree; bs = next((q for q in t.nodes if q.type == "BSDF_PRINCIPLED"), None)
        if bs is None or bs.inputs["Emission Strength"].default_value > 1.2 and not bs.inputs["Emission Strength"].is_linked:
            continue
        n_ = Nodes(t); g = n_("ShaderNodeNewGeometry"); z = n_("ShaderNodeSeparateXYZ", Vector=g.outputs["Normal"]).outputs[2]; q = n_("ShaderNodeTexNoise", Vector=g.outputs["Position"], Scale=1.1, Detail=6, Roughness=.6); road_ = "road" in m.name
        v = t.nodes.new("ShaderNodeValue"); v.outputs[0].default_value = vals[0]
        if max(vals) - min(vals) > 1e-6:
            curve(t, 'nodes["%s"].outputs[0].default_value' % v.name, 0, vals)
        # the pavement of the road keeps two dark wheel tracks on each side
        cover = n_.ramp(n_.math("ADD", n_.math("MULTIPLY", v.outputs[0], 1.25 if not road_ else 1.0), n_.math("SUBTRACT", q, .72 if not road_ else .78)), [(.10, 0), (.24, 1)])
        if road_:
            y = n_.math("ABSOLUTE", n_.math("SUBTRACT", n_("ShaderNodeSeparateXYZ", Vector=g.outputs["Position"]).outputs[1], MID)); w = n_.math("MINIMUM", n_.math("ABSOLUTE", n_.math("SUBTRACT", y, .85)), n_.math("ABSOLUTE", n_.math("SUBTRACT", y, 2.35))); cover = n_.math("MULTIPLY", cover, n_.math("ADD", .18, n_.math("MULTIPLY", n_.ramp(n_.math("ADD", w, n_.math("MULTIPLY", n_.math("SUBTRACT", q, .5), .5)), [(.18, 0), (.42, 1)]), .82)))
        f = n_.math("MULTIPLY", cover, n_.ramp(z, [(.42, 0), (.72, 1)])); c = bs.inputs["Base Color"]; src = c.links[0].from_socket if c.is_linked else tuple(c.default_value); n_.put(bs, "Base Color", n_.mix(f, src, (.74, .79, .88, 1)))
        r = bs.inputs["Roughness"]; rs = r.links[0].from_socket if r.is_linked else r.default_value; n_.put(bs, "Roughness", n_.math("ADD", n_.math("MULTIPLY", rs, n_.math("SUBTRACT", 1.0, f)), n_.math("MULTIPLY", f, .72))); me = bs.inputs["Metallic"]
        if not me.is_linked and me.default_value > 0:
            n_.put(bs, "Metallic", n_.math("MULTIPLY", me.default_value, n_.math("SUBTRACT", 1.0, f)))


def seasons(n, which, spots):
    """three dresses for every tree; which(frame) -> "green", "red" or None"""
    out = {}
    for k, c in (("green", (.050, .115, .022)), ("red", (.42, .085, .012))):
        old = set(o.name for o in bpy.data.objects)
        for x, y, sd, h in spots:
            maple(x, y, h, sd, c, 2600)
        new = [o for o in bpy.data.objects if o.name not in old]; out[k] = [o for o in new if o.name.startswith("leaves")]
        if k == "red":
            [setattr(o, "hide_render", True) for o in new if not o.name.startswith("leaves")]
    for k, os_ in out.items():
        for o in os_:
            curve(o, "hide_render", 0, [0.0 if which(i) == k else 1.0 for i in range(n)])


def maple(x, y, h=6.4, seed=1.0, col=(.42, .085, .012), dens=1500):
    return city.tree(x, y, h, seed, col, dens)


def parked(skip=()):
    """cars that belong to nobody in the story"""
    out = []
    for i, (st, x, y, yaw, col) in enumerate((("sedan", -15.5, 1, math.pi, (.42, .37, .27)), ("coupe", 23.5, 1, math.pi, (.10, .16, .13)), ("sedan", 30.5, 1, math.pi, (.20, .030, .025)), ("sedan", 14.0, 0, 0, (.10, .15, .22)), ("coupe", 26.0, 0, 0, (.36, .30, .20)), ("sedan", 40.0, 0, 0, (.32, .32, .33)))):
        if i in skip:
            continue
        c = cars.flash_car(st, col); c.root.location = (x, MID + (HALF - 1.12) * (1 if y else -1), -CURB); c.root.rotation_euler = (0, 0, yaw); out.append(c)
    return out


def street(lit=1.0, lamps=1.0, uplit=None, trees=True, wet=1.0, skip=(), near=(-4.6, 9.0), leaves=(.42, .085, .012), parks=True, far=True, tubs=None, real=((-10.6, 0), (-1.0, 0), (9.6, 0), (19.0, 0), (3.6, 1), (15.0, 1))):
    """the whole Main Street; returns materials and {number or name: Shop}"""
    M = city.mats(); S = {}; w0 = sum(s["w"] for s in NAMES[:4]) + NAMES[4]["w"] / 2; x = -w0
    for s in NAMES:
        s = dict(s); s["lit"] = lit
        if uplit is not None:
            s["uplit"] = uplit(s) or ()
        c = x + s["w"] / 2; x += s["w"]; S[s.get("num") or s["sign"]] = Shop(s, c)
    x = -20.0
    for k in range(9):
        s = dict(OTHER[k % 6]); s["lit"] = lit
        if uplit is not None:
            s["uplit"] = uplit(s) or ()
        c = x + s["w"] / 2; x += s["w"]; S["B%d" % k] = Shop(s, c, "B")
    ground(M, wet=wet); hills(); pole([-26, -4, 18, 40, 62]); signal(45.0); furniture(M, not trees and leaves is None, tubs); fallen() if trees else None
    if trees:
        for x, y, sd, h in ((-12.6, -WALK + .75, 2.0, 6.0), (12.2, -WALK + .75, 3.0, 6.4), (25.5, -WALK + .75, 4.0, 6.0), (-6.5, FARY + WALK - .8, 5.0, 6.2), (9.0, FARY + WALK - .8, 6.0, 6.6), (27.0, FARY + WALK - .8, 7.0, 6.2)):
            maple(x, y, h, sd, leaves, 3400 if leaves else 0)
    for i, x in enumerate((-20.2, -10.6, -1.0, 9.6, 19.0, 29.0, 39.0, 50.0, 62.0)):
        X = x if not CLEAR or not CLEAR[0] < x < CLEAR[1] else (CLEAR[0] if x < sum(CLEAR) / 2 else CLEAR[1])
        globe_lamp(M, X, -WALK + .42, lamps, (x, 0) in real)
    for i, x in enumerate((-18.0, -7.6, 3.6, 15.0, 25.0, 36.0, 47.0, 60.0)):
        globe_lamp(M, x, FARY + WALK - .42, lamps, (x, 1) in real)
    parked(skip) if parks else None
    if lit:
        for k in (23, 25, 27, "B1", "B2"):
            s = S[k]; y = 1 if s.side == "A" else -1; light("AREA", (s.x, 1.0 * y + (0 if y > 0 else FARY), 2.2), 34 * lit, (1, .56, .24), 2.4, look=(s.x, -3.4 * y + (0 if y > 0 else FARY), .0), name="shoplight", shadow=False)
        x = S[25].flat_x; light("POINT", (x, -.55, 3.1), 16 * lit, (1, .6, .27), .07, name="lantern")
    lantern(M, S[25].flat_x, 3.12); return M, S


def lantern(M, x, z, y=0.0):
    l = Mesh(); l.cyl((x, y - .34, z + .14), (x, y, z + .20), .014, M["iron"]); l.box((x, y - .36, z - .02), (.19, .19, .02), M["iron"]); l.box((x, y - .36, z - .28), (.14, .14, .02), M["iron"]); l.box((x, y - .36, z + .04), (.12, .12, .10), M["iron"], taper=.3); [l.cyl((x + a * .08, y - .36 + c * .08, z - .02), (x + a * .06, y - .36 + c * .06, z - .28), .007, M["iron"], 6) for a in (-1, 1) for c in (-1, 1)]; l.obj("lantern"); u = Mesh(); u.ball((x, y - .36, z - .14), (.04, .04, .06), glow("bulb", (1, .62, .28), 20)); o = u.obj("bulb"); o.visible_shadow = False


def ground_z(S25x=None):
    """height of the ground; S25x = middle of the door to the flats"""
    def z(x, y):
        if S25x is not None and abs(x - S25x) < .64:
            if y > -.40:
                return .32
            if y > -.76:
                return .16
        return 0.0 if (y > -WALK - .22 or y < FARY + WALK + .22) else -CURB
    return z


def sky_dusk(k=1.0):
    """the last gold light: teal above, orange over the hills at the end of the road"""
    city.sky((.018, .042, .085), (.085, .085, .115), (.62, .23, .070), .72 * k, .62, sun=((1, -.10, .06), (1.0, .46, .13), 1.2)); o = light("SUN", (0, 0, 9), 2.1 * k, (1.0, .50, .20), .035, look=Vector((0, 0, 9)) + Vector((-1, .34, -.24)), name="lastsun"); light("AREA", (-9, MID, 9), 300 * k, (.42, .52, 1.0), 7, look=(3, MID, 0), name="skyfill"); return o


def sky_winter(k=1.0):
    city.sky((.004, .008, .024), (.012, .026, .066), (.040, .070, .14), 1.05 * k, .55); light("AREA", (-8, MID - 5, 13), 1150 * k, (.36, .52, 1.0), 6, look=(5, MID, 0), name="moon")


def sky_morning(k=1.0):
    city.sky((.10, .20, .42), (.36, .40, .50), (1.0, .66, .38), 1.0 * k, .6, sun=((1, -.35, .12), (1.0, .66, .32), 1.6)); light("SUN", (0, 0, 9), 3.0 * k, (1.0, .66, .38), .03, look=Vector((0, 0, 9)) + Vector((-1, .55, -.38)), name="lastsun"); light("AREA", (-9, MID, 9), 420 * k, (.55, .68, 1.0), 7, look=(3, MID, 0), name="skyfill")
