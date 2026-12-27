"""film3d.cars: the old pickup, Flash's cars and the tow truck. Every car stands on its own root, nose towards +x, ground at z = 0."""
import math

import bpy
from mathutils import Matrix, Vector

from base import MATS, Mesh, Nodes, animate, clamp, empty, flat, glow, lerp, link, material, prop, rnd


def paint(name, col=None, metal=.45, rough=.30, rust=0.0):
    """car paint under clear coat; col None = read from the object's pr, pg, pb (colours that change with the years)"""
    def build(n, bs):
        if col is None:
            at = lambda k: n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=k).outputs[2]
            c = n("ShaderNodeCombineColor", Red=at("pr"), Green=at("pg"), Blue=at("pb")).outputs[0]
        else:
            c = (*col, 1)
        n.put(bs, "Metallic", metal); n.put(bs, "Roughness", rough); n.put(bs, "Coat Weight", 1.0); n.put(bs, "Coat Roughness", .06)
        if rust:
            P = n("ShaderNodeTexCoord").outputs["Object"]
            a = n("ShaderNodeTexNoise", Vector=P, Scale=2.6, Detail=8, Roughness=.7); q = n.math("MULTIPLY", n.ramp(a, [(.56, 0), (.64, 1)]), rust)
            f = n("ShaderNodeTexNoise", Vector=P, Scale=30, Detail=4)
            c = n.mix(n.math("MULTIPLY", n.ramp(f, [(.3, 0), (.8, 1)]), .22), c, (.03, .035, .03, 1))
            c = n.mix(q, c, n.mix(f.outputs[0], (.10, .032, .012, 1), (.24, .085, .028, 1)))
            n.put(bs, "Metallic", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, q), metal)); n.put(bs, "Roughness", n.math("ADD", rough, n.math("MULTIPLY", q, .45)))
            n.put(bs, "Coat Weight", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, q), .5))
        n.put(bs, "Base Color", c)
    return material(name, build)


def mats():
    return dict(chrome=flat("chrome", (.80, .80, .84), .10, 1.0), rubber=flat("rubber", (.014, .013, .014), .75), white=flat("whitewall", (.68, .65, .58), .6), black=flat("cblack", (.010, .010, .012), .5),
                seat=flat("seat", (.30, .030, .028), .45), tan=flat("tan", (.36, .20, .10), .5), glass=cglass(), head=lampmat("headlamp", (1.0, .86, .62)), tail=lampmat("taillamp", (1.0, .035, .02)), wood=flat("bedwood", (.16, .085, .040), .7))


def lampmat(name, col):
    def build(n, bs):
        a = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="on").outputs[2]
        n.put(bs, "Base Color", (*[.25 + .6 * v for v in col], 1)); n.put(bs, "Roughness", .15); n.put(bs, "Emission Color", (*col, 1)); n.put(bs, "Emission Strength", n.math("MULTIPLY", a, 18.0))
    return material(name, build)


def cglass():
    def build(n, bs):
        n.put(bs, "Base Color", (.02, .03, .035, 1)); n.put(bs, "Roughness", .04); n.put(bs, "Alpha", .26); n.put(bs, "Specular IOR Level", 1.0)
    m = material("carglass", build); m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True
    return m


def rrect(x0, x1, hw, z, n=48, p=5.0, y0=0.0):
    """a rounded rectangle ring at height z"""
    cx, a, out = (x0 + x1) / 2, (x1 - x0) / 2, []
    for i in range(n):
        t = 2 * math.pi * (i + .5) / n
        c, s = math.cos(t), math.sin(t)
        out.append((cx + a * math.copysign(abs(c) ** (2 / p), c), y0 + hw * math.copysign(abs(s) ** (2 / p), s), z))
    return out


def section(x, hw, z0, z1, n=36, p=4.0, y0=0.0, crown=1.0, tuck=1.0):
    """a rounded cross-section at x; crown narrows the top, tuck the bottom"""
    cz, h, out = (z0 + z1) / 2, (z1 - z0) / 2, []
    for i in range(n):
        t = 2 * math.pi * (i + .5) / n
        c, s = math.cos(t), math.sin(t)
        u = math.copysign(abs(s) ** (2 / p), s)
        k = lerp(1, crown, max(0, u) ** 2) * lerp(1, tuck, max(0, -u) ** 2)
        out.append((x, y0 + hw * k * math.copysign(abs(c) ** (2 / p), c), cz + h * u))
    return out


def smooth_rings(st, k=6):
    """stations [(x, hw, z0, z1, p, crown, tuck)] with soft curves in between (Catmull-Rom)"""
    out = []
    for i in range(len(st) - 1):
        a, b, c, d = st[max(0, i - 1)], st[i], st[i + 1], st[min(len(st) - 1, i + 2)]
        for j in range(k):
            u = j / k
            out.append(tuple(.5 * ((2 * q) + (-p + r) * u + (2 * p - 5 * q + 4 * r - s) * u * u + (-p + 3 * q - 3 * r + s) * u ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [st[-1]]


def wheel(r=.36, w=.22, white=True, hub="moon"):
    M = mats(); m = Mesh(); T = Matrix.Rotation(math.pi / 2, 4, "X")
    h = w / 2
    m.lathe([(r * .60, -h), (r * .86, -h * 1.04), (r * .97, -h * .84), (r, -h * .5), (r, h * .5), (r * .97, h * .84), (r * .86, h * 1.04), (r * .60, h)], M["rubber"], 40, T)
    if white:
        for s in (-1, 1):
            m.lathe([(r * .62, s * h * 1.05), (r * .80, s * h * 1.07)] if s > 0 else [(r * .80, s * h * 1.07), (r * .62, s * h * 1.05)], M["white"], 40, T)
    for s in (-1, 1):
        p = [(r * .64, h * .92), (r * .60, h * 1.10), (r * .50, h * .80), (r * .40, h * .86), (r * .22, h * 1.28), (0.001, h * 1.42)] if hub == "moon" else [(r * .64, h * .92), (r * .60, h * 1.08), (r * .52, h * .55), (r * .16, h * .55), (r * .12, h * .95), (.001, h * 1.0)]
        p = [(a, s * b) for a, b in p]
        m.lathe(p if s > 0 else p[::-1], M["chrome"], 40, T)
        if hub != "moon":
            for i in range(10):
                a = math.pi * 2 * i / 10; c, q = math.cos(a), math.sin(a)
                m.box((0, 0, 0), (r * .44, h * .12, r * .085), M["chrome"], Matrix.Translation((c * r * .36, s * h * .80, q * r * .36)) @ Matrix.Rotation(-a, 4, "Y"))
    for i in range(5):                                                       # holes, so that you see it turn
        a = math.pi * 2 * i / 5
        for s in (-1, 1):
            m.ball((math.cos(a) * r * .50, s * h * .86, math.sin(a) * r * .50), (r * .055, .012, r * .055), M["black"], 10, 6)
    return m


class Car:
    """.root moves; .body rocks on its springs; .wheels turn; .lights = objects with "on"; .seat = where the driver sits (body space)"""

    def __init__(self, name):
        self.root = empty(name); self.body = empty(name + "_body", self.root); self.wheels, self.lights, self.tails, self.painted = [], [], [], []
        self.wr, self.base = .36, 2.8

    def put_wheels(self, xs, y, r, w, white=True, hub="moon"):
        self.wr = r
        me = None
        for i, x in enumerate(xs):
            for s in (-1, 1):
                if me is None:
                    o = wheel(r, w, white, hub).obj("wheel", self.root); me = o.data
                else:
                    o = link(bpy.data.objects.new("wheel", me), self.root)
                o.location = (x, s * y, r); self.wheels.append((o, i))

    def lamp(self, x, y, z, r, back=False, M=None):
        M = M or mats(); m = Mesh(); T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2 * (-1 if back else 1), 4, "Y")
        m.lathe([(r * 1.16, -r * .6), (r * 1.20, r * .10), (r * 1.02, r * .20)], M["chrome"], 24, T); m.obj("bezel", self.body)
        g = Mesh(); g.lathe([(r, r * .12), (r * .8, r * .32), (r * .4, r * .44), (.001, r * .48)], M["tail" if back else "head"], 24, T); o = g.obj("lens", self.body); o["on"] = 0.0
        (self.tails if back else self.lights).append(o)

    def drive(self, xs, dt=1 / 60, f0=0, y=None, yaw=None, bump=.5, on=None):
        """xs: place along the road for every frame; the body leans with the acceleration and the wheels turn by the road covered"""
        n = len(xs); v = [(xs[min(i + 1, n - 1)] - xs[max(i - 1, 0)]) / (2 * dt if 0 < i < n - 1 else dt) for i in range(n)]
        acc = [(v[min(i + 1, n - 1)] - v[max(i - 1, 0)]) / (2 * dt) for i in range(n)]
        p = pv = h = hv = 0.0; pit, hh = [], []; dirn = -1 if yaw is not None and math.cos(yaw if isinstance(yaw, (int, float)) else yaw[0]) < 0 else 1
        for i in range(n):
            pv += (-(p - clamp(acc[i], -9, 9) * dirn * -.0060) * 95 - pv * 6.5) * dt; p += pv * dt
            road = bump * .010 * (math.sin(xs[i] * 3.1) + math.sin(xs[i] * 7.7 + 1)) * clamp(abs(v[i]) / 4)
            hv += (-(h - road) * 160 - hv * 8) * dt; h += hv * dt
            pit.append(p); hh.append(h)
        y = [0.0] * n if y is None else ([y] * n if isinstance(y, (int, float)) else y); yaw = [0.0] * n if yaw is None else ([yaw] * n if isinstance(yaw, (int, float)) else yaw)
        self.z = getattr(self, "z", -.16)
        from mathutils import Quaternion
        animate(self.root, [(a, b, self.z) for a, b in zip(xs, y)], [Quaternion((0, 0, 1), a) for a in yaw], f0=f0)
        animate(self.body, [(0, 0, a) for a in hh], [Quaternion((0, 1, 0), a) for a in pit], f0=f0)
        sg = [math.cos(a) for a in yaw]; turn, a = [], 0.0
        for i in range(n):
            a += (xs[i] - xs[max(0, i - 1)]) / self.wr * (1 if sg[i] >= 0 else -1); turn.append(a)
        for o, i in self.wheels:
            animate(o, None, [Quaternion((0, 1, 0), q) for q in turn], f0=f0)
        return v, pit, hh

    def shine(self, k=1.0, tail=.25, beams=True, energy=260, vis=None):
        for o in self.lights:
            o["on"] = k
        for o in self.tails:
            o["on"] = tail
        if beams and k:
            from city import light
            for o in self.lights:
                c = sum((Vector(v.co) for v in o.data.vertices), Vector()) / len(o.data.vertices)
                l = light("SPOT", c + Vector((.08, 0, 0)), energy * k, (1, .84, .60), .05, look=c + Vector((6, 0, -.55)), spot=62, blend=.8, name="beam"); l.parent = self.body

    def colour(self, c):
        for o in self.painted:
            o["pr"], o["pg"], o["pb"] = c


def arch(m, mat, cx, cy, cz, r, w, side, a0=-8, a1=188, bulge=.10, back=.0):
    """a fifties fender: a rounded cover carried round the wheel"""
    rings = []
    for i in range(29):
        u = i / 28; a = math.radians(lerp(a0, a1, u))
        k = 1 + back * max(0, -math.cos(a)) + .05 * max(0, math.cos(a))
        c, s = math.cos(a), math.sin(a); ring = []
        prof = [(-w * .55, r * .985), (-w * .55, r + .055), (-w * .30, r + bulge), (0, r + bulge * 1.18), (w * .30, r + bulge), (w * .50, r + bulge * .52), (w * .56, r + .015), (w * .55, r - .03), (w * .50, r - .02), (0, r + .02)]
        for y, q in prof:
            ring.append((cx + c * q * k, cy + side * y, cz + s * q * (1.0 if s > 0 else .8)))
        rings.append(ring if side > 0 else ring[::-1])
    m.loft(rings, mat, True, True)


def pickup(col=(.050, .115, .105), rust=1.0, hood_open=False, inside=True):
    """a 1950 half-ton that has seen things: 4.7 m, round fenders, plank bed"""
    c = Car("pickup"); M = mats(); P = paint("oldpaint", col, .15, .42, rust); b = Mesh(); R = .39
    ax = (1.48, -1.42)
    # cab: rings lying on top of each other, windows are faces of the same skin
    n = 56
    levels = [(.50, -.62, .74, .70), (.62, -.68, .80, .78), (1.02, -.70, .80, .80), (1.17, -.69, .76, .79), (1.24, -.68, .72, .775), (1.68, -.60, .42, .66), (1.76, -.56, .34, .62), (1.84, -.44, .20, .50), (1.875, -.20, .02, .26)]
    rings = [rrect(x0, x1, hw, z, n, 4.6) for z, x0, x1, hw in levels]

    def win(j, i):
        if j != 4:
            return None
        a = (i + 1) / n * 360 % 360
        if a < 38 or a > 322:                                                 # windscreen
            return M["glass"] if 3 < min(a, 360 - a) or True else None
        if 60 < a < 122 or 238 < a < 300 or 152 < a < 208:                    # doors, back window
            return M["glass"]
        return None
    b.loft(rings, P, True, True, True, None, win)
    # bonnet and nose
    st = smooth_rings([(.70, .60, .62, 1.24, 3.2, .80, 1.0), (1.10, .55, .62, 1.235, 3.0, .74, 1.0), (1.60, .49, .60, 1.19, 2.8, .70, 1.0), (1.95, .43, .58, 1.10, 2.7, .70, 1.0), (2.08, .36, .60, .98, 2.6, .72, 1.0)], 5)
    if hood_open:
        eng = Mesh(); eng.box((1.38, 0, .72), (1.25, .92, .36), M["black"])
        eng.box((1.35, 0, .98), (.62, .34, .30), flat("engine", (.10, .10, .11), .45, .8)); eng.cyl((1.35, 0, 1.12), (1.35, 0, 1.22), .17, M["chrome"], 22)
        for i in range(4):
            eng.cyl((1.12 + i * .15, -.17, 1.02), (1.12 + i * .15, -.32, .84), .028, M["chrome"], 8)
        eng.pipe([(1.0, .1, 1.05), (.9, .25, 1.10), (.8, .28, .95)], .03, M["rubber"]); eng.cyl((1.86, -.36, .80), (1.86, .36, .80), .06, M["black"], 10); eng.obj("engine", c.body, .01)
        low = [(x, hw, z0, min(z1, .92), 5.0, 1.0, tu) for x, hw, z0, z1, p, cr, tu in st]
        side = Mesh()
        for s in (-1, 1):
            side.loft([[(x, s * hw, .60), (x, s * hw * 1.0, .94), (x, s * (hw - .03), .94), (x, s * (hw - .03), .60)] for x, hw, *_ in st], P, True, True)
        side.box((2.02, 0, .82), (.12, .78, .42), P); side.obj("sides", c.body)
        c.hood = empty("hood", c.body, (.78, 0, 1.22)); h = Mesh()
        h.loft([section(x - .78, hw, .92 - 1.22 + .02, z1 - 1.22, 36, p, 0, cr, tu)[0:18] for x, hw, z0, z1, p, cr, tu in st], P, False, False); q = h.obj("hoodskin", c.hood); k = q.modifiers.new("t", "SOLIDIFY"); k.thickness = .02
    else:
        b.loft([section(x, hw, z0, z1, 36, p, 0, cr, tu) for x, hw, z0, z1, p, cr, tu in st], P)
    for s in (-1, 1):
        arch(b, P, ax[0], s * .70, R, .47, .34, s, -14, 176, .12, .22); arch(b, P, ax[1], s * .84, R, .47, .30, s, 0, 180, .10, .04)
        b.loft([section(x, .17, .52, z, 20, 3.0, s * .66) for x, z in ((1.0, .78), (1.5, .92), (1.9, .88), (2.12, .74))], P)
        b.box((.10, s * .84, .42), (1.75, .26, .05), M["black"])
        b.cyl((.30, s * .815, .995), (.44, s * .82, .995), .013, M["chrome"], 8)
        for x in (.72, -.66):
            b.box((x, s * .792, .90), (.008, .012, .66), M["black"])
    # bed
    for s in (-1, 1):
        b.box((-1.56, s * .70, .80), (1.72, .045, .46), P); b.cyl((-2.42, s * .70, 1.04), (-.70, s * .70, 1.04), .035, P, 12)
        for x in (-2.38, -1.84, -1.28, -.74):
            b.box((x, s * .735, .79), (.05, .05, .46), P)
    b.box((-2.42, 0, .80), (.05, 1.40, .46), P); b.box((-.70, 0, .80), (.04, 1.40, .46), P)
    for i in range(8):
        b.box((-1.56, -.61 + i * .175, .60), (1.72, .16, .035), M["wood"])
    b.box((0, 0, .46), (4.3, .80, .14), M["black"])
    b.obj("truck", c.body, .006, 2)
    t = Mesh()
    for i in range(6):                                                        # grille, bumper, trims
        w = .62 - abs(i - 2) * .035
        t.box((2.10 - .012 * i, 0, .56 + i * .070), (.06, w, .030), M["chrome"])
    t.loft([[(x + .030 * math.cos(a) * abs(math.cos(a)) ** -.4, y, .47 + .072 * math.sin(a)) for a in [2 * math.pi * i / 16 + .01 for i in range(16)]] for x, y in ((2.14, -.95), (2.24, -.91), (2.31, -.80), (2.345, -.55), (2.36, 0), (2.345, .55), (2.31, .80), (2.24, .91), (2.14, .95))], M["chrome"]); t.box((-2.52, 0, .50), (.05, 1.50, .12), M["chrome"])
    for s in (-1, 1):
        t.box((2.24, s * .45, .47), (.2, .06, .08), M["black"])
        t.cyl((.72, s * .80, 1.20), (.78, s * 1.02, 1.32), .010, M["chrome"], 6); t.lathe([(.001, -.02), (.085, -.02), (.09, .0), (.001, .012)], M["chrome"], 18, Matrix.Translation((.78, s * 1.04, 1.36)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))
    t.obj("chrome", c.body, .012, 3)
    for s in (-1, 1):
        c.lamp(2.06, s * .66, .86, .115, False, M); c.lamp(-2.47, s * .62, .72, .055, True, M)
    pl = Mesh(); pl.box((2.385, 0, .47), (.012, .34, .115), M["white"]); pl.obj("plate", c.body, .004)
    if inside:
        i = Mesh(); i.box((-.34, 0, .78), (.50, 1.36, .22), M["tan"]); i.box((-.56, 0, 1.08), (.14, 1.36, .52), M["tan"]); i.box((.56, 0, 1.10), (.22, 1.40, .16), P); i.obj("inside", c.body, .05, 3)
        c.steer = empty("steer", c.body, (.28, .36, 1.13), (0, math.radians(-62), 0)); w = Mesh(); ring = [(.19 * math.cos(a * math.pi / 14), .19 * math.sin(a * math.pi / 14), 0) for a in range(29)]
        for p, q in zip(ring, ring[1:]):
            w.cyl(p, q, .014, M["black"], 8, cap=False)
        w.cyl((-.19, 0, 0), (.19, 0, 0), .010, M["chrome"], 8); w.ball((0, 0, 0), (.04, .04, .02), M["chrome"]); w.obj("steering", c.steer)
    c.put_wheels(ax, .72, R, .19, False); c.seat = (-.32, .36, .90)
    c.exhaust = (-2.45, -.45, .34)
    return c


STYLES = {
    # x stations: (x, half width, bottom, top, roundness, crown, tuck)
    "cabrio": dict(st=[(-2.42, .62, .42, .72, 3.0, .9, .9), (-2.25, .82, .30, .90, 3.6, .86, .92), (-1.70, .93, .25, .99, 4.0, .84, .92), (-.90, .95, .24, .95, 4.2, .86, .92), (.10, .94, .24, .92, 4.2, .86, .92), (.90, .94, .24, .93, 4.0, .80, .92), (1.70, .92, .25, .88, 3.6, .74, .92), (2.22, .80, .30, .74, 3.2, .74, .92), (2.42, .60, .38, .62, 3.0, .8, .9)], ax=(1.48, -1.46), roof=None, r=.355),
    "coupe": dict(st=[(-2.25, .66, .42, .80, 3.0, .86, .9), (-2.10, .84, .30, .94, 3.4, .78, .92), (-1.55, .95, .23, 1.00, 3.8, .74, .92), (-.70, .94, .22, .92, 4.0, .84, .92), (.20, .92, .22, .88, 4.0, .84, .92), (.95, .93, .22, .86, 3.8, .76, .92), (1.60, .93, .23, .80, 3.4, .70, .92), (2.10, .82, .28, .64, 3.0, .72, .92), (2.30, .62, .34, .54, 3.0, .8, .9)], ax=(1.42, -1.36), roof=(-1.55, .72, .90, -.72, .02, 1.27, .74, .52), r=.36),
    "sedan": dict(st=[(-2.40, .70, .42, .86, 4.6, .92, .92), (-2.28, .84, .32, .97, 5.0, .90, .92), (-1.50, .90, .26, 1.00, 5.2, .90, .92), (-.60, .91, .25, .98, 5.2, .92, .92), (.50, .91, .25, .97, 5.2, .92, .92), (1.20, .90, .25, .96, 5.0, .90, .92), (2.10, .86, .30, .90, 4.8, .90, .92), (2.34, .74, .40, .80, 4.6, .92, .92)], ax=(1.46, -1.40), roof=(-1.45, 1.0, .95, -.92, .28, 1.46, .78, .60), r=.34),
}


def flash_car(style="cabrio", col=(.85, .42, .05), changing=False):
    """Flash's car of the year"""
    S = STYLES[style]; c = Car(style); M = mats(); P = paint("yearpaint" if changing else "paint_%s_%.2f_%.2f_%.2f" % (style, *col), None if changing else col, .55, .24); R = S["r"]
    rings = [section(x, hw, z0, z1, 44, p, 0, cr, tu) for x, hw, z0, z1, p, cr, tu in smooth_rings(S["st"], 6)]
    b = Mesh(); b.loft(rings, P); body = b.obj("shell", c.body)
    k = Mesh(); cut = flat("wellblack", (.006, .006, .007), .9)
    for x in S["ax"]:
        for s in (-1, 1):
            k.cyl((x, s * .62, R - .02), (x, s * 1.3, R - .02), R * 1.16, cut, 40)
    if style == "cabrio":
        k.box((-.42, 0, 1.02), (1.72, 1.50, .94), M["seat"])
    kc = k.obj("cutter", c.body); kc.hide_render = True; kc.hide_viewport = False; kc.display_type = "WIRE"
    body.data.materials.append(cut); body.data.materials.append(M["seat"])
    bo = body.modifiers.new("cut", "BOOLEAN"); bo.object = kc; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    try:
        bo.material_mode = "TRANSFER"
    except Exception:
        pass
    bv = body.modifiers.new("b", "BEVEL"); bv.width = .012; bv.segments = 2; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(50)
    c.painted.append(body)
    t = Mesh()
    sx = lambda x: min(smooth_rings(S["st"], 12), key=lambda q: abs(q[0] - x))
    for s in (-1, 1):
        for x0, x1, z, r_ in ((-.92, .96, .60, .012),):
            pp = [(lerp(x0, x1, i / 20), s * (sx(lerp(x0, x1, i / 20))[1] + (.004 if z > .5 else -.02)), z) for i in range(21)]
            t.loft([[(p[0], p[1] + r_ * math.cos(a), p[2] + r_ * math.sin(a)) for a in [2 * math.pi * k / 8 for k in range(8)]] for p in pp], M["chrome"])
        for x in (.62, -.72):
            q = sx(x); t.box((x, s * (q[1] - .016), .70), (.007, .036, .30), M["black"])
        t.box((-.42, s * (sx(-.42)[1] + .008), .74), (.20, .025, .028), M["chrome"])
        t.cyl((.60, s * .74, .84), (.61, s * .88, 1.00), .012, M["chrome"], 8); t.ball((.61, s * .91, 1.02), (.05, .075, .048), M["chrome"], 14, 8)
    a, z = S["st"][-1], S["st"][0]
    [t.pipe([(e[0] + sg * (.05 - .20 * abs(u) ** 2.6), e[1] * 1.30 * u, e[2] + .02 + dz) for u in [-1 + i / 12 for i in range(25)]], rr, M["chrome"], 12) for e, sg in ((a, 1), (z, -1)) for dz, rr in ((0, .052), (.052, .024))]; [t.box((e[0] + sg * .075, s * e[1] * .52, e[2] + .05), (.05, .055, .16), M["chrome"]) for e, sg in ((a, 1), (z, -1)) for s in (-1, 1)]
    for i in range(5):
        t.box((a[0] - .025, 0, a[2] + .09 + i * .032), (.06, a[1] * 1.1, .010), M["chrome"])
    t.obj("trim", c.body, .010, 2)
    zz = lambda x: sx(x)[3]
    for s in (-1, 1):
        q = sx(a[0] - .16); c.lamp(a[0] - (.115 if style != "sedan" else .02), s * q[1] * .74, (q[2] + q[3]) / 2 + .10, .085, False, M); c.lamp(a[0] - .16, s * q[1] * .90, (q[2] + q[3]) / 2 + .09, .065, False, M) if style == "cabrio" else None
        q = sx(z[0] + .14); c.lamp(z[0] + .085, s * q[1] * .78, (q[2] + q[3]) / 2 + .12, .06, True, M); c.lamp(z[0] + .06, s * q[1] * .55, (q[2] + q[3]) / 2 + .12, .06, True, M)
    if style == "cabrio":
        i = Mesh()
        for s in (-1, 1):
            i.box((-.55, s * .36, .62), (.56, .56, .20), M["seat"]); i.box((-.86, s * .36, .88), (.18, .56, .50), M["seat"], Matrix.Translation((0, 0, 0)))
        i.box((-1.14, 0, .72), (.22, 1.3, .36), M["seat"]); i.box((.34, 0, .86), (.26, 1.44, .17), M["black"])
        i.obj("inside", c.body, .06, 3)
        g = Mesh(); fr = Mesh(); W0, W1 = [], []
        for j in range(13):
            u = -1 + j / 6; W0.append((.56 - .16 * u * u, u * .78, .92)); W1.append((.20 - .10 * u * u, u * .68, 1.34))
        g.loft([W0, W1], M["glass"], False, False); g.obj("screen", c.body); fr.pipe(W0, .016, M["chrome"]); fr.pipe(W1, .016, M["chrome"]); fr.cyl(W0[0], W1[0], .018, M["chrome"]); fr.cyl(W0[-1], W1[-1], .018, M["chrome"]); fr.obj("screenframe", c.body)
        top = Mesh(); top.loft([section(-1.18 - .30 * u, .70 * (1 - .15 * u), .86, 1.06 - .07 * u, 20, 2.6) for u in (0, .33, .66, 1)], M["tan"]); top.obj("softtop", c.body)
    else:
        x0, x1, zb, u0, u1, zt, w0, w1 = S["roof"]; n = 56
        lv = [(zb - .06, x0 - .05, x1 + .05, w0 + .06), (zb, x0, x1, w0 + .04), (zb + .05, lerp(x0, u0, .1), lerp(x1, u1, .1), w0), (zt - .09, lerp(x0, u0, .84), lerp(x1, u1, .84), w1 + .05), (zt - .035, u0 + .02, u1 - .03, w1), (zt, u0 + .16, u1 - .16, w1 - .12)]
        g = Mesh()

        def win(j, i):
            a = (i + 1) / n * 360 % 360
            if j != 2:
                return None
            return M["glass"] if (a < 40 or a > 320 or 62 < a < 89 or 95 < a < 122 or 238 < a < 265 or 271 < a < 298 or 142 < a < 218) else None
        g.loft([rrect(p, q, w, zz_, n, 4.0) for zz_, p, q, w in lv], P, True, True, True, None, win); o = g.obj("roof", c.body, .006, 2); c.painted.append(o)
        i = Mesh(); i.box((-.5, 0, .80), (1.5, 1.3, .3), M["black"]); i.obj("inside", c.body, .05, 2)
    c.steer = empty("steer", c.body, (.10, .36, 1.0), (0, math.radians(-62), 0)); w = Mesh(); ring = [(.17 * math.cos(a * math.pi / 14), .17 * math.sin(a * math.pi / 14), 0) for a in range(29)]
    for p, q in zip(ring, ring[1:]):
        w.cyl(p, q, .012, M["black"], 8, cap=False)
    w.cyl((-.17, 0, 0), (.17, 0, 0), .010, M["chrome"], 8); w.obj("steering", c.steer)
    c.put_wheels(S["ax"], .80, R, .23, style == "cabrio", "moon" if style != "coupe" else "alloy"); c.seat = (-.55, .36, .74)
    c.colour(col); c.exhaust = (-2.35, -.5, .3)
    return c


def tow_truck(col=(.62, .30, .04)):
    """the pickup's bigger cousin with a crane and a turning light"""
    MATS.pop("oldpaint", None); c = pickup(col, .25); MATS.pop("oldpaint", None); M = mats(); y = flat("crane", (.70, .36, .05), .4, .3); t = Mesh()
    t.box((-1.5, 0, 1.10), (1.5, 1.1, .12), M["black"])
    for s in (-1, 1):
        t.cyl((-1.05, s * .42, 1.1), (-2.75, s * .10, 2.05), .05, y, 12); t.cyl((-2.0, s * .42, 1.1), (-2.75, s * .10, 2.05), .035, y, 12)
    t.cyl((-2.75, -.18, 2.05), (-2.75, .18, 2.05), .09, M["chrome"], 18); t.cyl((-1.3, -.3, 1.3), (-1.3, .3, 1.3), .14, M["black"], 18); t.cyl((-1.3, 0, 1.40), (-2.75, 0, 2.13), .012, M["chrome"], 6)
    t.obj("crane", c.body, .006); c.hook = (-2.84, 0, 2.05)
    b = Mesh(); b.lathe([(.10, 1.875), (.11, 1.90), (.10, 2.0), (.06, 2.05), (.001, 2.06)], glow("beacon", (1, .42, .03), 9), 18, Matrix.Translation((-.10, 0, 0))); b.obj("beacon", c.body)
    return c
