"""film3d.base: small helpers over Blender (bpy 5.x): meshes from boxes and lofts, procedural materials, baked animation.
Units are metres: x along the street, y into the houses, z up; the camera looks towards +y."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

FPS = 60


# ------------------------------------------------------------------ scene
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    return s


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def empty(name="e", parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location, o.rotation_euler = loc, rot
    return link(o, parent)


# ------------------------------------------------------------------ materials
MATS = {}


class Nodes:
    """a node tree written as short calls: n('ShaderNodeTexNoise', Scale=4)"""

    def __init__(self, tree):
        self.t = tree
        self.n = tree.nodes
        self.l = tree.links

    def __call__(self, kind, **kw):
        q = self.n.new(kind)
        for k, v in kw.items():
            if hasattr(q, k):
                setattr(q, k, v)
            else:
                self.put(q, k.replace("_", " ") if k.replace("_", " ") in q.inputs else k, v)
        return q

    def put(self, node, key, v):
        s = node.inputs[key]
        if hasattr(v, "bl_idname") and "NodeSocket" in v.bl_idname:
            self.l.new(v, s)
        elif hasattr(v, "outputs"):
            self.l.new(v.outputs[0], s)
        else:
            if isinstance(v, (tuple, list)) and len(v) == 3 and s.type == "RGBA":
                v = (*v, 1)
            s.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        q = self.n.new("ShaderNodeMath"); q.operation = op; q.use_clamp = clamp
        self.put(q, 0, a); self.put(q, 1, b)
        if c is not None:
            self.put(q, 2, c)
        return q.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        q = self.n.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = mode
        i = {"f": 0, "a": 6, "b": 7}
        for k, v in (("f", f), ("a", a), ("b", b)):
            self.put(q, i[k], v)
        return q.outputs[2]

    def ramp(self, f, stops, ease="LINEAR"):
        q = self.n.new("ShaderNodeValToRGB"); q.color_ramp.interpolation = ease
        e = q.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position = p
            el.color = (c, c, c, 1) if isinstance(c, (int, float)) else (*c[:3], 1)
        self.put(q, 0, f)
        return q.outputs[0]


def material(name, build=None, **pr):
    """a principled material; build(n, bsdf) wires the procedural part. Names are cached."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    b = next(q for q in n.n if q.type == "BSDF_PRINCIPLED")
    for k, v in pr.items():
        n.put(b, k.replace("_", " "), v)
    if build:
        build(n, b)
    MATS[name] = m
    return m


def flat(name, col, rough=.6, metal=0.0, **kw):
    return material(name, None, Base_Color=(*col, 1), Roughness=rough, Metallic=metal, **kw)


def glow(name, col, k):
    return material(name, None, Base_Color=(0, 0, 0, 1), Emission_Color=(*col, 1), Emission_Strength=k)


# ------------------------------------------------------------------ meshes
class Mesh:
    """collects faces with their materials and becomes one object"""

    def __init__(self):
        self.v, self.f, self.m, self.mats, self.sm = [], [], [], [], []

    def mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, verts, faces, m, smooth=False, M=None):
        o = len(self.v)
        self.v += [tuple(M @ Vector(p)) for p in verts] if M is not None else [tuple(p) for p in verts]
        k = self.mat(m)
        for f in faces:
            self.f.append([o + i for i in f]); self.m.append(k); self.sm.append(smooth)

    def box(self, c, s, m, M=None, taper=1.0):
        """centre, full sizes; taper = size of the top against the bottom"""
        (x, y, z), (a, b, h) = c, (s[0] / 2, s[1] / 2, s[2] / 2)
        v = [(x + sx * a * (taper if sz > 0 else 1), y + sy * b * (taper if sz > 0 else 1), z + sz * h) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.add(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, False, M)

    def cyl(self, a, b, r, m, n=12, r2=None, cap=True, M=None):
        """a tube from a to b"""
        a, b = Vector(a), Vector(b)
        d = (b - a)
        q = d.to_track_quat("Z", "Y").to_matrix()
        r2 = r if r2 is None else r2
        v = []
        for p, rr in ((a, r), (b, r2)):
            for i in range(n):
                t = 2 * math.pi * i / n
                v.append(p + q @ Vector((rr * math.cos(t), rr * math.sin(t), 0)))
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.add(v, f, m, True, M)
        if cap:
            self.add(v, [tuple(reversed(range(n))), tuple(range(n, 2 * n))], m, False, M)

    def pipe(self, pts, r, m, n=8, M=None):
        for a, b in zip(pts, pts[1:]):
            self.cyl(a, b, r, m, n, cap=False, M=M)
        for p in pts:
            self.ball(p, (r, r, r), m, 8, 6, M)

    def ball(self, c, r, m, n=16, k=10, M=None, zmin=-1.0, zmax=1.0):
        c = Vector(c)
        v, f = [], []
        for j in range(k + 1):
            u = math.asin(zmin) + (math.asin(zmax) - math.asin(zmin)) * j / k
            for i in range(n):
                t = 2 * math.pi * i / n
                v.append((c.x + r[0] * math.cos(u) * math.cos(t), c.y + r[1] * math.cos(u) * math.sin(t), c.z + r[2] * math.sin(u)))
        for j in range(k):
            for i in range(n):
                f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
        self.add(v, f, m, True, M)
        if zmin > -1:
            self.add(v, [tuple(reversed(range(n)))], m, False, M)
        if zmax < 1:
            self.add(v, [tuple(range(k * n, k * n + n))], m, False, M)

    def loft(self, rings, m, close=True, caps=True, smooth=True, M=None, m_of=None):
        """rings of points with the same count, skinned one after the other; m_of(j, i) may give another material"""
        n = len(rings[0])
        v = [p for r in rings for p in r]
        fs = {}
        for j in range(len(rings) - 1):
            for i in range(n if close else n - 1):
                k = (i + 1) % n
                mm = (m_of(j, i) or m) if m_of else m
                fs.setdefault(mm, []).append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
        o = len(self.v)
        self.v += [tuple(M @ Vector(p)) for p in v] if M is not None else [tuple(p) for p in v]
        for mm, ff in fs.items():
            k = self.mat(mm)
            for q in ff:
                self.f.append([o + i for i in q]); self.m.append(k); self.sm.append(smooth)
        if caps and close:
            k = self.mat(m)
            for q in (tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))):
                self.f.append([o + i for i in q]); self.m.append(k); self.sm.append(False)

    def lathe(self, prof, m, n=20, M=None):
        """(r, z) points turned round the z axis"""
        self.loft([[(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)] for r, z in prof], m, True, False, True, M)

    def obj(self, name, parent=None, bevel=0.0, seg=2, sub=0, ink=0.0, ink_mat=None, angle=35):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", self.sm)
        me.update()
        o = link(bpy.data.objects.new(name, me), parent)
        return dress(o, bevel, seg, sub, ink, ink_mat, angle)


def dress(o, bevel=0.0, seg=2, sub=0, ink=0.0, ink_mat=None, angle=35):
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = math.radians(angle); b.harden_normals = False
    if sub:
        q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = sub
    if ink:
        w = o.modifiers.new("w", "WELD"); w.merge_threshold = 1e-4
        k = o.modifiers.new("i", "SOLIDIFY"); k.thickness = ink; k.offset = 1; k.use_flip_normals = True; k.use_rim = False
        o.data.materials.append(ink_mat or ink_material()); k.material_offset = len(o.data.materials) - 1
    return o


def ink_material(name="ink", col=(.012, .009, .012)):
    if name in MATS:
        return MATS[name]
    m = glow(name, col, 1.0)
    m.use_backface_culling = True
    m.use_backface_culling_shadow = True
    return m


def sweep(profile, path):
    """not needed for round things: a flat profile [(u, v)] carried along 3D path points, v up"""
    rings = []
    for i, p in enumerate(path):
        a, b = Vector(path[max(0, i - 1)]), Vector(path[min(len(path) - 1, i + 1)])
        d = (b - a).normalized()
        s = d.cross(Vector((0, 0, 1))).normalized()
        rings.append([tuple(Vector(p) + s * u + Vector((0, 0, v))) for u, v in profile])
    return rings


def text(body, size, m, depth=.02, parent=None, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), font=None, bevel=.004, align="CENTER"):
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.size, c.extrude, c.bevel_depth, c.align_x, c.align_y = body, size, depth, bevel, align, "CENTER"
    if font:
        c.font = bpy.data.fonts.load(font, check_existing=True)
    c.materials.append(m)
    o = bpy.data.objects.new("t", c)
    o.location, o.rotation_euler = loc, rot
    return link(o, parent)


# ------------------------------------------------------------------ animation
def curve(owner, path, i, v, f0=0):
    """one value for every frame, straight into the action (motion blur needs real curves)"""
    if owner.animation_data is None:
        owner.animation_data_create()
    ad = owner.animation_data
    if ad.action is None:
        ad.action = bpy.data.actions.new(owner.name)
    fc = ad.action.fcurve_ensure_for_datablock(owner, path, index=max(i, 0))
    v = np.asarray(v, float)
    n = len(v)
    fc.keyframe_points.clear()
    if np.ptp(v) < 1e-7:
        fc.keyframe_points.add(1); fc.keyframe_points[0].co = (f0, float(v[0])); fc.update(); return
    fc.keyframe_points.add(n)
    co = np.empty(2 * n); co[0::2] = np.arange(f0, f0 + n); co[1::2] = v
    fc.keyframe_points.foreach_set("co", co)
    fc.keyframe_points.foreach_set("interpolation", np.full(n, 1, dtype=np.int32))      # straight lines
    fc.update()


def animate(o, loc=None, quat=None, scale=None, f0=0):
    if loc is not None:
        a = np.array([tuple(p) for p in loc])
        for i in range(3):
            curve(o, "location", i, a[:, i], f0)
    if quat is not None:
        o.rotation_mode = "QUATERNION"
        out, last = [], None
        for q in quat:
            q = q.copy()
            if last is not None and q.dot(last) < 0:
                q.negate()
            out.append(tuple(q)); last = q
        a = np.array(out)
        for i in range(4):
            curve(o, "rotation_quaternion", i, a[:, i], f0)
    if scale is not None:
        a = np.array([(p, p, p) if np.isscalar(p) else tuple(p) for p in scale], float)
        for i in range(3):
            curve(o, "scale", i, a[:, i], f0)


def prop(o, name, values, f0=0):
    """an animated number a material can read: Attribute node, type OBJECT"""
    o[name] = float(values[0])
    curve(o, '["%s"]' % name, 0, values, f0)


# ------------------------------------------------------------------ numbers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, u):
    return a + (b - a) * u


def smooth(a, b, x):
    u = clamp((x - a) / (b - a)) if b != a else float(x >= a)
    return u * u * (3 - 2 * u)


def rnd(i, s=0.0):
    x = math.sin(i * 127.1 + s * 311.7) * 43758.5453
    return x - math.floor(x)


def noise(t, s=0.0):
    """slow wandering, -1..1"""
    return (math.sin(t * 2.1 + s * 5.3) + math.sin(t * 3.37 + s * 9.1) * .6 + math.sin(t * 0.91 + s * 2.7) * .8) / 2.4


def track(keys, t):
    """[[t, value, ease?], ...]; ease: in, out, inout (default), lin"""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = (t - a[0]) / (b[0] - a[0]); e = b[2] if len(b) > 2 else "inout"
            u = u if e == "lin" else u * u * (3 - 2 * u) if e == "inout" else 1 - (1 - u) ** 3 if e == "out" else u ** 3 if e == "in" else u * u * u * (u * (6 * u - 15) + 10)
            if isinstance(a[1], (tuple, list)):
                return tuple(lerp(p, q, u) for p, q in zip(a[1], b[1]))
            return lerp(a[1], b[1], u)
    return keys[-1][1]
