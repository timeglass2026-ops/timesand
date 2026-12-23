"""The house style: inked figures with a smooth cream egg head, black tailoring, amber edge light, near-black rooms.
Egg(...) is a figure (a dressed Human whose head is drawn from scratch), ink() gives any object its contour line."""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

from . import human as H
from . import mat as M
from .kit import R, ball, box, empty, lathe, link, obj, tube

CREAM = "#e6cfa9"
LINE = 0.0042


# ------------------------------------------------------------------ the contour line
def _ink_mat():
    """black, seen only from inside the blown-up shell, and only by the camera"""
    if "ink" in bpy.data.materials:
        return bpy.data.materials["ink"]
    m = bpy.data.materials.new("ink"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    ge, lp, inv, mu, tr, em, mx, out = (N.new("ShaderNode" + x) for x in ("NewGeometry", "LightPath", "Math", "Math", "BsdfTransparent", "Emission", "MixShader", "OutputMaterial"))
    em.inputs[0].default_value = (0.0025, 0.0015, 0.001, 1)
    inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(ge.outputs["Backfacing"], inv.inputs[1])
    mu.operation = "MULTIPLY"; L.new(inv.outputs[0], mu.inputs[0]); L.new(lp.outputs["Is Camera Ray"], mu.inputs[1])
    L.new(mu.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return m


def ink(o, w=LINE):
    """a contour round the object (an outward shell with its normals turned in)"""
    o.data.materials.append(_ink_mat())
    s = o.modifiers.new("ink", "SOLIDIFY")
    s.thickness, s.offset, s.use_flip_normals, s.use_rim = w, 1.0, True, False
    s.material_offset = len(o.data.materials) - 1
    s.use_quality_normals = True
    return o


# ------------------------------------------------------------------ cloth
def _dark(path, lift=0.55, tie="#0b0a0c"):
    """the suit photo as black tailoring: the cloth goes to black, the shirt stays warm white, the tie loses its pattern"""
    import cv2
    out = os.path.join(M.TMP, "black_%s.png" % os.path.basename(path).split(".")[0])
    im = cv2.imread(path)
    c = im.astype(np.float32) / 255
    g = cv2.GaussianBlur(c.max(2), (0, 0), 1.2)
    w = np.clip((g - 0.52) / 0.2, 0, 1)[..., None]
    cloth = np.clip(c.mean(2, keepdims=True) * lift, 0, 1) * np.array([0.92, 0.95, 1.0], np.float32) * 0.16
    shirt = np.clip(c.mean(2, keepdims=True) * 1.05, 0, 1) * np.array([0.80, 0.91, 1.0], np.float32)
    if "male_elegantsuit01" in path and "female" not in path:         # the tie: plain black satin with a soft fold
        k = im.shape[0] / 900.0
        tie = np.zeros(g.shape, np.uint8)
        cv2.fillPoly(tie, [np.array([(341, 73), (372, 72), (375, 98), (345, 143), (324, 168), (321, 152), (338, 100)], np.float32).__mul__(k).astype(np.int32)], 1)
        cloth = np.where(tie[..., None] > 0, np.array([0.050, 0.046, 0.046], np.float32), cloth); w = np.where(tie[..., None] > 0, 0, w)
    cv2.imwrite(out, np.clip((cloth * (1 - w) + shirt * w) * 255, 0, 255).astype(np.uint8))
    return out


def stripe_uv(h, o):
    """a second uv whose x runs across the cloth, so the pinstripes always follow the body, the legs and the sleeves"""
    me = o.data; uv = me.uv_layers[0].data; st = me.uv_layers.new(name="stripe").data
    co = [v.co for v in me.vertices]
    ax = {s: (h.rest["lowerarm01." + s].translation - h.rest["upperarm01." + s].translation).normalized() for s in "LR"}
    x0 = abs(h.rest["upperarm01.L"].translation.x) * 1.02
    for f in me.polygons:
        i = list(f.loop_indices); vs = [me.loops[k].vertex_index for k in i]
        c = f.center; sd = "L" if c.x > 0 else "R"; v = c - h.rest["upperarm01." + sd].translation; pr = v.dot(ax[sd])
        arm = pr > 0.02 and (v - ax[sd] * pr).length < 0.115 and abs(c.x) > x0 * 0.98
        d = ax["L" if c.x > 0 else "R"] if arm else Vector((0, 0, -1))
        gu = gv = 0.0
        for a in range(len(i)):
            b = (a + 1) % len(i); l = (co[vs[b]] - co[vs[a]]).dot(d)
            gu += (uv[i[b]].uv.x - uv[i[a]].uv.x) * l; gv += (uv[i[b]].uv.y - uv[i[a]].uv.y) * l
        u0 = uv[i[0]].uv
        shirt = 0.345 < u0.x < 0.49 and u0.y > 0.812
        for k in i:
            q = uv[k].uv
            st[k].uv = (0.51 / 46, 0) if shirt else ((q.x, q.y) if abs(gv) >= abs(gu) else (q.y, q.x))


def pinstripe(name, file, stripe="#6b5a47", n=46.0, width=0.05, rough=0.62):
    m, N, L, b = M._new(name)
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(_dark(os.path.join(H.DATA, "textures", file)), check_existing=True)
    uv, sx, mu, fr, lt = (N.new("ShaderNode" + x) for x in ("UVMap", "SeparateXYZ", "Math", "Math", "Math"))
    uv.uv_map = "stripe"
    bw, dk, an, mx = N.new("ShaderNodeRGBToBW"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeMix")
    mu.operation, fr.operation, lt.operation, dk.operation, an.operation = "MULTIPLY", "FRACT", "LESS_THAN", "LESS_THAN", "MULTIPLY"
    mu.inputs[1].default_value = n; lt.inputs[1].default_value = width; dk.inputs[1].default_value = 0.10
    L.new(uv.outputs[0], sx.inputs[0]); L.new(sx.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], fr.inputs[0]); L.new(fr.outputs[0], lt.inputs[0])
    L.new(t.outputs["Color"], bw.inputs[0]); L.new(bw.outputs[0], dk.inputs[0]); L.new(lt.outputs[0], an.inputs[0]); L.new(dk.outputs[0], an.inputs[1])
    mx.data_type = "RGBA"; L.new(an.outputs[0], mx.inputs[0]); L.new(t.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (*M.srgb(stripe), 1)
    L.new(mx.outputs[2], b.inputs["Base Color"]); M.setp(b, rough=rough, spec=0.25)
    return m


def strands(name, stops, k=60.0):
    """hair drawn in strokes: colour by uv.y (0 root line .. 1 tip), fine strands along it"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, b = M._new(name)
    uv, sx, mp, no, ad, r = (N.new("ShaderNode" + x) for x in ("UVMap", "SeparateXYZ", "Mapping", "TexNoise", "Math", "ValToRGB"))
    mp.inputs["Scale"].default_value = (k, 1.6, 1); no.inputs["Scale"].default_value = 1.0; no.inputs["Detail"].default_value = 2
    L.new(uv.outputs[0], sx.inputs[0]); L.new(uv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], no.inputs["Vector"])
    ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.9; L.new(no.outputs[0], ad.inputs[0])
    s2 = N.new("ShaderNodeMath"); s2.operation = "SUBTRACT"; s2.inputs[1].default_value = 0.45; L.new(sx.outputs[1], s2.inputs[0]); L.new(s2.outputs[0], ad.inputs[2])
    e = r.color_ramp.elements
    for i, (p, c) in enumerate(stops):
        x = e[i] if i < 2 else e.new(p)
        x.position, x.color = p, (*M.srgb(c), 1)
    L.new(ad.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Base Color"])
    bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.6; bu.inputs["Distance"].default_value = 0.004
    L.new(no.outputs[0], bu.inputs["Height"]); L.new(bu.outputs[0], b.inputs["Normal"]); M.setp(b, rough=0.6)
    return m


# ------------------------------------------------------------------ the figure
class Egg(H.Human):
    """a dressed figure with the drawn head. Face parts live in head space: P(az, el, off) is a point on the egg
    (degrees; az + = its left, el + = up)."""

    def __init__(self, name, r=0.166, skin=CREAM, suit=True, line=LINE, **kw):
        a = dict(sex="male", age="old", height=1.70, head=1.0, outfit="male_elegantsuit01", shoes="shoes02", weight="maxweight")
        a.update(kw)
        super().__init__(name, **a)
        for k in ("eyes", "eyebrows", "eyelashes", "hair"):
            if k in self.parts:
                bpy.data.objects.remove(self.parts.pop(k))
        self.r, self.line = r * self.rig_scale(), line
        sk = self.skin = M.plain("skin_" + skin, skin, 0.55, sss=0.0)
        b = self.parts["body"]
        reg = H.load("base")[1]["regions"]
        q = self.world(self.p); zc = q[reg == 0][:, 2].min()
        neck = zc + 0.03
        self.trim("body", lambda c: c.z < neck or abs(c.x) > 0.25)
        b.data.materials.clear(); b.data.materials.append(sk)
        if suit and "outfit" in self.parts:
            o = self.parts["outfit"]; m = H.load("proxies/outfit_" + a["outfit"])[0]["material"]
            stripe_uv(self, o)
            o.data.materials.clear(); o.data.materials.append(pinstripe("cloth_" + name, m["diffuse"]))
        if "shoes" in self.parts:
            self.parts["shoes"].data.materials.clear(); self.parts["shoes"].data.materials.append(M.plain("shoe", "#0d0b0b", 0.18, coat=0.8))
        for o in self.parts.values():
            for md in [x for x in o.modifiers if x.type == "SUBSURF"]:
                md.levels = 0
            ink(o, line)
        for s in "LR":
            self.rig.pose.bones["wrist." + s].scale = (1.18,) * 3
        hb = self.rig.data.bones["head"].head_local
        self.c = Vector((0, hb.y - 0.10 * self.r, zc + 1.02 * self.r))
        self.face_ob = {}
        self._egg()

    def rig_scale(self):
        return 1.0

    def P(self, az, el, off=0.0):
        a, e = R(az), R(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        low = max(0.0, -d.z)
        k = Vector((1.0 - 0.10 * low ** 1.5, 0.96 - 0.06 * low, 1.13))
        return self.c + Vector((d.x * k.x, d.y * k.y, d.z * k.z)) * (self.r + off)

    def on(self, o, key=None, line=None):
        """hang a part on the head, with its contour"""
        if line != 0:
            ink(o, line or self.line * 0.8)
        self.head_attach(o)
        if key:
            self.face_ob[key] = o
        return o

    def patch(self, name, f, mat, nu=48, nv=14, line=None, key=None, sub=1):
        """a sheet on the head: f(u, v) -> point, u -1..1, v 0..1; uv = (u, v)"""
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv")
        g = [[bm.verts.new(f(2 * i / nu - 1, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu):
                fa = bm.faces.new((g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]))
                for l, (a, b) in zip(fa.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                    l[uv].uv = (a / nu, b / nv)
        return self.on(obj(self.name + "_" + name, bm, mat, smooth=True, sub=sub), key, line)

    def _egg(self):
        bm = bmesh.new(); n, m = 64, 40; g = []
        for j in range(m + 1):
            g.append([bm.verts.new(self.P(360 * i / n, -89.9 + 179.8 * j / m)) for i in range(n)])
        for a, b in zip(g, g[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.on(obj(self.name + "_egg", bm, self.skin, smooth=True), "egg", self.line)

    def nose(self, w=0.20, z=0.0):
        r = self.r
        o = ball(self.name + "_nose", 1.0, self.P(0, z, 0.02 * r), self.skin, (w * r, w * r * 0.85, w * r * 0.72))
        return self.on(o, "nose", self.line / (w * r))

    def cap(self, col="#0e0c0c", el=23):
        """a big soft newsboy cap: eight panels, a button, a stiff peak pulled low"""
        r, n = self.r, 64
        m = M.plain("cap" + col, col, 0.9, 0.3, 160, 0.22, spec=0.2)
        c = self.c + Vector((0, 0.02 * r, r * 1.13 * math.sin(R(el))))
        prof = [(1.00, -0.06), (1.04, 0.02), (1.17, 0.16), (1.23, 0.32), (1.14, 0.50), (0.88, 0.66), (0.52, 0.76), (0.14, 0.805), (0.01, 0.81)]
        rad = math.cos(R(el)) * r * 1.03
        bm = bmesh.new(); g = []; seams = [[] for _ in range(8)]
        for k, (q, z) in enumerate(prof):
            row = []
            for i in range(n):
                a = 2 * math.pi * i / n + math.pi / 8
                fr, side = max(0.0, -math.sin(a)), abs(math.cos(a))
                pinch = 1 - 0.020 * math.cos(4 * (a - math.pi / 8)) ** 12 * (z > 0.05)
                x = math.cos(a) * rad * q * pinch
                y = math.sin(a) * rad * q * pinch * (1.0 + 0.10 * fr * min(1, max(z, 0) * 5))
                zz = max(-0.06, z * (1 - 0.30 * fr * min(1, q)) + (0.05 * max(0, math.sin(a)) if z > 0.05 else 0)) * r
                row.append(bm.verts.new(c + Vector((x, y, zz))))
                if i % 8 == 0:
                    seams[i // 8].append(row[-1].co * 1.0)
            g.append(row)
        for a, b in zip(g, g[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.on(obj(self.name + "_cap", bm, m, smooth=True, sub=1), "cap", self.line)
        se = M.plain("seam", "#3b2a1c", 0.8)
        for s in seams:
            self.head_attach(tube(self.name + "_seam", [p + (p - c) * 0.004 for p in s[2:]], 0.0011 * r / 0.15, se))
        self.on(ball(self.name + "_btn", 1.0, c + Vector((0, 0, 0.82 * r)), m, (0.10 * r, 0.10 * r, 0.045 * r)), "btn", self.line / (0.1 * r))

        def peak(u, v):
            t = u * 1.12
            q = rad * (1.03 + 0.42 * v * (1 - 0.45 * abs(u) ** 2.4))
            return c + Vector((math.sin(t) * q * (1 - 0.06 * v), -math.cos(t) * q * 1.02, r * (0.035 - 0.27 * v ** 1.25 + 0.035 * math.cos(t) * (1 - v))))
        pk = self.patch("peak", peak, m, 32, 6, line=self.line, key="peak")
        so = pk.modifiers.new("th", "SOLIDIFY"); so.thickness = 0.05 * r; so.offset = 0
        pk.modifiers.move(len(pk.modifiers) - 1, 0)

    def shades(self, el=13):
        """wraparound black glasses with two slanted window reflections"""
        r = self.r
        m = M.plain("lens", "#050405", 0.06, coat=1.0, spec=0.6)

        def edge(u):
            x = abs(u)
            top = el + 13 - 5 * x ** 2
            lens = math.sin(math.pi * min(1, max(0, (x - 0.045) / 0.86))) ** 0.55 if 0.045 < x < 0.905 else 0
            return top, el + 6 - 24.5 * lens - 2 * x

        def f(u, v):
            t, b = edge(u)
            return self.P(74 * u, t + (b - t) * v, r * (0.105 - 0.05 * abs(u) ** 3))
        g = self.patch("shades", f, m, 72, 10, line=self.line, key="shades")
        gl = M.glow("glint", "#d9b48a", 0.55)
        for s, (a0, w) in ((-1, (-44, 13)), (1, (32, 13)), (1, (50, 4))):
            def q(u, v, a0=a0, w=w):
                e = el + 8 - 12 * v
                return self.P(a0 + w * u * 0.5 + (0.5 - v) * 15, e, r * 0.115)
            self.patch("glint", q, gl, 4, 4, line=0)
        return g

    def beard(self, stops=((0.0, "#0b0908"), (0.05, "#1a1512"), (0.13, "#a59c90"), (0.28, "#fff6e8")), width=80, chin=1.0):
        """a trimmed beard: black at its edge, white where it is long; and the moustache"""
        r = self.r
        m = strands("beard_" + self.name, stops, 70)

        def edge(u):
            x = abs(u)
            top = -40 + 14 * min(1, x / 0.42) ** 2.0 if x < 0.42 else -26 + 34 * ((x - 0.42) / 0.58) ** 1.7
            bot = -86 + 62 * max(0, (x - 0.25) / 0.75) ** 1.6
            return top, min(bot, top - 1.5)

        def f(u, v):
            t, b = edge(u); x = abs(u)
            th = math.sin(math.pi * min(1, v * 1.05 + 0.02)) ** 0.6
            p = self.P(width * u, t + (b - t) * v, r * (0.012 + (0.13 - 0.07 * x) * th))
            tip = max(0, 1 - (x / 0.6) ** 2) * th * chin
            p.z -= 0.10 * r * tip; p.y -= 0.12 * r * tip
            jag = noise.noise((u * 26, v * 2.0, 0.3)) * 0.03 * r * th
            return p + Vector((0, -jag, jag * 0.6 - (0.02 * r * noise.noise((u * 60, 0, 1)) * (v > 0.8))))
        self.patch("beard", f, m, 96, 20, key="beard")
        mm = strands("stache_" + self.name, ((0.0, "#070505"), (0.5, "#15100d"), (0.9, "#2a211c")), 50)
        for s in (-1, 1):
            def g(u, v, s=s):
                t = (u + 1) / 2                                  # 0 under the nose .. 1 the tip
                a = s * (1.0 + 37 * t); e = -15.5 - 1.5 * math.sin(t * math.pi) - 17 * t ** 2.2
                w = 7.5 * (1 - t) ** 0.55 * (0.62 + 0.55 * math.sin(min(1, t * 2.2) * math.pi / 2)) + 0.5
                return self.P(a, e + w * (0.5 - v), r * (0.03 + 0.085 * math.sin(math.pi * v) * (1 - 0.6 * t)))
            self.patch("stache", g, mm, 26, 8, key="stache%d" % s)

    def mouth(self, el=-30, w=13):
        """a drawn mouth: say(open, smile) moves it"""
        r = self.r; self.mouth_el, self.mouth_w = el, w
        o = ball(self.name + "_mouth", 1.0, self.P(0, el, 0.012 * r), M.plain("mouthin", "#1c0705", 0.5), (w / 57 * r, 0.05 * r, 0.012 * r), seg=24)
        o.rotation_euler.x = R(-el * 0.9)
        self.on(o, "mouth", 0)

    def watch(self, side="L"):
        """gold watch, white cuff and its dark link on a wrist"""
        gold = M.plain("gold", "#e0a040", 0.22, 0.1, 30, metal=1.0)
        b = self.rig.data.bones["wrist." + side]; lo = self.rig.data.bones["lowerarm02." + side]
        e = empty(self.name + "_watch"); e.parent = self.rig; e.parent_type = "BONE"; e.parent_bone = lo.name
        rr = 0.036
        for i in range(18):
            a = 2 * math.pi * i / 18
            q = box("lnk", (0.0115, 0.017, 0.0045), (rr * math.cos(a) * 1.05, 0.004, rr * math.sin(a) * 0.84), gold, (0, -math.degrees(a) + 90, 0), 0.0014, e); ink(q, 0.0012)
        d = empty("dial", (0, 0.004, rr * 0.84 + 0.004), parent=e)
        lathe("case", [(0, 0), (0.021, 0), (0.0225, 0.003), (0.0215, 0.0085), (0.0175, 0.0088)], gold, parent=d); lathe("dl", [(0, 0.0078), (0.018, 0.0078)], M.plain("dial", "#f2cf83", 0.3, coat=1), parent=d)
        for i in range(12):
            a = i * math.pi / 6
            box("tick", (0.0013, 0.0036, 0.0008), (0.0145 * math.cos(a), 0.0145 * math.sin(a), 0.0086), M.plain("inkb", "#120a06"), (0, 0, math.degrees(a) - 90), 0, d)
        for a, l in ((60, 0.009), (200, 0.0125)):
            box("hand", (0.0015, l, 0.0008), (0.5 * l * math.cos(R(a)), 0.5 * l * math.sin(R(a)), 0.0092), M.plain("inkb", "#120a06"), (0, 0, a - 90), 0, d)
        return e


def cigar(L=0.115, r=0.0105):
    """along +Y from the mouth end; e['tip'] is the ember"""
    e = empty("cigar")
    o = lathe("cg", [(0, 0), (r * 0.62, 0.002), (r * 0.95, 0.014), (r, L * 0.5), (r * 0.97, L)], M.plain("leaf", "#4a2412", 0.65, 0.35, 60, 0.4), rot=(-90, 0, 0), n=20, parent=e); ink(o, 0.0014)
    ink(lathe("cb", [(r * 1.04, L * 0.30), (r * 1.05, L * 0.42)], M.plain("band", "#b98a35", 0.3, metal=0.8), rot=(-90, 0, 0), n=20, parent=e), 0.001)
    lathe("ash", [(r * 0.98, L), (r * 0.93, L + 0.004), (0, L + 0.005)], M.glow("ember", "#ff3a0c", 9), rot=(-90, 0, 0), n=20, parent=e)
    t = lathe("hot", [(r * 0.55, L + 0.0052), (0, L + 0.0062)], M.glow("ember2", "#ffc27a", 26), rot=(-90, 0, 0), n=9, parent=e)
    e["tip"] = t.name
    return e


def smoke_mat(col="#e9c9ae", k=0.42):
    """a veil: bright only where the sheet is seen edge-on, like real cigar smoke"""
    if "smoke" in bpy.data.materials:
        return bpy.data.materials["smoke"]
    m = bpy.data.materials.new("smoke"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    lw, pw, uv, sx, r, mu, em, tr, ad, out = (N.new("ShaderNode" + x) for x in ("LayerWeight", "Math", "UVMap", "SeparateXYZ", "ValToRGB", "Math", "Emission", "BsdfTransparent", "AddShader", "OutputMaterial"))
    lw.inputs[0].default_value = 0.5; pw.operation = "POWER"; pw.inputs[1].default_value = 2.6; L.new(lw.outputs["Facing"], pw.inputs[0])
    base = N.new("ShaderNodeMath"); base.operation = "ADD"; base.inputs[1].default_value = 0.05; L.new(pw.outputs[0], base.inputs[0])
    L.new(uv.outputs[0], sx.inputs[0]); L.new(sx.outputs[1], r.inputs[0])
    e = r.color_ramp.elements; e[0].position, e[0].color = 0.0, (1, 1, 1, 1); e[1].position, e[1].color = 1.0, (0, 0, 0, 1)
    side = N.new("ShaderNodeValToRGB"); L.new(sx.outputs[0], side.inputs[0]); q = side.color_ramp.elements
    q[0].position, q[0].color = 0.0, (0, 0, 0, 1); q[1].position, q[1].color = 0.12, (1, 1, 1, 1)
    for p_, c_ in ((0.88, 1), (1.0, 0)):
        x = q.new(p_); x.color = (c_, c_, c_, 1)
    mu.operation = "MULTIPLY"; m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m3 = N.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = k
    L.new(base.outputs[0], mu.inputs[0]); L.new(r.outputs[0], mu.inputs[1]); L.new(mu.outputs[0], m2.inputs[0]); L.new(side.outputs[0], m2.inputs[1]); L.new(m2.outputs[0], m3.inputs[0])
    em.inputs[0].default_value = (*M.srgb(col), 1); L.new(m3.outputs[0], em.inputs[1])
    L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    return m


class Smoke:
    """cigar smoke: thin folded veils that rise, curl and open out. s(t, tip) redraws them (a frame handler calls it)"""

    def __init__(self, h=0.75, n=4, width=0.22, seed=1):
        self.h, self.w, self.seed, self.obs = h, width, seed, []
        nu, nv = 44, 110
        for k in range(n):
            bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv")
            g = [[bm.verts.new((0, 0, 0)) for _ in range(nu + 1)] for _ in range(nv + 1)]
            for j in range(nv):
                for i in range(nu):
                    f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
                    for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                        l[uv].uv = (a / nu, b / nv)
            o = obj("smoke", bm, smoke_mat(), smooth=True); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            self.obs.append(o)
        self.nu, self.nv = nu, nv

    def __call__(self, t, tip=(0, 0, 0), side=(1, 0, 0)):
        S = Vector(side); D = S.cross(Vector((0, 0, 1)))
        T = Vector(tip)
        for k, o in enumerate(self.obs):
            q = 7.3 * k + self.seed; co = []
            for j in range(self.nv + 1):
                v = j / self.nv; z = v * self.h; ph = z * 5.2 - t * 0.55
                gr = v ** 0.75
                cx = gr * self.h * (0.30 * noise.noise((ph * 0.55, q, 0.0)) + 0.13 * noise.noise((ph * 1.5, q, 3.0))) + 0.10 * gr * (k - 1) * self.h * v
                cy = gr * self.h * 0.16 * noise.noise((ph * 0.7, q, 9.0))
                a = 2.6 * noise.noise((ph * 0.45, q, 17.0)) * gr * 2 + k * 1.9
                w = 0.004 + self.w * gr * (0.55 + 0.6 * abs(noise.noise((ph * 0.8, q, 5.0))))
                for i in range(self.nu + 1):
                    u = 2 * i / self.nu - 1
                    fold = w * gr * (0.75 * noise.noise((u * 1.6 + q, ph * 0.9, 21.0)) + 0.30 * noise.noise((u * 4.0 + q, ph * 1.8, 31.0)))
                    x = cx + w * u * math.cos(a) - fold * math.sin(a); y = cy + w * u * math.sin(a) + fold * math.cos(a)
                    p = T + S * x + D * y
                    co += (p.x, p.y, p.z + z + 0.35 * w * noise.noise((u * 2.0, ph, q + 40)) * gr)
            o.data.vertices.foreach_set("co", co); o.data.update()


def don(name="grandpa", **kw):
    """Grandpa, after the owner's picture"""
    h = Egg(name, **kw)
    h.rig.scale = (1.14, 1.10, 1.0)
    h.nose(0.165, -7); h.shades(); h.beard(); h.cap(); h.mouth(-29, 11)
    return h
