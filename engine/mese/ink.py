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

CREAM = "#dcb08a"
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


# ------------------------------------------------------------------ drawn light: flat tones with hard edges
def _cel_group():
    """the brush: a shadow tone, a light tone and an amber edge, all with a hard border. The light lives in two shared
    directions (key, rim) that cel_light() sets for the shot, so the drawing never gets grainy or soft"""
    if "cel" in bpy.data.node_groups:
        return bpy.data.node_groups["cel"]
    g = bpy.data.node_groups.new("cel", "ShaderNodeTree"); I = g.interface
    I.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor")
    for n, v in (("Shadow", 0.42), ("Rim", 1.0)):
        I.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat").default_value = v
    I.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N, L = g.nodes, g.links
    gi, go, ge, lw = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5

    def mth(op, a, b=None, c=None):
        m = N.new("ShaderNodeMath"); m.operation = op
        for i, x in enumerate((a, b, c)):
            if x is not None:
                if isinstance(x, (int, float)):
                    m.inputs[i].default_value = x
                else:
                    L.new(x, m.inputs[i])
        return m.outputs[0]

    def dot(name, d):
        v = N.new("ShaderNodeCombineXYZ"); v.name = name
        for i in range(3):
            v.inputs[i].default_value = d[i]
        m = N.new("ShaderNodeVectorMath"); m.operation = "DOT_PRODUCT"; L.new(ge.outputs["Normal"], m.inputs[0]); L.new(v.outputs[0], m.inputs[1]); return m.outputs["Value"]
    def hard(x, e, w=0.025):
        m = mth("MULTIPLY_ADD", x, 1 / w, -e / w + 0.5); N[m.node.name].use_clamp = True; return m
    k, r1, r2 = dot("key", (-0.45, -0.75, 0.48)), dot("rimL", (0.95, 0.25, 0.2)), dot("rimR", (-0.95, 0.25, 0.2))
    lit, half = hard(k, 0.10), hard(k, -0.42)
    lev = N.new("ShaderNodeValue"); lev.name = "level"; lev.outputs[0].default_value = 1.0
    rc = N.new("ShaderNodeRGB"); rc.name = "rimcol"; rc.outputs[0].default_value = (1.0, 0.36, 0.075, 1); kc = N.new("ShaderNodeRGB"); kc.name = "keycol"; kc.outputs[0].default_value = (1.0, 0.90, 0.78, 1)
    # shadow -> half -> full
    sh = gi.outputs["Shadow"]; tone = mth("ADD", mth("MULTIPLY", sh, mth("MULTIPLY_ADD", half, 0.45, 0.55)), mth("MULTIPLY", lit, mth("SUBTRACT", 1.0, sh)))
    tone = mth("MULTIPLY", tone, lev.outputs[0])
    mk = N.new("ShaderNodeVectorMath"); mk.operation = "MULTIPLY"; L.new(gi.outputs["Color"], mk.inputs[0]); L.new(kc.outputs[0], mk.inputs[1])
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; L.new(mk.outputs[0], sc.inputs[0]); L.new(tone, sc.inputs["Scale"])
    edge = hard(lw.outputs["Facing"], 0.66, 0.05)
    rim = mth("MULTIPLY", edge, mth("MAXIMUM", hard(r1, 0.35, 0.08), hard(r2, 0.35, 0.08)))
    amt = N.new("ShaderNodeValue"); amt.name = "rim"; amt.outputs[0].default_value = 1.0
    rim = mth("MULTIPLY", mth("MULTIPLY", rim, gi.outputs["Rim"]), amt.outputs[0])
    lum = N.new("ShaderNodeRGBToBW"); L.new(gi.outputs["Color"], lum.inputs[0])
    rs = N.new("ShaderNodeVectorMath"); rs.operation = "SCALE"; L.new(rc.outputs[0], rs.inputs[0]); L.new(mth("MULTIPLY", rim, mth("MULTIPLY_ADD", lum.outputs[0], 1.5, 0.75)), rs.inputs["Scale"])
    ad = N.new("ShaderNodeVectorMath"); ad.operation = "ADD"; L.new(sc.outputs[0], ad.inputs[0]); L.new(rs.outputs[0], ad.inputs[1])
    em = N.new("ShaderNodeEmission"); L.new(ad.outputs[0], em.inputs[0]); L.new(em.outputs[0], go.inputs[0])
    return g


def cel_light(key=(-0.45, -0.75, 0.48), level=1.0, rim=1.0, keycol="#ffeed8", rimcol="#ffa244"):
    g = _cel_group().nodes; d = Vector(key).normalized()
    for i in range(3):
        g["key"].inputs[i].default_value = d[i]
    g["level"].outputs[0].default_value = level; g["rim"].outputs[0].default_value = rim
    g["keycol"].outputs[0].default_value = (*M.srgb(keycol), 1); g["rimcol"].outputs[0].default_value = (*M.srgb(rimcol), 1)


def draw_flat(m, shadow=0.42, rim=1.0):
    """turn a painted material into a drawn one"""
    if m is None or m.get("cel") or not m.use_nodes:
        return
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None); out = next((n for n in N if n.type == "OUTPUT_MATERIAL"), None)
    if b is None or b.inputs["Metallic"].default_value > 0.4 or b.inputs["Coat Weight"].default_value > 0.4 or b.inputs["Emission Strength"].default_value > 0:
        return
    g = N.new("ShaderNodeGroup"); g.node_tree = _cel_group(); s = b.inputs["Base Color"]
    if s.is_linked:
        L.new(s.links[0].from_socket, g.inputs["Color"])
    else:
        g.inputs["Color"].default_value = s.default_value
    g.inputs["Shadow"].default_value = shadow; g.inputs["Rim"].default_value = rim
    L.new(g.outputs[0], out.inputs[0]); m["cel"] = 1; m.cycles.emission_sampling = "NONE"


def draw_figure(h):
    for o in [h.rig] + list(h.rig.children_recursive):
        if o.type in ("MESH", "CURVE"):
            for m in o.data.materials:
                if m and m.name != "ink":
                    if m.name.startswith("eyeink"):
                        m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.0; draw_flat(m, 1.0, 0.0)
                    else:
                        draw_flat(m, 0.52 if m.name.startswith("skin") else 0.40)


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
    ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.8; L.new(no.outputs[0], ad.inputs[0])
    s2 = N.new("ShaderNodeMath"); s2.operation = "SUBTRACT"; s2.inputs[1].default_value = 0.40; L.new(sx.outputs[1], s2.inputs[0]); L.new(s2.outputs[0], ad.inputs[2])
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
        self.outfit = a["outfit"]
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

    def beard(self, stops=((0.0, "#0b0908"), (0.05, "#1a1512"), (0.13, "#a59c90"), (0.28, "#fff6e8")), width=66, chin=1.0):
        """a trimmed beard: black at its edge, white where it is long; and the moustache"""
        r = self.r
        m = strands("beard_" + self.name, stops, 70)

        def edge(u):
            x = abs(u)
            top = -40 + 14 * min(1, x / 0.42) ** 2.0 if x < 0.42 else -26 + 33 * ((x - 0.42) / 0.58) ** 1.3
            bot = -86 + 66 * max(0, (x - 0.35) / 0.65) ** 1.7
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

    # ---- the drawn face: a mouth, eyes, brows that emo() redraws
    def _redraw(self, key, f):
        o = self.face_ob[key]; me = o.data; nu, nv = o["nu"], o["nv"]
        me.vertices.foreach_set("co", [c for j in range(nv + 1) for i in range(nu + 1) for c in f(2 * i / nu - 1, j / nv)]); me.update()

    def _part(self, key, mat, nu, nv, line=0):
        o = self.patch(key, lambda u, v: self.P(20 * u, -20 * v, 0.03 * self.r), mat, nu, nv, line=line, key=key)
        o["nu"], o["nv"] = nu, nv
        return o

    def mouth(self, el=-30, w=13):
        self.mouth_el, self.mouth_w = el, w
        self._part("mouth", M.plain("mouthin", "#1c0705", 0.5), 20, 6)
        self._part("tongue", M.plain("tongue", "#8a2a22", 0.5), 12, 4)

    def eyes(self, az=17, el=3, size=1.0, brow="#120c09", lash=False):
        """ink eyes with a lamp glint; brows as brush strokes"""
        self.eye = (az, el, size); self.lash = lash
        k, w = M.plain("eyeink", "#060405", 0.12, coat=1.0), M.glow("eyeglint", "#ffe9c8", 3.0)
        for s in "LR":
            self._part("eye" + s, k, 16, 12); self._part("gl" + s, w, 6, 4); self._part("brow" + s, M.plain("brow" + brow, brow, 0.8), 14, 4)
            if lash:
                self._part("lash" + s, k, 12, 3)

    def emo(self, open=0.0, smile=0.0, blink=0.0, brow=0.0, sad=0.0, look=(0, 0), wide=0.0, oo=0.0):
        """open/oo 0..1, smile -1..1, blink 0..1, brow -1 (angry) .. 1 (raised), sad 0..1 (inner brows up), look (left, up) -1..1"""
        r = self.r
        if "mouth" in self.face_ob:
            w = self.mouth_w * (1 + 0.25 * max(0, smile) - 0.45 * oo); h = 1.1 + 15 * open + 8 * oo; e0 = self.mouth_el - 3.5 * open
            cen = lambda x: e0 + smile * 6.0 * (x * x - 0.4)

            def m(u, v):
                q = math.sqrt(max(0, 1 - abs(u) ** 2.6))
                up, dn = cen(u) + h * 0.32 * q, cen(u) - h * 0.68 * q
                return self.P(w * u, up + (dn - up) * v, r * 0.028)
            self._redraw("mouth", m)

            def tg(u, v):
                q = math.sqrt(max(0, 1 - u * u)); b = cen(u * 0.6) - h * 0.60 * math.sqrt(max(0, 1 - abs(u * 0.6) ** 2.6))
                return self.P(w * 0.6 * u, b + 0.36 * h * q * (1 - v) * min(1, open * 2), r * 0.034)
            self._redraw("tongue", tg)
        if "beard" in self.face_ob:
            self.face_ob["beard"].location = (0, 0, -0.045 * r * open * 2)
        if "eyeL" in self.face_ob:
            az, el, z = self.eye
            for s, k in (("L", 1), ("R", -1)):
                cx, cy = k * az + 5 * look[0], el + 5 * look[1]
                hw, hh = 4.6 * z, 8.6 * z * (1 + 0.18 * wide) * max(0.07, 1 - blink)
                bend = 3.2 * blink * z

                def ey(u, v):
                    a = math.pi * 2 * (u + 1) / 2
                    return self.P(cx + hw * v * math.cos(a) * (1 + 0.45 * blink), cy + hh * v * math.sin(a) - bend * (1 - (v * math.cos(a)) ** 2), r * 0.03)
                self._redraw("eye" + s, ey)
                self._redraw("gl" + s, lambda u, v: self.P(cx - 1.3 * z + 1.5 * z * v * math.cos(math.pi * u), cy + 3.6 * z * (1 - blink) + 1.9 * z * (1 - blink) * v * math.sin(math.pi * u), r * 0.036))
                by = el + (13.5 + 4 * brow + 2 * wide) * z

                def br(u, v):
                    inn = -u * k                                   # 1 at the nose side
                    e = by + inn * (6.0 * sad + 5.0 * min(0, brow)) - 2.4 * u * u
                    t = 2.2 * z * (1 - 0.75 * max(0, -inn) ** 2) * math.sqrt(max(0, 1 - u ** 4))
                    return self.P(k * az + 7.8 * z * u, e + t * (0.5 - v), r * (0.03 + 0.03 * math.sin(math.pi * v)))
                self._redraw("brow" + s, br)
                if self.lash:
                    self._redraw("lash" + s, lambda u, v: self.P(cx + hw * 1.25 * u + k * 1.6 * v * abs(u + k) / 2, cy + hh * math.sqrt(max(0, 1 - 0.8 * u * u)) - bend * (1 - u * u) + 2.6 * v * (0.35 + 0.65 * max(0, u * k)), r * 0.036))

    def hair(self, line, col=("#0c0706", "#24140c", "#3a2214", "#5a371f"), th=0.10, k=60, wave=0.03, taper=0.6):
        """a shell of brushed hair: line(az) is the elevation of its edge (az -180..180)"""
        r = self.r; m = strands("hair_" + self.name, tuple(zip((0.0, 0.3, 0.6, 0.95), col)), k)

        def f(u, v):
            a = 180 * u; e0 = line(a); e = 89.5 + (e0 - 89.5) * v
            t = th * (min(1, (1 - v) * 7)) ** taper * (0.8 + 0.2 * math.cos(3 * v)) + wave * noise.noise((a / 22, v * 2.2, 4.0)) * min(1, v * 3)
            return self.P(a, e, r * max(0.012, t))
        return self.patch("hair", f, m, 120, 22, key="hair")

    def tail(self, az, el, L=0.9, r0=0.20, col=None, out=(0.5, 0.25, -1.0)):
        """a bunch of hair hanging from the head (pigtail, bun when short)"""
        r = self.r; c = self.P(az, el, 0.05 * r); s = 1 if az > 0 else -1; d = Vector((s * out[0], out[1], out[2])).normalized()
        m = bpy.data.materials["hair_" + self.name]

        def f(u, v):
            a = math.pi * u; q = r0 * r * (math.sin(math.pi * min(1, v * 0.93 + 0.05)) ** 0.7) * (1 - 0.35 * v)
            p = c + d * (v * L * r) + Vector((s * 0.18 * r * math.sin(v * math.pi), 0, 0.12 * r * math.sin(v * math.pi)))
            x = d.cross(Vector((0, 1, 0))).normalized(); y = d.cross(x)
            return p + (x * math.cos(a) + y * math.sin(a)) * q
        return self.patch("tail", f, m, 22, 12, key="tail%d" % az)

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


def dye(h, col, rough=0.75, flat=0):
    """plain cloth in one colour family (the photo keeps only its folds)"""
    o = h.parts["outfit"]; ink_ = o.data.materials[-1]; f = H.load("proxies/outfit_" + h.outfit)[0]["material"]["diffuse"]
    m = M.tex("cloth_%s" % h.name, f, tint=M.srgb_id(col), rough=rough, soft=1.0, spec=0.2, flat=flat)
    o.data.materials[0] = m
    return m


def young(name="young", col=("#0a0605", "#1c100a", "#2c1a10", "#3c2415")):
    """Grandpa at thirty: slicked dark hair, a short black beard, the same moustache"""
    h = Egg(name, age="young", weight=None, r=0.156, height=1.78)
    h.rig.scale = (1.06, 1.05, 1.0)
    h.nose(0.165, -7); h.mouth(-30, 12); h.eyes(18, 3, 1.0)
    h.beard(((0.0, "#0b0706"), (0.4, "#1a0f0a"), (0.8, "#3a2416")), chin=0.35)
    h.hair(lambda a: (30 + 6 * math.sin(R(a * 2 + 40))) if abs(a) < 52 else (30 - (abs(a) - 52) * 1.4 if abs(a) < 80 else (-24 if abs(a) < 100 else -24 - (abs(a) - 100) * 0.14)), col, th=0.13)
    h.emo(); draw_figure(h)
    return h


def merchant(name="merchant"):
    """the buyer of evenings: very tall, thin, top hat, a gold monocle, a white imperial moustache"""
    h = Egg(name, age="old", weight="minweight", r=0.140, height=1.98, skin="#d8b496", outfit="toigo_suit_with_dinner_jacket", suit=False)
    h.outfit = "toigo_suit_with_dinner_jacket"; dye(h, "#1b0406")
    r = h.r
    h.nose(0.20, -6); h.mouth(-33, 11); h.eyes(17, 4, 0.92, "#e9e2d6")
    w = strands("stache_m", ((0.0, "#5d554c"), (0.4, "#d8cfc2"), (0.9, "#fff8ec")), 40)
    for s in (-1, 1):
        def g(u, v, s=s):
            t = (u + 1) / 2; e = -19 - 6 * math.sin(t * math.pi) + 20 * t ** 3
            return h.P(s * (1 + 50 * t), e + (8 * (1 - t) ** 0.7 + 0.6) * (0.5 - v), r * (0.03 + 0.10 * math.sin(math.pi * v) * (1 - 0.6 * t) + 0.08 * t ** 2))
        h.patch("stache", g, w, 26, 8)
    h.hair(lambda a: 28 if abs(a) < 60 else (28 - (abs(a) - 60) * 1.7 if abs(a) < 84 else -12 - (abs(a) - 84) * 0.15), ("#5d554c", "#b9b0a2", "#e9e2d6", "#ffffff"), th=0.08)
    hat = M.plain("silk", "#0b090b", 0.35, 0.3, 30, sheen=0.3); c = h.c + Vector((0, 0.03 * r, 0.66 * r))
    q = lathe(h.name + "_hat", [(0.0, 0.02 * r), (1.42 * r, 0.0), (1.50 * r, 0.05 * r), (1.40 * r, 0.05 * r), (0.93 * r, 0.05 * r), (0.90 * r, 0.6 * r), (1.02 * r, 1.45 * r), (0.98 * r, 1.50 * r), (0, 1.50 * r)], hat, c, n=48, sub=1); q.rotation_euler = (R(-5), 0, 0); h.on(q, "hat", LINE)
    q = lathe(h.name + "_band", [(0.955 * r, 0.10 * r), (0.945 * r, 0.32 * r)], M.plain("band_r", "#8a1a1c", 0.5), c, n=48); q.rotation_euler = (R(-5), 0, 0); h.head_attach(q)
    gold = M.plain("gold", "#e0a040", 0.22, 0.1, 30, metal=1.0)
    p = [h.P(17 + 9.5 * math.cos(a), 4 + 10.5 * math.sin(a), 0.07 * r) for a in [k * math.pi / 20 for k in range(40)]]
    h.head_attach(tube(h.name + "_mono", p, 0.02 * r, gold, cyclic=True))
    h.head_attach(tube(h.name + "_ch", [p[0] + (Vector((0.02, 0.0, -1.1 * r)) * t + Vector((0.25 * r, 0.05 * r, -0.15 * r)) * math.sin(t * math.pi)) for t in [k / 12 for k in range(13)]], 0.008 * r, gold))
    h.emo(); draw_figure(h)
    return h


def wife(name="wife"):
    h = Egg(name, sex="female", age="young", weight=None, r=0.148, height=1.66, outfit="toigo_dress_with_tiered_skirt", suit=False, shoes="shoes02", skin="#e3b48f")
    h.outfit = "toigo_dress_with_tiered_skirt"; dye(h, "#a82a22")
    h.nose(0.12, -7); h.mouth(-30, 9); h.eyes(18, 2, 1.0, "#2a130a", lash=True)
    h.hair(lambda a: 38 - 14 * math.sin(R(a + 20)) if abs(a) < 50 else (38 - (abs(a) - 50) * 2.8 if abs(a) < 74 else -29 - 14 * min(1, (abs(a) - 74) / 30)), ("#1a0a05", "#43200f", "#6b3517", "#8c4a20"), th=0.20, taper=0.35, wave=0.05)
    h.emo(); draw_figure(h)
    return h


def girl(name="girl", dress="#d9a441"):
    h = Egg(name, sex="female", age="child", weight=None, r=0.142, height=1.06, outfit="female_casualsuit02", suit=False, shoes="shoes04", skin="#e8b993")
    h.outfit = "female_casualsuit02"; dye(h, dress, flat=121)
    h.nose(0.11, -9); h.mouth(-31, 10); h.eyes(18, -1, 1.12, "#3a1c0d", lash=True)
    h.hair(lambda a: 30 - 5 * math.cos(R(a * 6)) if abs(a) < 55 else (30 - (abs(a) - 55) * 1.7 if abs(a) < 85 else -21 - (abs(a) - 85) * 0.1), ("#1d0c05", "#4a230f", "#7a3d18", "#a5571f"), th=0.11)
    h.tail(82, 20); h.tail(-82, 20); h.emo(); draw_figure(h)
    return h


def boy(name="kid"):
    h = Egg(name, sex="male", age="child", weight=None, r=0.145, height=1.10, outfit="male_casualsuit04", suit=False, shoes="shoes04", skin="#e4b48c")
    h.outfit = "male_casualsuit04"; dye(h, "#5e1c12", flat=121)
    h.nose(0.12, -9); h.mouth(-31, 10); h.eyes(18, -1, 1.15, "#1c0f08")
    h.hair(lambda a: 34 + 7 * math.sin(R(a * 7)) if abs(a) < 55 else (34 - (abs(a) - 55) * 1.5 if abs(a) < 85 else -11 - (abs(a) - 85) * 0.22 + 3 * math.sin(R(a * 9))), ("#0c0605", "#26140b", "#432414", "#5e3520"), th=0.17, wave=0.10)
    h.emo(); draw_figure(h)
    return h


def don(name="grandpa", **kw):
    """Grandpa, after the owner's picture"""
    h = Egg(name, **kw)
    h.rig.scale = (1.14, 1.10, 1.0)
    h.nose(0.165, -7); h.shades(); h.beard(); h.cap(); h.mouth(-29, 11)
    h.hair(lambda a: 24 if abs(a) < 72 else (-6 if abs(a) < 96 else -6 - (abs(a) - 96) * 0.35), ("#0d0a09", "#2a2420", "#6d645a", "#b8ada0"), th=0.05)
    h.emo(); draw_figure(h)
    return h
