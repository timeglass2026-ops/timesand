"""film3d.lake: a mountain lake at dawn, in the rain, at sunset and from below; the rowing boat SUNDAY, the dock, the tackle box, the fish"""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

import city
import yard
from base import Mesh, animate, clamp, curve, empty, flat, glow, lerp, link, material, noise, rnd, smooth, text, track
from city import light

SEAT = .25                                                                    # top of the benches over the water
FLOOR = .06


# ------------------------------------------------------------------ water
def water(n, col=(.006, .030, .038), rough=.045, wave=1.0, y1=90, name="lakewater"):
    """a big plane; the waves are two drifting noises, so the mirror picture of the hills breaks like on a real lake"""
    def build(q, bs):
        v = q("ShaderNodeNewGeometry").outputs["Position"]; a = q("ShaderNodeTexNoise", noise_dimensions="4D", Vector=q("ShaderNodeMapping", Vector=v, Scale=(1.0, 2.6, 1.0)).outputs[0], Scale=1.35, Detail=3, Roughness=.55); b = q("ShaderNodeTexNoise", noise_dimensions="4D", Vector=q("ShaderNodeMapping", Vector=v, Scale=(1.0, 3.4, 1.0)).outputs[0], Scale=6.5, Detail=2, Roughness=.5)
        for s, k in ((a, .42), (b, .95)):
            w = s.inputs["W"]; w.default_value = 0; w.keyframe_insert("default_value", frame=0); w.default_value = k * n / 60; w.keyframe_insert("default_value", frame=n)
        h = q.math("ADD", q.math("MULTIPLY", a.outputs[0], 1.0), q.math("MULTIPLY", b.outputs[0], .22)); q.put(bs, "Normal", q("ShaderNodeBump", Height=h, Strength=.16 * wave, Distance=.35).outputs[0]); q.put(bs, "Base Color", (*col, 1)); q.put(bs, "Roughness", rough); q.put(bs, "Specular IOR Level", .62); q.put(bs, "IOR", 1.33)
    m = material(name, build)
    for t in bpy.data.node_groups:
        pass
    if m.node_tree.animation_data and m.node_tree.animation_data.action:
        for f in _fcurves(m.node_tree):
            for k in f.keyframe_points:
                k.interpolation = "LINEAR"
    q = Mesh(); q.box((0, y1 / 2 - 8, -.05), (260, y1 + 16, .1), m); return q.obj("water")


def _fcurves(idb):
    a = idb.animation_data.action
    try:
        return list(a.fcurves)
    except AttributeError:
        return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]


def rings(n, at, times, r=.8, m=None, life=1.6, w=.010):
    """circles that run away over the water from a point; at = point or fn(t)"""
    m = m or material("ring", None, Base_Color=(.75, .82, .90, 1), Roughness=.08, Alpha=.15, Emission_Color=(.70, .78, .86, 1), Emission_Strength=.08)
    m.surface_render_method = "BLENDED"
    for t0 in times:
        q = Mesh(); k = 48
        q.loft([[(a * math.cos(2 * math.pi * i / k), a * math.sin(2 * math.pi * i / k), z) for i in range(k)] for a, z in ((1 - w * 1.6, .0), (1 - w * .5, .010), (1 + w * .4, .0))], m, True, False); o = q.obj("ring"); o.visible_shadow = False; p = Vector(at(t0) if callable(at) else at)
        animate(o, [tuple(p + Vector((0, 0, .004)))] * n, None, [max(.0001, r * (1 - (1 - clamp((i / 60 - t0) / life)) ** 1.7)) if 0 <= i / 60 - t0 < life else .0001 for i in range(n)])


# ------------------------------------------------------------------ the shore
def pine(q, x, y, z, h, ms, seed):
    """one fir: a trunk and ragged skirts"""
    q.cyl((x, y, z), (x, y, z + h * .3), .035 * h, ms[3], 6)
    for j in range(6):
        u = j / 6; r = h * .25 * (1 - u) ** .85 + .03 * h; a = z + h * (.14 + .80 * u); k = 11; top = (x, y, min(z + h * 1.06, a + h * .30)); ring = []
        for i in range(k * 2):
            t = 2 * math.pi * i / (k * 2) + rnd(seed, j); s = r * ((1.0 if i % 2 else .66) + .16 * (rnd(seed + i, j) - .5)); ring.append((x + s * math.cos(t), y + s * math.sin(t), a - (.05 * h if i % 2 else 0)))
        v = ring + [top]; q.add(v, [(i, (i + 1) % len(ring), len(ring)) for i in range(len(ring))], ms[int(rnd(seed, j + 3) * 3)])


def shore(haze=(.62, .44, .40), night=0.0, seed=1.0, y=46, near=True, snow=(.78, .72, .74)):
    """three walls of mountains, the forest, the reeds"""
    mixc = lambda c, k: tuple(lerp(a, b, k) for a, b in zip(c, haze)); g = Mesh()
    for l, (Y, H, k, c) in enumerate(((150, 46, .62, (.10, .12, .20)), (112, 27, .42, (.045, .07, .09)), (78, 13, .20, (.022, .045, .032)))):
        m = flat("ridge%d%.2f" % (l, haze[0]), mixc(c, k), 1.0); s = flat("ridgesnow%.2f" % haze[0], mixc(snow, .45), .9); X = [-150 + i * 2.5 for i in range(121)]; top = [H * (.42 + .38 * noise(x * .021, 3 + l * 7) + .16 * noise(x * .07, 5 + l) + .06 * noise(x * .23, 9 + l)) * (1.0 - .45 * math.exp(-((x + 8 - l * 14) / 26) ** 2)) for x in X]; top = [max(2.0, t) for t in top]
        g.loft([[(x, Y, -1) for x in X], [(x, Y + 6, t * .55 + 1.2 * noise(x * .5, l)) for x, t in zip(X, top)], [(x, Y + 12, t) for x, t in zip(X, top)]], m, False, False, False)
        if l == 0:
            q = [(x, Y + 11.6 - 0 * x, t) for x, t in zip(X, top)]; b = [(x, Y + 8.6, max(0, t - (t - H * .46) * (1.0 + .5 * noise(x * .9, 2)) * .9 if t > H * .46 else t - .01)) for x, t in zip(X, top)]; g.loft([b, q], s, False, False, False)
    g.obj("ridges"); ms = [flat("fir%d%.2f" % (i, haze[0]), mixc(c, .10), .95) for i, c in enumerate(((.012, .034, .022), (.018, .045, .028), (.010, .026, .022)))] + [flat("firtrunk", (.06, .035, .022), .9)]; far = [flat("firfar%d%.2f" % (i, haze[0]), mixc(c, .34), .95) for i, c in enumerate(((.012, .034, .022), (.018, .045, .028), (.010, .026, .022)))] + [ms[3]]; q = Mesh(); q.loft([[(-90 + i * 3, y + a + 2.0 * noise(i * .3, 4), z) for i in range(61)] for a, z in ((-1.5, -.15), (0, .25), (6, 1.2), (30, 5))], flat("bank%.2f" % haze[0], mixc((.030, .040, .020), .15), 1.0), False, False)
    for i in range(210):
        x = (rnd(i, seed) - .5) * 120; b = rnd(i, seed + 1); Y = y + 1.0 + 26 * b; pine(q, x, Y, .3 + 4.0 * b, 3.6 + 4.4 * rnd(i, seed + 2), far if b > .35 else ms, i)
    q.obj("forest")


def reeds(n, spots, seed=3.0, h=1.0, col=(.16, .15, .045)):
    """clumps of reed with cattails, bending in the wind"""
    m = flat("reed%.2f" % col[0], col, .8); c = flat("cattail", (.10, .045, .018), .95)
    for k, (x, y, count) in enumerate(spots):
        q = Mesh(); r = empty("reeds", None, (x, y, 0))
        for i in range(count):
            a = 6.28 * rnd(i, seed + k); d = .34 * rnd(i, seed + 1 + k) ** .5; px, py = d * math.cos(a), d * math.sin(a) * .7; H = h * (.7 + .6 * rnd(i, 7 + k)); b = .20 * (rnd(i, 9 + k) - .5) + .06; P = [(px + b * u * u * H, py + .05 * u * u, H * u) for u in (0, .25, .5, .75, 1)]
            q.loft([[(p[0] - w, p[1], p[2]), (p[0] + w, p[1] + .004, p[2])] for p, w in zip(P, (.007, .009, .008, .005, .001))], m, False, False)
            if i % 4 == 0:
                q.cyl((P[3][0], P[3][1], P[3][2]), (P[4][0], P[4][1], P[3][2] + .13), .014, c, 8)
        o = q.obj("reed", r); animate(r, None, [Quaternion((0, 1, 0), .035 * math.sin(i / 60 * 1.6 + k) + .015 * math.sin(i / 60 * 3.7 + k * 2)) for i in range(n)])


# ------------------------------------------------------------------ the light of the day
def dawn(k=1.0):
    city.sky((.075, .135, .33), (.52, .33, .34), (1.0, .56, .26), .95 * k, .55, sun=((-.42, 1, .09), (1.0, .60, .24), 2.2)); light("SUN", (0, 0, 9), 3.6 * k, (1.0, .60, .32), .03, look=Vector((0, 0, 9)) + Vector((.50, -1, -.30)), name="lastsun"); light("AREA", (-4, -8, 6), 240 * k, (.62, .66, 1.0), 6, look=(0, 0, .5), name="skyfill")


def storm(k=1.0):
    city.sky((.045, .062, .095), (.12, .15, .20), (.24, .28, .34), .85 * k, .9); light("AREA", (-5, -6, 9), 620 * k, (.58, .70, 1.0), 7, look=(0, 0, .4), name="skyfill")


def golden(k=1.0):
    city.sky((.10, .13, .31), (.74, .33, .16), (1.0, .47, .12), 1.0 * k, .65, sun=((.32, 1, .11), (1.0, .52, .16), 2.8)); light("SUN", (0, 0, 9), 5.0 * k, (1.0, .54, .22), .03, look=Vector((0, 0, 9)) + Vector((-.42, -1, -.34)), name="lastsun"); light("AREA", (5, -8, 6), 230 * k, (.72, .66, .95), 6, look=(0, 0, .5), name="skyfill")


def rain(n, box=((-3.2, -1.3), (3.2, 9)), count=2600, v=8.5, slant=.9, seed=2.0, lens=1.2):
    m = material("raindrop", None, Base_Color=(.7, .8, .95, 1), Emission_Color=(.55, .68, .90, 1), Emission_Strength=.30, Roughness=.2, Alpha=.42); m.surface_render_method = "BLENDED"; (x0, y0), (x1, y1) = box; H = v * n / 60 + 5
    for l in range(2):
        q = Mesh()
        for i in range(count // 2):
            x, y, z = lerp(x0 - 1, x1 + 1, rnd(i, seed + l)), lerp(y0, y1, rnd(i, seed + 3 + l)), H * rnd(i, seed + 5 + l); L = .10 + .10 * rnd(i, 6); w = .0011 + .0010 * rnd(i, 8); s = slant * L / v * 2; q.add([(x - w, y, z), (x + w, y, z), (x + w - s, y, z + L), (x - w - s, y, z + L)], [(0, 1, 2, 3)], m)
        o = q.obj("rain"); o.visible_shadow = False; vv = v * (1 + .12 * l); animate(o, [(slant * i / 60, 0, -vv * i / 60) for i in range(n)])


def drops(n, count=130, box=((-2.6, -2.0), (2.6, 7)), seed=4.0):
    """rain on the lake: little rings and crowns"""
    for i in range(count):
        t = -1 + rnd(i, seed) * (n / 60 + 1); rings(n, (lerp(box[0][0], box[1][0], rnd(i, seed + 1)), lerp(box[0][1], box[1][1], rnd(i, seed + 2) ** 1.4), 0), [t], .045 + .035 * rnd(i, 5), material("dropring", None, Base_Color=(.55, .66, .80, 1), Roughness=.1, Alpha=.45, Emission_Color=(.55, .66, .80, 1), Emission_Strength=.10), .45, .05)


# ------------------------------------------------------------------ the boat
def beam(s):
    return .62 * (1 - s ** 2.3) ** .72 + .014 if s > 0 else .62 - .20 * s * s


def sheer(s):
    return .335 + .12 * max(0, s) ** 2.2 + .035 * s * s


def keel(s):
    return -.15 + .30 * max(0, s) ** 5 + .05 * s * s


def side_y(s, z):
    """half width of the hull at height z"""
    u = clamp((z - keel(s)) / (sheer(s) - keel(s))); return beam(s) * u ** .36


LEN = 1.78


def boat(n, rock=1.0, yaw=0.0, at=(0, 0), name="SUNDAY", drift=(0, 0), seed=1.0, col=(.46, .045, .030)):
    """own space: bow towards +x, water at 0. Returns the empty that carries everything in it and its place for every frame"""
    r = empty("ship"); out, cream, wood, rail = city.wood("hullred", col, 1.3, .42), city.wood("hullcream", (.62, .54, .40), 1.3, .45), city.wood("hullin", (.30, .165, .075), 1.5, .5), city.wood("hullrail", (.22, .105, .042), 1.8, .34); S = [-1 + 2 * i / 34 for i in range(35)]; S[-1] = .996; q = Mesh(); N = 7
    for sg in (1, -1):
        for j in range(N):                                                    # planks that overlap
            u0, u1 = j / N, (j + 1) / N; ring = []
            for s in S:
                k, h, b = keel(s), sheer(s) - keel(s), beam(s); P = lambda u, o: (s * LEN, sg * (b * u ** .36 + o), k + h * u); lo, hi = (P(u0, .017) if j else (s * LEN, 0, k)), P(u1, .004); ring.append([lo, hi])
            q.loft([x if sg > 0 else x[::-1] for x in ring], cream if j == N - 1 else out, False, False, False)
        inn = [[(s * LEN * .985, sg * max(.004, beam(s) * (u / 8) ** .36 - .022), keel(s) + .022 + (sheer(s) - keel(s) - .022) * u / 8) for u in range(9)] for s in S]; q.loft([x[::-1] if sg > 0 else x for x in inn], wood, False, False, True)
        q.pipe([(s * LEN, sg * (beam(s) - .006), sheer(s) + .008) for s in S], .021, rail, 8); q.pipe([(s * LEN, sg * (beam(s) + .006), sheer(s) - .055) for s in S], .010, rail, 6)
        for i in range(9):                                                    # ribs
            s = -.86 + i * .20; q.pipe([(s * LEN, sg * max(.0, beam(s) * (u / 8) ** .36 - .026), keel(s) + .030 + (sheer(s) - keel(s) - .04) * u / 8) for u in range(9)], .011, rail, 6)
    t = [(-LEN, side_y(-1, z), z) for z in [lerp(keel(-1), sheer(-1), i / 10) for i in range(11)]]; ring = t + [(x, -y, z) for x, y, z in t[::-1]]; q.add(ring, [tuple(range(len(ring)))], out); q.add([(x + .035, y * .96, z) for x, y, z in ring], [tuple(range(len(ring)))[::-1]], wood); q.pipe([(-LEN, side_y(-1, sheer(-1)) * i / 6, sheer(-1) + .008) for i in range(-6, 7)], .020, rail, 8)
    for i in range(-3, 4):                                                    # floor boards
        q.box((-.10, i * .105, FLOOR - .012), (2.3 - .16 * abs(i), .094, .018), wood)
    for x, w in ((-.98, .30), (.02, .24), (.84, .26)):
        q.box((x, 0, SEAT - .014), (w, 2 * side_y(x / LEN, SEAT) - .05, .028), rail); q.box((x, 0, .14), (.03, .05, .20), wood)
    iron = flat("rowlock", (.10, .10, .11), .4, .9)
    for sg in (1, -1):
        x = -.30; y = beam(x / LEN); q.cyl((x, sg * y, sheer(x / LEN)), (x, sg * y, sheer(x / LEN) + .06), .010, iron, 8); q.pipe([(x + .038 * math.cos(a), sg * y, sheer(x / LEN) + .10 + .038 * math.sin(a)) for a in [math.pi * (.75 + 1.5 * i / 10) for i in range(11)]], .008, iron, 6)
    q.obj("hull", r, .0)
    for sg in (1, -1):                                                        # the name on both bows
        s = .50; y = side_y(s, .24) + .040; dy = (side_y(s + .05, .24) - side_y(s - .05, .24)) / (.1 * LEN); lean = (side_y(s, .30) - side_y(s, .18)) / .12; o = text(name, .125, flat("boatname", (.80, .70, .48), .5), .003, r, (s * LEN, sg * y, .222), (math.pi / 2 - .0, 0, 0), font=os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "PlayfairDisplay-Black.ttf")); x_ax = Vector((-sg, -dy, 0)).normalized() if sg > 0 else Vector((1, -dy, 0)).normalized(); up = Vector((0, sg * lean, 1)).normalized(); nr = x_ax.cross(up); R = Matrix((x_ax, up, nr)).transposed(); o.rotation_euler = R.to_euler()
    lo, qt = [], []
    for i in range(n):
        t = i / 60 + seed * 3; lo.append((at[0] + drift[0] * i / 60, at[1] + drift[1] * i / 60, rock * (.012 * math.sin(t * 1.7) + .006 * math.sin(t * 2.9)))); qt.append(Quaternion((0, 0, 1), yaw + .012 * rock * math.sin(t * .8)) @ Quaternion((1, 0, 0), rock * (.030 * math.sin(t * 1.35 + .6) + .010 * math.sin(t * 3.1))) @ Quaternion((0, 1, 0), rock * (.016 * math.sin(t * 1.1 + 2))))
    animate(r, lo, qt); place = [Matrix.Translation(Vector(p)) @ a.to_matrix().to_4x4() for p, a in zip(lo, qt)]; return r, place


def oars(ship, inside=True):
    """laid along the benches"""
    m = city.wood("oar", (.42, .26, .12), 2.2, .45); b = flat("oarblade", (.55, .48, .34), .5)
    for sg in (1, -1):
        q = Mesh(); q.cyl((-1.45, 0, 0), (.95, 0, 0), .019, m, 12, .016); q.loft([[(x, w * math.cos(a), .012 * math.sin(a)) for a in [2 * math.pi * i / 12 for i in range(12)]] for x, w in ((.92, .018), (1.02, .060), (1.20, .072), (1.40, .066), (1.42, .030))], b); o = q.obj("oar", ship); o.location = (.02, sg * .27, SEAT + .022); o.rotation_euler = (sg * .3, -.012, sg * -.075); o.scale = (.80,) * 3


def aboard(ship, make):
    """everything make() creates sails with the ship"""
    old = set(bpy.data.objects); out = make()
    for o in set(bpy.data.objects) - old:
        if o.parent is None:
            o.parent = ship
    return out


def bucket(parent=None, k=1.0, face=False):
    """a zinc bucket; face = somebody painted two eyes and a smile on it (towards -y)"""
    r = empty("bucket", parent); m = flat("zinc", (.36, .38, .40), .38, .9); q = Mesh(); q.lathe([(.001, .006), (.088, .006), (.092, 0), (.098, .004), (.128, .215), (.134, .222), (.134, .232), (.126, .232), (.120, .215), (.092, .014), (.001, .014)], m, 36); q.lathe([(.104, .075), (.109, .080), (.106, .085)], m, 36); q.lathe([(.116, .155), (.121, .160), (.118, .165)], m, 36); q.pipe([(.132 * math.cos(t), .02 * math.sin(t) - .11 * math.sin(t) * .55, .20 + .03 * math.sin(t)) for t in [math.pi * i / 14 for i in range(15)]], .0045, m, 6); q.obj("bucket", r)
    if face:
        p = flat("bucketface", (.012, .010, .014), .35, 0, Coat_Weight=.5); R = lambda z: .0985 + .030 * z / .215; at = lambda a, z, o=.002: ((R(z) + o) * math.sin(a), -(R(z) + o) * math.cos(a), z); q = Mesh(); [q.ball(at(s * .36, .150), (.0125, .0065, .0190), p, 16, 12) for s in (1, -1)]; q.pipe([at(a, .088 + .055 * a * a) for a in [-.62 + 1.24 * i / 14 for i in range(15)]], .0048, p, 8); q.obj("face", r)
    r.scale = (k,) * 3; return r


def straw_hat(parent=None, k=1.0, band=(.10, .030, .018)):
    """dad's hat; origin in the middle of its opening"""
    r = empty("strawhat", parent); m = city.stone("straw", (.62, .45, .19), 26.0, .5); q = Mesh(); N = 48; rr = []
    for a, z in ((.246, .000), (.300, -.006), (.352, -.012), (.400, -.006), (.404, .002), (.352, -.002), (.300, .004), (.262, .012), (.250, .040), (.240, .110), (.222, .152), (.170, .176), (.10, .170), (.001, .166)):
        rr.append([(a * math.cos(t), a * math.sin(t), z + (.030 * math.cos(2 * t) * ((a - .25) / .15) if z < .013 and a > .25 else 0) + (.012 * math.cos(2 * t) if a < .2 else 0)) for t in [2 * math.pi * i / N for i in range(N)]])
    q.loft(rr, m); q.lathe([(.2525, .016), (.2560, .020), (.2520, .058), (.2480, .062)], flat("hatband", band, .8), N); q.obj("straw", r); r.scale = (k,) * 3; return r


def flat_cap(parent=None, k=1.0, col=(.040, .034, .036)):
    """the same cap the boy wears"""
    import actor
    class C:
        pass
    c = C(); c.head = empty("caphead", parent); c.line = actor.ink_material("ink_cap", (.030, .012, .010)); actor.Actor._cap(c, col); c.head.scale = (k,) * 3; return c.head


def tackle(n, parent=None, opened=None, cards=0, k=1.0):
    """the tackle box: dented green tin, two trays that climb out. opened(t) = 0..1; returns (root, lid, trays)"""
    r = empty("tackle", parent); g = flat("tacklegreen", (.030, .095, .060), .38, .3, Coat_Weight=.35); b = flat("tackleedge", (.35, .30, .20), .35, 1.0); inn = flat("tacklein", (.20, .17, .11), .7); W, D, H = .40, .21, .155; q = Mesh()
    for x, y, w, d in ((0, -D / 2, W, .006), (0, D / 2, W, .006), (-W / 2, 0, .006, D), (W / 2, 0, .006, D)):
        q.box((x, y, H / 2), (w, d, H), g)
    q.box((0, 0, .004), (W, D, .008), inn); [q.box((x, y, H / 2), (.018, .018, H + .004), b) for x in (-W / 2, W / 2) for y in (-D / 2, D / 2)]; q.box((0, -D / 2 - .006, H - .030), (.050, .010, .045), b); q.obj("tin", r, .003)
    lid = empty("lid", r, (0, D / 2, H)); q = Mesh(); q.loft([[(x, -D / 2 + (D / 2 + .004) * c, .004 + z) for x in (-W / 2 - .004, W / 2 + .004)] for c, z in ((-1, 0), (-1, .022), (-.86, .040), (-.5, .050), (0, .053), (.5, .050), (.86, .040), (1, .022), (1, 0))], g, False, False, False); [q.add([(x, -D / 2 + (D / 2 + .004) * c, .004 + z) for c, z in ((-1, 0), (-1, .022), (-.86, .040), (-.5, .050), (0, .053), (.5, .050), (.86, .040), (1, .022), (1, 0))][::s], [tuple(range(9))], g) for x, s in ((-W / 2 - .004, 1), (W / 2 + .004, -1))]; q.pipe([(-.055, -D / 2, .053), (-.050, -D / 2, .078), (.050, -D / 2, .078), (.055, -D / 2, .053)], .006, b, 8); q.obj("lidtin", lid, .0)
    trays = []
    for j in range(2):
        t = empty("tray%d" % j, r); q = Mesh(); w, d, h = W - .020, .092, .036
        for x, y, a, c in ((0, -d / 2, w, .004), (0, d / 2, w, .004), (-w / 2, 0, .004, d), (w / 2, 0, .004, d), (-w / 6, 0, .003, d), (w / 6, 0, .003, d)):
            q.box((x, y, h / 2), (a, c, h), b)
        q.box((0, 0, .002), (w, d, .004), inn); q.obj("tray", t, .0015); trays.append(t)
    op = opened or (lambda t: 0.0); O = [clamp(op(i / 60)) for i in range(n)]
    animate(lid, None, [Quaternion((1, 0, 0), -1.75 * smooth(0, .75, o)) for o in O]); [animate(t, [(0, lerp(-.048 + .0 * j, -.155 - .105 * (1 - j) + .0, smooth(.35, 1, o)) if j == 0 else lerp(.048, -.100, smooth(.35, 1, o)), lerp(.105, .175 + .060 * j, smooth(.30, .85, o))) for o in O]) for j, t in enumerate(trays)]; r.scale = (k,) * 3; return r, lid, trays


def fill(box, trays, k=1.0, W=.112):
    """cards standing in every compartment"""
    def files(parent, at, count, seed, up=.0, gap=.0052):
        for i in range(max(4, int(count * k))):
            o = card("son%d.jpg" % (1 + (i + int(seed)) % 4), W, parent, .004); o.location = (at[0] + .003 * math.sin(i * 1.7 + seed), at[1] - .029 + i * gap / k, at[2] + .042 + up + .004 * rnd(i, seed)); o.rotation_euler = (1.36 + .05 * rnd(i, seed + 1), 0, .03 * math.sin(i * 2.3 + seed))
    [files(trays[j], (x, 0, .0), 12, 3 * j + i) for j in range(2) for i, x in enumerate((-.127, 0, .127))]; [files(box, (x, -.030, .012), 18, 9 + i, .012, .0066) for i, x in enumerate((-.127, 0, .127))]


def card(file, w=.15, parent=None, bend=.008):
    return yard.note(w, bend, parent, yard.note_mat(file, "son0.jpg"), 1.0)


# ------------------------------------------------------------------ rod and line
def rod(parent=None, L=2.1):
    """bamboo; the butt at the origin, the tip along +x"""
    r = empty("rod", parent); m = city.wood("bamboo", (.20, .095, .030), 3.0, .4); q = Mesh(); q.loft([[(x, a * math.cos(t), a * math.sin(t) - .05 * (x / L) ** 3) for t in [2 * math.pi * i / 10 for i in range(10)]] for x, a in [(-.25 + (L + .25) * i / 16, lerp(.014, .0035, i / 16) * (1.12 if i % 3 == 0 else 1)) for i in range(17)]], m); q.cyl((-.27, 0, 0), (.02, 0, 0), .019, flat("cork", (.42, .26, .13), .9), 14); q.cyl((.05, 0, -.035), (.05, 0, .0), .030, flat("reel", (.30, .30, .32), .3, 1.0), 18); q.obj("rod", r); return r, Vector((L, 0, -.05))


def line(n, top, end, m=None, r=.0016, sag=0.0):
    """a straight fishing line between two moving points"""
    q = Mesh(); q.cyl((0, 0, 0), (0, 0, -1), r, m or glow("fishline", (.95, .93, .86), .9), 6); o = q.obj("line"); o.visible_shadow = False; lo, qt, sc = [], [], []
    for i in range(n):
        a, b = Vector(top(i)), Vector(end(i)); d = b - a; lo.append(tuple(a)); qt.append(d.to_track_quat("-Z", "Y")); sc.append((1, 1, max(.001, d.length)))
    animate(o, lo, qt, sc); return o


def bare_end(k=1.0, dark=False):
    """the end of the line: a little lead ball, a knot and nothing else"""
    r = empty("bareend"); q = Mesh(); q.ball((0, 0, .045), (.014, .014, .017), flat("lead", (.30, .30, .33), .35, 1.0), 18, 12); m = flat("linecream", (.92, .90, .82), .6) if not dark else flat("darkline", (.035, .028, .026), .6); q.cyl((0, 0, .06), (0, 0, -.012), .0024, m, 8); q.ball((0, 0, -.012), (.0060, .0060, .0050), m, 12, 8); q.pipe([(0, 0, -.012), (.006, 0, -.022), (.003, .002, -.034)], .0018, m, 6); q.obj("bare", r); r.scale = (k,) * 3; return r


# ------------------------------------------------------------------ under water
class Fish:
    """a lake bass with the eyes of our figures; own space: looks to +x"""
    def __init__(self, n, k=1.0, col=(.72, .30, .030), belly=(.85, .70, .40), fin=(.60, .10, .020), name="fish"):
        self.n = n; self.root = empty(name); self.body = empty(name + "b", self.root); ink = __import__("actor").ink_material("ink_fish", (.030, .014, .010)); N = 24; m = city.stone("scales%.2f" % col[0], col, 9.0, .5); b = flat("belly%.2f" % belly[0], belly, .5, 0, Coat_Weight=.4); f = flat("fin%.2f" % fin[0], fin, .5, 0, Coat_Weight=.3); q = Mesh(); P = ((.205, .004, .006), (.200, .030, .034), (.175, .052, .062), (.12, .072, .090), (.04, .080, .104), (-.05, .066, .086), (-.13, .040, .052), (-.19, .018, .030), (-.215, .010, .026))
        q.loft([[(x, w * math.cos(t), h * math.sin(t) + .006 * math.sin(x * 9)) for t in [2 * math.pi * i / N for i in range(N)]] for x, w, h in P][::-1], m, m_of=(lambda j, i: b if math.sin(2 * math.pi * (i + .5) / N) < -.45 else m)); o = q.obj("fishbody", self.body, ink=.005, ink_mat=ink)
        q = Mesh(); self._fin(q, [(.07, .100), (.03, .165), (-.03, .172), (-.09, .120), (-.12, .058)], [(.07, .085), (.03, .085), (-.03, .085), (-.09, .065), (-.12, .045)], f); self._fin(q, [(-.02, -.085), (-.05, -.135), (-.09, -.120), (-.11, -.050)], [(-.02, -.075), (-.05, -.070), (-.09, -.055), (-.11, -.040)], f); q.obj("fins", self.body, ink=.004, ink_mat=ink)
        self.tail = empty(name + "t", self.body, (-.205, 0, 0)); q = Mesh(); self._fin(q, [(.01, .024), (-.06, .075), (-.125, .115), (-.095, .0), (-.125, -.110), (-.06, -.070), (.01, -.022)], None, f); q.obj("tail", self.tail, ink=.004, ink_mat=ink); self.side = {}
        for s in (1, -1):
            e = empty(name + "s", self.body, (.05, s * .074, -.025)); q = Mesh(); self._fin(q, [(.0, .016), (-.055, .028), (-.085, .0), (-.060, -.030), (.0, -.014)], None, f); q.obj("pec", e, ink=.004, ink_mat=ink); self.side[s] = e
            w = Mesh(); w.ball((.130, s * .058, .030), (.030, .020, .034), flat("fisheye", (.90, .87, .80), .2, 0, Coat_Weight=.8), 20, 14); w.obj("white", self.body, ink=.0035, ink_mat=ink)
        self.pup = {}; blk = flat("eye", (.004, .004, .006), .08, 0, Coat_Weight=1.0)
        for s in (1, -1):
            e = empty("pup", self.body, (.134, s * .074, .030)); q = Mesh(); q.ball((0, 0, 0), (.0155, .0085, .0190), blk, 16, 12); q.ball((.004, s * .008, .008), (.0045, .0025, .0055), glow("spark", (1, .97, .92), 1.6), 8, 6); q.obj("pupil", e); self.pup[s] = e
        self.jaw = empty("jaw", self.body, (.196, 0, -.012)); q = Mesh(); q.ball((0, 0, 0), (.014, .024, .016), flat("fishmouth", (.12, .016, .014), .6), 16, 10); q.loft([[(.004 + .010 * math.cos(a), .024 * math.sin(t), .016 * math.cos(t) + .0) for t in [2 * math.pi * i / 20 for i in range(20)]] for a in (1.2, .5, -.2)], b, True, False); q.obj("lips", self.jaw); self.root.scale = (k,) * 3

    @staticmethod
    def _fin(q, up, lo, m):
        if lo:
            v = [(x, s * .0045, z) for s in (1, -1) for x, z in lo + up[::-1]]; k = len(lo) + len(up)
        else:
            v = [(x, s * .0045, z) for s in (1, -1) for x, z in up]; k = len(up)
        q.add(v, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], m)

    def swim(self, place, face, speed=1.0, look=None, gape=None, roll=0.0, seed=0.0):
        """place(t) -> point, face(t) -> (yaw, pitch); yaw 0 = to +x"""
        n = self.n; T = [i / 60 for i in range(n)]; animate(self.root, [tuple(place(t)) for t in T], [Quaternion((0, 0, 1), face(t)[0]) @ Quaternion((0, 1, 0), -face(t)[1]) @ Quaternion((1, 0, 0), roll + .05 * math.sin(t * 1.9 + seed)) for t in T]); w = 5.2 * speed
        animate(self.body, None, [Quaternion((0, 0, 1), .055 * math.sin(t * w + seed)) for t in T]); animate(self.tail, None, [Quaternion((0, 0, 1), .42 * math.sin(t * w - .9 + seed)) for t in T])
        for s, e in self.side.items():
            animate(e, None, [Quaternion((0, 0, 1), s * (-.55 - .32 * math.sin(t * w * .8 + seed + s))) @ Quaternion((1, 0, 0), s * .5) for t in T])
        for s, e in self.pup.items():
            lk = look or (lambda t: (0, 0)); animate(e, [(.134 + .010 * lk(t)[0], s * (.0740 - .003 * abs(lk(t)[0])), .030 + .012 * lk(t)[1]) for t in T])
        g = gape or (lambda t: .35 + .30 * math.sin(t * 2.6 + seed)); animate(self.jaw, None, None, [(1, .75 + .35 * g(t), .45 + 1.0 * g(t)) for t in T])


def below(n, warm=0.0, depth=3.4, seed=2.0):
    """the world under the boat: a shining skin of water above, rays, weeds, stones; the surface is at z = 0"""
    C = lambda a, b: tuple(lerp(x, y, warm) for x, y in zip(a, b)); w = bpy.data.worlds.new("deep"); bpy.context.scene.world = w; w.use_nodes = True; bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); bg.inputs[0].default_value = (*C((.012, .135, .165), (.170, .110, .045)), 1); bg.inputs[1].default_value = .75
    def skin(q, bs):
        v = q("ShaderNodeNewGeometry").outputs["Position"]; a = q("ShaderNodeTexVoronoi", voronoi_dimensions="4D", feature="SMOOTH_F1", Vector=q("ShaderNodeVectorMath", operation="ADD").outputs[0], Scale=1.9); add = a.inputs["Vector"].links[0].from_node; q.put(add, 0, v); q.put(add, 1, q("ShaderNodeVectorMath", operation="SCALE").outputs[0]); sc = add.inputs[1].links[0].from_node; q.put(sc, 0, q("ShaderNodeTexNoise", Vector=v, Scale=1.3).outputs[1]); sc.inputs["Scale"].default_value = .55; a.inputs["W"].default_value = 0; a.inputs["W"].keyframe_insert("default_value", frame=0); a.inputs["W"].default_value = .75 * n / 60; a.inputs["W"].keyframe_insert("default_value", frame=n)
        d = q("ShaderNodeVectorMath", operation="LENGTH"); q.put(d, 0, q("ShaderNodeMapping", Vector=v, Scale=(1, .55, 0), Location=(.4, -1.4, 0)).outputs[0]); near = q.ramp(d.outputs["Value"], [(0, 1), (1.0, 0)]) ; near = q.math("POWER", q.math("MAXIMUM", q.math("SUBTRACT", 1.0, q.math("DIVIDE", d.outputs["Value"], 5.5)), 0.0), 2.2)
        c = q.ramp(a.outputs[0], [(.0, C((.010, .16, .20), (.20, .13, .05))), (.50, C((.020, .27, .32), (.50, .28, .08))), (.74, C((.16, .66, .68), (.95, .60, .20))), (.92, C((.80, 1.0, .96), (1.0, .84, .45)))]); q.put(bs, "Base Color", (0, 0, 0, 1)); q.put(bs, "Emission Color", c); q.put(bs, "Emission Strength", q.math("ADD", .20, q.math("MULTIPLY", near, 2.0))); q.put(bs, "Specular IOR Level", 0.0)
    m = material("underskin%.1f" % warm, skin)
    for f in _fcurves(m.node_tree):
        for k in f.keyframe_points:
            k.interpolation = "LINEAR"
    q = Mesh(); q.box((0, 6, .03), (44, 44, .02), m); o = q.obj("skin"); o.visible_shadow = False
    def ray(q, bs):
        uv = q("ShaderNodeSeparateXYZ", Vector=q("ShaderNodeUVMap")); e = q.math("MULTIPLY", q.math("POWER", q.math("SINE", q.math("MULTIPLY", uv.outputs[0], math.pi)), 2.0), q.math("POWER", uv.outputs[1], 1.25)); q.put(bs, "Base Color", (0, 0, 0, 1)); q.put(bs, "Emission Color", (*C((.42, .95, .92), (1.0, .72, .32)), 1)); q.put(bs, "Emission Strength", .85); q.put(bs, "Specular IOR Level", 0.0); q.put(bs, "Alpha", q.math("MULTIPLY", e, .30))
    rm = material("ray%.1f" % warm, ray); rm.surface_render_method = "BLENDED"
    for i in range(16):
        x = lerp(-3.4, 3.4, rnd(i, seed)); y = lerp(.8, 6.0, rnd(i, seed + 1)); w0 = .10 + .30 * rnd(i, seed + 2); L = depth * (.75 + .35 * rnd(i, 3)); o = yard.grid("ray", lambda u, v: ((u - .5) * w0 * (1 + 2.0 * (1 - v)) + (1 - v) * .55 * L * .35, 0, -L * (1 - v)), 6, 8, rm); o.visible_shadow = False; animate(o, [(x + .10 * math.sin(t / 60 * .7 + i), y, .02) for t in range(n)], [Quaternion((0, 1, 0), .05 * math.sin(t / 60 * .6 + i * 1.7)) for t in range(n)])
    bed = lambda x, y: -depth + .18 * noise(x * .7, 3) + .16 * noise(y * .8, 5) + .035 * max(0, y - 1) ** 1.5; g = Mesh(); g.loft([[(x * .5 - 12, y * .5 - 3, bed(x * .5 - 12, y * .5 - 3)) for x in range(49)] for y in range(40)], city.stone("lakebed%.1f" % warm, C((.075, .110, .080), (.17, .12, .055)), 2.0, .8), False, False)
    for i in range(70):
        x, y, s = lerp(-4, 4, rnd(i, 11)), lerp(-1, 7, rnd(i, 12)), .05 + .20 * rnd(i, 13) ** 2; g.ball((x, y, bed(x, y) + s * .3), (s * 1.3, s, s * .7), city.stone("pebble%d" % (i % 3), ((.10, .13, .12), (.15, .13, .09), (.06, .09, .09))[i % 3], 3.0, .5), 14, 9)
    g.obj("bed"); weed = [flat("weed%d%.1f" % (i, warm), c, .7) for i, c in enumerate(((.030, .130, .040), (.055, .160, .035), (.020, .090, .055)))]
    for i in range(46):
        x, y = lerp(-3.4, 3.4, rnd(i, 21)), lerp(.6, 6, rnd(i, 22))
        if abs(x) < .55 and y < 2.2:
            continue
        H = .8 + 1.5 * rnd(i, 23); q = Mesh(); q.loft([[(a * w_ + .10 * math.sin(u * 5 + i) * u, .02 * a, H * u) for a in (-1, 1)] for u, w_ in [(j / 10, .034 * math.sin(math.pi * (.12 + .86 * j / 10)) + .002) for j in range(11)]], weed[i % 3], False, False); o = q.obj("weed"); animate(o, [(x, y, bed(x, y) - .02)] * n, [Quaternion((0, 1, 0), .10 * math.sin(t / 60 * 1.1 + i) + .10) @ Quaternion((0, 0, 1), i + .15 * math.sin(t / 60 * .8 + i)) for t in range(n)])
    light("SUN", (0, 0, 5), 2.4, C((.62, 1.0, .95), (1.0, .78, .42)), .2, look=Vector((0, 0, 5)) + Vector((.22, .30, -1)), name="skyfill"); light("AREA", (-1.4, -1.8, -.4), 46, C((.70, 1.0, .95), (1.0, .84, .55)), 1.4, look=(0, .5, -1.2), name="key"); light("AREA", (1.7, 2.2, -.3), 60, C((.40, 1.0, .95), (1.0, .60, .22)), 1.2, look=(0, .4, -1.2), name="rim")


def bubbles(n, src, count=30, seed=5.0, k=1.0, v=.55):
    """air that wobbles up"""
    m = material("airbubble", None, Base_Color=(.8, 1, 1, 1), Roughness=.05, Alpha=.35, Emission_Color=(.7, 1, .95, 1), Emission_Strength=.35, Specular_IOR_Level=1.0); m.surface_render_method = "BLENDED"
    for i in range(count):
        t0 = -1.2 + (n / 60 + 1.2) * rnd(i, seed); s = k * (.006 + .014 * rnd(i, seed + 1) ** 2); q = Mesh(); q.ball((0, 0, 0), (s, s, s * .85), m, 12, 8); o = q.obj("bubble"); o.visible_shadow = False; p = Vector(src(max(0, t0))) + Vector(((rnd(i, 3) - .5) * .06, (rnd(i, 4) - .5) * .06, 0)); animate(o, [tuple(p + Vector((.03 * math.sin(f / 60 * 5 + i), .02 * math.cos(f / 60 * 4 + i), v * (.8 + .5 * rnd(i, 6)) * max(0, f / 60 - t0)))) for f in range(n)], None, [1 if f / 60 >= t0 and p.z + v * (f / 60 - t0) < -.02 else .0001 for f in range(n)])


def hull_below(n, x=0.0, y=1.0, yaw=.5):
    """the boat seen from underneath: its real hull through the skin"""
    r, _ = boat(n, .7, yaw, (x, y)); return r


# ------------------------------------------------------------------ the dock and the boat house
def dock(x=0.0, y0=-2.4, y1=7.0, w=1.15, z=.36):
    m = [city.wood("dock%d" % i, c, 1.5, .75) for i, c in enumerate(((.20, .135, .080), (.165, .115, .072), (.235, .160, .095)))]; q = Mesh(); y = y0; i = 0
    while y < y1:
        q.box((x + .03 * (rnd(i, 1) - .5), y, z - .02 + .006 * rnd(i, 2)), (w + .06 * rnd(i, 3), .135, .036), m[i % 3]); y += .150; i += 1
    for yy in [y0 + .6 + 1.9 * j for j in range(int((y1 - y0) / 1.9) + 1)]:
        for s in (-1, 1):
            q.cyl((x + s * (w / 2 - .02), yy, -.6), (x + s * (w / 2 - .02), yy, z + .20 + .10 * rnd(yy, s)), .055, m[1], 12); q.lathe([(.056, 0), (.060, .02), (.030, .05), (.001, .055)], m[0], 12, Matrix.Translation((x + s * (w / 2 - .02), yy, z + .20 + .10 * rnd(yy, s))))
    [q.box((x + s * (w / 2 - .12), (y0 + y1) / 2, z - .08), (.07, y1 - y0, .10), m[1]) for s in (-1, 1)]; q.obj("dock", None, .003)
