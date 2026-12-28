"""film3d.yard: the back yard of an American family house: grass in the wind, an oak with a swing, picket fence, porch, hills; the jar, the notes, the ball"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import city
import den
import town
from base import Mesh, Nodes, animate, clamp, curve, empty, flat, glow, lerp, link, material, noise, prop, rnd, smooth, text
from city import light

PICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pics")
HOLE = (0.0, 0.0)
OAK = (1.75, 2.1)
BLUE_HOUR, NIGHT = 0, 1


# ------------------------------------------------------------------ pictures on paper
def picture(n, file, vec):
    t = n("ShaderNodeTexImage", Vector=vec); t.image = bpy.data.images.load(os.path.join(PICS, file), check_existing=True); t.extension = "EXTEND"; return t.outputs[0]


def note_mat(front="later.jpg", back="kupon.jpg"):
    """paper with a picture on each side; needs a UV map"""
    def build(n, bs):
        uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeUVMap")); g = n("ShaderNodeNewGeometry"); a = picture(n, front, n("ShaderNodeCombineXYZ", X=uv.outputs[0], Y=uv.outputs[1]).outputs[0]); b = picture(n, back, n("ShaderNodeCombineXYZ", X=n.math("SUBTRACT", 1.0, uv.outputs[0]), Y=uv.outputs[1]).outputs[0])
        n.put(bs, "Base Color", n.mix(g.outputs["Backfacing"], a, b)); n.put(bs, "Roughness", .82); n.put(bs, "Subsurface Weight", .12)
    return material("note_%s_%s" % (front[:-4], back[:-4]), build)


def pic_mat(file, k=0.0, rough=.8):
    def build(n, bs):
        c = picture(n, file, n("ShaderNodeUVMap").outputs[0]); n.put(bs, "Base Color", c); n.put(bs, "Roughness", rough)
        if k:
            n.put(bs, "Emission Color", c); n.put(bs, "Emission Strength", k)
    return material("pic_%s_%.1f" % (file[:5], k), build)


def grid(name, fn, nu, nv, m, parent=None):
    """a sheet fn(u, v) -> point, with its UV map"""
    v = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]; f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m); uv = me.uv_layers.new(name="UVMap"); q = np.array([[(k % (nu + 1)) / nu, (k // (nu + 1)) / nv] for p in f for k in p], np.float32); uv.data.foreach_set("uv", q.ravel()); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.update(); return link(bpy.data.objects.new(name, me), parent)


def note(w=.150, bend=.010, parent=None, m=None, seed=0.0):
    """lies in its x-y plane, LATER up, the promise underneath"""
    h = w * .633; return grid("note", lambda u, v: ((u - .5) * w, (v - .5) * h, bend * (4 * (u - .5) ** 2 + .35 * math.sin(u * 5 + seed) * (v - .5)) - .006 * w / .15 * abs(math.sin(math.pi * (u - .5))) * 0), 10, 6, m or note_mat(), parent)


# ------------------------------------------------------------------ the jar
def jar_glass():
    def build(n, bs):
        f = n("ShaderNodeLayerWeight", Blend=.35).outputs[1]; n.put(bs, "Base Color", (.55, .72, .70, 1)); n.put(bs, "Roughness", .04); n.put(bs, "Alpha", n.math("ADD", .07, n.math("MULTIPLY", n.math("POWER", f, 2.2), .55))); n.put(bs, "Specular IOR Level", 1.0); n.put(bs, "Coat Weight", 1.0); n.put(bs, "Coat Roughness", .03)
    m = material("jarglass", build); m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True; return m


def jar(parent=None, full=1.0, lid=True, k=1.0, old=False):
    """a big preserving jar with her label; origin at the bottom, front to -y; returns (root, lid)"""
    r = empty("jar", parent); g = jar_glass(); q = Mesh(); R, H = .088, .225
    q.lathe([(.001, .004), (R * .86, .004), (R * .97, .012), (R, .030), (R, H * .72), (R * .97, H * .80), (R * .80, H * .90), (R * .76, H * .93), (R * .76, H)], g, 48); o = q.obj("glass", r); o.visible_shadow = False
    t = empty("lid", r, (0, 0, H - .006)); z = flat("jarzinc" + ("old" if old else ""), (.62, .47, .24) if not old else (.36, .25, .15), .34 if not old else .6, 1.0); q = Mesh(); q.lathe([(R * .79, -.018), (R * .84, -.018), (R * .84, .012), (R * .80, .020), (.001, .020)], z, 48)
    for i in range(36):
        a = 2 * math.pi * i / 36; q.box((R * .845 * math.cos(a), R * .845 * math.sin(a), -.003), (.004, .004, .024), z)
    q.obj("lid", t, .0012)
    if not lid:
        t.scale = (.0001,) * 3
    w = math.radians(118); lz0, lz1 = .042, .150
    grid("label", lambda u, v: ((R + .0016 + .0012 * math.sin(v * 9 + u * 7)) * math.sin((u - .5) * w), -(R + .0016 + .0012 * math.sin(v * 9 + u * 7)) * math.cos((u - .5) * w), lerp(lz0, lz1, v)), 24, 6, pic_mat("dad.jpg", .0), r)
    nm = note_mat(); pm = [flat("fold%d" % i, c, .85) for i, c in enumerate(((.78, .72, .58), (.70, .64, .50), (.82, .77, .66)))]; cnt = int(74 * full); p = Mesh()
    for i in range(cnt):
        z_ = .014 + (H * .80 - .02) * (i / 74) * .98; a = 2 * math.pi * rnd(i, 1); rr = R * .60 * rnd(i, 2) ** .5; M = Matrix.Translation((rr * math.cos(a), rr * math.sin(a), z_)) @ Matrix.Rotation(rnd(i, 3) * 6.28, 4, "Z") @ Matrix.Rotation((rnd(i, 4) - .5) * 1.5, 4, "X") @ Matrix.Rotation((rnd(i, 5) - .5) * 1.0, 4, "Y"); s = .019 + .008 * rnd(i, 6); d = .003 + .010 * rnd(i, 7)
        p.add([M @ Vector(v) for v in ((-s, 0, 0), (s, 0, 0), (s, s * 1.1, d), (-s, s * 1.1, d), (s, -s * 1.1, d * .8), (-s, -s * 1.1, d * .8))], [(0, 1, 2, 3), (1, 0, 5, 4)], pm[i % 3])
    p.obj("folded", r)
    for i in range(int(7 * full)):                                             # some lean against the glass so that the red word shows
        a = -math.pi / 2 + (-1) ** i * (1.18 + .22 * (i // 2)); o = note(.075, .004, r, nm, i); z_ = .045 + .021 * i; o.location = (R * .80 * math.cos(a), R * .80 * math.sin(a), z_); o.rotation_euler = (math.pi / 2 - .15, (rnd(i, 9) - .5) * .9, a + math.pi / 2)
    r.scale = (k,) * 3; return r, t


def ball(k=.115):
    """the red ball with a cream band; origin in its middle"""
    r = empty("ball"); q = Mesh(); q.ball((0, 0, 0), (k, k, k), flat("ballred", (.62, .018, .016), .28, 0, Coat_Weight=.7), 36, 24); b = flat("ballcream", (.84, .76, .58), .35, 0, Coat_Weight=.6); n = 40
    q.loft([[(k * 1.004 * math.cos(t) * math.cos(a), k * 1.004 * math.cos(t) * math.sin(a), k * 1.004 * math.sin(t)) for a in [2 * math.pi * i / n for i in range(n)]] for t in (-.17, -.09, 0, .09, .17)], b, True, False); q.obj("ball", r); return r


def barn_lamp(k=1.0, power=16.0, parent=None):
    """a stable lantern with a living flame"""
    r = empty("barnlamp", parent); m = flat("lampred", (.20, .020, .016), .35, .3, Coat_Weight=.5); s = flat("lampsteel", (.30, .27, .23), .35, 1.0); q = Mesh(); q.lathe([(.001, 0), (.070, 0), (.074, .012), (.062, .045), (.040, .062)], m, 28); q.lathe([(.046, .188), (.052, .196), (.030, .222), (.026, .250), (.001, .252)], m, 28)
    for a in (0, math.pi):
        q.pipe([(math.cos(a) * .062, 0, .04), (math.cos(a) * .078, 0, .09), (math.cos(a) * .078, 0, .18), (math.cos(a) * .046, 0, .235)], .0062, s, 8)
    q.pipe([(.05 * math.cos(t), 0, .235 + .095 * math.sin(t)) for t in [math.pi * i / 10 for i in range(11)]], .0035, s, 6); q.obj("lamp", r); g = Mesh(); g.lathe([(.036, .062), (.052, .095), (.054, .125), (.044, .165), (.040, .190)], city.glass(), 28); o = g.obj("chimney", r); o.visible_shadow = False
    f = Mesh(); f.lathe([(.001, .066), (.011, .078), (.014, .094), (.008, .118), (.0005, .142)], glow("lampflame", (1, .56, .17), 34), 14); o = f.obj("flame", r); o.visible_shadow = False
    l = light("POINT", (0, 0, .115), power, (1, .56, .22), .035, name="lantern"); l.parent = r; r.scale = (k,) * 3; return r


# ------------------------------------------------------------------ the ground
def rise(x, y):
    """soft waves of the lawn; flat where the figures are"""
    d = clamp((math.hypot(x, y) - 2.0) / 5.0); return (.10 * math.sin(x * .55 + 1) * math.sin(y * .43 + .4) + .05 * math.sin(x * 1.3 + y * .8)) * d


def dig(x, y, deep=1.0, pile=(.62, .22)):
    """(height, how much bare earth) round the hole"""
    r = math.hypot(x - HOLE[0], (y - HOLE[1]) * 1.08) + .018 * math.sin(math.atan2(y, x) * 5 + 1) + .010 * math.sin(math.atan2(y, x) * 11); z = -.36 * deep * (1 - smooth(.150, .225, r)); e = 1 - smooth(.24, .34, r); a, b = x - pile[0], y - pile[1]
    p = math.exp(-((a / .22) ** 2 + (b / .17) ** 2)); z += deep * (.17 * p * (1 + .16 * math.sin(x * 31) * math.sin(y * 27)) + .020 * math.exp(-((r - .27) / .05) ** 2)); return z, max(e, smooth(.10, .34, p)) * (1 if deep else 0)


def lawn_mat(name, a, b, soil=(.055, .032, .019)):
    def build(n, bs):
        P = n("ShaderNodeNewGeometry").outputs["Position"]; q = n("ShaderNodeTexNoise", Vector=P, Scale=.7, Detail=5); f = n("ShaderNodeTexNoise", Vector=P, Scale=28, Detail=5, Roughness=.7); d = n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="dirt").outputs[2]
        g = n.mix(n.ramp(q, [(.35, 0), (.65, 1)]), (*a, 1), (*b, 1)); s = n.mix(n.ramp(f, [(.3, 0), (.7, 1)]), (*[v * .45 for v in soil], 1), (*[v * 1.6 for v in soil], 1)); n.put(bs, "Base Color", n.mix(d, g, s)); n.put(bs, "Roughness", .92); n.put(bs, "Normal", n("ShaderNodeBump", Height=f, Strength=.9, Distance=.03).outputs[0])
    return material(name, build)


def axis(lo, hi, fine, step, grow=1.16):
    """coordinates, close together round 0, wider and wider outside"""
    p, x, s = [0.0], 0.0, step
    while x < hi:
        s = step if x < fine else s * grow; x += s; p.append(x)
    x, s = 0.0, step
    while x > lo:
        s = step if -x < fine else s * grow; x -= s; p.insert(0, x)
    return p


def lawn(n, col=((.040, .075, .016), (.070, .110, .022)), tip=(.24, .30, .055), deep=1.0, blades=46000, wind=1.0, high=.105, near=(-3.4, 3.4, -4.4, 7.5), free=(), seed=1.0, name="lawn"):
    """earth with a hole and blades of grass that lie down in running waves; free = [(x, y, radius)] without blades"""
    X, Y = axis(-34, 34, 1.0, .030), axis(-9, 46, 1.0, .030); v, di = [], []
    for y in Y:
        for x in X:
            z, e = dig(x, y, deep); v.append((x, y, rise(x, y) + z)); di.append(e)
    k = len(X); f = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(len(Y) - 1) for i in range(k - 1)]; me = bpy.data.meshes.new("earth"); me.from_pydata(v, [], f); me.materials.append(lawn_mat(name, *col)); me.polygons.foreach_set("use_smooth", [True] * len(f)); a = me.attributes.new("dirt", "FLOAT", "POINT"); a.data.foreach_set("value", di); me.update(); link(bpy.data.objects.new("earth", me))
    if not blades:
        return
    r = np.random.default_rng(int(seed * 7)); x0, x1, y0, y1 = near; u = r.random((int(blades * 1.35), 2)); px = x0 + (x1 - x0) * u[:, 0]; py = y0 + (y1 - y0) * u[:, 1] ** 1.15; ok = np.array([dig(a, b, deep)[1] < .30 and all(math.hypot(a - c, b - d) > e for c, d, e in free) for a, b in zip(px, py)]); px, py = px[ok][:blades], py[ok][:blades]; m = len(px)
    patch = .5 + .5 * np.sin(px * 2.1 + 1.3 * np.sin(py * 1.7)) * np.sin(py * 2.6 + 1); h = high * (.55 + .75 * r.random(m)) * (.75 + .5 * patch); an = r.random(m) * 6.283; ln = h * (.10 + .55 * r.random(m)); w = .0036 + .0030 * r.random(m); w *= 1 + .10 * np.clip(np.hypot(px, py + 3), 0, 9); z = np.array([rise(a, b) + dig(a, b, deep)[0] for a, b in zip(px, py)]) - .006; dx, dy = np.cos(an), np.sin(an); sx, sy = -np.sin(an + 1.1), np.cos(an + 1.1)
    base = np.zeros((m, 5, 3), np.float32); hh = [0, 0, .55, .55, 1.0]; ww = [-1, 1, -.75, .75, 0]
    for j in range(5):
        b = hh[j] ** 1.8; base[:, j, 0] = px + dx * ln * b + sx * w * ww[j]; base[:, j, 1] = py + dy * ln * b + sy * w * ww[j]; base[:, j, 2] = z + h * hh[j] * (1 - .12 * b)
    V = base.reshape(-1, 3); i0 = np.arange(m) * 5; F = np.concatenate([np.stack([i0, i0 + 1, i0 + 3, i0 + 2], 1).ravel(), np.stack([i0 + 2, i0 + 3, i0 + 4], 1).ravel()]); st = np.concatenate([np.arange(m) * 4, m * 4 + np.arange(m) * 3]); me = bpy.data.meshes.new("blades"); me.vertices.add(m * 5); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(F)); me.loops.foreach_set("vertex_index", F.astype(np.int32)); me.polygons.add(2 * m); me.polygons.foreach_set("loop_start", st.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(2 * m, bool)); at = me.attributes.new("up", "FLOAT", "POINT"); at.data.foreach_set("value", np.tile(np.array(hh, np.float32), m)); at = me.attributes.new("tone", "FLOAT", "POINT"); at.data.foreach_set("value", np.repeat(r.random(m).astype(np.float32) * .6 + .4 * patch.astype(np.float32), 5)); me.update(); me.validate()

    def build(q, bs):
        g = lambda s: q("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=s).outputs[2]; c = q.mix(q.math("MULTIPLY", g("up"), .85), (*[v * .55 for v in col[0]], 1), (*tip, 1)); c = q.mix(q.math("MULTIPLY", g("tone"), .55), c, (*[v * .8 + w_ * .5 for v, w_ in zip(col[1], tip)], 1)); q.put(bs, "Base Color", c); q.put(bs, "Roughness", .55); q.put(bs, "Subsurface Weight", .25); q.put(bs, "Subsurface Radius", (.02, .03, .01)); q.put(bs, "Specular IOR Level", .3)
    me.materials.append(material("grass_" + name, build)); o = link(bpy.data.objects.new("blades", me)); o.shape_key_add(name="Basis"); ph = np.repeat(px * 1.9 + py * 1.1 + .5 * np.sin(py * 1.3) + .7 * r.random(m), 5); up = np.tile(np.array(hh, np.float32) ** 1.6, m) * np.repeat(h, 5) * .42
    for s, fn in (("a", np.cos), ("b", np.sin)):
        kb = o.shape_key_add(name=s); kb.slider_min = -2.0; kb.slider_max = 2.0; d = V.copy(); d[:, 0] += up * fn(ph); d[:, 1] += up * fn(ph) * .35; d[:, 2] -= up * .18 * np.abs(fn(ph)); kb.data.foreach_set("co", d.ravel())
    gust = lambda t: wind * (.62 + .38 * math.sin(t * .9 + 1))
    curve(me.shape_keys, 'key_blocks["a"].value', 0, [gust(i / 60) * math.cos(i / 60 * 3.6) for i in range(n)]); curve(me.shape_keys, 'key_blocks["b"].value', 0, [gust(i / 60) * math.sin(i / 60 * 3.6) for i in range(n)]); return o


# ------------------------------------------------------------------ the oak
def oak(n, at=OAK, leaf=((.030, .062, .012), (.085, .130, .022)), dens=15000, wind=1.0, swing=True, seed=2.0, k=1.0):
    """a wide old oak, one bough straight out to the left with a swing on it"""
    def bk(q, bs):
        P = q("ShaderNodeTexCoord").outputs["Object"]; a = q("ShaderNodeTexNoise", Vector=q("ShaderNodeMapping", Vector=P, Scale=(7, 7, 1.5)).outputs[0], Scale=2.2, Detail=7, Roughness=.65); v = q("ShaderNodeTexVoronoi", Vector=q("ShaderNodeMapping", Vector=P, Scale=(9, 9, 2.0)).outputs[0], Scale=1.6, feature="DISTANCE_TO_EDGE")
        q.put(bs, "Base Color", q.mix(q.ramp(a, [(.3, 0), (.7, 1)]), (.022, .015, .011, 1), (.115, .080, .054, 1))); q.put(bs, "Roughness", .9); q.put(bs, "Normal", q("ShaderNodeBump", Height=q.math("ADD", a, q.math("MULTIPLY", q.ramp(v, [(0, 0), (.16, 1)]), .7)), Strength=1.0, Distance=.05).outputs[0])
    bark = material("oakbark", bk); X, Y = at; t = Mesh(); tips = []

    def bough(pts, r0, r1, sides=14):
        rr = []
        for i, p in enumerate(pts):
            u = i / (len(pts) - 1); d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized(); q = d.to_track_quat("Z", "Y"); r = lerp(r0, r1, u ** .8); rr.append([Vector(p) + q @ Vector((r * (1 + .10 * math.sin(3 * a + i)) * math.cos(a), r * (1 + .10 * math.sin(2 * a + i * .7)) * math.sin(a), 0)) for a in [2 * math.pi * j / sides for j in range(sides)]])
        t.loft(rr, bark, True, True)
    trunk = [(X + .05 * math.sin(z * 1.4), Y + .04 * math.sin(z * 2 + 1), z) for z in (-.1, .06, .22, .5, .9, 1.4, 1.9, 2.5, 3.1)]; rr = []
    for i, p in enumerate(trunk):
        z = p[2]; r = (.30 + .30 * math.exp(-max(z, 0) / .20) - .030 * z) * k; rr.append([(p[0] + r * (1 + (.20 * math.exp(-max(z, 0) / .25) + .05) * math.sin(5 * a + .5 * i * .3)) * math.cos(a), p[1] + r * (1 + (.20 * math.exp(-max(z, 0) / .25) + .05) * math.sin(5 * a + .5 * i * .3)) * math.sin(a), z) for a in [2 * math.pi * j / 28 for j in range(28)]])
    t.loft(rr, bark, True, True); top = Vector(trunk[-1])

    def grow(p, d, L, r, lv, s):
        pts, q, e = [p], Vector(p), Vector(d).normalized()
        for i in range(5):
            e = (e + Vector(((rnd(s + i, 1) - .5), (rnd(s + i, 2) - .5), (rnd(s + i, 3) - .38))) * .34).normalized(); q = q + e * L / 5; pts.append(q)
        bough(pts, r, r * .55, 10 if lv > 1 else 6)
        if lv == 0:
            tips.extend(pts[2:]); return
        tips.extend(pts[4:])
        for i in range(3):
            a = 2 * math.pi * (i / 3 + rnd(s, 5 + i)); g = (e + Vector((math.cos(a), math.sin(a), .10)) * (.70 + .4 * rnd(s + i, 6))).normalized(); grow(pts[-1 if i < 2 else 3], g, L * (.62 + .18 * rnd(s + i, 8)), r * .52, lv - 1, s * 1.9 + i * 3.1 + 1)
    for i, (d, L, r) in enumerate((((.55, .35, .8), 1.7, .17), ((-.35, .65, .9), 1.7, .16), ((.2, -.55, .95), 1.5, .14), ((.0, .1, 1.0), 1.6, .15))):
        grow(top - Vector((0, 0, .25)), d, L * k, r * k, 2, seed + i * 7.3)
    arm = [Vector((X - .10, Y - .02, 2.35)), Vector((X - .7, Y - .20, 2.66)), Vector((X - 1.5, Y - .42, 2.84)), Vector((X - 2.4, Y - .52, 2.90)), Vector((X - 3.3, Y - .55, 3.10))]; bough([arm[0].lerp(arm[1], .5 * j) for j in range(2)] + arm[1:], .165, .055, 14)
    for i, (j, dy) in enumerate(((2, .5), (3, -.4), (4, .25), (4, -.3), (3, .6), (2, -.6))):
        grow(arm[j], (-.7 + .2 * i % 1, dy, .75), .95, .045, 1, seed + 31 + i * 3.7)
    t.obj("oak")
    if dens:
        r = np.random.default_rng(int(seed * 11)); T = np.array([tuple(q) for q in tips]); c = T[r.integers(0, len(T), dens)] + r.normal(0, .23, (dens, 3)); s = .045 + .035 * r.random(dens); a, b = r.random(dens) * 6.283, (r.random(dens) - .5) * 2.4; shape = np.array([(-1, 0, 0), (-.35, -.52, .10), (.40, -.46, .08), (1, 0, 0), (.40, .46, .08), (-.35, .52, .10)], np.float32); V = shape[None] * s[:, None, None]
        y_, z_ = V[..., 1] * np.cos(b)[:, None] - V[..., 2] * np.sin(b)[:, None], V[..., 1] * np.sin(b)[:, None] + V[..., 2] * np.cos(b)[:, None]; x_ = V[..., 0]; P = np.stack([x_ * np.cos(a)[:, None] - y_ * np.sin(a)[:, None], x_ * np.sin(a)[:, None] + y_ * np.cos(a)[:, None], z_], -1) + c[:, None]; P = P.reshape(-1, 3).astype(np.float32); i0 = np.arange(dens) * 6; F = np.stack([i0, i0 + 1, i0 + 2, i0 + 3, i0, i0 + 3, i0 + 4, i0 + 5], 1).ravel()
        me = bpy.data.meshes.new("oakleaves"); me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel()); me.loops.add(len(F)); me.loops.foreach_set("vertex_index", F.astype(np.int32)); me.polygons.add(2 * dens); me.polygons.foreach_set("loop_start", (np.arange(2 * dens) * 4).astype(np.int32)); at_ = me.attributes.new("tone", "FLOAT", "POINT"); at_.data.foreach_set("value", np.repeat(r.random(dens).astype(np.float32), 6)); me.update(); me.validate()

        def build(q, bs):
            g = q("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="tone").outputs[2]; q.put(bs, "Base Color", q.mix(g, (*leaf[0], 1), (*leaf[1], 1))); q.put(bs, "Roughness", .6); q.put(bs, "Subsurface Weight", .35); q.put(bs, "Subsurface Radius", (.05, .05, .02))
        me.materials.append(material("oakleaf%.2f" % leaf[1][0], build)); o = link(bpy.data.objects.new("oakleaves", me)); o.shape_key_add(name="Basis"); ph = np.repeat(c[:, 0] * 1.4 + c[:, 2] * 1.7 + 1.2 * r.random(dens), 6)
        for q, fn in (("a", np.cos), ("b", np.sin)):
            kb = o.shape_key_add(name=q); kb.slider_min, kb.slider_max = -2.0, 2.0; d = P.copy(); d[:, 0] += .040 * fn(ph); d[:, 2] += .024 * fn(ph + 1); kb.data.foreach_set("co", d.ravel())
        curve(me.shape_keys, 'key_blocks["a"].value', 0, [wind * math.cos(i / 60 * 4.3) for i in range(n)]); curve(me.shape_keys, 'key_blocks["b"].value', 0, [wind * math.sin(i / 60 * 4.3) for i in range(n)])
    if swing:
        s = empty("swing", None, tuple(arm[3] + Vector((0, 0, -.06)))); q = Mesh(); rp = flat("rope", (.30, .21, .12), .9); L = 2.36
        for a in (-.25, .25):
            q.cyl((a, 0, 0), (a, 0, -L), .011, rp, 8); q.ball((a, 0, -L - .03), (.022, .022, .022), rp, 8, 6)
        q.box((0, 0, -L), (.62, .20, .032), city.wood("swingwood", (.26, .14, .06), 2.0, .6, 0)); q.obj("swing", s, .003); animate(s, None, [Quaternion((1, 0, 0), .10 * wind * math.sin(i / 60 * 2.03 + 1)) @ Quaternion((0, 1, 0), .03 * math.sin(i / 60 * 1.7)) for i in range(n)])
    return tips


# ------------------------------------------------------------------ fence, house, far hills
def fence(y=6.6, x0=-13, x1=13, gate=(-1.2, .1)):
    q = Mesh(); w = flat("picket", (.70, .68, .62), .6); x = x0
    while x < x1:
        if not gate[0] < x < gate[1]:
            z = rise(x, y); q.box((x, y, z + .42), (.075, .022, .78), w); q.add([(x - .0375, y - .011, z + .81), (x + .0375, y - .011, z + .81), (x, y - .011, z + .885), (x - .0375, y + .011, z + .81), (x + .0375, y + .011, z + .81), (x, y + .011, z + .885)], [(0, 1, 2), (4, 3, 5), (0, 2, 5, 3), (1, 4, 5, 2)], w)
        x += .135
    for a, b in ((x0, gate[0]), (gate[1], x1)):
        for h in (.24, .62):
            q.box(((a + b) / 2, y + .025, h + .02), (b - a, .03, .07), w)
        for p in (a, b):
            q.box((p, y + .03, .48), (.11, .11, .98), w); q.box((p, y + .03, .99), (.14, .14, .04), w)
    q.obj("fence")


def house(n, x=-2.4, y=12.5, lit=1.0, flag=True, col=(.62, .60, .53)):
    """a white two-storey farmhouse with a porch"""
    M = city.mats(); wl = town.clapboard("yardhouse", col); tr = flat("housetrim", (.74, .72, .66), .6); rf = city.stone("shingle", (.050, .040, .040), 3.0, .5); W, D, H = 7.6, 5.0, 5.3; q = Mesh(); q.box((x, y + D / 2, H / 2 + .3), (W, D, H), wl)
    a, b, t = x - W / 2 - .35, x + W / 2 + .35, H + .3; q.add([(a, y - .4, t), (b, y - .4, t), (b, y + D / 2, t + 2.3), (a, y + D / 2, t + 2.3), (a, y + D + .4, t), (b, y + D + .4, t)], [(0, 1, 2, 3), (3, 2, 5, 4)], rf); q.add([(x - W / 2, y, t), (x - W / 2, y + D, t), (x - W / 2, y + D / 2, t + 2.1), (x + W / 2, y, t), (x + W / 2, y + D, t), (x + W / 2, y + D / 2, t + 2.1)], [(0, 1, 2), (4, 3, 5)], wl); gx = x + 1.5
    q.add([(gx - 1.5, y - .45, t - .1), (gx + 1.5, y - .45, t - .1), (gx, y - .45, t + 1.75)], [(0, 1, 2)], wl); q.add([(gx - 1.75, y - .62, t - .18), (gx, y - .62, t + 1.92), (gx, y + D / 2, t + 1.92), (gx - 1.75, y + D / 2, t - .18), (gx + 1.75, y - .62, t - .18), (gx + 1.75, y + D / 2, t - .18)], [(0, 1, 2, 3), (1, 4, 5, 2)], rf); q.box((x - 2.5, y + D / 2, t + 2.6), (.75, .75, 2.0), city.brick("chimney", (.16, .050, .034), (.09, .030, .022)))
    PY, PZ = 1.9, 2.85; q.box((x, y - PY / 2, .24), (W, PY, .12), city.wood("porchwood", (.20, .16, .13), 1.2, .6, 0)); q.add([(a, y - PY - .3, PZ), (b, y - PY - .3, PZ), (b, y + .02, PZ + .85), (a, y + .02, PZ + .85)], [(0, 1, 2, 3)], rf); q.box((x, y - PY - .12, PZ - .06), (W + .4, .16, .20), tr)
    for i in range(5):
        px = x - W / 2 + .15 + i * (W - .3) / 4; q.box((px, y - PY + .08, PZ / 2 + .1), (.14, .14, PZ - .30), tr)
    for i in range(44):
        px = x - W / 2 + .2 + i * (W - .4) / 43
        if abs(px - x) > .85:
            q.box((px, y - PY + .08, .70), (.035, .035, .70), tr)
    for a_, b_ in ((x - W / 2 + .15, x - .85), (x + .85, x + W / 2 - .15)):
        q.box(((a_ + b_) / 2, y - PY + .08, 1.05), (b_ - a_, .07, .06), tr)
    for i in range(3):
        q.box((x, y - PY - .18 - .28 * i, .20 - .08 * i), (1.6, .30, .08), tr)
    q.box((x, y - .03, 1.36), (1.02, .06, 2.1), flat("reddoor", (.30, .030, .024), .4, 0, Coat_Weight=.4)); q.box((x, y - .02, 1.40), (1.24, .05, 2.3), tr); q.obj("house", None, .010); wm = glow("windowwarm", (1.0, .55, .20), 4.2) if lit else flat("windowdark", (.02, .03, .05), .1); g, c = Mesh(), Mesh()
    for wx, wz in ((-2.4, 1.55), (-1.45, 1.55), (1.75, 1.55), (2.7, 1.55), (-2.6, 4.2), (-.7, 4.2), (1.05, 4.2), (1.95, 4.2)):
        g.box((x + wx, y - .012, wz), (.70, .03, 1.15), wm if (wx, wz) != (-.7, 4.2) else flat("windowdark", (.02, .03, .05), .1))
        for s in (-1, 1):
            c.box((x + wx + s * .39, y - .05, wz), (.09, .06, 1.34), tr); c.box((x + wx, y - .05, wz + s * .62), (.86, .06, .10), tr); c.box((x + wx + s * .60, y - .03, wz), (.30, .04, 1.30), flat("shutter", (.040, .075, .060), .6))
        c.box((x + wx, y - .05, wz), (.72, .035, .045), tr); c.box((x + wx, y - .05, wz), (.035, .035, 1.16), tr)
    g.obj("panes"); c.obj("frames", None, .006)
    if lit:
        light("POINT", (x, y - .9, 2.45), 55 * lit, (1, .60, .27), .10, name="lantern"); u = Mesh(); u.ball((x, y - .9, 2.62), (.10, .10, .11), glow("bulb", (1, .62, .28), 20)); u.obj("porchlamp").visible_shadow = False; light("AREA", (x + .2, y - 2.1, 1.6), 60 * lit, (1, .56, .24), 2.4, look=(x + .3, y - 6, 0), name="shoplight", shadow=False)
    if flag:
        f = den.flag(n, x + W / 2 - .55, y - PY - .15, 2.35, .95)


def far(col=((.030, .040, .020), (.045, .050, .022), (.026, .030, .022)), haze=(.16, .10, .12), mix=.30, tower=True, count=1500, snow=False):
    """wooded hills behind the house and the water tower of the town"""
    h = lambda x, y: 9 * math.exp(-((y - 95) / 34) ** 2) * (.75 + .25 * math.sin(x * .05 + 1)) + 5 * math.exp(-((y - 62) / 14) ** 2) * (.6 + .4 * math.sin(x * .09 + 2.2)); g = Mesh(); g.loft([[(-95 + i * 5, 42 + j * 4.2, h(-95 + i * 5, 42 + j * 4.2) - .4) for i in range(39)] for j in range(18)], city.stone("yardhill", (.05, .055, .024) if not snow else (.42, .46, .54), .2, .4), False, False); g.obj("hill"); ms = [material("far%d%d" % (k, snow), None, Base_Color=(*[lerp(v, w, mix) for v, w in zip(c, haze)], 1), Roughness=.95) for k, c in enumerate(col)]; t = Mesh()
    for i in range(count):
        x, y = (rnd(i, 1) - .5) * 170, 44 + 62 * rnd(i, 2) ** 1.4; s = 1.0 + 1.3 * rnd(i, 3) ** 2; t.ball((x, y, h(x, y) + s * .8), (s, s, s * 1.15), ms[int(rnd(i, 4) * 3) % 3], 8, 5)
    for i in range(26):                                                       # a hedge of trees behind the fence
        x = -24 + i * 1.95 + rnd(i, 7); s = 1.3 + 1.0 * rnd(i, 8); y = 25 + 6 * rnd(i, 9)
        if s > 1.4 and i % 3:
            [t.ball((x + a, y, 1.6 * s + b), (s * .9, s * .8, s * .9), ms[(i + int(b)) % 3], 12, 8) for a, b in ((0, 0), (.7 * s, -.3 * s), (-.6 * s, -.2 * s), (.1, .8 * s))]
    t.obj("woods")
    if tower:
        q = Mesh(); m = flat("tower", (.40, .37, .36), .6); X, Y, Z = 9.0, 46, 13.5; q.lathe([(.001, -1.2), (1.6, -.6), (2.1, .2), (2.1, 2.2), (1.9, 2.5), (.001, 3.8)], m, 28, Matrix.Translation((X, Y, Z)))
        for a in range(4):
            c, s = math.cos(a * math.pi / 2 + .6), math.sin(a * math.pi / 2 + .6); q.cyl((X + 1.8 * c, Y + 1.8 * s, Z), (X + 2.8 * c, Y + 2.8 * s, 0), .12, m, 8)
        q.cyl((X, Y, Z - 1), (X, Y, 0), .25, m, 10); q.obj("tower")


def fireflies(n, box=((-2.6, -1.5, .15), (2.6, 4.5, 2.0)), count=34, seed=4.0, lamps=3):
    """little lights that glow up, drift and go out"""
    m = glow("firefly", (.95, 1.0, .25), 26); (x0, y0, z0), (x1, y1, z1) = box
    for i in range(count):
        q = Mesh(); q.ball((0, 0, 0), (.0062, .0062, .0062), m, 8, 6); o = q.obj("fly"); o.visible_shadow = False; p = Vector((lerp(x0, x1, rnd(i, seed)), lerp(y0, y1, rnd(i, seed + 1)), lerp(z0, z1, rnd(i, seed + 2) ** 1.3))); w = 1.5 + 1.6 * rnd(i, 5); on = [max(0.0, math.sin(f / 60 * w * 2 + 6.28 * rnd(i, 6))) ** 1.6 for f in range(n)]
        lo = [p + Vector((.22 * math.sin(f / 60 * 1.1 + i) + .06 * math.sin(f / 60 * 3.1 + i * 2), .15 * math.cos(f / 60 * .9 + i * 3), .16 * math.sin(f / 60 * 1.4 + i * 1.7))) for f in range(n)]; animate(o, lo, None, [max(.001, a * (1 + .4 * rnd(i, 9))) for a in on])
        if i < lamps:
            l = light("POINT", p, 0, (.85, 1.0, .25), .02, name="fly"); animate(l, lo); curve(l.data, "energy", 0, [.35 * a for a in on]); l.data.use_shadow = False


def fallen(count=700, box=(-4, 4, -4, 7), col=(.42, .15, .02), seed=5.0, z=.055):
    r = np.random.default_rng(int(seed)); q = Mesh(); ms = [flat("dead%d" % i, c, .8) for i, c in enumerate((col, tuple(v * .5 for v in col), (.50, .27, .03)))]
    for i in range(count):
        x, y = lerp(box[0], box[1], r.random()), lerp(box[2], box[3], r.random()); d, e = dig(x, y); s = .035 + .03 * r.random(); R = Matrix.Translation((x, y, rise(x, y) + d + (z if e < .3 else .008) * (.6 + .8 * r.random()))) @ Matrix.Rotation(r.random() * 6.28, 4, "Z") @ Matrix.Rotation((r.random() - .5) * .9, 4, "X")
        q.add([R @ Vector(v) for v in ((-s, 0, 0), (-s * .3, -s * .5, .010), (s * .4, -s * .45, .006), (s, 0, .004), (s * .4, s * .45, .010), (-s * .3, s * .5, .004))], [(0, 1, 2, 3), (0, 3, 4, 5)], ms[i % 3])
    q.obj("deadleaves")


def whirl(n, t0, origin, count, lens, seed=3.0, size=.150, flat_z=.06, wild=1.0, face_at=None):
    """the notes shoot out of the jar, turn round it like leaves in a gust and come down; many of them show their word to the lens (its path);
    none stays in front of the face (face_at: its path)"""
    m = note_mat("later.jpg", "later.jpg"); out = []; O = Vector(origin)
    for i in range(count):
        o = note(size * (.85 + .35 * rnd(i, seed + 6)), .012 + .014 * rnd(i, seed + 7), None, m, i); a0 = 2 * math.pi * rnd(i, seed); s0 = t0 + .55 * rnd(i, seed + 1) ** 1.3; R = (.25 + 1.05 * rnd(i, seed + 2)) * wild; H = .55 + 1.75 * rnd(i, seed + 3); sp = 1.6 + 1.5 * rnd(i, seed + 4); face = rnd(i, seed + 5) < .62; loc, qt, sc = [], [], []; w = 1.8 + 2.4 * rnd(i, 8)
        for f in range(n):
            t = f / 60 - s0
            if t <= 0:
                loc.append(tuple(O)); qt.append(Quaternion()); sc.append(.0001); continue
            u = 1 - math.exp(-2.6 * t); a = a0 + sp * t * (1 - .12 * t); r_ = R * u; z = H * (1 - math.exp(-4.2 * t)) - .30 * t * t * (.6 + .5 * rnd(i, 10)); p = O + Vector((r_ * math.cos(a), r_ * math.sin(a) * .8, max(z, flat_z - O.z + .02 * rnd(i, 12)))); C = Vector(lens[min(f, len(lens) - 1)])
            if face_at is not None:
                a_ = (face_at[f] - C); k_ = (p - C).dot(a_) / a_.length_squared; off = p - (C + a_ * k_); need = .34 * k_ + .02
                if .15 < k_ < 1.15 and off.length < need * 1.6:             # a soft bow round the line of sight
                    d_ = off.length; off = Vector((off.x if abs(off.x) > .02 else .02 * (-1) ** i, off.y, off.z)); p = p + off.normalized() * (need * (1 - d_ / (need * 1.6)))
            loc.append(tuple(p)); L = C - p; tw = math.exp(-.7 * t)
            if face:
                q = L.to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), .35 * math.sin(i * 2.1) + .25 * math.sin(t * w + i)) @ Quaternion((1, 0, 0), .55 * math.sin(t * w * 1.3 + i * 1.7) * tw + .2 * math.sin(i)) @ Quaternion((0, 1, 0), .75 * math.sin(t * w + i * 2.3) * tw)
            else:
                q = Quaternion(Vector((math.sin(i), math.cos(i * 1.7), .5)).normalized(), t * w * 1.7 + i)
            qt.append(q); sc.append(min(1.0, .15 + t * 7))
        animate(o, loc, qt, sc); out.append(o)
    return out


def shovel():
    """stands on its blade, handle up"""
    r = empty("shovel"); s = flat("shovelsteel", (.34, .32, .30), .4, 1.0); q = Mesh(); q.loft([[(w * math.cos(t), .028 * math.sin(t) + d, z) for t in [2 * math.pi * i / 16 for i in range(16)]] for z, w, d in ((0, .012, -.03), (.05, .070, -.022), (.14, .100, -.010), (.26, .104, 0), (.30, .060, .006), (.34, .020, .006))], s); q.cyl((0, .006, .30), (0, .006, 1.18), .016, city.wood("handle", (.30, .17, .08), 2.0, .5), 12); q.cyl((-.075, .006, 1.20), (.075, .006, 1.20), .015, city.wood("handle", (.30, .17, .08), 2.0, .5), 12); q.obj("shovel", r, .002); return r


def snowman(at, k=1.0):
    r = empty("snowman", None, at); m = city.stone("snowball", (.74, .79, .88), 2.0, .5); q = Mesh(); [q.ball((0, 0, z), (s, s, s * .94), m, 32, 22) for z, s in ((.34, .40), (.92, .29), (1.35, .205))]; q.obj("snowman", r); b = flat("coal", (.010, .010, .012), .5); q = Mesh(); [q.ball((x, y, z), (s, s, s), b, 10, 8) for x, y, z, s in ((-.07, -.185, 1.41, .022), (.07, -.185, 1.41, .022), (0, -.285, .82, .024), (0, -.275, .98, .024))]; [q.ball((.10 * math.sin(a), -.20 + .02 * abs(a), 1.285 + .05 * a * a), (.013, .013, .013), b, 8, 6) for a in (-.9, -.45, 0, .45, .9)]
    q.cyl((0, -.19, 1.345), (.01, -.37, 1.335), .030, flat("carrot", (.70, .20, .02), .6), 12, .004); w = flat("twig", (.06, .035, .02), .9); [q.pipe([(s * .26, 0, 1.0), (s * .50, -.05, 1.12), (s * .68, -.08, 1.30)], .012, w, 6) for s in (-1, 1)]; q.pipe([(.50, -.05, 1.12), (.62, -.05, 1.10)], .009, w, 6)
    h = flat("felt", (.022, .018, .024), .8); q.lathe([(.20, 1.515), (.205, 1.525), (.135, 1.53), (.130, 1.72), (.001, 1.73)], h, 28); c = flat("scarfred", (.46, .020, .020), .85); q.lathe([(.18, 1.115), (.235, 1.13), (.235, 1.17), (.17, 1.19)], c, 28); q.box((.10, -.225, 1.02), (.075, .030, .24), c, Matrix.Identity(4)); q.obj("bits", r, .003); r.scale = (k,) * 3; return r


# ------------------------------------------------------------------ the light of the seasons
def sky_summer(k=1.0):
    """just after sunset: gold behind the house, violet above"""
    city.sky((.020, .030, .085), (.125, .065, .125), (.82, .30, .085), .85 * k, .62, sun=((-.55, 1, .05), (1.0, .46, .13), 1.3)); light("SUN", (0, 0, 9), 1.5 * k, (1.0, .50, .20), .05, look=Vector((0, 0, 9)) + Vector((.62, -1, -.42)), name="lastsun"); light("AREA", (-5, -7, 7), 300 * k, (.44, .46, 1.0), 6, look=(0, 0, .5), name="skyfill")


def sky_autumn(k=1.0):
    """a clear cold night with a moon"""
    city.sky((.004, .008, .026), (.014, .026, .068), (.060, .080, .150), 1.0 * k, .5, sun=((.5, 1, .55), (.55, .70, 1.0), .9)); light("SUN", (0, 0, 9), .85 * k, (.46, .62, 1.0), .03, look=Vector((0, 0, 9)) + Vector((-.5, -1, -.75)), name="moon"); light("AREA", (-6, -7, 8), 330 * k, (.34, .48, 1.0), 6, look=(0, 0, .5), name="skyfill")


def sky_snow(k=1.0):
    city.sky((.10, .15, .28), (.25, .31, .44), (.52, .55, .62), .80 * k, .7); light("AREA", (-7, -6, 10), 1300 * k, (.60, .74, 1.0), 7, look=(0, 1, 0), name="moon")


def sky_gold(k=1.0):
    """a late golden afternoon"""
    city.sky((.085, .15, .34), (.62, .34, .20), (1.0, .50, .15), 1.0 * k, .55, sun=((-.6, 1, .16), (1.0, .56, .18), 2.4)); light("SUN", (0, 0, 9), 6.0 * k, (1.0, .57, .24), .03, look=Vector((0, 0, 9)) + Vector((.62, -1, -.42)), name="lastsun"); light("AREA", (-5, -8, 7), 300 * k, (.62, .70, 1.0), 6, look=(0, 0, .5), name="skyfill")
