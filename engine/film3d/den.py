"""film3d.den: Grandpa's house by the sea: library, fireplace, two golden lions, red leather armchair, whisky, cigar, cane;
behind the tall window the porch, the flag and the ocean at sunset. The armchair stands at the origin and looks towards -y."""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

import city
import props
from base import Mesh, Nodes, animate, clamp, curve, empty, flat, glow, lerp, link, material, noise, prop, rnd, text
from city import light

GOLD = dict(col=(1.0, .60, .17), rough=.24, metal=1.0)
WALL = 2.35                                                                    # the back wall
FX, WX = -1.32, 1.42                                                           # middle of the fireplace and of the window


def gold(name="liongold", col=(1.0, .58, .16), rough=.26):
    def build(n, bs):
        q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=22, Detail=5); ao = n("ShaderNodeAmbientOcclusion", Distance=.05); ao.samples = 8
        c = n.mix(n.ramp(ao.outputs[1], [(.35, .8), (.9, 0)]), (*col, 1), (.16, .060, .012, 1)); n.put(bs, "Base Color", c); n.put(bs, "Metallic", 1.0); n.put(bs, "Roughness", n.ramp(q, [(.3, rough), (.8, rough + .16)]))
    return material(name, build)


def leather(name="redleather", col=(.175, .011, .010)):
    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Object"]; q = n("ShaderNodeTexVoronoi", Vector=P, Scale=150); a = n("ShaderNodeTexNoise", Vector=P, Scale=7, Detail=5); ao = n("ShaderNodeAmbientOcclusion", Distance=.06); ao.samples = 8
        c = n.mix(n.ramp(a, [(.3, 0), (.7, 1)]), (*[v * .62 for v in col], 1), (*[v * 1.2 for v in col], 1)); n.put(bs, "Base Color", n.mix(n.ramp(ao.outputs[1], [(.3, .85), (.85, 0)]), c, (.045, .004, .004, 1))); n.put(bs, "Roughness", .34); n.put(bs, "Coat Weight", .25); n.put(bs, "Coat Roughness", .3)
        n.put(bs, "Normal", n("ShaderNodeBump", Height=q.outputs[0], Strength=.10, Distance=.003).outputs[0])
    return material(name, build)


def lion(k=1.0, parent=None):
    """a seated lion, cast in gold; looks to -y"""
    r = empty("lion", parent); g = gold(); q = Mesh(); B = lambda c, s, M=None: q.ball(c, s, g, 22, 16, M)
    B((0, .10, .20), (.115, .150, .190)); B((0, -.005, .30), (.100, .105, .185)); B((0, .16, .11), (.135, .130, .115))
    for s in (-1, 1):
        q.cyl((s * .066, -.055, .34), (s * .070, -.100, .035), .038, g, 14, .030); B((s * .070, -.125, .028), (.040, .060, .030)); B((s * .118, .10, .10), (.062, .125, .105)); B((s * .130, -.015, .026), (.040, .085, .028))
        for i in range(3):
            B((s * .070 + (i - 1) * .020, -.178, .020), (.012, .016, .014))
    B((0, -.075, .550), (.088, .098, .092)); B((0, -.160, .520), (.052, .052, .042)); B((0, -.200, .540), (.022, .014, .014)); B((0, -.150, .485), (.036, .036, .022))
    for s in (-1, 1):
        B((s * .046, -.150, .578), (.018, .016, .013)); B((s * .082, -.030, .640), (.028, .018, .032)); B((s * .026, -.188, .512), (.026, .022, .022))
    for ring, (y, R, z0, w, m) in enumerate(((-.045, .115, .548, .048, 15), (.010, .150, .530, .055, 17), (.060, .150, .490, .062, 15))):
        for i in range(m):                                                      # the mane: locks in rings round the face
            a = 2 * math.pi * i / m + ring * .2; p = Vector((R * math.cos(a), y, z0 + R * 1.05 * math.sin(a))); q.ball((0, 0, 0), (w * .62, w * .62, w * 1.35), g, 10, 8, Matrix.Translation(p) @ Matrix.Rotation(-a + math.pi / 2, 4, "Y") @ Matrix.Rotation(-.45, 4, "X"))
    for i in range(12):
        a = lerp(math.pi * 1.12, math.pi * 1.88, i / 11); q.ball((0, 0, 0), (.030, .030, .078), g, 10, 8, Matrix.Translation((.095 * math.cos(a), -.060 - .02 * (i % 2), .420 + .075 * math.sin(a))) @ Matrix.Rotation(-a + math.pi / 2, 4, "Y"))
    t = [(.10 + .03 * math.sin(i * .5), .24 + .05 * math.cos(i * .45), .05 + i * .030) for i in range(9)]
    for a, b in zip(t, t[1:]):
        q.cyl(a, b, .016, g, 10)
    B(t[-1], (.034, .034, .050)); o = q.obj("lion", r); v = o.modifiers.new("r", "REMESH"); v.mode = "VOXEL"; v.voxel_size = .0065; v.use_smooth_shade = True; m = o.modifiers.new("s", "SMOOTH"); m.iterations = 3; m.factor = .45
    e = Mesh()
    for s in (-1, 1):
        e.ball((s * .038, -.166, .570), (.012, .008, .010), flat("lioneye", (.020, .008, .004), .1), 12, 8)
    e.obj("eyes", r); b = Mesh(); b.box((0, .03, -.035), (.36, .50, .07), flat("lionbase", (.012, .010, .010), .18, 0, Coat_Weight=.6)); b.obj("base", r, .008, 2)
    r.scale = (k, k, k); return r


def armchair(rot=0.0, at=(0, 0, 0), L=None):
    r = empty("chair", None, at, (0, 0, rot)); L = L or leather(); g = gold("stud", (1.0, .56, .16), .3); wd = city.wood("chairwood", (.090, .034, .014), 1.2, .28)
    q = Mesh(); nu, nv = 84, 84; rows = []; st = Mesh()

    def pt(u, v):
        A, B_ = u * 2.6 + v * 3.0, u * 2.6 - v * 3.0; pf = .040 * (abs(math.sin(math.pi * A)) * abs(math.sin(math.pi * B_))) ** .42 * (1 - smooth_(.86, 1.0, abs(u))) * (1 - smooth_(.93, 1.0, v)); wing = clamp((abs(u) - .74) / .26)
        x = u * .44 * (1 - .16 * clamp((v - .72) / .28) ** 2); z = .44 + v * .86 + .075 * math.cos(u * math.pi / 2) * v ** 3; y = .285 + .13 * v - pf - .20 * wing ** 1.5 * smooth_(.12, .40, v) * (1 - .75 * smooth_(.80, 1.0, v)); return (x, y, z)
    for j in range(nv + 1):
        rows.append([pt(-1 + 2 * i / nu, j / nv) for i in range(nu + 1)])
    q.loft(rows, L, False, False); o = q.obj("back", r); s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = .085; s.offset = 1; b = o.modifiers.new("b", "BEVEL"); b.width = .02; b.segments = 3; b.limit_method = "ANGLE"
    for a in range(-6, 7):
        for c in range(-6, 7):
            if (a + c) % 1 == 0:
                u, v = (a + c) / 5.2, (a - c) / 6.0
                if abs(u) < .84 and .04 < v < .93:
                    p = Vector(pt(u, v)); st.ball(p + Vector((0, -.004, 0)), (.0125, .008, .0125), L, 12, 8)
    s2 = Mesh(); s2.box((0, -.06, .385), (.80, .74, .17), L); s2.obj("seat", r, .055, 5); s3 = Mesh(); s3.box((0, -.04, .23), (1.02, .80, .20), L); s3.obj("base", r, .02, 3)
    for sg in (-1, 1):
        a = Mesh(); x = sg * .475; pr = [(.001, 0), (.070, .0), (.098, .012), (.104, .03), (.104, .76), (.09, .78), (.001, .78)]; a.lathe(pr, L, 30, Matrix.Translation((x, -.45, .635)) @ Matrix.Rotation(-math.pi / 2, 4, "X")); a.box((x, -.06, .42), (.135, .74, .40), L); a.obj("arm", r, .02, 3)
        for i in range(20):
            t = 2 * math.pi * i / 20; st.ball((x + .080 * math.cos(t), -.4525, .635 + .080 * math.sin(t)), (.0075, .005, .0075), g, 10, 6)
        for i in range(8):
            st.ball((x + .052 * sg * 0 + (-.055 if i % 2 else .055), -.434, .20 + (i // 2) * .085), (.0075, .005, .0075), g, 10, 6)
        for y in (-.40, .30):
            f = Mesh(); f.lathe([(.020, 0), (.028, .02), (.022, .05), (.040, .10), (.045, .135)], wd, 20, Matrix.Translation((sg * .44, y, 0))); f.obj("foot", r)
    for i in range(27):
        st.ball((-.47 + i * .94 / 26, -.443, .155), (.0075, .005, .0075), g, 10, 6)
    st.obj("studs", r); return r


def smooth_(a, b, x):
    u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u)


def panel_wall(q, x0, x1, y, z0, z1, m, k=1):
    """wood panelling with raised frames"""
    q.box(((x0 + x1) / 2, y + .05, (z0 + z1) / 2), (x1 - x0, .10, z1 - z0), m); n = max(1, round((x1 - x0) / .62)); w = (x1 - x0) / n
    for i in range(n):
        c = x0 + (i + .5) * w
        for a, b in ((z0 + .10, z0 + .86), (z0 + 1.02, z1 - .16)):
            if b - a < .2:
                continue
            for s in (-1, 1):
                q.box((c + s * (w / 2 - .075), y - .012, (a + b) / 2), (.030, .034, b - a), m)
            for z in (a, b):
                q.box((c, y - .012, z), (w - .12, .034, .030), m)
            q.box((c, y - .006, (a + b) / 2), (w - .26, .02, b - a - .12), m)
    q.box(((x0 + x1) / 2, y - .02, z0 + .94), (x1 - x0, .06, .05), m); q.box(((x0 + x1) / 2, y - .02, z0 + .05), (x1 - x0, .06, .10), m); q.box(((x0 + x1) / 2, y - .05, z1 - .06), (x1 - x0, .12, .12), m)


def books(x0, x1, z0, shelves, y, wood_, seed=1.0, depth=.26):
    """shelves full of leather backs with gold bands"""
    c = Mesh(); H = .36; cols = [(.22, .020, .018), (.030, .085, .045), (.030, .045, .115), (.16, .075, .025), (.26, .16, .06), (.055, .030, .045)]; ms = [flat("book%d" % i, v, .55) for i, v in enumerate(cols)]; g = gold("bookgold", (1.0, .60, .2), .35); f = Mesh()
    for s in range(shelves + 1):
        f.box(((x0 + x1) / 2, y - depth / 2, z0 + s * H), (x1 - x0 + .06, depth + .04, .030), wood_)
    for x in (x0 - .02, x1 + .02):
        f.box((x, y - depth / 2, z0 + shelves * H / 2), (.045, depth + .05, shelves * H + .04), wood_)
    f.box(((x0 + x1) / 2, y - .005, z0 + shelves * H / 2), (x1 - x0, .02, shelves * H), wood_); f.obj("shelf", None, .004)
    for s in range(shelves):
        x = x0 + .015; i = 0
        while x < x1 - .05:
            i += 1; k = seed + s * 17.3 + i; w = .026 + .026 * rnd(k, 1); h = .22 + .085 * rnd(k, 2); m = ms[int(rnd(k // 4, 3) * 6) % 6]
            if rnd(k, 5) > .94:
                x += .07; continue
            z = z0 + s * H + .016 + h / 2; c.box((x + w / 2, y - depth * .52, z), (w - .002, depth * .72, h), m)
            for q_ in (.32, -.30):
                c.box((x + w / 2, y - depth * .52 - .0005, z + h * q_), (w, depth * .72 + .002, .007), g)
            x += w
    c.obj("books", None, .003, 1)


def painting():
    """our own ship at sunset, in oil"""
    def build(n, bs):
        t = n("ShaderNodeTexImage", Vector=n("ShaderNodeMapping", Vector=n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"]).outputs[0]).outputs[0]) if False else None; g = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"]); q = n("ShaderNodeTexImage", Vector=n("ShaderNodeCombineXYZ", X=g.outputs[0], Y=g.outputs[2]).outputs[0]); q.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pics", "ship.jpg"), check_existing=True)
        n.put(bs, "Base Color", n.mix(1.0, q.outputs[0], (.80, .72, .62, 1), "MULTIPLY")); n.put(bs, "Roughness", .42); n.put(bs, "Emission Color", q.outputs[0]); n.put(bs, "Emission Strength", .10); n.put(bs, "Coat Weight", .25)
    return material("painting", build)


def fireplace(n, x=FX, y=WALL):
    """marble mantel, logs, living flames; returns the light's strength for every frame"""
    mb = city.stone("marble", (.62, .55, .46), 1.6, .10, rough=(.25, .45)); bk = city.brick("firebrick", (.075, .040, .030), (.040, .022, .018)); dk = flat("soot", (.006, .005, .005), .95); q = Mesh(); W, Hh, D = .96, .82, .30
    for s in (-1, 1):
        q.box((x + s * (W / 2 + .14), y - D / 2, Hh / 2 + .06), (.24, D + .02, Hh + .12), mb); q.box((x + s * (W / 2 + .14), y - D / 2 - .015, .08), (.30, D + .06, .16), mb); q.box((x + s * (W / 2 + .14), y - D / 2 - .015, Hh + .06), (.29, D + .05, .07), mb)
        for i in range(4):
            q.cyl((x + s * (W / 2 + .14) + (i - 1.5) * .048, y - D - .012, .18), (x + s * (W / 2 + .14) + (i - 1.5) * .048, y - D - .012, Hh), .013, mb, 8)
    q.box((x, y - D / 2, Hh + .20), (W + .54, D + .02, .22), mb); q.box((x, y - D / 2 - .05, Hh + .345), (W + .76, D + .16, .07), mb); q.box((x, y - D / 2 - .03, Hh + .295), (W + .66, D + .10, .04), mb); q.box((x, y - D / 2 - .30, .025), (W + .75, D + .62, .05), mb); q.obj("mantel", None, .008, 2)
    b = Mesh(); b.box((x, y + .28, Hh / 2 + .05), (W, .06, Hh), bk); b.box((x - W / 2, y + .05, Hh / 2 + .05), (.04, .6, Hh), bk); b.box((x + W / 2, y + .05, Hh / 2 + .05), (.04, .6, Hh), bk); b.box((x, y + .02, .055), (W, .6, .02), dk); b.obj("firebox"); g = gold("medal", (1, .6, .2), .3); m = Mesh(); m.lathe([(.001, 0), (.055, .002), (.060, .012), (.045, .016), (.001, .022)][::-1], g, 26, Matrix.Translation((x, y - D - .0, Hh + .20)) @ Matrix.Rotation(math.pi / 2, 4, "X")); m.obj("medal")
    lg = Mesh(); bark = city.stone("log", (.085, .045, .026), 5.0, .9)
    for a, c in (((-.30, .02, .13), (.28, -.02, .13)), ((-.26, .16, .14), (.30, .12, .13)), ((-.22, .10, .235), (.24, .03, .235))):
        lg.cyl(Vector(a) + Vector((x, y, 0)), Vector(c) + Vector((x, y, 0)), .055, bark, 14)
    lg.obj("logs"); em = Mesh()
    for i in range(34):
        em.ball((x + (rnd(i, 1) - .5) * .56, y + (rnd(i, 2) - .4) * .26, .075 + .02 * rnd(i, 3)), (.022, .020, .014), glow("ember", (1, .16, .02), 7), 8, 6)
    em.obj("embers")

    def fl(nt, bs):
        z = nt("ShaderNodeSeparateXYZ", Vector=nt("ShaderNodeTexCoord").outputs["Generated"]).outputs[2]; f = nt("ShaderNodeLayerWeight", Blend=.45).outputs[1]; k = nt.math("POWER", nt.math("SUBTRACT", 1.0, f), 1.5)
        nt.put(bs, "Base Color", (0, 0, 0, 1)); nt.put(bs, "Emission Color", nt.ramp(z, [(0, (1.0, .50, .10)), (.35, (1.0, .30, .035)), (1.0, (.85, .06, .008))])); nt.put(bs, "Emission Strength", nt.ramp(z, [(0, 9.0), (1, 9.0)]) if False else 2.6); nt.put(bs, "Alpha", nt.math("MULTIPLY", k, nt.ramp(z, [(0, .9), (.55, .8), (1.0, .05)])))
    fm = material("flame", fl); fm.surface_render_method = "BLENDED"
    for i in range(11):
        q = Mesh(); h = .30 + .22 * rnd(i, 4); w = .060 + .035 * rnd(i, 5); rr = []
        for j in range(15):
            u = j / 14; rr.append([(w * math.sin(math.pi * min(1, .10 + u ** .75 * .92)) * math.cos(t) + .02 * math.sin(u * 5 + i) * u, w * .8 * math.sin(math.pi * min(1, .10 + u ** .75 * .92)) * math.sin(t), h * u) for t in [2 * math.pi * k / 14 for k in range(14)]])
        q.loft(rr, fm, True, False); o = q.obj("flame"); o.visible_shadow = False; px = x + (i / 10 - .5) * .52; py = y + .02 + .10 * rnd(i, 6); sc, qa = [], []
        for f in range(n):
            t = f / 60 + i * 3.7; sc.append((1 + .16 * math.sin(t * 9.1 + i), 1, .78 + .26 * math.sin(t * 6.3 + i * 2) + .14 * math.sin(t * 14.7 + i))); qa.append(Quaternion((0, 1, 0), .16 * math.sin(t * 4.3 + i) + .07 * math.sin(t * 11 + i * 3)) @ Quaternion((0, 0, 1), i + t * .8))
        animate(o, [(px, py, .13 + .04 * (i % 3))] * n, qa, sc)
    flick = [1 + .13 * math.sin(f / 60 * 8.3) + .09 * math.sin(f / 60 * 13.7 + 1) + .07 * math.sin(f / 60 * 21 + 2) for f in range(n)]
    for loc, e, sz in (((x, y - .10, .36), 34, .12), ((x, y - .62, .42), 26, .25)):
        o = light("POINT", loc, e, (1, .42, .12), sz, name="fire"); curve(o.data, "energy", 0, [e * v for v in flick])
    props.puffs(n, [], None)
    sp = glow("spark_", (1, .40, .08), 14)
    for i in range(16):
        q = Mesh(); q.ball((0, 0, 0), (.0035, .0035, .006), sp, 6, 4); o = q.obj("spark"); lo = []
        for f in range(n):
            u = (f / 60 * (.45 + .4 * rnd(i, 1)) + rnd(i, 2)) % 1; lo.append((x + (rnd(i, 3) - .5) * .4 + .05 * math.sin(u * 9 + i), y - .02 - .16 * u * rnd(i, 4), .20 + .75 * u))
        animate(o, lo, None, [max(.001, 1 - ((l[2] - .2) / .75) ** 2) if abs(lo[min(k + 1, n - 1)][2] - l[2]) < .2 else .001 for k, l in enumerate(lo)])
    return flick


def flag(n, x, y, z, k=1.0):
    """stars and stripes on the porch, waving"""
    W, H = 1.15 * k, .62 * k; red, wh, bl = flat("fred", (.50, .012, .022), .7), flat("fwhite", (.80, .78, .74), .7), flat("fblue", (.014, .030, .15), .7); q = Mesh(); nx = 40
    for r in range(13):
        a, b = H / 2 - r * H / 13, H / 2 - (r + 1) * H / 13
        for i in range(nx):
            u0, u1 = i / nx * W, (i + 1) / nx * W; m = bl if (r < 7 and u1 <= W * .4001) else (red if r % 2 == 0 else wh); q.add([(u0, 0, b), (u1, 0, b), (u1, 0, a), (u0, 0, a)], [(0, 1, 2, 3)], m, True)
    for r in range(5):
        for c in range(6):
            sx, sz = W * .4 * (c + .5) / 6, H / 2 - H * 7 / 13 * (r + .5) / 5
            for d in (-.004, .004):
                q.add([(sx + .012 * k * math.cos(t), d, sz + .012 * k * math.sin(t)) for t in [2 * math.pi * j / 10 for j in range(10)]], [tuple(range(10))], wh)
    o = q.obj("flag"); wd = o.modifiers.new("weld", "WELD"); wd.merge_threshold = 1e-4; sk = o.shape_key_add(name="Basis"); K = 24; co = [v.co.copy() for v in o.data.vertices]
    for s, ph in (("a", 0), ("b", math.pi / 2)):
        kb = o.shape_key_add(name=s)
        for p, c in zip(kb.data, co):
            u = c.x / W; p.co = c + Vector((-.03 * u * u * W, .11 * k * u ** .8 * math.sin(u * 7.5 + ph + c.z * 1.2), .025 * k * u * math.sin(u * 5 + ph)))
    # two waves a quarter turn apart give a running one
    for s, fn in (("a", math.cos), ("b", math.sin)):
        o.data.shape_keys.key_blocks[s].slider_min = -1.0; curve(o.data.shape_keys, 'key_blocks["%s"].value' % s, 0, [-fn(f / 60 * 6.5) if s == "b" else fn(f / 60 * 6.5) for f in range(n)])
    o.location = (x, y, z); p = Mesh(); p.cyl((x, y, z - H / 2 - 1.6 * k), (x, y, z + H / 2 + .12), .018 * k, wh, 12); p.ball((x, y, z + H / 2 + .15), (.034 * k,) * 3, gold("polegold"), 14, 10); p.obj("pole"); return o


def sea(n):
    """the ocean under the setting sun, a white porch rail, a lighthouse, a sail"""
    def build(nt, bs):
        P = nt("ShaderNodeNewGeometry").outputs["Position"]; a = nt("ShaderNodeTexNoise", Vector=nt("ShaderNodeMapping", Vector=P, Scale=(.10, .42, 1)).outputs[0], Scale=1.0, Detail=6, Roughness=.62); a.noise_dimensions = "4D"; build.w = a
        nt.put(bs, "Base Color", (.010, .030, .050, 1)); nt.put(bs, "Roughness", .10); nt.put(bs, "Specular IOR Level", .8); nt.put(bs, "Normal", nt("ShaderNodeBump", Height=a, Strength=.55, Distance=.8).outputs[0])
        g = nt.ramp(a, [(.60, 0), (.68, 1)]); nt.put(bs, "Emission Color", (1.0, .48, .20, 1)); nt.put(bs, "Emission Strength", nt.math("MULTIPLY", g, .45))
    m = material("sea", build); curve(m.node_tree, 'nodes["%s"].inputs["W"].default_value' % build.w.name, 0, [f / 60 * .22 for f in range(n)]); q = Mesh(); q.add([(-160, 14, -3.4), (190, 14, -3.4), (190, 230, -3.4), (-160, 230, -3.4)], [(0, 1, 2, 3)], m); q.obj("sea")
    sd = Mesh(); r = []
    for j in range(7):
        y = 5 + j * 2.0; r.append([(-20 + i * 2.0, y, -.9 - .42 * j + .20 * noise(i * .8, j) - .1) for i in range(31)])
    sd.loft(r, city.stone("sand", (.42, .29, .17), .8, .6), False, False); sd.obj("dune"); gr = flat("dunegrass", (.17, .16, .055), .9); gm = Mesh()
    for i in range(420):
        x = -8 + 26 * rnd(i, 1); y = 5.4 + 3.0 * rnd(i, 2); z = -.98 - .21 * (y - 5); h = .30 + .40 * rnd(i, 3); l = (rnd(i, 4) - .3) * .30; gm.add([(x - .008, y, z), (x + .008, y, z), (x + l, y, z + h)], [(0, 1, 2)], gr)
    gm.obj("grass"); w = flat("porchwhite", (.74, .70, .64), .5); p = Mesh(); p.box((0, 3.6, -.06), (16, 2.4, .12), w); Y = 4.6
    p.box((1.5, Y, .98), (13, .08, .07), w); p.box((1.5, Y, .16), (13, .06, .06), w)
    for i in range(80):
        p.box((-5 + i * .165, Y, .57), (.045, .045, .80), w)
    for x in (-2.2, .15, 2.55, 4.9):
        p.box((x, Y, 1.7), (.16, .16, 3.4), w)
    p.obj("porch", None, .006); lt = Mesh(); X, YY = 13.5, 34.0; lt.lathe([(1.7, 0), (1.15, 7.4)], w, 26, Matrix.Translation((X, YY, -2.6))); lt.lathe([(1.45, 2.4), (1.33, 4.0)], flat("lhred", (.46, .02, .02), .5), 26, Matrix.Translation((X, YY, -2.6))); lt.lathe([(1.55, 7.4), (1.55, 7.7), (.9, 7.7), (.9, 9.0), (1.1, 9.0), (.001, 10.1)], flat("lhred", (.46, .02, .02), .5), 26, Matrix.Translation((X, YY, -2.6))); lt.lathe([(.93, 7.8), (.93, 8.9)], glow("lhlight", (1, .82, .5), 12), 20, Matrix.Translation((X, YY, -2.6))); lt.ball((X, YY, -4.4), (7, 4, 2.3), city.stone("rock", (.09, .075, .07), .6, .9), 20, 12); lt.obj("lighthouse")
    b = Mesh(); b.loft([[(a, c * .5, -.5 + d) for a, c, d in ((-1.9, 0, .35), (0, 1, .25), (1.7, 0, .45), (0, -1, .25))], [(a * .8, c * .35, -1.0 + d) for a, c, d in ((-1.9, 0, .35), (0, 1, .25), (1.7, 0, .45), (0, -1, .25))]][::-1], w); b.add([(.05, 0, .1), (1.6, 0, .1), (.05, 0, 5.0)], [(0, 1, 2)], w); b.add([(-.05, 0, .1), (-1.4, 0, .1), (-.05, 0, 4.2)], [(0, 1, 2)], w); b.cyl((0, 0, -.3), (0, 0, 5.2), .05, w); s = b.obj("sail"); animate(s, [(5.4 + f / 60 * .16, 52, -2.9 + .10 * math.sin(f / 60 * 1.3)) for f in range(n)], [Quaternion((0, 1, 0), .05 * math.sin(f / 60 * 1.1)) for f in range(n)])


def window(x=WX, w=1.36, z0=.42, z1=2.62):
    """tall white-barred window with velvet curtains"""
    wd = city.wood("windowwood", (.10, .042, .018), 1.0, .30); f = Mesh(); y = WALL
    for s in (-1, 1):
        f.box((x + s * w / 2, y - .01, (z0 + z1) / 2), (.10, .18, z1 - z0 + .1), wd)
    for z in (z0, z1):
        f.box((x, y - .01, z), (w + .10, .18, .10), wd)
    f.box((x, y - .06, z0 - .07), (w + .30, .30, .05), wd)
    for i in (1, 2):
        f.box((x - w / 2 + i * w / 3, y + .02, (z0 + z1) / 2), (.030, .04, z1 - z0), wd)
    for i in (1, 2, 3):
        f.box((x, y + .02, z0 + i * (z1 - z0) / 4), (w, .04, .030), wd)
    f.obj("window", None, .006); vel = material("velvet", None, Base_Color=(.24, .010, .014, 1), Roughness=.85, Sheen_Weight=.8, Sheen_Tint=(1, .35, .3, 1)); g = gold("rodgold", (1, .6, .2), .3)
    for s in (-1, 1):
        c = Mesh(); r = []
        for j in range(25):
            v = j / 24; z = lerp(.05, z1 + .20, v); tie = math.exp(-((z - 1.15) / .32) ** 2); a, b = x + s * (w / 2 + .30), x + s * (w / 2 - .20 + .28 * tie + .06 * (1 - v)); r.append([(lerp(a, b, i / 26), y - .20 + .040 * math.sin(i * 1.45) * (1 - .5 * tie), z) for i in range(27)])
        c.loft(r, vel, False, False); c.obj("curtain"); t = Mesh(); t.cyl((x + s * (w / 2 + .31), y - .26, 1.16), (x + s * (w / 2 + .06), y - .26, 1.12), .018, g, 10); t.obj("tie")
    rd = Mesh(); rd.cyl((x - w / 2 - .42, y - .20, z1 + .24), (x + w / 2 + .42, y - .20, z1 + .24), .022, g, 14)
    for s in (-1, 1):
        rd.ball((x + s * (w / 2 + .45), y - .20, z1 + .24), (.045,) * 3, g)
    rd.obj("rod")


def rug():
    def build(n, bs):
        P = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"]); x, y = P.outputs[0], P.outputs[1]; d = n.math("MINIMUM", n.math("MINIMUM", x, n.math("SUBTRACT", 1.0, x)), n.math("MULTIPLY", n.math("MINIMUM", y, n.math("SUBTRACT", 1.0, y)), .8))
        v = n("ShaderNodeTexVoronoi", Vector=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", x, 18), Y=n.math("MULTIPLY", y, 14)).outputs[0], Scale=1.0, Randomness=0.0); v.distance = "MANHATTAN"; w = n("ShaderNodeTexMagic", Vector=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", x, 9), Y=n.math("MULTIPLY", y, 7)).outputs[0], Scale=3.0)
        c = n.mix(n.ramp(v.outputs[0], [(.32, 1), (.42, 0)]), (.20, .010, .012, 1), (.40, .20, .055, 1)); c = n.mix(n.math("MULTIPLY", n.ramp(w.outputs[1], [(.55, 0), (.65, 1)]), .5), c, (.018, .024, .070, 1))
        b = n.mix(n.ramp(v.outputs[0], [(.25, 1), (.35, 0)]), (.020, .022, .055, 1), (.46, .27, .09, 1)); c = n.mix(n.math("LESS_THAN", d, .115), c, b)
        for a in (.022, .115, .135):
            c = n.mix(n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", d, a)), .006), c, (.50, .32, .12, 1))
        n.put(bs, "Base Color", c); n.put(bs, "Roughness", .95); n.put(bs, "Sheen Weight", .4); f = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=170); n.put(bs, "Normal", n("ShaderNodeBump", Height=f, Strength=.5, Distance=.005).outputs[0])
    q = Mesh(); q.box((0, -.35, .012), (3.3, 2.5, .024), material("rug", build)); q.obj("rug", None, .006)


def crystal():
    """cut glass: clear in the middle, bright where it turns away"""
    def build(n, bs):
        f = n("ShaderNodeLayerWeight", Blend=.45).outputs[1]; n.put(bs, "Base Color", (.16, .13, .11, 1)); n.put(bs, "Roughness", .04); n.put(bs, "Specular IOR Level", 1.0); n.put(bs, "Alpha", n.math("ADD", .06, n.math("MULTIPLY", n.math("POWER", f, 2.2), .85))); n.put(bs, "Emission Color", (1.0, .70, .42, 1)); n.put(bs, "Emission Strength", n.math("MULTIPLY", n.math("POWER", f, 3.0), .55))
    m = material("crystal", build); m.surface_render_method = "BLENDED"; return m


def decanter(at):
    gl = crystal(); wh = material("whisky", None, Base_Color=(.32, .062, .003, 1), Roughness=.05, Alpha=.90, Emission_Color=(.90, .19, .008, 1), Emission_Strength=.30); r = empty("decanter", None, at); q = Mesh(); q.lathe([(.001, .008), (.062, .008), (.066, .02), (.066, .105), (.050, .128), (.020, .150), (.018, .190), (.026, .196)], gl, 8); q.obj("glass", r); w = Mesh(); w.lathe([(.001, .014), (.058, .014), (.060, .085), (.001, .085)], wh, 8); w.obj("whisky", r); s = Mesh(); s.ball((0, 0, .228), (.030, .030, .034), gl, 8, 6); s.cyl((0, 0, .185), (0, 0, .21), .013, gl); s.obj("stopper", r); return r


def tumbler(parent=None, ice=True):
    gl = crystal(); wh = material("whisky", None, Base_Color=(.32, .062, .003, 1), Roughness=.05, Alpha=.90, Emission_Color=(.90, .19, .008, 1), Emission_Strength=.30); r = empty("tumbler", parent); q = Mesh(); q.lathe([(.001, .0), (.036, .0), (.040, .010), (.043, .092), (.040, .092), (.037, .012), (.001, .011)], gl, 12); q.obj("glass", r); w = Mesh(); w.lathe([(.001, .013), (.0365, .013), (.0385, .050), (.001, .050)], wh, 12); w.obj("whisky", r)
    if ice:
        i = Mesh(); i.box((.008, .004, .048), (.028, .028, .028), material("ice", None, Base_Color=(.8, .85, .9, 1), Roughness=.1, Alpha=.5), Matrix.Rotation(.3, 4, "X")); i.obj("ice", r, .004)
    return r


def cigar(parent=None):
    """points along -y, the ember at the far end, the mouth end at the origin"""
    r = empty("cigar", parent); q = Mesh(); q.cyl((0, 0, 0), (0, -.118, 0), .0105, city.stone("tobacco", (.15, .062, .026), 8, .6), 16, .0115); q.cyl((0, -.030, 0), (0, -.044, 0), .0118, gold("cband"), 16); q.cyl((0, -.118, 0), (0, -.128, 0), .0112, flat("ash", (.35, .33, .32), .95), 16); q.obj("cigar", r); e = Mesh(); e.cyl((0, -.1275, 0), (0, -.1295, 0), .0098, glow("cember", (1, .20, .03), 16), 14); e.obj("ember", r); return r


def cane(at, lean=(0, 0, 0)):
    """black stick with a golden lion's head"""
    r = empty("cane", None, at, lean); q = Mesh(); q.cyl((0, 0, 0), (0, 0, .84), .011, flat("canewood", (.012, .009, .008), .2, 0, Coat_Weight=.8), 16, .014); q.cyl((0, 0, 0), (0, 0, .045), .0135, gold("canegold"), 16); q.cyl((0, 0, .80), (0, 0, .845), .0165, gold("canegold"), 16); q.obj("stick", r); l = lion(.0, r); 
    for c in list(l.children):
        bpy.data.objects.remove(c)
    k = Mesh(); g = gold("canegold"); k.ball((0, 0, .885), (.032, .036, .036), g); k.ball((0, -.034, .878), (.018, .018, .015), g)
    for i in range(12):
        a = 2 * math.pi * i / 12; k.ball((.034 * math.cos(a), -.004, .885 + .036 * math.sin(a)), (.013, .016, .013), g, 10, 8)
    k.obj("knob", r); return r


def chandelier(at=(.05, .55, 2.42)):
    """gold arms, candle bulbs and strings of crystal"""
    r = empty("chandelier", None, at); g = gold("chgold", (1.0, .60, .20), .25); q = Mesh(); q.lathe([(.001, -.20), (.035, -.18), (.055, -.13), (.025, -.08), (.030, .02), (.075, .06), (.030, .11), (.018, .26), (.045, .30), (.012, .34), (.010, .64), (.06, .66), (.06, .68), (.001, .68)], g, 24); e = Mesh(); f = Mesh(); cr = material("chcrystal", None, Base_Color=(.90, .84, .74, 1), Roughness=.05, Specular_IOR_Level=1.0, Emission_Color=(1, .66, .34, 1), Emission_Strength=.30)
    for i in range(8):
        a = 2 * math.pi * i / 8 + .2; c, s = math.cos(a), math.sin(a); R = .37; q.pipe([(c * .04, s * .04, .03), (c * .14, s * .14, -.07), (c * .26, s * .26, -.06), (c * R, s * R, .03)], .009, g, 8); q.lathe([(.012, 0), (.040, .012), (.042, .02), (.012, .02)], g, 14, Matrix.Translation((c * R, s * R, .03))); q.cyl((c * R, s * R, .05), (c * R, s * R, .13), .011, flat("wax", (.80, .72, .58), .5), 10); f.lathe([(.001, .13), (.010, .147), (.006, .170), (.0005, .188)], glow("chflame", (1, .58, .22), 26), 10, Matrix.Translation((c * R, s * R, 0)))
        for k in range(5):
            e.ball((c * R, s * R, .012 - k * .021), (.0085, .0085, .010), cr, 6, 4)
        b = a + math.pi / 8
        for k in range(9):
            u = k / 8; x0, y0 = c * .10, s * .10; x1, y1 = math.cos(b) * R * .92, math.sin(b) * R * .92; e.ball((lerp(x0, x1, u), lerp(y0, y1, u), lerp(.24, .0, u) - .10 * 4 * u * (1 - u) * .8), (.0075,) * 3, cr, 6, 4)
    q.obj("arms", r); e.obj("crystals", r); o = f.obj("flames", r); o.visible_shadow = False; light("POINT", (at[0], at[1], at[2] + .10), 13, (1, .62, .30), .34, name="chandelier"); return r


def room(n, k=1.0, evening=.6):
    """everything round the armchair; returns the flicker of the fire"""
    wd = city.wood("panelwood", (.062, .022, .011), .8, .30); q = Mesh(); H = 3.1; w = 1.36; x0, x1 = WX - w / 2, WX + w / 2
    panel_wall(q, -4, FX - .48, WALL, 0, H, wd); panel_wall(q, FX + .48, x0, WALL, 0, H, wd); q.box((FX, WALL + .05, 1.98), (.98, .10, 2.26), wd); panel_wall(q, x1, 4, WALL, 0, H, wd); q.box((WX, WALL + .05, .19), (w, .1, .40), wd); q.box((WX, WALL + .05, 2.9), (w, .1, .5), wd); q.obj("wall", None, .005)
    f = Mesh(); fl = city.wood("parquet", (.13, .055, .024), .7, .26)
    for i in range(44):
        f.box((-4 + i * .19, -1.2, -.02), (.186, 7.4, .04), fl)
    f.obj("floor", None, .002); c = Mesh(); c.box((0, -.8, H + .05), (8.4, 6.6, .1), flat("ceiling", (.045, .024, .014), .9)); 
    for i in range(5):
        c.box((-3.2 + i * 1.6, -.8, H - .06), (.16, 6.4, .16), wd)
    c.obj("ceiling"); s = Mesh(); s.box((-4.05, -.8, 1.5), (.1, 6.6, 3.2), wd); s.box((4.05, -.8, 1.5), (.1, 6.6, 3.2), wd); s.obj("sides"); rug(); window(); sea(n); fk = fireplace(n)
    books(-3.55, -2.35, .30, 7, WALL - .02, wd, 1.0); books(2.62, 3.6, .30, 7, WALL - .02, wd, 7.0)
    for x, y, k, r in ((.80, 1.62, 1.0, -.12), (-1.95, .95, 1.15, .55)):            # two golden lions on black plinths
        l = lion(k); l.location = (x, y, .47 + .07 * k); l.rotation_euler = (0, 0, r); pl = Mesh(); c = city.stone("blackmarble", (.022, .020, .022), 1.4, .05, rough=(.10, .25)); pl.box((0, .03 * k, .235), (.40 * k, .54 * k, .47), c); pl.box((0, .03 * k, .03), (.48 * k, .62 * k, .06), c); pl.box((0, .03 * k, .45), (.46 * k, .60 * k, .04), c); o = pl.obj("plinth", None, .010, 2); o.location = (x, y, 0); o.rotation_euler = (0, 0, r); light("SPOT", (x - .35, y - .95, 2.3), 13 * k, (1, .74, .44), .05, look=(x, y, .85), spot=34, blend=.8, name="lionlight")
    t = Mesh(); fr = gold("framegold", (.95, .55, .17), .34); y = WALL - .03
    for a, b, cc, d in ((0, .47, 1.12, .09), (0, -.47, 1.12, .09), (.52, 0, .09, 1.03), (-.52, 0, .09, 1.03)):
        t.box((FX + a, y - .02, 1.98 + b), (cc, .06, d), fr)
    t.obj("frame", None, .02, 3); pc = Mesh(); pc.add([(FX - .47, y - .012, 1.53), (FX + .47, y - .012, 1.53), (FX + .47, y - .012, 2.43), (FX - .47, y - .012, 2.43)], [(0, 1, 2, 3)], painting()); pc.obj("picture")
    mn = Mesh(); 
    for sx in (-.46, .46):                                                       # candles and a clock on the mantel
        mn.lathe([(.045, 0), (.02, .02), (.014, .09), (.030, .11)], gold("candlegold"), 18, Matrix.Translation((FX + sx, WALL - .22, 1.20))); mn.cyl((FX + sx, WALL - .22, 1.31), (FX + sx, WALL - .22, 1.45), .013, flat("wax", (.80, .72, .58), .5), 14)
    mn.obj("candles"); 
    for sx in (-.46, .46):
        cf = Mesh(); cf.lathe([(.001, 0), (.008, .012), (.004, .032), (.0005, .042)], glow("candleflame", (1, .56, .16), 22), 12); o = cf.obj("cflame"); o.visible_shadow = False; animate(o, [(FX + sx, WALL - .22, 1.455)] * n, None, [(1, 1, 1 + .12 * math.sin(i / 60 * 11 + sx * 9)) for i in range(n)])
        light("POINT", (FX + sx, WALL - .26, 1.50), 1.6, (1, .55, .2), .03, name="candle")
    armchair(); tb = Mesh(); X, Y = -.86, -.12; tb.lathe([(.001, .56), (.25, .56), (.255, .575), (.25, .59), (.001, .59)], city.wood("tablew", (.11, .042, .018), 1.2, .22), 40, Matrix.Translation((X, Y, 0))); tb.lathe([(.16, 0), (.15, .03), (.03, .06), (.025, .30), (.045, .36), (.022, .45), (.06, .56)], wd, 24, Matrix.Translation((X, Y, 0))); tb.obj("sidetable"); dc = decanter((X - .07, Y + .08, .59)); a = Mesh(); a.lathe([(.001, .006), (.05, .006), (.062, .030), (.055, .030), (.045, .012), (.001, .012)], gold("ashtray"), 26, Matrix.Translation((X + .02, Y - .13, .59))); a.obj("ashtray")
    lp = Mesh(); LX, LY = .98, .62; lp.lathe([(.15, 0), (.14, .025), (.018, .05), (.014, 1.46)], gold("lampgold"), 24, Matrix.Translation((LX, LY, 0))); lp.obj("lampfoot"); sh = Mesh(); sh.lathe([(.235, 1.38), (.150, 1.68)], material("shade", None, Base_Color=(.20, .105, .045, 1), Emission_Color=(1, .44, .12, 1), Emission_Strength=.75, Roughness=.9), 36, Matrix.Translation((LX, LY, 0))); o = sh.obj("shade"); o.visible_shadow = False
    light("POINT", (LX, LY, 1.52), 9, (1, .60, .28), .10, name="lamp"); light("SPOT", (LX, LY, 1.50), 40, (1, .60, .28), .09, look=(LX, LY - .01, 0), spot=78, blend=.6, name="lampcone")
    city.sky((.014, .030, .075), (.070, .080, .135), (.46, .17, .060), .75, .62, sun=((.62, 1, .055), (1.0, .50, .16), 1.0)); light("SUN", (0, 0, 5), .8 * evening / .6, (1.0, .48, .18), .02, look=Vector((0, 0, 5)) - Vector((.62, 1.0, .22)) * 3, name="sunset")
    chandelier(); armchair(math.pi + .75, (1.95, -1.25, 0), leather("greenleather", (.012, .030, .022)))
    for x in (-2.95, 3.11):                                                    # a small brass lamp on each bookcase
        b = Mesh(); b.cyl((x, WALL - .30, 2.62), (x, WALL - .48, 2.72), .010, gold("candlegold"), 8); b.cyl((x - .16, WALL - .48, 2.71), (x + .16, WALL - .48, 2.71), .028, gold("candlegold"), 14); b.obj("booklamp"); light("SPOT", (x, WALL - .50, 2.68), 26, (1, .62, .30), .05, look=(x, WALL - .10, 1.2), spot=95, blend=.8, name="booklight")
    light("SPOT", (FX, WALL - .55, 2.75), 16, (1, .70, .42), .05, look=(FX, WALL, 1.95), spot=60, blend=.7, name="picturelight")
    flag(n, 1.62, 4.35, 2.02, .82); return fk
