"""film3d.penz: money and time larger than life, for the films about saving, investing and lost years.

homokora   a giant hourglass, the sand (or the money) runs out while people stand beside it
penzhegy   somebody stands on a hill of gold that grows under him: the street, roofs, clouds stay below
telek      an empty lot in fast time: a shack, a small house, a big house, a mansion grow out of the ground
ket_halom  two heaps of money beside two people; what is in the heap is exactly in proportion to the dollars
orlap      they stand on a giant clock, its hands race round

Every builder returns what places.Place needs; places.py calls them."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import cars
import city
import den
import furn
import props
from base import *
from city import light


def F():
    import film
    return film


def small():
    return .02 if F().PLAIN else 1.0


# ------------------------------------------------------------------ pieces of money
def coin_mesh(r=.052, h=.014):
    q = Mesh(); g = den.gold("coingold", (1.0, .60, .17), .22); d = den.gold("coinedge", (.86, .44, .10), .34)
    q.lathe([(.0008, h * .32), (r * .70, h * .32), (r * .74, h * .5), (r * .92, h * .5), (r, h * .30), (r, -h * .30), (r * .92, -h * .5), (r * .74, -h * .5), (r * .70, -h * .32), (.0008, -h * .32)], g, 26); q.box((0, 0, h * .36), (r * .16, r * .86, h * .20), d); [q.box((0, s * r * .33, h * .37), (r * .56, r * .13, h * .20), d) for s in (-1, 0, 1)]; [q.box((s * r * .22, s * r * .17, h * .37), (r * .13, r * .34, h * .20), d) for s in (-1, 1)]
    return q.obj("coin")


def bundle_mesh(k=1.0):
    """a strapped bundle of bank notes"""
    q = Mesh(); g = flat("billgreen", (.16, .36, .17), .75); e = flat("billedge", (.46, .56, .40), .85); d = flat("billdark", (.05, .16, .07), .75); s = flat("billstrap", (.80, .66, .34), .6); w, l, h = .175 * k, .078 * k, .034 * k
    q.box((0, 0, 0), (w, l, h), e); q.box((0, 0, h * .5), (w * .995, l * .995, .002), g); q.box((0, 0, -h * .5), (w * .995, l * .995, .002), g); q.box((0, 0, 0), (w * .19, l * 1.03, h * 1.10), s); [q.box((0, y * l * .40, h * .53), (w * .90, l * .05, .0014), d) for y in (-1, 1)]; [q.box((x * w * .42, 0, h * .53), (w * .035, l * .80, .0014), d) for x in (-1, 1)]; q.lathe([(l * .24, h * .56), (.0008, h * .56)], flat("billlight", (.52, .66, .44), .75), 18, Matrix.Translation((w * .28, 0, 0)))
    return q.obj("bundle")


def plate_mesh(food=True):
    """a dinner plate, full and cold, or empty"""
    q = Mesh(); q.lathe([(.001, .000), (.075, .000), (.125, .012), (.128, .016), (.122, .016), (.074, .005), (.001, .005)], flat("china", (.82, .79, .72), .15, 0, Coat_Weight=.8), 30); q.lathe([(.108, .0135), (.114, .0150)], flat("chinaline", (.40, .05, .05), .3), 30)
    if food:
        q.ball((-.022, .010, .018), (.052, .040, .020), city.stone("meat", (.20, .075, .030), 9.0, .4, rough=(.35, .6)), 14, 8); [q.ball((.050 + .014 * math.cos(i * 1.9), -.012 + .016 * math.sin(i * 1.9), .016), (.0095,) * 3, flat("peas", (.10, .24, .035), .4), 7, 5) for i in range(7)]; q.ball((.026, .050, .018), (.034, .026, .018), flat("mash", (.70, .60, .38), .8), 12, 8)
    return q.obj("dinnerplate")


def bar_mesh(k=1.0):
    q = Mesh(); w, l, h = .19 * k, .085 * k, .050 * k; a = [(-w / 2, -l / 2, 0), (w / 2, -l / 2, 0), (w / 2, l / 2, 0), (-w / 2, l / 2, 0)]; b = [(x * .86, y * .74, h) for x, y, _ in a]; q.add(a + b, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], den.gold("bargold", (1.0, .56, .14), .18), False, Matrix.Translation((0, 0, -h / 2))); return q.obj("bar", None, .005 * k, 2)


def copies(o):
    """more objects with the same mesh (they cost almost nothing); the first one is put away"""
    o.hide_render = True; o.location = (0, 0, -60)

    def new():
        c = link(bpy.data.objects.new(o.name, o.data), o.parent)
        for m in o.modifiers:
            k = c.modifiers.new(m.name, m.type)
            for a in ("width", "segments", "limit_method", "angle_limit"):
                if hasattr(m, a):
                    setattr(k, a, getattr(m, a))
        return c
    return new


def grown(keys, vmax):
    """dollars at a second -> height of the heap, 0..1 (the height is the money, like a column of a chart; it gets wider more slowly)"""
    return lambda t: max(0.0, track([[a, max(0.0, b), "lin"] for a, b in keys], t) / vmax)


def heap_mat(kind):
    """what shows between the pieces: edges of notes in all directions, or worn gold"""
    def build(N, b):
        v = N("ShaderNodeTexVoronoi", Vector=N("ShaderNodeTexCoord").outputs["Object"], Scale=11.0); c = N("ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs[0]
        N.put(b, "Base Color", N.mix(c, (.030, .085, .036, 1), (.11, .22, .10, 1)) if kind != "arany" else N.mix(c, (.40, .17, .03, 1), (1.0, .56, .14, 1))); N.put(b, "Roughness", .75 if kind != "arany" else .28); N.put(b, "Metallic", 0.0 if kind != "arany" else 1.0); N.put(b, "Normal", N("ShaderNodeBump", Height=v.outputs[0], Strength=.9, Distance=.05).outputs[0])
    return material("heapbody" + kind, build)


def heap(n, at, keys, vmax, R=.60, H=.95, count=330, kind="bankjegy", seed=1.0, z=0.0, wall=None):
    """a heap that grows (or melts) with the money.  Every piece lies on the surface the heap has at the moment it falls down, so the picture is honest: twice the money is twice as high."""
    at = Vector(at); S = grown(keys, vmax); s = [S(f / 60) for f in range(n)]; top = max(s); kinds = [copies(bundle_mesh(1.75)), copies(coin_mesh(.085, .020))] if kind != "arany" else [copies(bar_mesh(1.1)), copies(coin_mesh(.060))]; out = []
    prof = lambda r: H * max(0.0, 1 - r ** 2.1) ** .95                               # height of the full heap over a point at r (0..1)
    body = Mesh(); m = heap_mat(kind); body.loft([[(r * R * .93 * (1 + .05 * math.sin(3 * a + seed) + .03 * math.sin(7 * a)) * math.cos(a), r * R * .93 * (1 + .05 * math.sin(3 * a + seed)) * math.sin(a), prof(r) * .93) for a in [2 * math.pi * i / 40 for i in range(40)]] for r in (1.0, .85, .7, .55, .4, .25, .1, .01)], m, True, False)
    b = body.obj("heapbody"); animate(b, [at] * n, None, [(max(.001, v) ** (1 / 3),) * 2 + (max(.001, v),) for v in s])
    for i in range(count):
        u = (i + rnd(i, seed)) / count; k = max(.012, u ** .6); r = rnd(i, seed + 1) ** .40 * .98; a = 2 * math.pi * rnd(i, seed + 2)
        if k > top * 1.0001:
            continue
        w_ = k ** (1 / 3); p = at + Vector((w_ * R * r * math.cos(a), w_ * R * r * math.sin(a), k * prof(r) + .012)); coin = rnd(i, seed + 5) < (.34 if kind != "arany" else .62); o = kinds[1 if coin else 0](); slope = math.atan2(H * 2.1 * k * max(.02, r) ** 1.1, R * w_) * .82; q = Quaternion((-math.sin(a), math.cos(a), 0), slope) @ Quaternion((0, 0, 1), 6.3 * rnd(i, seed + 3)) @ Quaternion((1, 0, 0), .5 * (rnd(i, seed + 4) - .5)); on = [v >= k for v in s]; loc, sc, qt = [], [], []
        if all(on):
            o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q; out.append(o); continue
        state, t0 = on[0], -99
        nxt = next((f for f in range(n) if on[f]), None)
        for f in range(n):
            if on[f]:
                loc.append(p); sc.append(1.0); qt.append(q); last = f
            elif nxt is not None and f < nxt and f > nxt - 17 and not any(on[:f]):          # falls down, a little early
                v = (nxt - f) / 17; loc.append(p + Vector((.10 * math.sin(i), .06 * math.cos(i), 1.5)) * v * v); sc.append(1.0); qt.append(q @ Quaternion((1, .4, 0), 5 * v))
            else:
                g = f - last if any(on[:f]) else 99; w = g / 20; loc.append(p + Vector((.25 * math.sin(i * 2.1), -.12, .9)) * (w if g <= 20 else 0)); sc.append(max(.0001, 1 - w) if g <= 20 else .0001); qt.append(q @ Quaternion((.3, 1, 0), 4 * w if g <= 20 else 0))
        animate(o, loc, qt, sc); out.append(o)
    return out


# ------------------------------------------------------------------ the stage: dark, wet, gold light
def stage(n, col=(1.0, .74, .42), y1=9.0, floor=True):
    city.sky((.003, .003, .006), (.006, .005, .009), (.020, .012, .010), 1.0, .3); q = Mesh()
    if floor:
        q.box((0, 1, -.05), (26, 26, .10), city.stone("stagefloor", (.045, .036, .036), .7, .06, rough=(.06, .20))); q.obj("floor")
    F().air(.016, (1.0, .84, .62), ((-7, -7.5, 0), (7, y1, 9)))
    for x, y, z, e in ((-3.4, 3.8, 7.6, 900), (3.6, 4.4, 7.8, 760)):
        light("SPOT", (x, y, z), e, col, .12 * small(), look=(x * .10, .7, .8), spot=34, blend=.5, name="shaft")
    if not F().PLAIN:
        props.dust(n, ((-2.6, -1.8, .3), (2.6, 2.6, 4.2)), 130, .0016, (1.0, .70, .32), 1.1)


def rigged(key=40, rim=70, kc=(1.0, .78, .52), rc=(1.0, .62, .26)):
    return lambda p: F().rig(p, key, rim, kc, rc, 1)


# ------------------------------------------------------------------ the hourglass
HB, HT, HN = .30, 4.75, 2.52                                                    # lower inside, upper inside, neck


def bulb(z):
    """inside radius of the glass at a height"""
    u = abs(z - HN) / (HT - HN); return .050 + 1.02 * math.sin(min(1.0, u * 1.06) ** .80 * math.pi / 2) ** 1.25 * (1 - .16 * max(0, u - .72) / .28)


def levels(side):
    """[(share of the sand, height of its edge)]: how high the sand stands"""
    z = np.linspace(HN + .02, HT - .30, 90) if side > 0 else np.linspace(HB, HN - .35, 90); a = np.array([bulb(v) ** 2 for v in z]); c = np.concatenate([[0], np.cumsum((a[1:] + a[:-1]) / 2)]); return c / c[-1], z


def homokora(n, tol=1.0, ig=0.0, anyag="homok"):
    stage(n); c = Vector((0, .75, 0)); r = empty("hourglass", None, c); wood = city.wood("hourwood", (.085, .026, .012), 1.0, .22); g = den.gold("hourgold", (1.0, .60, .18), .20); f = Mesh()
    for z, s in ((.02, 1), (HT + .28, -1)):
        f.lathe([(.001, z), (1.42, z), (1.46, z + .05 * s), (1.38, z + .10 * s), (1.34, z + .16 * s), (1.22, z + .20 * s), (.001, z + .20 * s)], wood, 64); f.lathe([(1.25, z + .20 * s), (1.30, z + .23 * s), (1.22, z + .27 * s), (1.10, z + .24 * s)], g, 64)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; x, y = 1.18 * math.cos(a), 1.18 * math.sin(a); H = HT + .08; f.lathe([(.075, .22), (.075, .32), (.045, .38), (.045, .75), (.085, .95), (.040, 1.15), (.055, H / 2 - .12), (.095, H / 2), (.055, H / 2 + .12), (.040, H - 1.0), (.085, H - .8), (.045, H - .6), (.045, H - .2), (.075, H - .14), (.075, H)], g, 24, Matrix.Translation((x, y, 0)))
    f.obj("hourframe", r, .004, 1); q = Mesh(); zs = list(np.linspace(HB - .02, HT + .02, 70)); q.lathe([(bulb(z) + .035, z) for z in zs], glass(), 72); o = q.obj("hourglassglass", r); o.visible_shadow = False
    sand = material("goldsand", lambda N, b: (N.put(b, "Base Color", N.mix(N("ShaderNodeTexNoise", Vector=N("ShaderNodeTexCoord").outputs["Object"], Scale=140, Detail=3).outputs[0], (.90, .44, .08, 1), (.55, .22, .030, 1))), N.put(b, "Roughness", .55), N.put(b, "Metallic", .35), N.put(b, "Emission Color", (1.0, .55, .14, 1)), N.put(b, "Emission Strength", .10)))
    share = [lerp(tol, ig, smooth(-.15, n / 60 + .15, i / 60)) for i in range(n)]; lt, lz = levels(1); bt, bz = levels(-1); zt = [float(np.interp(v, lt, lz)) for v in share]; zb = [float(np.interp(1 - v, bt, bz)) for v in share]
    for nm, z0, z1, L, up in (("topsand", HN - .02, HT - .05, zt, -.16), ("lowsand", HB, HN - .05, zb, .42)):
        m = clipped(nm, sand); q = Mesh(); zz = np.linspace(z0, z1, 46); q.lathe([(bulb(z) * .985, z) for z in zz], m, 64); o = q.obj(nm, r); prop(o, "level", L); q = Mesh(); K = 14; q.loft([[(k / K * math.cos(a), k / K * math.sin(a), up * (1 - (k / K)) ** (1.0 if up > 0 else 2.0)) for a in [2 * math.pi * i / 64 for i in range(64)]] for k in range(K, 0, -1)], sand, True, True); o = q.obj(nm + "cap", r); R = [bulb(z) * .985 for z in L]; animate(o, [Vector((0, 0, z)) for z in L], None, [(a, a, min(1.0, a * 1.1)) for a in R])
        if up > 0 and anyag == "penz":                                         # coins and notes on the lower hill
            new = [copies(coin_mesh(.085, .020)), copies(bundle_mesh(1.4))]
            for i in range(120):
                u, a = math.sqrt(rnd(i, 3)) * .94, 2 * math.pi * rnd(i, 4); w = new[0 if rnd(i, 5) < .62 else 1](); tilt = Quaternion((-math.sin(a), math.cos(a), 0), .32) @ Quaternion((0, 0, 1), 6 * rnd(i, 6)); animate(w, [Vector((u * R[j] * math.cos(a), u * R[j] * math.sin(a), L[j] + up * min(1.0, R[j] * 1.1) * (1 - u) + .012)) for j in range(n)], [tilt] * n, [1.0 if R[j] > .25 else .001 for j in range(n)]); w.parent = r
    run = [v > .004 and tol != ig for v in share]; q = Mesh(); q.cyl((0, 0, 0), (0, 0, 1), .020, sand, 10); o = q.obj("stream", r); animate(o, [Vector((.003 * math.sin(i * 2.3), .003 * math.cos(i * 1.7), zb[i] + .3)) for i in range(n)], None, [(1 + .18 * math.sin(i * 2.9), 1 + .18 * math.sin(i * 2.9), max(.01, HN - zb[i] - .28)) if run[i] else (.001, .001, .001) for i in range(n)])
    new = copies(coin_mesh(.060, .016)) if anyag == "penz" else None; tiny = None
    for i in range(16 if anyag == "penz" else 60):                              # what falls through the neck
        if new:
            w = new()
        else:
            if tiny is None:
                q = Mesh(); q.ball((0, 0, 0), (.011,) * 3, sand, 8, 6); tiny = copies(q.obj("grain", r))
            w = tiny()
        T = .72; loc, qt, sc = [], [], []
        for j in range(n):
            t = (j / 60 + T * rnd(i, 8)) % T; z = HN - .05 - .5 * 9.8 * .85 * t * t; ok = run[j] and z > zb[j] + .30; loc.append(Vector((.05 * (rnd(i, 1) - .5) * (1 + 3 * t), .05 * (rnd(i, 2) - .5) * (1 + 3 * t), z))); sc.append(1.0 if ok else .0001); qt.append(Quaternion((1, .5 * rnd(i, 3), 0), 9 * t + i))
        animate(w, loc, qt, sc); w.parent = r
    furn.curtain_wall(-8, 8, 5.2, 10.5, 0.0, (.26, .014, .016), .30); [light("AREA", (s * 4.2, 2.6, .5), 320, (1.0, .42, .18), 1.6 * small(), look=(s * 2.6, 5.2, 4.2), name="skyfill") for s in (-1, 1)]; light("AREA", (0, 3.6, 2.4), 520, (1.0, .56, .22), 2.6 * small(), look=(0, .7, 2.2), name="rim2"); light("AREA", (0, -5.5, 4.2), 240, (1.0, .82, .62), 3.0 * small(), look=(0, 0, 1.9), name="fill"); light("SPOT", (-2.6, -4.5, 5.4), 2600, (1.0, .80, .50), .3 * small(), look=(0, .6, 3.2), spot=34, blend=.7, name="shaft")
    return dict(o=(0, 0, 0), cam=(-3.0, 3.0, -8.4, -1.9, .35, 3.0), rig=rigged(70, 90), view=((-1.5, .75, 5.05), (1.5, .75, 5.05), (0, .75, 0)), lens=30)


def glass():
    if "bigglass" in MATS:
        return MATS["bigglass"]
    m = bpy.data.materials.new("bigglass"); m.use_nodes = True; n = Nodes(m.node_tree); n.n.clear(); t = n("ShaderNodeBsdfTransparent"); n.put(t, "Color", (.96, .98, 1.0, 1)); g = n("ShaderNodeBsdfGlossy"); n.put(g, "Color", (1, .95, .86, 1)); n.put(g, "Roughness", .05); w = n("ShaderNodeLayerWeight", Blend=.28); x = n("ShaderNodeMixShader"); n.put(x, 0, n.math("MINIMUM", n.math("ADD", w.outputs[1], .025), .55)); e = n("ShaderNodeEmission", Color=(1.0, .80, .52, 1), Strength=.22); a = n("ShaderNodeAddShader"); n.l.new(g.outputs[0], a.inputs[0]); n.l.new(e.outputs[0], a.inputs[1]); n.l.new(t.outputs[0], x.inputs[1]); n.l.new(a.outputs[0], x.inputs[2]); o = n("ShaderNodeOutputMaterial"); n.l.new(x.outputs[0], o.inputs[0]); m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True; MATS["bigglass"] = m; return m


def clipped(name, like):
    """the material of `like`, cut off above the object's number "level" """
    m = like.copy(); m.name = name + "clip"; n = Nodes(m.node_tree); b = next(q for q in n.n if q.type == "BSDF_PRINCIPLED"); a = n("ShaderNodeAttribute"); a.attribute_type, a.attribute_name = "OBJECT", "level"; z = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Object"]).outputs[2]; n.put(b, "Alpha", n.math("LESS_THAN", z, a.outputs["Fac"])); m.surface_render_method = "DITHERED"; return m


# ------------------------------------------------------------------ the hill of gold
def plates_far(N, b):
    """white plates with a thin red line, side by side: the part of the hill that is too far for real ones"""
    d = N("ShaderNodeTexVoronoi", Vector=N("ShaderNodeTexCoord").outputs["Object"], Scale=3.6).outputs[0]
    c = N.mix(N.ramp(d, [(.395, 0), (.400, 1), (.425, 1), (.430, 0)]), (.80, .77, .70, 1), (.40, .05, .05, 1)); N.put(b, "Base Color", N.mix(N.ramp(d, [(.50, 0), (.56, 1)]), c, (.16, .13, .11, 1))); N.put(b, "Roughness", .25)
    N.put(b, "Normal", N("ShaderNodeBump", Height=N.ramp(d, [(.28, 0), (.46, 1), (.52, .9), (.56, 0)]), Strength=.7, Distance=.03).outputs[0])


def penzhegy(n, tol=0.0, ig=1.0, anyag="arany"):
    P = F(); H = 46.0; h = [H * lerp(tol, ig, smooth(-.10, n / 60 + .2, i / 60)) for i in range(n)]; city.sky((.010, .020, .070), (.050, .070, .20), (.62, .30, .16), 1.0, .35, ((.15, 1, .10), (1.0, .56, .22), .5))
    body = Mesh(); m = material("hillplates", plates_far) if anyag == "tanyer" else material("hillgold", lambda N, b: (N.put(b, "Metallic", 1.0), N.put(b, "Roughness", .30), N.put(b, "Base Color", N.mix(N("ShaderNodeTexVoronoi", Vector=N("ShaderNodeTexCoord").outputs["Object"], Scale=9.0).outputs[0], (1.0, .58, .16, 1), (.42, .18, .03, 1))), N.put(b, "Normal", N("ShaderNodeBump", Height=N("ShaderNodeTexVoronoi", Vector=N("ShaderNodeTexCoord").outputs["Object"], Scale=9.0).outputs[0], Strength=.9, Distance=.06).outputs[0]))); prof = lambda r: -.02 - .62 * max(0, r - .85) ** 1.12
    body.loft([[(r * math.cos(a), r * math.sin(a), prof(r) - .03 + .05 * math.sin(a * 5 + r) * min(1, r - .5)) for a in [2 * math.pi * i / 72 for i in range(72)]] for r in (60, 36, 20, 11, 7, 4.6, 3.2, 2.3, 1.6, 1.1, .7, .3, .01)], m, True, False); body.obj("ground"); new = [copies(coin_mesh(.085, .020)), copies(bar_mesh(1.25) if anyag == "arany" else bundle_mesh(1.35))] if anyag != "tanyer" else [copies(plate_mesh(False))] * 2
    plates = 1300 if anyag == "tanyer" else 0
    for i in range(plates or 620):                                              # real pieces near the top; the rest is far away
        r = 5.2 * math.sqrt((i + .5) / plates) + .05 * (rnd(i, 1) - .5) if plates else .10 + 4.4 * rnd(i, 1) ** .62; a = 2.39996 * i if plates else 2 * math.pi * rnd(i, 2); o = new[0 if rnd(i, 3) < (.70 if anyag == "arany" else .45) else 1](); sl = .52 * smooth(.6, 1.4, r); up = 0.0 if r < .85 else .012 + .02 * rnd(i, 5)
        if r < .55 and rnd(i, 6) < .5 and not plates:
            r += .5
        o.location = (r * math.cos(a), r * math.sin(a), prof(r) + .005 + up); o.scale = (1.30 if plates else 1.0,) * 3; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Quaternion((-math.sin(a), math.cos(a), 0), sl) @ Quaternion((0, 0, 1), 6.3 * rnd(i, 4)) @ Quaternion((1, 0, 0), (.45 if plates else .9 if r > .9 else .12) * (rnd(i, 7) - .5))
    for i in range(70 if anyag != "tanyer" else 0):                             # and some that slide down as it grows
        a = 2 * math.pi * rnd(i, 11); o = new[0](); r0 = .9 + 2.4 * rnd(i, 12); v = 1.0 + 1.2 * rnd(i, 13); loc, qt = [], []
        for f in range(n):
            r = .85 + (r0 - .85 + v * f / 60 * (1 if tol != ig else 0)) % 4.2; loc.append(Vector((r * math.cos(a + .1 * math.sin(r * 3)), r * math.sin(a + .1 * math.sin(r * 3)), prof(r) + .05 + .05 * abs(math.sin(r * 9 + i))))); qt.append(Quaternion((-math.sin(a), math.cos(a), 0), .5 + r * 5) @ Quaternion((0, 0, 1), i))
        animate(o, loc, qt)
    w = empty("below"); animate(w, [Vector((0, 0, -.6 - x)) for x in h]); q = Mesh(); gm = material("fields", lambda N, b: (N.put(b, "Base Color", (.030, .040, .034, 1)), N.put(b, "Roughness", .95), N.put(b, "Emission Color", (.60, .29, .155, 1)), N.put(b, "Emission Strength", N.ramp(N.math("DIVIDE", N("ShaderNodeCameraData").outputs["View Z Depth"], 130.0), [(.10, 0), (.75, 1)])))); q.box((0, 40, -.1), (260, 260, .2), gm); q.obj("plain", w)
    b = Mesh(); wl = [flat("hwall%d" % i, c, .85) for i, c in enumerate(((.16, .085, .060), (.12, .12, .13), (.20, .15, .10), (.085, .075, .085)))]; gw = glow("hwin", (1.0, .62, .26), 3.2); rf = flat("hroof", (.045, .032, .032), .9)
    for i in range(150):                                                        # the town that stays behind
        x = (rnd(i, 1) - .5) * 80; y = 5 + 62 * rnd(i, 2) ** 1.3; s = 1 if x > 0 else -1
        if abs(x) < 3.4 and y < 9:
            x = s * (3.6 + 3 * rnd(i, 4))
        a, d, t = 2.2 + 2.6 * rnd(i, 5), 2.4 + 2 * rnd(i, 6), 2.6 + 7 * rnd(i, 7) ** 2.2 + (6 if y > 40 else 0); b.box((x, y, t / 2), (a, d, t), wl[i % 4]); b.box((x, y, t + .08), (a + .2, d + .2, .16), rf)
        for k in range(int(t / .9)):
            for j in range(int(a / .75)):
                if rnd(i * 31 + k * 7 + j, 9) < .55:
                    b.box((x - a / 2 + .5 + j * .75, y - d / 2 - .02, .8 + k * .9), (.30, .03, .42), gw)
    b.obj("town", w); cm = material("cloudm", lambda N, bs: (N.put(bs, "Base Color", (.80, .70, .70, 1)), N.put(bs, "Roughness", 1.0), N.put(bs, "Emission Color", (.80, .46, .40, 1)), N.put(bs, "Emission Strength", .16), N.put(bs, "Subsurface Weight", .4)))
    for i in range(66):                                                         # clouds in layers: they pass by and stay below; at the end he stands over a sea of them
        a = -1.35 + 2.7 * rnd(i, 21) + math.pi / 2; d = 6.5 + 26 * rnd(i, 22); z = (15, 27, 40, 41.5)[i % 4] + (5 if i % 4 < 2 else 2.2) * rnd(i, 23) - (d * .10 if i % 4 > 1 else 0); q = Mesh(); k = 1.0 + d / 14
        [q.ball(((j - 3) * .85 * k, (rnd(i * 7 + j, 2) - .5) * k, .45 * k * math.sin(j / 6 * math.pi) * (.6 + rnd(i * 7 + j, 3))), (k * (.75 + .6 * rnd(i * 7 + j, 1)),) * 2 + (k * (.45 + .35 * rnd(i * 7 + j, 4)),), cm, 20, 12) for j in range(7)]; o = q.obj("cloud", w); o.location = (d * math.cos(a), d * math.sin(a), z)
    s = Mesh(); sm = glow("stars", (1.0, .92, .80), 5.0)
    for i in range(240):
        a = math.pi * rnd(i, 31); d = 70; z = 6 + 50 * rnd(i, 32); s.ball((d * math.cos(a), d * math.sin(a), z), (.10 + .12 * rnd(i, 33) ** 3,) * 3, sm, 6, 4)
    o = s.obj("stars"); o.visible_shadow = False; animate(o, None, None, [1.0 if x > 20 else .0001 if x < 12 else (x - 12) / 8 for x in h]); q = Mesh(); q.ball((-16, 58, 16), (3.4,) * 3, glow("moondisc", (1.0, .88, .66), 3.0), 40, 24); o = q.obj("moonball"); o.visible_shadow = False
    light("SUN", (0, 0, 20), 1.6, (1.0, .60, .34), .06, look=(3, -4, 0), name="sun"); light("SUN", (0, 0, 20), .7, (.46, .58, 1.0), .2, look=(-3, 5, 6), name="moon"); P.air(.004, (1.0, .80, .66), ((-30, -6, -2.5), (30, 40, 10)))
    if not P.PLAIN:
        props.dust(n, ((-2.4, -1.6, .1), (2.4, 2.4, 3.0)), 90, .0018, (1.0, .74, .34), 1.3)
    return dict(o=(0, 0, 0), cam=(-2.8, 2.8, -7.5, -1.7, .10, 3.2), rig=rigged(44, 74, (1.0, .76, .50), (1.0, .60, .30)), view=((-1.9, 0, -1.3), (1.9, 0, -1.3), (0, 0, 2.4)), lens=30, ground=lambda x, y: 0.0 if math.hypot(x, y) < .95 else prof(math.hypot(x, y)))


# ------------------------------------------------------------------ the lot
def house(level):
    """what stands on the lot; the origin is the middle of its front wall on the ground"""
    r = empty("house%d" % level); q = Mesh(); win = glow("housewin", (1.0, .58, .22), 1.15); wh = furn.paint((.72, .68, .60), .5, .15); g = den.gold("housegold", (1.0, .60, .20), .25)
    if level == 0:
        w = furn.wood("pine", 1.0, .7, 1); [q.cyl((x, .2, 0), (x, .2, .95), .035, w, 10) for x in (-.34, .34)]; b = flat("saleboard", (.80, .76, .66), .7); q.box((0, .17, .82), (.96, .04, .46), b); q.obj("houseshape", r, .006, 1); text("FOR SALE", .165, flat("salered", (.50, .025, .020), .5), .006, r, (0, .142, .87)); text("$1,000", .15, flat("saleink", (.05, .05, .06), .5), .006, r, (0, .142, .70)); return r
    W, D, Hh, fl, wall, roof = {1: (1.7, 1.5, 1.55, 1, (.23, .15, .085), (.10, .085, .075)), 2: (2.9, 2.4, 2.0, 1, (.56, .50, .36), (.17, .050, .040)), 3: (4.0, 3.0, 3.7, 2, (.42, .52, .56), (.075, .080, .10)), 4: (6.0, 3.4, 4.3, 2, (.72, .66, .54), (.060, .062, .075))}[level]; wm = furn.wood("pine", 1.4, .8, 2) if level == 1 else furn.paint(wall, .55, .25); rm = flat("roof%d" % level, roof, .8); q.box((0, D / 2, Hh / 2), (W, D, Hh), wm)
    if level > 1:
        [q.box((0, -.008, .10 + i * .17), (W + .012, .012, .012), flat("lap%d" % level, tuple(v * .72 for v in wall), .8)) for i in range(int(Hh / .17) - 1)]; q.box((0, D / 2, .06), (W + .14, D + .14, .12), flat("foundation", (.16, .14, .13), .9)); [q.box((s * (W / 2 + .005), -.012, Hh / 2), (.12, .05, Hh), wh) for s in (-1, 1)]
    e, rh = .22 if level > 1 else .14, W * (.30 if level < 3 else .24) if level < 4 else 1.15
    for s in (-1, 1):                                                          # gable roof
        a = [(0, -e, Hh + rh), (0, D + e, Hh + rh), (s * (W / 2 + e), D + e, Hh - .10), (s * (W / 2 + e), -e, Hh - .10)]; q.add(a + [(x, y, z - .10) for x, y, z in a], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7)] if s < 0 else [(3, 2, 1, 0), (4, 5, 6, 7), (4, 7, 3, 0), (2, 6, 5, 1), (7, 6, 2, 3)], rm)
    q.add([(-W / 2, 0, Hh), (W / 2, 0, Hh), (0, 0, Hh + rh * .93)], [(0, 1, 2)], wm); door = {1: 0, 2: -.55, 3: 0, 4: 0}[level]; dh = 1.25 if level == 1 else 1.62; dc = furn.paint({1: (.12, .09, .06), 2: (.42, .04, .035), 3: (.06, .16, .14), 4: (.030, .028, .034)}[level], .3, .1); q.box((door, -.02, dh / 2 + .06), (.72 if level < 4 else 1.05, .06, dh), dc); q.ball((door + .24, -.07, dh * .48), (.03,) * 3, g, 12, 8)
    if level > 1:
        [q.box((door + s * (.41 if level < 4 else .60), -.03, dh / 2 + .08), (.09, .08, dh + .12), wh) for s in (-1, 1)]; q.box((door, -.03, dh + .14), (.98 if level < 4 else 1.4, .09, .11), wh)
    xs = {1: (.52,), 2: (.62,), 3: (-1.30, 1.30), 4: (-2.35, -1.45, 1.45, 2.35)}[level]
    for f in range(fl):
        for x in xs if f == 0 else xs + ((0,) if level > 2 else ()):
            z = (1.10 if level > 1 else .95) + f * 1.75; ww, wh_ = (.62, .82) if level > 1 else (.38, .38); q.box((x, -.006, z), (ww, .02, wh_), win); [q.box((x + s * (ww / 2 + .035), -.02, z), (.07, .05, wh_ + .10), wh) for s in (-1, 1)]; [q.box((x, -.02, z + s * (wh_ / 2 + .035)), (ww + .14, .05, .07), wh) for s in (-1, 1)]; q.box((x, -.022, z), (.03, .03, wh_), wh); q.box((x, -.022, z), (ww, .03, .03), wh)
            if level in (2, 3):
                [q.box((x + s * (ww / 2 + .19), -.02, z), (.20, .035, wh_ + .06), dc) for s in (-1, 1)]
    if level in (2, 3):                                                       # porch
        pw = W if level == 3 else 1.7; px = 0 if level == 3 else door; q.box((px, -.55, .07), (pw, 1.10, .14), furn.wood("oak", 1, .6, 0)); q.add([(px - pw / 2 - .1, -1.2, 1.88), (px + pw / 2 + .1, -1.2, 1.88), (px + pw / 2 + .1, .02, 2.16), (px - pw / 2 - .1, .02, 2.16)], [(0, 1, 2, 3)], rm); q.box((px, -1.12, 1.84), (pw + .16, .10, .10), wh); [q.cyl((px + pw * (i / (3 if level == 3 else 1) - .5) * .94, -1.08, .12), (px + pw * (i / (3 if level == 3 else 1) - .5) * .94, -1.08, 1.82), .05, wh, 14) for i in range(4 if level == 3 else 2)]
    if level == 4:                                                            # columns, steps, lions
        st = city.stone("mansionstone", (.62, .56, .46), 1.0, .08); [q.box((0, -.75 - .18 * i, .24 - .08 * i), (3.6 + .3 * i, 1.5, .08), st) for i in range(3)]; [q.lathe([(.20, .26), (.20, .34), (.145, .40), (.125, 2.2), (.13, 3.35), (.20, 3.44), (.20, 3.56)], st, 26, Matrix.Translation((x, -1.15, 0))) for x in (-1.55, -.85, .85, 1.55)]; q.box((0, -.62, 3.66), (3.7, 1.35, .20), st); q.add([(-1.9, -1.30, 3.76), (1.9, -1.30, 3.76), (0, -1.30, 4.72), (-1.9, .05, 3.76), (1.9, .05, 3.76), (0, .05, 4.72)], [(0, 1, 2), (0, 2, 5, 3), (1, 4, 5, 2)], st); q.ball((0, -1.31, 4.12), (.24, .03, .24), win, 24, 12)
        for s in (-1, 1):
            l = den.lion(1.05, r); l.location = (s * 1.95, -2.0, .02); q.box((s * 2.7, D * .5, Hh + .75), (.42, .42, 1.6), st)
    elif level > 1:
        q.box((W * .30, D * .55, Hh + rh * .62), (.38, .38, rh * 1.15), flat("chimney", (.22, .065, .045), .9))
    q.obj("houseshape", r, .008, 1); return r


def telek(n, szintek=((0, 0), (.8, 1), (1.6, 2), (2.4, 3), (3.2, 4)), ido="morning"):
    P = F(); import places; H = places.HOUR[ido]; city.sky(*H["sky"][:3], H["sky"][3], .6); y0, big = 5.2, 1.55; import yard; yard.lawn(n, ((.040, .085, .016), (.070, .125, .024)), deep=0, blades=1500 if P.PLAIN else 42000, high=.075, near=(-5.2, 5.2, -5.6, 5.0), free=((-.66, -.4, .22), (.66, -.4, .22), (0, -.6, .22)) + tuple((0, y / 2, .52) for y in range(1, 11))); q = Mesh(); [q.box((.06 * math.sin(i * 2.2), .7 + i * .62, .012), (.86, .50, .05), city.stone("pathstone", (.42, .38, .32), 3.0, .1)) for i in range(7)]; q.obj("path", None, .012, 2); K = [[float(a), int(b)] for a, b in szintek]
    t = Mesh(); lf = flat("farleaf", (.055, .095, .030) if ido != "dusk" else (.030, .045, .030), .95); tr = flat("fartrunk", (.06, .035, .022), .95)
    for i in range(26):
        x = (rnd(i, 1) - .5) * 52; y = 13 + 22 * rnd(i, 2); k = 1.3 + 1.6 * rnd(i, 3); t.cyl((x, y, 0), (x, y, 2.0 * k), .13 * k, tr, 8); [t.ball((x + (rnd(i * 5 + j, 4) - .5) * 1.6 * k, y + (rnd(i * 5 + j, 5) - .5) * k, (1.9 + 1.0 * rnd(i * 5 + j, 6)) * k), (.95 * k, .85 * k, .80 * k), lf, 16, 10) for j in range(5)]
    fc = furn.paint((.72, .70, .64), .6, .1); [t.box((s * (5.5 + .24 * i), 5.6, .48), (.15, .03, .96), fc) for s in (-1, 1) for i in range(34)]; [t.box((s * 9.4, 5.63, z), (8.2, .03, .07), fc) for s in (-1, 1) for z in (.28, .66)]; t.obj("trees")
    for j, (t0, lv) in enumerate(K):                                            # each one jumps out of the ground, the one before sinks
        h = house(lv); t1 = K[j + 1][0] if j + 1 < len(K) else 99; h.location = (0, y0, 0); sc = []
        for f in range(n):
            s = f / 60; u = clamp((s - t0) / .42) if t0 > 0 else 1.0; up = 1 - math.exp(-6 * u) * math.cos(9 * u) if 0 < u < 1 else u; dn = clamp((s - t1) / .16); v = max(.0001, up * (1 - dn)) if s >= t0 - 1e-6 else .0001; w_ = big * min(1.0, .55 + .45 * up); sc.append((w_, w_, big * v) if v > .001 else (.0001,) * 3)
        animate(h, None, None, sc)
        if t0 > 0 and not P.PLAIN:
            m = props.smoke_mat("growdust", (.56, .47, .36), .5, .08, 5.0); W = {0: .9, 1: 1.6, 2: 2.5, 3: 3.4, 4: 4.8}[lv]; props.puffs(n, [(t0 + .012 * i, Vector((W * (-1 + 2 * i / 21), y0 - .25 - (2.4 if lv == 4 else .5) * rnd(i, 5), .15)), (.9 * (rnd(i, 1) - .5), -.5 * rnd(i, 2), .6 + .7 * rnd(i, 3)), .18, .75, .80, .55) for i in range(22)], m, 3.0 + j)
    e = dict(morning=2.2, gold=2.0, dusk=.9)[ido]; s = light("SUN", (0, 0, 20), e, H["beam"][0], .03, look=(4, 9, 6), name="sun"); T = n / 60; w = [math.radians(lerp(-46, 46, i / max(1, n - 1))) for i in range(n)]; animate(s, None, [(Vector((math.sin(a) * .8, .62, -.75))).to_track_quat("-Z", "Y") for a in w]); light("AREA", (0, -5, 7), 90, H["win"][0], 5 * small(), look=(0, 1, 1), name="skyfill"); P.air(.0022, H["air"][1], ((-9, -9, 0), (9, 14, 8)))
    return dict(o=(0, 0, 0), cam=(-3.4, 3.4, -11.0, -1.9, .40, 3.2), rig=rigged(30, 46, H["key"][0], H["rim"][0]), view=((-4.9, y0, 0), (4.9, y0, 0), (0, y0, 7.9)), lens=30, ground=lambda x, y: yard.rise(x, y))


# ------------------------------------------------------------------ two heaps
def ket_halom(n, bal=((0, 1000), (3, 4000)), jobb=((0, 1000), (3, 90000)), anyag="bankjegy", csucs=None):
    """csucs = the dollars of a heap of full height: the same number in every shot of a film keeps the heaps comparable"""
    stage(n); vmax = csucs or max(v for k in (bal, jobb) for _, v in k) or 1; tops = {}
    for s, k, sd in ((-1, bal, 1.0), (1, jobb, 4.0)):
        tops["top_left" if s < 0 else "top_right"] = (lambda S, s: lambda i: (s * 1.12, 1.05, .14 + 2.30 * S(i / 60)))(grown([tuple(v) for v in k], vmax), s)
        q = Mesh(); q.lathe([(.001, .10), (1.16, .10), (1.19, .08), (1.20, .0)], city.stone("plinth", (.030, .024, .026), 1.0, .06, rough=(.08, .2)), 56, Matrix.Translation((s * 1.12, 1.05, 0))); q.lathe([(1.17, .085), (1.20, .10), (1.185, .115), (1.15, .105)], den.gold("plinthgold", (1.0, .62, .20), .2), 56, Matrix.Translation((s * 1.12, 1.05, 0))); q.obj("plinth"); heap(n, (s * 1.12, 1.05, .105), [tuple(v) for v in k], vmax, 1.12, 2.30, 1050, anyag, sd)
        light("SPOT", (s * 2.2, -3.2, 5.6), 2600, (1.0, .80, .52), .25 * small(), look=(s * 1.12, 1.05, 1.1), spot=34, blend=.6, name="shaft")
    q = Mesh(); q.box((0, 3.4, 5.0), (14, .2, 10.0), city.stone("vaultwall", (.075, .056, .052), 1.0, .2)); st = flat("vaultsteel", (.30, .29, .28), .28, 1.0); M = Matrix.Translation((0, 3.26, 2.05)) @ Matrix.Rotation(math.pi / 2, 4, "X"); q.lathe([(1.70, 0), (1.70, .16), (1.52, .20), (1.48, .10), (.001, .10)], st, 80, M); q.lathe([(1.22, .10), (1.22, .24), (1.10, .27), (.001, .27)], st, 80, M); g = den.gold("vaultgold", (1.0, .60, .18), .22); q.lathe([(1.53, .19), (1.56, .23), (1.50, .24), (1.47, .20)], g, 80, M); [q.cyl(tuple(M @ Vector((1.36 * math.cos(a), 1.36 * math.sin(a), .10))), tuple(M @ Vector((1.36 * math.cos(a), 1.36 * math.sin(a), .20))), .07, g, 16) for a in [2 * math.pi * i / 16 for i in range(16)]]; q.obj("vault", None, .006, 1)
    w = empty("vaultwheel", None, (0, 2.94, 2.05)); q = Mesh(); q.pipe([(.46 * math.cos(a), 0, .46 * math.sin(a)) for a in [2 * math.pi * i / 40 for i in range(41)]], .035, g, 12); [q.cyl((0, 0, 0), (.60 * math.cos(a), 0, .60 * math.sin(a)), .026, g, 10) for a in [2 * math.pi * i / 6 for i in range(6)]]; q.ball((0, 0, 0), (.11, .08, .11), g, 20, 12); q.obj("wheelbody", w); animate(w, None, [Quaternion((0, 1, 0), .35 * i / 60) for i in range(n)]); light("AREA", (0, .6, 5.6), 420, (1.0, .64, .32), 2.2 * small(), look=(0, 3.3, 2.0), name="skyfill"); light("AREA", (0, -5.0, 3.4), 150, (1.0, .82, .62), 3.0 * small(), look=(0, 0, 1.0), name="fill")
    return dict(o=(0, 0, 0), cam=(-2.8, 2.8, -8.0, -1.8, .40, 2.9), rig=rigged(70, 90), move=tops, view=((-2.15, 1.05, 0), (2.15, 1.05, 0), (0, 1.05, 2.6)), lens=30)


# ------------------------------------------------------------------ the clock
def gear(r, teeth, m, th=.16, holes=5):
    """a toothed wheel, its axis along y"""
    q = Mesh(); R = Matrix.Rotation(math.pi / 2, 4, "X"); q.lathe([(r * .93, -th / 2), (r * .93, th / 2), (r * .74, th / 2), (r * .74, -th / 2), (r * .93, -th / 2)], m, 72, R); q.lathe([(r * .24, -th * .7), (r * .24, th * .7), (r * .07, th * .7), (r * .07, -th * .7), (r * .24, -th * .7)], m, 40, R)
    for i in range(teeth):
        a = 2 * math.pi * i / teeth; q.box((0, 0, 0), (r * .11, th, 2 * math.pi * r / teeth * .50), m, Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((r * .97, 0, 0)))
    for i in range(holes):
        a = 2 * math.pi * i / holes; q.box((0, 0, 0), (r * .56, th * .6, r * .13), m, Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((r * .49, 0, 0)))
    return q


def orlap(n, ora=12.0, korok=3.0):
    stage(n, floor=False); q = Mesh(); face = city.stone("clockface", (.060, .046, .050), .8, .05, rough=(.06, .22)); iv = city.stone("clockring", (.78, .70, .54), 1.4, .06, rough=(.2, .4)); g = den.gold("clockgold", (1.0, .62, .20), .20); q.lathe([(3.10, -.35), (3.10, .0), (2.95, .05), (2.82, .0), (.001, .0)], face, 120); q.lathe([(2.66, .004), (1.72, .004)], iv, 120); [q.lathe([(r + .040, .0), (r + .018, .03), (r - .018, .03), (r - .040, .0)], g, 120) for r in (2.66, 1.72, 2.97)]; q.box((0, 6, -.45), (40, 40, .1), city.stone("voidfloor", (.030, .024, .026), .7, .06, rough=(.06, .2)))
    for i in range(60):
        a = 2 * math.pi * i / 60; w = .06 if i % 5 == 0 else .018; q.box((0, 0, .012), (w, .17 if i % 5 == 0 else .10, .024), g if i % 5 == 0 else flat("tick", (.03, .025, .025), .5), Matrix.Rotation(-a, 4, "Z") @ Matrix.Translation((0, 2.54, 0)))
    q.lathe([(1.00, .0), (1.00, .15), (.96, .18), (.001, .18)], face, 72); q.lathe([(1.01, .12), (1.04, .15), (1.00, .19), (.94, .185)], g, 72); q.obj("clock"); import town
    for i, s in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        a = -math.pi * i / 6 + math.pi / 2; p = (2.08 * math.cos(a), 2.08 * math.sin(a), .014); text(s, .50, flat("numeral", (.030, .022, .022), .35), .02, None, p, (0, 0, a - math.pi / 2), font=town.F("PlayfairDisplay-Black.ttf"))
    for nm, L, w, z, k in (("hour", 1.72, .13, .060, 1 / 12), ("minute", 2.52, .095, .105, 1.0)):
        r = empty(nm, None, (0, 0, z)); q = Mesh(); q.add([(-w * .5, .6, 0), (-w, L * .66, 0), (0, L, 0), (w, L * .66, 0), (w * .5, .6, 0), (-w * .5, .6, .035), (-w, L * .66, .035), (0, L, .035), (w, L * .66, .035), (w * .5, .6, .035)], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9), (0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8)], g); q.box((0, .4, .017), (w, .9, .034), g); q.obj(nm + "hand", r, .006, 2); a0 = ora / 12 * 2 * math.pi if nm == "hour" else (ora % 1) * 2 * math.pi; animate(r, None, [Quaternion((0, 0, 1), -(a0 + 2 * math.pi * korok * k * (smooth(0, 1, i / max(1, n - 1)) * .5 + .5 * i / max(1, n - 1)))) for i in range(n)])
    old = den.gold("gearold", (.72, .38, .12), .34); dark = den.gold("geardark", (.30, .17, .08), .42)      # the works of the clock stand behind them
    for x, y, z, r, teeth, m, v in ((-1.55, 4.2, 2.3, 1.75, 30, old, .22), (1.30, 4.6, 3.55, 1.45, 24, g, -.275), (1.75, 4.0, .95, 1.10, 18, old, .367), (-.45, 5.0, 5.2, 1.60, 28, dark, -.236), (-3.2, 5.2, 4.7, 1.3, 22, dark, -.3), (3.3, 5.2, 2.4, 1.4, 24, dark, .275), (.10, 3.7, 1.35, .62, 12, g, -.55)):
        o = gear(r, teeth, m).obj("gear", None, .012, 2); o.location = (x, y, z); f = korok / max(.5, n / 60) * 1.6; animate(o, None, [Quaternion((0, 1, 0), v * f * 2 * math.pi * i / 60) for i in range(n)])
    light("SPOT", (0, -.8, 8.0), 5200, (1.0, .82, .58), .30 * small(), look=(0, .1, 0), spot=50, blend=.6, name="shaft"); light("AREA", (-3.4, .8, 5.6), 700, (1.0, .66, .34), 1.8 * small(), look=(0, 4.6, 2.6), name="skyfill"); light("AREA", (3.6, 1.6, 1.0), 260, (1.0, .50, .20), 1.4 * small(), look=(0, 4.6, 3.0), name="skyfill"); light("AREA", (0, -5.5, 3.6), 120, (1.0, .82, .62), 3 * small(), look=(0, 0, .8), name="fill")
    return dict(o=(0, 0, .18), cam=(-3.4, 3.4, -7.4, -1.7, .30, 4.0), rig=rigged(70, 100), view=((-2.75, 0, -.18), (2.75, 0, -.18), (0, 2.6, -.18), (0, -2.6, -.18)), lens=30)
