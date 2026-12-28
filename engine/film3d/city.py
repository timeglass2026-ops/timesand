"""film3d.city: a brownstone street built by code: brick with real relief, worn stone, iron railings, lit rooms behind
curtains, wet asphalt, lamps, trees, fire escapes, the far city and the sky."""
import math

import bpy
from mathutils import Matrix, Vector

from base import Mesh, Nodes, animate, clamp, empty, flat, glow, lerp, link, material, noise, prop, rnd, text

W, GAP = 6.6, 0.0                       # width of one house
NUMS = (21, 23, 25, 27, 29)
BRICKS = {21: ((.17, .055, .035), (.095, .032, .025)), 23: ((.105, .062, .042), (.065, .040, .030)), 25: ((.24, .035, .030), (.125, .016, .018)),
          27: ((.20, .085, .040), (.115, .045, .026)), 29: ((.13, .040, .045), (.075, .022, .028))}
DOORS = {21: (.035, .075, .055), 23: (.16, .030, .025), 25: (.115, .022, .018), 27: (.030, .050, .095), 29: (.10, .055, .020)}
AO = True
SIDEWALK, CURB, ROAD = 5.4, .16, 8.4    # depths
LAND, RUN, STEPS, BASE = 1.15, .33, 7, 1.28          # the stoop


# ------------------------------------------------------------------ materials
def _box_uv(n, k=1.0):
    """wall coordinates in metres whatever way the wall faces"""
    g = n("ShaderNodeNewGeometry"); p = n("ShaderNodeSeparateXYZ", Vector=g.outputs["Position"]); m = n("ShaderNodeSeparateXYZ", Vector=g.outputs["True Normal"])
    side = n.math("GREATER_THAN", n.math("ABSOLUTE", m.outputs[0]), .5)
    u = n.math("ADD", n.math("MULTIPLY", p.outputs[0], n.math("SUBTRACT", 1.0, side)), n.math("MULTIPLY", p.outputs[1], side))
    return n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", u, k), Y=n.math("MULTIPLY", p.outputs[2], k)).outputs[0], p


def brick(name, a, b, mortar=(.075, .062, .058)):
    def build(n, bs):
        uv, p = _box_uv(n)
        t = n("ShaderNodeTexBrick", Vector=uv, Color1=(*a, 1), Color2=(*b, 1), Mortar=(*mortar, 1), Scale=1.0, Mortar_Size=.0085, Mortar_Smooth=.25, Bias=-.1, Brick_Width=.235, Row_Height=.078)
        t.offset = .5
        big = n("ShaderNodeTexNoise", Vector=uv, Scale=.55, Detail=5, Roughness=.65)
        fine = n("ShaderNodeTexNoise", Vector=uv, Scale=26, Detail=6, Roughness=.7)
        streak = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(2.2, .16, 1)).outputs[0], Scale=2.0, Detail=4)
        c = n.mix(n.ramp(big, [(.30, 0), (.72, 1)]), n.mix(.5, t.outputs[0], (*[v * .42 for v in a], 1)), t.outputs[0])
        c = n.mix(n.math("MULTIPLY", n.ramp(streak, [(.50, 0), (.72, 1)]), .45), c, (*[v * .28 for v in b], 1))
        c = n.mix(n.math("MULTIPLY", n.ramp(fine, [(.35, 0), (.75, 1)]), .28), c, (*[min(1, v * 1.9) for v in a], 1))
        ao = n("ShaderNodeAmbientOcclusion", Distance=.55); ao.samples = 8
        if AO:
            c = n.mix(n.ramp(ao.outputs[1], [(.25, .85), (.85, 0)]), c, (.012, .008, .010, 1))
        n.put(bs, "Base Color", c)
        h = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, t.outputs[1]), 1.0), n.math("MULTIPLY", fine, .55))
        n.put(bs, "Normal", n("ShaderNodeBump", Height=h, Strength=.75, Distance=.014).outputs[0])
        n.put(bs, "Roughness", n.ramp(fine, [(.2, .62), (.8, .92)]))
    return material(name, build)


def stone(name, col, scale=1.0, bump=.35, slabs=None, wet=False, rough=(.55, .9), cracks=1.0):
    """worn limestone / concrete; slabs = size of paving slabs with cracks; wet leaves shining puddles"""
    def build(n, bs):
        g = n("ShaderNodeNewGeometry"); P = g.outputs["Position"]
        a = n("ShaderNodeTexNoise", Vector=P, Scale=1.3 * scale, Detail=7, Roughness=.68)
        f = n("ShaderNodeTexNoise", Vector=P, Scale=38 * scale, Detail=5, Roughness=.75)
        c = n.mix(n.ramp(a, [(.30, 0), (.70, 1)]), (*[v * .58 for v in col], 1), (*[min(1, v * 1.12) for v in col], 1))
        c = n.mix(n.math("MULTIPLY", n.ramp(f, [(.40, 0), (.72, 1)]), .35), c, (*[v * .45 for v in col], 1))
        h = n.math("MULTIPLY", f, .6)
        r = n.ramp(f, [(.2, rough[0]), (.8, rough[1])])
        if slabs:
            s = n("ShaderNodeSeparateXYZ", Vector=P)
            lines = None
            for i, size in ((0, slabs[0]), (1, slabs[1])):
                q = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("DIVIDE", s.outputs[i], size)), .5))
                e = n.math("GREATER_THAN", q, .5 - .012 / size)
                lines = e if lines is None else n.math("MAXIMUM", lines, e)
            warp = n("ShaderNodeVectorMath", operation="ADD"); n.put(warp, 0, P); n.put(warp, 1, n("ShaderNodeVectorMath", operation="SCALE").outputs[0])
            sc = warp.inputs[1].links[0].from_node; n.put(sc, 0, n("ShaderNodeTexNoise", Vector=P, Scale=2.4, Detail=4).outputs[1]); n.put(sc, 3, .55)
            v = n("ShaderNodeTexVoronoi", Vector=warp.outputs[0], Scale=.62); v.feature = "DISTANCE_TO_EDGE"
            crack = n.math("MULTIPLY", n.math("LESS_THAN", v.outputs[0], .010 * cracks), n.ramp(a, [(.46, 0), (.52, 1)]))
            d = n.math("MAXIMUM", lines, crack)
            c = n.mix(n.math("MULTIPLY", d, .88), c, (.010, .008, .010, 1))
            h = n.math("SUBTRACT", h, n.math("MULTIPLY", d, 1.6))
        if wet:
            pd = n("ShaderNodeTexNoise", Vector=P, Scale=.85, Detail=4, Roughness=.55)
            w = n.ramp(pd, [(.49, 0), (.60, 1)])
            c = n.mix(n.math("MULTIPLY", w, .55), c, (*[v * .22 for v in col], 1))
            r = n.math("ADD", n.math("MULTIPLY", r, n.math("SUBTRACT", 1.0, w)), n.math("MULTIPLY", w, .13))
            h = n.math("MULTIPLY", h, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", w, .85)))
        ao = n("ShaderNodeAmbientOcclusion", Distance=.45); ao.samples = 8
        if AO:
            c = n.mix(n.ramp(ao.outputs[1], [(.2, .8), (.8, 0)]), c, (*[v * .10 for v in col], 1))
        n.put(bs, "Base Color", c); n.put(bs, "Roughness", r)
        n.put(bs, "Normal", n("ShaderNodeBump", Height=h, Strength=bump, Distance=.01).outputs[0])
    return material(name, build)


def asphalt():
    def build(n, bs):
        P = n("ShaderNodeNewGeometry").outputs["Position"]
        a = n("ShaderNodeTexNoise", Vector=P, Scale=.42, Detail=6, Roughness=.6); f = n("ShaderNodeTexNoise", Vector=P, Scale=70, Detail=3, Roughness=.8)
        st = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=P, Scale=(.10, 1.6, 1)).outputs[0], Scale=1.2, Detail=5)
        w = n.ramp(a, [(.36, 0), (.60, 1)])
        c = n.mix(n.ramp(f, [(.35, 0), (.75, 1)]), (.010, .010, .013, 1), (.040, .038, .042, 1))
        n.put(bs, "Base Color", n.mix(n.math("MULTIPLY", w, .7), c, (.006, .006, .008, 1)))
        r = n.math("ADD", n.math("MULTIPLY", w, -.42), n.math("ADD", .56, n.math("MULTIPLY", st, .16)))
        n.put(bs, "Roughness", n.math("MAXIMUM", r, .10))
        n.put(bs, "Specular IOR Level", .65)
        n.put(bs, "Normal", n("ShaderNodeBump", Height=n.math("MULTIPLY", f, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", w, .88))), Strength=.42, Distance=.01).outputs[0])
    return material("asphalt", build)


def wood(name, col, k=1.0, rough=.42, along=2):
    """along: the axis the grain runs along"""
    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Object"]
        g = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=P, Scale=tuple(.7 * k if a == along else 9 * k for a in range(3))).outputs[0], Scale=2.2, Detail=6, Roughness=.6)
        n.put(bs, "Base Color", n.mix(n.ramp(g, [(.30, 0), (.70, 1)]), (*[v * .45 for v in col], 1), (*[min(1, v * 1.25) for v in col], 1)))
        n.put(bs, "Roughness", rough); n.put(bs, "Coat Weight", .35)
        n.put(bs, "Normal", n("ShaderNodeBump", Height=g, Strength=.18, Distance=.01).outputs[0])
    return material(name, build)


def room():
    """a lit room seen through a window: the object's "lit" (0..1) turns it on, "hue" picks the lamp"""
    def build(n, bs):
        at = lambda k: n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=k).outputs[2]
        uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"])
        lamp = n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n("ShaderNodeVectorMath", operation="LENGTH").outputs[1], 1.35))
        ln = lamp.node.inputs[1].links[0].from_node.inputs[0].links[0].from_node
        sub = n("ShaderNodeCombineXYZ", X=n.math("SUBTRACT", uv.outputs[0], .55), Y=n.math("MULTIPLY", n.math("SUBTRACT", uv.outputs[2], .74), .8)); n.put(ln, 0, sub.outputs[0])
        k = n.math("ADD", .10, n.math("POWER", n.math("MAXIMUM", lamp, 0.0), 2.4))

        def rect(x, y, w, h):                                                  # a picture and a cupboard on the far wall
            return n.math("MULTIPLY", n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", uv.outputs[0], x)), w), n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", uv.outputs[2], y)), h))
        k = n.math("MULTIPLY", k, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", rect(.36, .60, .075, .085), .72))); k = n.math("MULTIPLY", k, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", rect(.72, .30, .15, .20), .62)))
        c = n.mix(at("hue"), (1.0, .47, .14, 1), (.62, .74, 1.0, 1))
        n.put(bs, "Base Color", (.05, .04, .04, 1)); n.put(bs, "Emission Color", c)
        n.put(bs, "Emission Strength", n.math("MULTIPLY", n.math("MULTIPLY", k, 3.1), at("lit")))
    return material("room", build)


def glass():
    def build(n, bs):
        w = n("ShaderNodeTexNoise", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=1.3, Detail=2)
        n.put(bs, "Base Color", (.02, .025, .035, 1)); n.put(bs, "Roughness", .06); n.put(bs, "Alpha", .24); n.put(bs, "Specular IOR Level", .9)
        n.put(bs, "Normal", n("ShaderNodeBump", Height=w, Strength=.05, Distance=.2).outputs[0])
    m = material("glass", build)
    m.surface_render_method = "BLENDED"
    m.use_transparent_shadow = True
    return m


def mats():
    return dict(lime=stone("lime", (.46, .37, .28)), step=stone("step", (.40, .32, .265), 1.4), walk=stone("walk", (.25, .225, .215), 1.0, .5, (1.55, 1.55), True), curb=stone("curb", (.27, .25, .24)),
                iron=flat("iron", (.012, .012, .016), .38, .6), frame=flat("frame", (.020, .017, .018), .45), dark=flat("dark", (.008, .007, .010), .8), brass=flat("brass", (.95, .60, .20), .28, 1.0),
                curtain=flat("curtain", (.42, .33, .24), .9), white=flat("white", (.75, .72, .66), .7), roof=flat("roof", (.03, .03, .035), .9), glass=glass(), room=room(), asphalt=asphalt())


# ------------------------------------------------------------------ one house
class House:
    """number, x of its middle, storeys above the parlour floor; .windows = [(object, floor, x)] whose "lit" can be animated"""

    def __init__(self, num, x, storeys=3, side=1, detail=True, lit=lambda f, i: 0.0, escape=False, parent=None):
        self.num, self.x, self.windows, self.detail = num, x, [], detail
        M = mats(); self.M = M
        br = brick("brick%d" % num, *BRICKS[num])
        self.base, fh = 1.28, 3.05
        self.H = self.base + 3.35 + storeys * fh
        xs = (-2.1, 0.0, 2.1)
        dx = xs[2] * side                                                     # the door's column
        self.door_x = x + dx
        holes = []                                                            # (x0, x1, z0, z1)
        for i, wx in enumerate(xs):
            if abs(wx - dx) > .1:
                holes.append((wx - .56, wx + .56, self.base + .72, self.base + 2.72, 0, i))
            else:
                holes.append((wx - .92, wx + .92, self.base, self.base + 3.02, -1, i))
        for f in range(storeys):
            z = self.base + 3.35 + f * fh + .62
            for i, wx in enumerate(xs):
                holes.append((wx - .52, wx + .52, z, z + 1.78, f + 1, i))
        wall, st = Mesh(), Mesh()
        # the wall is laid in rows of panels round its openings
        zs = sorted({0.0, self.H} | {h[2] for h in holes} | {h[3] for h in holes})
        for z0, z1 in zip(zs, zs[1:]):
            row = sorted(h for h in holes if h[2] <= z0 + 1e-6 and h[3] >= z1 - 1e-6)
            a = -W / 2
            for h in row + [(W / 2, W / 2, 0, 0)]:
                if h[0] - a > 1e-6:
                    wall.box((x + (a + h[0]) / 2, .15, (z0 + z1) / 2), (h[0] - a, .30, z1 - z0), M["lime"] if z1 <= self.base + 1e-6 else br)
                a = h[1]
        wall.obj("wall%d" % num, parent)
        # bands, cornice, base mould
        st.box((x, -.045, self.base), (W, .13, .16), M["lime"]); st.box((x, -.05, self.base + 3.35), (W, .12, .15), M["lime"])
        for f in range(1, storeys):
            st.box((x, -.025, self.base + 3.35 + f * fh), (W, .06, .09), M["lime"])
        z = self.H
        for k, (d, h) in enumerate(((.10, .16), (.20, .12), (.34, .14), (.46, .10))):
            st.box((x, -d / 2 + .05, z - .42 + sum(q[1] for q in ((.10, .16), (.20, .12), (.34, .14), (.46, .10))[:k]) + h / 2), (W + (.02 if k < 2 else 0), d + .1, h), M["frame"])
        for i in range(12):
            st.box((x - W / 2 + (i + .5) * W / 12, -.12, z - .33), (.10, .22, .20), M["frame"])
        st.box((x, 2.4, z + .02), (W, 5, .1), M["roof"])
        for h in holes:
            if h[4] < 0:
                self._door(st, x + dx, side)
            else:
                self._window(st, x + (h[0] + h[1]) / 2, h[2], h[1] - h[0], h[3] - h[2], h[4], h[5], lit(h[4], h[5]))
        self._stoop(st, x + dx)
        st.obj("stone%d" % num, parent, .012, 2)
        if escape:
            self._escape(x - dx, storeys, fh)

    def _window(self, st, x, z, w, h, f, i, lit):
        M = self.M
        big = f == 0
        st.box((x, -.05, z + h + .13), (w + .42, .16, .26), M["lime"]); st.box((x, -.07, z + h + .28), (w + .54, .22, .07), M["lime"])
        if big:
            st.box((x, -.09, z + h + .15), (.20, .20, .32), M["lime"], taper=1.25)
        st.box((x, -.07, z - .07), (w + .34, .24, .13), M["lime"])
        for s in (-1, 1):
            st.box((x + s * (w / 2 + .085), -.03, z + h / 2), (.17, .10, h), M["lime"])
            st.box((x + s * (w / 2 + .10), -.055, z - .19), (.12, .16, .12), M["lime"])
        fr = Mesh()
        for s in (-1, 1):
            fr.box((x + s * (w / 2 - .035), .15, z + h / 2), (.07, .09, h), M["frame"])
        for zz, t in ((z + .035, .07), (z + h - .035, .07), (z + h * .5, .06)):
            fr.box((x, .15, zz), (w, .09, t), M["frame"])
        fr.box((x, .16, z + h * .25), (.028, .05, h * .5), M["frame"]); fr.box((x, .17, z + h * .75), (.028, .05, h * .5), M["frame"])
        fr.obj("frame", None, .006, 1)
        g = Mesh(); g.add([(x - w / 2, .17, z), (x + w / 2, .17, z), (x + w / 2, .17, z + h), (x - w / 2, .17, z + h)], [(0, 1, 2, 3)], M["glass"]); g.obj("pane")
        # the room: back wall with a lamp, curtains, now and then a plant or a picture
        r = Mesh(); d = 1.25
        r.add([(x - w * .95, d, z - .5), (x + w * .95, d, z - .5), (x + w * .95, d, z + h + .15), (x - w * .95, d, z + h + .15)], [(0, 1, 2, 3)], M["room"])
        for s in (-1, 1):
            r.add([(x + s * w * .95, d, z - .5), (x + s * w * .62, .30, z - .5), (x + s * w * .62, .30, z + h + .15), (x + s * w * .95, d, z + h + .15)], [(0, 1, 2, 3)], M["room"])
        ro = r.obj("room%d_%d_%d" % (self.num, f, i)); ro["lit"] = float(lit); ro["hue"] = 1.0 if rnd(self.num + f * 3.1 + i * 7.7, 2) > .86 else .12 * rnd(i + f * 5, 3)
        ro.visible_shadow = False
        self.windows.append((ro, f, i, (x, z, w, h)))
        if rnd(self.num * 1.7 + f * 2.3 + i, 5) > .22:
            c = Mesh()
            for s in (-1, 1):
                n = 14; open_ = .30 + .16 * rnd(i + f, 8)
                a, b = x + s * w * .5, x + s * w * (.5 - open_)
                rings = [[(lerp(a, b * (1 + 0) if zz > .5 else lerp(b, a, .0), k / n), .24 + .035 * math.sin(k * 2.0), zz2) for k in range(n + 1)] for zz, zz2 in ((1, z + h), (0, z + .02))]
                c.loft(rings, M["curtain"], False, False)
            c.obj("curtain")

    def _door(self, st, x, side):
        M, b, w, h = self.M, self.base, 1.84, 3.02
        d = wood("door%d" % self.num, DOORS[self.num])
        for s in (-1, 1):                                                     # pilasters and the hood
            st.box((x + s * (w / 2 + .17), -.13, b + h / 2), (.34, .26, h), M["lime"]); st.box((x + s * (w / 2 + .17), -.16, b + .14), (.42, .34, .28), M["lime"])
            st.box((x + s * (w / 2 + .17), -.17, b + h - .14), (.44, .36, .16), M["lime"])
        st.box((x, -.14, b + h + .16), (w + .74, .30, .34), M["lime"]); st.box((x, -.24, b + h + .38), (w + .98, .52, .12), M["lime"]); st.box((x, -.20, b + h + .48), (w + .8, .42, .08), M["lime"])
        q = Mesh()
        q.box((x, .24, b + h / 2), (w, .06, h), M["dark"])
        for s in (-1, 1):
            c = x + s * .44
            q.box((c, .17, b + 1.10), (.84, .08, 2.20), d)
            for (zz, hh) in ((.42, .52),):
                q.box((c, .125, b + zz), (.56, .03, hh), d)
            for dz in (.92, 1.98):
                q.box((c, .122, b + dz), (.62, .03, .05), d)
            for ss in (-1, 1):
                q.box((c + ss * .29, .122, b + 1.45), (.05, .03, 1.10), d)
            q.cyl((x + s * .09, .085, b + .92), (x + s * .09, .085, b + 1.42), .018, M["brass"], 10); q.box((x + s * .44, .12, b + .09), (.70, .02, .13), M["brass"])
        q.box((x, .14, b + 2.24), (w, .12, .10), d)
        q.obj("door%d" % self.num, None, .008, 2)
        for s in (-1, 1):                                                     # panes in the doors, lit hall behind
            g = Mesh(); c = x + s * .44; z0, z1 = b + .95, b + 1.95
            g.add([(c - .265, .126, z0), (c + .265, .126, z0), (c + .265, .126, z1), (c - .265, .126, z1)], [(0, 1, 2, 3)], self.M["room"])
            o = g.obj("doorpane%d" % self.num); o["lit"] = .42; o["hue"] = 0.0
        t = Mesh(); t.box((x, .155, b + 2.65), (w - .06, .05, .70), d); t.obj("transom", None, .01)
        text(str(self.num), .62, flat("gold", (1.0, .55, .12), .30, .85, Emission_Color=(1, .5, .12, 1), Emission_Strength=.22), .035, None, (x, .10, b + 2.63), font=FONT, bevel=.010)
        # lantern
        l = Mesh(); z = b + h + .20
        l.cyl((x, -.44, z + .14), (x, -.30, z + .22), .014, M["iron"]); l.box((x, -.46, z - .02), (.20, .20, .02), M["iron"]); l.box((x, -.46, z - .30), (.15, .15, .02), M["iron"]); l.box((x, -.46, z + .04), (.13, .13, .10), M["iron"], taper=.3)
        for a in (-1, 1):
            for c in (-1, 1):
                l.cyl((x + a * .085, -.46 + c * .085, z - .02), (x + a * .065, -.46 + c * .065, z - .30), .007, M["iron"], 6)
        l.obj("lantern"); u = Mesh(); u.ball((x, -.46, z - .15), (.045, .045, .07), glow("bulb", (1, .62, .28), 26)); u.obj("bulb")
        self.lamp = (x, -.55, z - .16)

    def _stoop(self, st, x):
        """seven steps between side walls with iron railings"""
        M, n = self.M, 7
        rise, run, w = self.base / n, .33, 2.5
        for i in range(n):
            y1 = -(LAND - run + (n - 1 - i) * run)
            st.box((x, y1 / 2 - run / 2, rise * (i + .5)), (w, -y1 + run, rise), M["step"])
            st.box((x, y1 - run + .02, rise * (i + 1) - .022), (w + .02, .09, .045), M["step"])
        L = LAND - run + n * run
        for s in (-1, 1):
            xx = x + s * (w / 2 + .15)
            v = [(-1, 0, 0), (-1, -L - .1, 0), (-1, -L - .1, .42), (-1, -LAND + .1, self.base + .30), (-1, 0, self.base + .30)]
            pts = [(xx - .15, y, z) for _, y, z in v] + [(xx + .15, y, z) for _, y, z in v]
            st.add(pts, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) for i in range(5)], M["lime"])
            st.box((xx, -L - .12, .52), (.46, .46, 1.04), M["lime"]); st.box((xx, -L - .12, 1.07), (.56, .56, .09), M["lime"])
            r = Mesh()
            a, b = Vector((xx, -L - .02, 1.12)), Vector((xx, -.38, self.base + .30))
            top = [Vector((xx, -L - .12, 1.12)), Vector((xx, -L - .12, 1.92)), Vector((xx, -L + .1, 1.98)), Vector((xx, -LAND + .02, self.base + 1.14)), Vector((xx, -.02, self.base + 1.14))]
            r.pipe(top[1:], .026, M["iron"]); r.cyl(top[0], top[1], .034, M["iron"]); r.ball(top[1] + Vector((0, 0, .06)), (.06, .06, .06), M["iron"])
            for k in range(1, 15):
                u = k / 15; y = lerp(-L + .1, -LAND + .02, u); zt = lerp(1.98, self.base + 1.14, u); zb = lerp(.42, self.base + .30, clamp((y + L + .1) / (L - LAND + .2)))
                r.cyl((xx, y, zb), (xx, y, zt), .010, M["iron"], 6, cap=False)
                if k % 3 == 1:
                    r.ball((xx, y, (zb + zt) / 2), (.030, .030, .030), M["iron"], 8, 6)
            for k in range(1, 8):
                y = lerp(-LAND + .02, -.02, k / 8); r.cyl((xx, y, self.base + .28), (xx, y, self.base + 1.14), .010, M["iron"], 6, cap=False)
            r.obj("rail")

    def _escape(self, x, storeys, fh):
        """iron fire escape down the front"""
        M = self.M; e = Mesh(); w, d = 2.3, .95
        for f in range(1, storeys + 1):
            z = self.base + 3.35 + (f - 1) * fh + .38
            for i in range(9):
                e.box((x, -.12 - i * d / 9, z), (w, .055, .02), M["iron"])
            for zz in (z + .02, z + .5, z + .95):
                e.pipe([(x - w / 2, -.02, zz), (x - w / 2, -d, zz), (x + w / 2, -d, zz), (x + w / 2, -.02, zz)], .013, M["iron"], 6)
            for i in range(15):
                e.cyl((x - w / 2 + w * i / 14, -d, z), (x - w / 2 + w * i / 14, -d, z + .95), .007, M["iron"], 5, cap=False)
            for s in (-1, 1):
                e.cyl((x + s * w * .42, -.02, z - .5), (x + s * w * .42, -d, z), .014, M["iron"], 6)
            if f < storeys:                                                   # stairs between the landings
                s = 1 if f % 2 else -1
                a, b = Vector((x - s * w * .36, -d * .62, z)), Vector((x + s * w * .30, -d * .62, z + fh))
                for dy in (-.24, .24):
                    e.cyl(a + Vector((0, dy, 0)), b + Vector((0, dy, 0)), .018, M["iron"], 6)
                for i in range(1, 11):
                    p = a.lerp(b, i / 11); e.box(tuple(p), (.16, .46, .015), M["iron"])
        e.obj("escape")


FONT = None


def stoop_z(door_x):
    """how high the ground is at x, y: the pavement, the steps of the house whose door is at door_x, the road"""
    def z(x, y):
        if abs(x - door_x) < 1.27:
            for i in range(STEPS - 1, -1, -1):
                if y >= -(LAND + (STEPS - 1 - i) * RUN) - .03:
                    return BASE / STEPS * (i + 1)
        return 0.0 if y > -SIDEWALK - .15 else -CURB
    return z


# ------------------------------------------------------------------ the street
def ground(M, x0=-46, x1=46):
    g = Mesh()
    g.box(((x0 + x1) / 2, -SIDEWALK / 2, -.10), (x1 - x0, SIDEWALK, .20), M["walk"])
    g.obj("walk")
    c = Mesh(); n = int((x1 - x0) / 1.8)
    for i in range(n):
        c.box((x0 + (i + .5) * 1.8, -SIDEWALK - .10, -.08), (1.785, .22, .19), M["curb"])
    c.obj("curb", None, .02, 2)
    r = Mesh(); y0, y1 = -SIDEWALK - .2, -SIDEWALK - .2 - ROAD
    r.add([(x0, y1, -CURB), (x1, y1, -CURB), (x1, y0, -CURB), (x0, y0, -CURB)], [(0, 1, 2, 3)], M["asphalt"]); r.obj("road")
    far = Mesh(); far.box(((x0 + x1) / 2, y1 - 2.4, -.10), (x1 - x0, 4.6, .20), M["walk"]); far.obj("walk2")


def lamp_post(M, x, y=-SIDEWALK + .42, k=1.0, on=True):
    p = Mesh()
    p.lathe([(.17, 0), (.17, .10), (.12, .16), (.11, .55), (.075, .66), (.055, .75), (.048, 3.5), (.075, 3.56), (.05, 3.64), (.04, 3.9)], M["iron"], 16, Matrix.Translation((x, y, 0)))
    p.lathe([(.05, 3.9), (.17, 4.02), (.18, 4.05), (.02, 4.05)], M["iron"], 16, Matrix.Translation((x, y, 0))); p.lathe([(.27, 4.52), (.20, 4.62), (.10, 4.70), (.02, 4.80)], M["iron"], 16, Matrix.Translation((x, y, 0)))
    p.obj("post")
    g = Mesh(); g.lathe([(.15, 4.06), (.20, 4.25), (.24, 4.52)], glow("lampglass", (1, .66, .32), 9.0 * k if on else .05), 16, Matrix.Translation((x, y, 0))); o = g.obj("lampglass"); o.visible_shadow = False
    return (x, y, 4.3)


def hydrant(x, y=-SIDEWALK + .5):
    m = flat("hydrant", (.42, .028, .022), .42)
    h = Mesh(); T = Matrix.Translation((x, y, 0))
    h.lathe([(.17, 0), (.17, .05), (.12, .07), (.115, .46), (.15, .48), (.15, .52), (.12, .54), (.11, .60), (.06, .68), (.02, .70)], m, 18, T); h.cyl((x - .20, y, .38), (x + .20, y, .38), .05, m, 10); h.cyl((x, y - .19, .36), (x, y, .36), .065, m, 10); h.cyl((x, y, .69), (x, y, .75), .03, m, 6)
    h.obj("hydrant", None, .006)


def tree(x, y, h=6.0, seed=1.0, leaves=(.20, .10, .025), dens=520, snow=False):
    """a street tree: branching trunk and a cloud of leaf cards; bare when dens = 0"""
    bark = stone("bark", (.10, .070, .050), 3.0, .8)
    t = Mesh(); tips = []

    def grow(p, d, L, r, k, s):
        q = p + d * L
        t.cyl(p, q, r, bark, 8, r * .68, False)
        if k == 0:
            tips.append(q); return
        for i in range(3 if k > 1 else 2):
            a = 2 * math.pi * (rnd(s * 3.1 + i, k) + i / 3)
            e = (d + Vector((math.cos(a), math.sin(a), .25)) * (.55 + .30 * rnd(s + i, 7))).normalized()
            grow(q, e, L * (.62 + .16 * rnd(s + i, 9)), r * .62, k - 1, s * 1.7 + i + 1)
    grow(Vector((x, y, 0)), Vector((.03, 0, 1)).normalized(), h * .36, .11, 4, seed)
    t.obj("tree")
    if dens:
        def build(n, bs):
            q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=2.0)
            n.put(bs, "Base Color", n.mix(n.ramp(q, [(.35, 0), (.65, 1)]), (*[v * .5 for v in leaves], 1), (*[min(1, v * 1.8) for v in leaves], 1))); n.put(bs, "Roughness", .7); n.put(bs, "Subsurface Weight", .3)
        lm = material("leaf%.2f" % leaves[0], build); l = Mesh()
        for i in range(dens):
            c = tips[int(rnd(i, seed) * len(tips)) % len(tips)] + Vector((rnd(i, 11) - .5, rnd(i, 12) - .5, rnd(i, 13) - .5)) * 1.5
            s = .055 + .045 * rnd(i, 14); R = Matrix.Rotation(rnd(i, 15) * 6.28, 3, "Z") @ Matrix.Rotation(rnd(i, 16) * 2.5, 3, "X")
            l.add([c + R @ Vector(v) for v in ((-s, 0, 0), (-s * .25, -s * .62, s * .12), (s * .45, -s * .50, s * .10), (s, 0, 0), (s * .45, s * .50, s * .10), (-s * .25, s * .62, s * .12))], [(0, 1, 2, 3), (0, 3, 4, 5)], lm)
        l.obj("leaves")
    g = Mesh(); g.box((x, y, .012), (1.1, 1.1, .03), flat("soil", (.030, .020, .014), .95)); g.obj("soil")
    return tips


def far_city(night=1.0, y=26, seed=0.0, col=(.030, .026, .055)):
    """tall blocks behind the roofs, with a few lit windows"""
    def build(n, bs):
        uv, p = _box_uv(n)
        q = n("ShaderNodeTexBrick", Vector=uv, Color1=(0, 0, 0, 1), Color2=(1, 1, 1, 1), Mortar=(0, 0, 0, 1), Scale=1.0, Mortar_Size=.34, Mortar_Smooth=0, Bias=-.35, Brick_Width=1.5, Row_Height=2.1); q.offset = 0
        n.put(bs, "Base Color", (*col, 1)); n.put(bs, "Roughness", .9)
        n.put(bs, "Emission Color", n.mix(n("ShaderNodeTexNoise", Vector=uv, Scale=.6).outputs[0], (1, .62, .26, 1), (.75, .85, 1, 1)))
        n.put(bs, "Emission Strength", n.math("MULTIPLY", n.ramp(q.outputs[0], [(.55, 0), (.60, 1)]), 1.1 * night))
    m = material("farcity", build); c = Mesh()
    for i in range(15):
        w = 5 + 5 * rnd(i, seed); h = 15 + 26 * rnd(i, seed + 1) ** 1.6
        c.box((-62 + i * 9 + 4 * rnd(i, 3), y + 14 * rnd(i, 4), h / 2), (w, 8, h), m)
        if rnd(i, 5) > .5:
            c.box((-62 + i * 9 + 4 * rnd(i, 3), y + 14 * rnd(i, 4), h + 1.2), (w * .5, 4, 2.4), m)
    c.obj("far")


def across(M, night=1.0, lit=.35):
    """the plain fronts on the other side of the road: they close the view and stand in the puddles"""
    y = -SIDEWALK - .2 - ROAD - 4.7
    br = brick("brick_across", (.12, .05, .038), (.07, .032, .028)); c = Mesh(); r = {0: Mesh(), 1: Mesh()}
    for i in range(-5, 6):
        x = i * 7.0; h = 10.5 + 3 * rnd(i, 1)
        c.box((x, y - .5, h / 2), (6.96, 1.0, h), br); c.box((x, y + .1, h), (7.0, .35, .35), M["frame"])
        for f in range(4):
            for k in range(3):
                wx, z = x - 2.1 + k * 2.1, 1.6 + f * 2.75
                if z + 1.7 > h - .5:
                    continue
                c.box((wx, y + .03, z + 1.80), (1.4, .14, .2), M["lime"]); c.box((wx, y + .03, z - .06), (1.3, .16, .12), M["lime"])
                on = int(rnd(i * 13 + f * 5 + k, 4) < lit)
                r[on].add([(wx + .5, y + .012, z), (wx - .5, y + .012, z), (wx - .5, y + .012, z + 1.7), (wx + .5, y + .012, z + 1.7)], [(0, 1, 2, 3)], M["room"])
    c.obj("across")
    for on, q in r.items():
        if q.v:
            o = q.obj("across_win"); o["lit"] = .55 * on * night; o["hue"] = 0.2


def sky(top, mid, low, k=1.0, cloud=.5, sun=None):
    """an HDRI-like sky: gradient, clouds, a glow where the sun or the city is"""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
    n = Nodes(w.node_tree); bg = next(q for q in n.n if q.type == "BACKGROUND")
    v = n("ShaderNodeTexCoord").outputs["Generated"]; z = n("ShaderNodeSeparateXYZ", Vector=v).outputs[2]
    c = n.ramp(z, [(0.0, low), (.18, mid), (.62, top)])
    cl = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=v, Scale=(1.2, 1.2, 3.6)).outputs[0], Scale=2.1, Detail=7, Roughness=.6)
    c = n.mix(n.math("MULTIPLY", n.ramp(cl, [(.44, 0), (.68, 1)]), cloud), c, (*[min(1, a * 1.6 + b * .7) for a, b in zip(mid, low)], 1))
    if sun:
        d, col, s = sun
        dot = n("ShaderNodeVectorMath", operation="DOT_PRODUCT"); n.put(dot, 0, v); n.put(dot, 1, tuple(Vector(d).normalized()))
        g = n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", dot.outputs[1], 0.0), 26), s)
        c = n.mix(1.0, c, n.mix(g, (0, 0, 0, 1), (*col, 1)), "ADD")
    n.put(bg, "Color", c); n.put(bg, "Strength", k)


def light(kind, loc, energy, col, size=.5, look=None, spot=None, blend=.6, name="L", shadow=True):
    d = bpy.data.lights.new(name, kind); d.energy, d.color = energy, col
    if kind == "SUN":
        d.angle = size
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size, d.spot_blend = math.radians(spot or 60), blend
    d.use_shadow = shadow
    if name in ("key", "rim", "rim2", "fill", "skyfill", "moon", "shoplight", "glowlight"):          # helpers must not show in the air or as spots on paint
        d.volume_factor = 0.0; d.specular_factor = .12 if name in ("key", "shoplight") else 0.0 if name == "glowlight" else .5     # a glow beside a face would be a white disc in the window
    if name in ("post", "lantern", "lamp", "candle", "chandelier", "fire", "picturelight"):                      # a bare bulb this near would burn a patch into the air
        d.volume_factor = .25
    o = link(bpy.data.objects.new(name, d)); o.location = loc
    if look is not None:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def haze(dens=.012, col=(1, 1, 1), box=((-46, -20, -1), (46, 40, 30)), aniso=.35):
    """air you can see light in"""
    m = bpy.data.materials.new("haze"); m.use_nodes = True; n = Nodes(m.node_tree); n.n.clear()
    v = n("ShaderNodeVolumePrincipled"); n.put(v, "Color", (*col, 1)); n.put(v, "Anisotropy", aniso)
    q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=.22, Detail=2)
    n.put(v, "Density", n.math("MULTIPLY", n.ramp(q, [(.25, .35), (.75, 1.0)]), dens))
    out = n("ShaderNodeOutputMaterial"); n.l.new(v.outputs[0], out.inputs["Volume"])
    b = Mesh(); (a, c, e), (f, g, h) = box
    b.box(((a + f) / 2, (c + g) / 2, (e + h) / 2), (f - a, g - c, h - e), m); o = b.obj("haze"); o.visible_shadow = False
    return o


def street(lit=lambda num, f, i: 0.0, night=1.0, far=True, front=True, nums=NUMS):
    M = mats(); H = {}
    for k, num in enumerate(NUMS):
        if num not in nums:
            continue
        H[num] = House(num, (k - 2) * W, 3 if num != 23 else 4, 1, lit=lambda f, i, num=num: lit(num, f, i), escape=num in (23, 29))
    ground(M)
    for x in (-14.6, -3.2, 8.6, 19.5):
        lamp_post(M, x, on=night > 0)
    hydrant(4.9)
    if far:
        far_city(night)
    if front:
        across(M, night)
    return M, H
