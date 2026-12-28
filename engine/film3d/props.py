"""film3d.props: envelopes, money, paper, keys, coffee can, letter box, signs; snow, leaves, confetti, smoke"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import city
from base import Mesh, Nodes, animate, clamp, curve, empty, flat, glow, lerp, link, material, noise, prop, rnd, text


def paper_mat(name="paper", col=(.82, .77, .66)):
    def build(n, bs):
        q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=14, Detail=6)
        n.put(bs, "Base Color", n.mix(n.ramp(q, [(.35, 0), (.65, 1)]), (*[v * .86 for v in col], 1), (*col, 1))); n.put(bs, "Roughness", .8); n.put(bs, "Subsurface Weight", .15)
    return material(name, build)


def lines_mat(name, col=(.82, .77, .66), ink=(.05, .045, .07), rows=13, top=.80, gap=.62):
    """paper with rows of small writing you cannot read"""
    def build(n, bs):
        uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"]); x, y = uv.outputs[0], uv.outputs[1]
        r = n.math("MULTIPLY", y, rows); f = n.math("FRACT", r); row = n.math("FLOOR", r)
        w = n("ShaderNodeTexWhiteNoise"); w.noise_dimensions = "1D"; n.put(w, "W", row)
        q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", x, 46), Y=n.math("MULTIPLY", row, 7.3)).outputs[0], Scale=1.0, Detail=2)
        on = n.math("MULTIPLY", n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", f, .5)), .16), n.math("GREATER_THAN", q.outputs[0], .42))
        on = n.math("MULTIPLY", on, n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", x, .48)), n.math("ADD", .30, n.math("MULTIPLY", w.outputs[0], .10))))
        on = n.math("MULTIPLY", on, n.math("MULTIPLY", n.math("LESS_THAN", y, top), n.math("GREATER_THAN", y, 1 - gap)))
        n.put(bs, "Base Color", n.mix(on, (*col, 1), (*ink, 1))); n.put(bs, "Roughness", .8)
    return material(name, build)


def sheet(w, h, m, bend=0.0, name="sheet", parent=None, nx=10, ny=14, thick=0.0):
    """paper in its own x-y plane, z up; bend curls it"""
    q = Mesh(); r = []
    for j in range(ny + 1):
        y = (j / ny - .5) * h; r.append([((i / nx - .5) * w, y, bend * ((i / nx - .5) ** 2 * 4 + .6 * (j / ny - .5) ** 2 * 4)) for i in range(nx + 1)])
    q.loft(r, m, False, False); o = q.obj(name, parent)
    if thick:
        k = o.modifiers.new("t", "SOLIDIFY"); k.thickness = thick
    return o


def envelope(parent=None, col=(.80, .66, .42), w=.21, h=.12, stamp=True, cash=False, name="env"):
    """stands in the x-z plane, front towards -y"""
    r = empty(name, parent); p = paper_mat("env%.2f" % col[0], col); q = Mesh(); q.box((0, 0, 0), (w, .012, h), p); q.obj("env", r, .004, 2, ink=.0035)
    f = Mesh(); f.add([(-w / 2, -.0075, h / 2), (w / 2, -.0075, h / 2), (0, -.0085, -.004)], [(0, 2, 1)], paper_mat("flap%.2f" % col[0], [v * .8 for v in col])); f.obj("flap", r) if not stamp else None
    if stamp:
        s = Mesh(); s.box((w * .36, -.0072, h * .27), (.030, .002, .036), flat("stamp", (.45, .05, .05), .6)); s.obj("stamp", r)
        for i, l in enumerate((.09, .07, .075)):
            k = Mesh(); k.box((-.01, -.0072, .010 - i * .019), (l, .002, .005), flat("inktext", (.05, .05, .09), .7)); k.obj("line", r)
    if cash:
        for i in range(5):
            b = bill(r); b.location = (-.05 + i * .024, .001 + i * .0012, h * .62 + .012 * math.sin(i * 1.7)); b.rotation_euler = (math.pi / 2, math.radians(90 + (i - 2) * -13), 0)
    return r


def bill(parent=None):
    g = flat("billgreen", (.16, .36, .17), .75); d = flat("billdark", (.05, .16, .07), .75); l = flat("billlight", (.52, .66, .44), .75); q = Mesh(); W, H = .155, .068; r = []
    for i in range(9):
        x = (i / 8 - .5) * W; r.append([(x, -H / 2, .006 * math.sin(i * .9)), (x, H / 2, .006 * math.sin(i * .9))])
    q.loft(r, g, False, False)
    for s in (1, -1):
        q.lathe([(.001, .0085 * s + .004), (.021, .0085 * s + .004)] if s < 0 else [(.021, .0085 * s), (.001, .0085 * s)], l, 16)
        q.box((0, H * .40, .0065 * s + .002), (W * .9, .004, .001), d); q.box((0, -H * .40, .0065 * s + .002), (W * .9, .004, .001), d)
    return q.obj("bill", parent)


def key(parent=None, tag=None, k=1.0, col=(1.0, .62, .20)):
    """hangs down along -z from its ring hole at the origin"""
    r = empty("key", parent); m = flat("keybrass%.2f" % col[0], col, .25, 1.0); q = Mesh(); R = .017 * k; ring = [(R * math.cos(a), 0, -R + R * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(21)]]
    for a, b in zip(ring, ring[1:]):
        q.cyl(a, b, .0045 * k, m, 8, cap=False)
    q.cyl((0, 0, -2 * R), (0, 0, -2 * R - .052 * k), .0045 * k, m, 10); q.box((.009 * k, 0, -2 * R - .046 * k), (.017 * k, .005 * k, .010 * k), m); q.box((.007 * k, 0, -2 * R - .031 * k), (.013 * k, .005 * k, .007 * k), m); q.obj("key", r)
    if tag:
        t = Mesh(); t.cyl((0, -.0022 * k, 0), (0, .0022 * k, 0), .021 * k, flat("tagbrass", (.95, .52, .13), .3, 1.0), 26); o = t.obj("tag", r, .001); o.location = (-.022 * k, -.006, -.046 * k)
        x = text(str(tag), .023 * k, flat("tagtext", (.05, .02, .01), .5), .0006, r, (-.022 * k, -.0095, -.046 * k), font=city.FONT, bevel=0)
    return r


def coffee_can(parent=None, h=.17, r=.066):
    c = empty("can", parent); m = flat("canred", (.40, .030, .025), .34, .2, Coat_Weight=.5); st = flat("tin", (.70, .68, .64), .22, 1.0); q = Mesh()
    q.lathe([(.001, .003), (r, .003), (r, .010), (r * .975, .014), (r * .975, h - .014), (r, h - .010), (r * 1.01, h), (r * .95, h), (r * .95, .012), (.001, .010)], st, 40)
    q.lathe([(r * .984, .018), (r * .984, h - .018)], m, 40); q.lathe([(r * .990, h * .30), (r * .990, h * .70)], flat("cancream", (.80, .70, .50), .6), 40); q.obj("can", c)
    for i, ch in enumerate("COFFEE"):
        a = math.radians(-90 + (i - 2.5) * 17); text(ch, .040, flat("cantext", (.12, .02, .015), .5), .0006, c, (r * .995 * math.cos(a), r * .995 * math.sin(a), h * .5), (math.pi / 2, 0, a + math.pi / 2), city.FONT, 0)
    return c


def letter_box(parent=None):
    """brass box with a slot; stands in the x-z plane, front to -y"""
    r = empty("lbox", parent); b = flat("boxbrass", (.62, .38, .14), .32, 1.0); d = flat("boxdark", (.012, .008, .006), .6); g = flat("boxgreen", (.030, .055, .045), .35, .2, Coat_Weight=.6); q = Mesh()
    q.box((0, 0, 0), (.36, .15, .46), g); q.box((0, -.015, .245), (.40, .20, .035), g); q.box((0, -.078, .13), (.27, .012, .070), b); q.box((0, -.085, .130), (.215, .004, .024), d); q.box((0, -.079, -.02), (.315, .010, .125), b); q.box((0, -.0845, -.02), (.295, .004, .105), flat("enamel", (.80, .73, .58), .35, 0, Coat_Weight=.5)); q.box((0, -.079, -.15), (.035, .012, .05), b)
    q.obj("box", r, .008, 3); text("LANDLORD", .058, flat("engrave", (.012, .008, .008), .5), .0015, r, (0, -.0878, -.02), font=city.FONT, bevel=0)
    return r


def sold_sign(x, y, n, on_at, f0=0):
    """a red SOLD board that swings in"""
    r = empty("sold"); r.location = (x, y, 0); q = Mesh(); w = flat("signwood", (.50, .42, .32), .7); q.box((0, 0, .75), (.07, .07, 1.5), w); q.box((.36, 0, 1.42), (.80, .05, .06), w); q.obj("post", r, .006)
    b = empty("board", r, (.40, 0, 1.38)); q = Mesh(); q.box((0, -.0, -.24), (.66, .035, .40), flat("signred", (.50, .018, .016), .5)); q.obj("board", b, .008); text("SOLD", .235, flat("signwhite", (.85, .82, .74), .6), .003, b, (0, -.022, -.245), font=city.FONT, bevel=0)
    sc, qs = [], []
    for i in range(n):
        t = (i - on_at) / 60; s = 0.001 if t < 0 else 1 - math.exp(-9 * t) * math.cos(17 * t); sc.append(max(.001, s)); qs.append(Quaternion((0, 1, 0), 0 if t < 0 else .5 * math.exp(-3 * t) * math.sin(9 * t)))
    animate(r, None, None, sc, f0); animate(b, None, qs, None, f0)
    return r


# ------------------------------------------------------------------ things in the air
def _flakes(n, box, size, m, seed, tilt=True, shape=5, drop=None):
    q = Mesh(); (x0, y0, z0), (x1, y1, z1) = box
    for i in range(n):
        c = Vector((lerp(x0, x1, rnd(i, seed)), lerp(y0, y1, rnd(i, seed + 1)), lerp(z0, z1, rnd(i, seed + 2))))
        if drop is not None and drop(c):
            continue
        s = size * (.55 + .9 * rnd(i, seed + 3)); R = Matrix.Rotation(rnd(i, seed + 4) * 6.28, 3, "Z") @ Matrix.Rotation(rnd(i, seed + 5) * 3.1, 3, "X")
        if shape == 0:
            q.ball(c, (s, s, s), m, 6, 4)
        else:
            q.add([c + R @ Vector((s * math.cos(2 * math.pi * k / shape), s * math.sin(2 * math.pi * k / shape) * (1 if shape != 4 else .55), 0)) for k in range(shape)], [tuple(range(shape))], m)
    return q


def snow(n, box=((-9, -13, 0), (12, 0, 9)), count=420, size=.016, wind=.35, speed=1.15, seed=3.0, layers=3, lens=None, near=1.7):
    """falling snow: a few sheets of flakes sinking at their own pace; none comes nearer than "near" to the lens (its path)"""
    m = material("snowflake", None, Base_Color=(.9, .92, 1, 1), Emission_Color=(.75, .82, 1, 1), Emission_Strength=.55, Roughness=.9); H = box[1][2] - box[0][2]; out = []
    for l in range(layers):
        v = speed * (.75 + .30 * l)                                    # never more than one box height per shot
        ways = [[(wind * .5 * (i / 60) * (1 if l % 2 else .6) - 1 + .10 * math.sin(i / 60 * 1.3 + l), .08 * math.sin(i / 60 * 1.1 + l * 2), -v * i / 60 + k * H) for i in range(n)] for k in (0, 1)]
        gap = None if lens is None else np.array([[np.array(tuple(lens[i])) - np.array(w[i]) for i in range(0, n, 4)] for w in ways]).reshape(-1, 3)
        me = _flakes(count, box, size * (1 + .25 * l), m, seed + l * 7, shape=0, drop=None if gap is None else lambda c: np.linalg.norm(gap - np.array(tuple(c)), axis=1).min() < near); a = me.obj("snow")
        for k in (0, 1):
            o = a if k == 0 else link(bpy.data.objects.new("snow2", a.data)); o.visible_shadow = False; loc = ways[k]
            # the twin above fills the box from the top
            animate(o, loc); out.append(o)
    return out


def leaves(n, box, count=60, seed=2.0, col=(.45, .16, .02), wind=1.2):
    m = flat("fallleaf%.2f" % col[0], col, .7); out = []
    for i in range(count):
        q = Mesh(); s = .05 + .03 * rnd(i, 1); q.add([(-s, 0, 0), (0, -s * .5, .01), (s, 0, 0), (0, s * .5, .01)], [(0, 1, 2, 3)], m); o = q.obj("leaf"); loc, qt = [], []; p = [lerp(box[0][k], box[1][k], rnd(i, seed + k)) for k in range(3)]; H = box[1][2]
        for f in range(n):
            t = f / 60; z = (p[2] - 1.1 * t * (1 + .4 * rnd(i, 9))) % H; loc.append((p[0] + wind * t + .3 * math.sin(t * 2.4 + i), p[1] + .2 * math.sin(t * 1.9 + i * 2), z)); qt.append(Quaternion((math.sin(i), math.cos(i), .4), t * (2 + 3 * rnd(i, 10)) + i))
        animate(o, loc, qt); out.append(o)
    return out


def burst(n, start, origin, count=70, kind="confetti", speed=5.0, up=1.0, seed=1.0, floor=0.0, spread=1.0, drift=(0, 0, 0)):
    """confetti or bank notes thrown up; they slow down in the air, flutter and land"""
    cols = [(1.0, .55, .05), (.85, .05, .06), (.90, .85, .75), (.10, .45, .75)]; out = []
    for i in range(count):
        if kind == "money":
            o = bill(); k = 1.25
        else:
            q = Mesh(); s = .030 + .02 * rnd(i, 3); q.add([(-s, -s * .45, 0), (s, -s * .45, 0), (s, s * .45, 0), (-s, s * .45, 0)], [(0, 1, 2, 3)], flat("conf%d" % (i % 4), cols[i % 4], .5)); o = q.obj("conf"); k = 1.0
        a = 2 * math.pi * rnd(i, seed); r = rnd(i, seed + 1) ** .5 * spread; v = Vector((math.cos(a) * r * .55, math.sin(a) * r * .45, up * (.55 + .6 * rnd(i, seed + 2)))) * speed; p = Vector(origin); t0 = start + rnd(i, seed + 4) * .25; loc, qt, sc = [], [], []; w = (2 + 5 * rnd(i, 7)); ax = Vector((rnd(i, 8) - .5, rnd(i, 9) - .5, .3)).normalized(); an = 6 * rnd(i, 10)
        for f in range(n):
            t = f / 60
            if t >= t0 and p.z > floor + .012:
                v += (Vector((0, 0, -9.8)) - v * (3.4 if kind != "money" else 2.9)) / 60; v += Vector((math.sin(t * 5 + i), math.cos(t * 4 + i * 2), 0)) * .035; p = p + v / 60 + Vector(drift) / 60; an += w / 60; p.z = max(p.z, floor + .012)
            loc.append(tuple(p)); qt.append(Quaternion(ax, an) if p.z > floor + .02 else Quaternion((0, 0, 1), an)); sc.append(k if t >= t0 else .0001)
        animate(o, loc, qt, sc); out.append(o)
    return out


def smoke_mat(name, col, dens=1.0, emit=0.0, scale=7.0):
    def build(n, bs):
        a = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="a").outputs[2]
        f = n("ShaderNodeLayerWeight", Blend=.5).outputs[1]; q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=scale, Detail=5, Roughness=.62, Distortion=1.2)
        k = n.math("POWER", n.math("SUBTRACT", 1.0, f), 2.4); k = n.math("MULTIPLY", k, n.ramp(q, [(.36, 0), (.66, 1)]))
        n.put(bs, "Base Color", (*col, 1)); n.put(bs, "Roughness", 1.0); n.put(bs, "Alpha", n.math("MULTIPLY", n.math("MULTIPLY", k, a), dens)); n.put(bs, "Specular IOR Level", 0.0)
        if emit:
            n.put(bs, "Emission Color", (*col, 1)); n.put(bs, "Emission Strength", emit)
    m = material(name, build); m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True
    return m


def puffs(n, items, m, seed=1.0):
    """items: (start, place, drift per second, first size, last size, life, strength)"""
    out = []
    for i, (t0, p, d, r0, r1, life, k) in enumerate(items):
        q = Mesh(); q.ball((0, 0, 0), (1, 1, 1), m, 20, 14); o = q.obj("puff"); o.visible_shadow = False; loc, sc, al, qt = [], [], [], []; p = Vector(p); d = Vector(d)
        for f in range(n):
            u = (f / 60 - t0) / life; v = clamp(u); e = 1 - (1 - v) ** 2.4; loc.append(tuple(p + d * life * e + Vector((.05 * math.sin(i + v * 4), .05 * math.cos(i * 2 + v * 3), 0)) * v)); s = lerp(r0, r1, e); sc.append((s * (1 + .15 * math.sin(i)), s, s * (1 - .1 * math.sin(i * 2))) if 0 <= u <= 1 else (.0001,) * 3); al.append(k * min(1, v * 7) * (1 - v) ** 1.3 if 0 <= u <= 1 else 0.0); qt.append(Quaternion((.3, .2, 1), i + v * 1.2))
        animate(o, loc, qt, sc); prop(o, "a", al); out.append(o)
    return out


def splash(n, t0, place, count=46, seed=4.0, dirx=1.0, diry=1.0):
    m = material("water", None, Base_Color=(.35, .42, .55, 1), Roughness=.05, Alpha=.7, Emission_Color=(.45, .55, .75, 1), Emission_Strength=.25)
    for i in range(count):
        q = Mesh(); s = .012 + .022 * rnd(i, seed) ** 2; q.ball((0, 0, 0), (s, s, s * 1.5), m, 8, 6); o = q.obj("drop"); p = Vector(place) + Vector((rnd(i, seed + 5) * 1.6 * dirx, 0, 0)); st = t0 + rnd(i, seed + 5) * .12; v = Vector((dirx * (.6 + 2.2 * rnd(i, seed + 1)), diry * (-.8 + 2.6 * rnd(i, seed + 2)), 1.6 + 3.2 * rnd(i, seed + 3))); loc, sc = [], []
        for f in range(n):
            t = f / 60 - st; z = p.z + v.z * t - 4.9 * t * t; ok = t > 0 and z > p.z - .02; loc.append((p.x + v.x * max(t, 0), p.y + v.y * max(t, 0), max(z, p.z))); sc.append(1.0 if ok else .0001)
        animate(o, loc, None, sc)


def snowcap(objs, thick=.035):
    pass


def snow_cover(M, x0=-46, x1=46, road=True, door_xs=(), seed=1.0, footpath=True):
    """fresh snow on pavement, steps, sills: soft white slabs"""
    def build(n, bs):
        P = n("ShaderNodeNewGeometry").outputs["Position"]; q = n("ShaderNodeTexNoise", Vector=P, Scale=1.6, Detail=6, Roughness=.55); f = n("ShaderNodeTexNoise", Vector=P, Scale=60, Detail=3)
        n.put(bs, "Base Color", (.78, .82, .90, 1)); n.put(bs, "Roughness", .75); n.put(bs, "Subsurface Weight", .25); n.put(bs, "Subsurface Radius", (.04, .05, .07)); n.put(bs, "Normal", n("ShaderNodeBump", Height=n.math("ADD", q, n.math("MULTIPLY", f, .12)), Strength=.5, Distance=.08).outputs[0])
    m = material("snow", build); q = Mesh(); W = city.SIDEWALK; r = []
    nx, ny = 160, 12
    for j in range(ny + 1):
        y = -W - .16 + (W + .1) * j / ny; r.append([(lerp(x0, x1, i / nx), y, (.045 + .020 * noise(lerp(x0, x1, i / nx) * 1.3, y) + .012 * noise(y * 3, lerp(x0, x1, i / nx))) * (.35 if j == 0 else 1)) for i in range(nx + 1)])
    q.loft(r, m, False, False); o = q.obj("snowwalk")
    s = Mesh(); rise = city.BASE / city.STEPS
    for dx in door_xs:
        for i in range(city.STEPS):
            y1 = -(city.LAND - city.RUN + (city.STEPS - 1 - i) * city.RUN); a = y1 - city.RUN; b = -.02 if i == city.STEPS - 1 else y1
            for sg in (-1, 1):
                s.box((dx + sg * .92, (a + b) / 2, rise * (i + 1) + .018), (.62, b - a - .02, .045), m)
        for sg in (-1, 1):
            s.box((dx + sg * 1.40, -(city.LAND - city.RUN + city.STEPS * city.RUN) - .12, 1.14), (.52, .52, .06), m)
    s.obj("snowsteps", None, .02, 3)
    if road:
        t = Mesh(); y0 = -W - .2; r = []
        for j, (y, z) in enumerate(((y0, .03), (y0 - .9, .015), (y0 - 1.4, -.02))):
            r.append([(lerp(x0, x1, i / nx), y + .16 * noise(lerp(x0, x1, i / nx) * 1.1, 3), -city.CURB + z) for i in range(nx + 1)])
        t.loft([p for p in r][::-1], m, False, False); t.obj("snowroad")
    return m


def sills_snow(H, m):
    q = Mesh()
    for h in H.values():
        for o, f, i, (x, z, w, hh) in h.windows:
            q.box((x, -.075, z + .012), (w + .30, .20, .045), m); q.box((x, -.085, z + hh + .335), (w + .50, .19, .045), m)
        q.box((h.door_x, -.25, h.base + 3.02 + .545), (2.5, .42, .05), m)
    q.obj("snowsills", None, .018, 3)


def dust(n, box, count=60, size=.0013, col=(1.0, .72, .36), k=.9, seed=8.0, layers=3):
    """specks that float in the light"""
    m = material("dust%.2f" % col[2], None, Base_Color=(0, 0, 0, 1), Emission_Color=(*col, 1), Emission_Strength=k)
    for l in range(layers):
        o = _flakes(count, box, size * (1 + .5 * l), m, seed + 5 * l, shape=0).obj("dust"); o.visible_shadow = False
        animate(o, [(.10 * i / 60 * (1 - l * .8) + .12 * math.sin(i / 60 * .8 + l), .10 * math.sin(i / 60 * .6 + 2 * l), .05 * i / 60 + .08 * math.sin(i / 60 * .7 + l * 3)) for i in range(n)])


def carry(o, actor, s, off=(0, 0, 0), tilt=(0, 0, 0), show=None, k=1.0, lag=.35):
    """keeps a thing in the hand, upright towards where the figure looks, trailing a little behind quick moves"""
    p = actor.pos["hand" + s]; n = len(p); yaw = actor.yaw; loc, q, sc = [], [], []; sw = sv = 0.0
    for i in range(n):
        v = (p[min(i + 1, n - 1)] - p[max(i - 1, 0)]) * 30; qz = Quaternion((0, 0, 1), yaw[i]); side = (qz.inverted() @ v).x
        sv += (-(sw + side * lag * .55) * 120 - sv * 12) / 60; sw += sv / 60
        t = tilt(i) if callable(tilt) else tilt; r = qz @ Quaternion((0, 1, 0), t[1] + sw) @ Quaternion((1, 0, 0), t[0]) @ Quaternion((0, 0, 1), t[2]); q.append(r); f = off(i) if callable(off) else off; loc.append(tuple(p[i] + qz @ Vector(f))); a = 1.0 if show is None else show(i); sc.append(max(.0001, a * k))
    animate(o, loc, q, sc); return o
