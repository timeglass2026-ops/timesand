"""Characters of the fairy-tale 3D films: the CC0 MakeHuman body, morphs, clothes and hair, built into Blender.

The data is the npm package "ara3d-data" (CC0 1.0, from MakeHuman; see its LICENSE.txt), unpacked; MESE_DATA points at its
assets folder. Nothing of that package is run, only its data files are read: gzip > "MHP1" > u32 header size > JSON header
> typed arrays. One unit is a decimetre in the data, a metre here; the figure faces -Y, Z is up.
"""
import gzip
import json
import math
import os
import struct

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector

DATA = os.environ.get("MESE_DATA", "/tmp/b/pk_ara3d-data/package/assets")
_T = {"Uint32Array": "<u4", "Uint16Array": "<u2", "Uint8Array": "u1", "Float32Array": "<f4", "Int16Array": "<i2"}
_CACHE = {}
IKA = {"L": 90, "R": -90}
FRAME = None                       # the frame the acting is being written to (film.py sets it)


def _R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def load(name):
    """(meta, arrays) of a .pack"""
    if name not in _CACHE:
        b = gzip.open(os.path.join(DATA, name + ".pack")).read()
        n = struct.unpack("<I", b[4:8])[0]
        h, b = json.loads(b[8:8 + n]), b[8 + n:]
        _CACHE[name] = h["meta"], {a["name"]: np.frombuffer(b, _T[a["type"]], a["length"], a["offset"]) for a in h["arrays"]}
    return _CACHE[name]


def target(name):
    """(vertex indices, xyz offsets) of one morph"""
    m, a = load("targets")
    o, n, s = m["targets"][name]
    s16 = [((a[c + "lo"][o:o + n].astype(np.uint16) | (a[c + "hi"][o:o + n].astype(np.uint16) << 8)).astype(np.int16)) for c in "xyz"]
    return np.cumsum(a["idx"][o:o + n].astype(np.int64)), np.stack([np.cumsum(v, dtype=np.int16) for v in s16], 1).astype(np.float32) * s


def targets_like(*parts):
    return [t for t in load("targets")[0]["targets"] if all(p in t for p in parts)]


# ------------------------------------------------------------------ shape
def shape(sex="male", age="old", head=1.30, eyes=0.9, weight=None, morphs=None, height=None, muscle="averagemuscle"):
    """the body's points: a macro shape, extra morphs, then the fairy-tale proportions (a bigger head, bigger eyes)"""
    b, a = load("base")
    p = a["positions"].reshape(-1, 3).astype(np.float64).copy()
    mix = {"macrodetails/caucasian-%s-%s" % (sex, age): 1.0}
    w = weight or "averageweight"
    mix["macrodetails/universal-%s-%s-%s-%s" % (sex, age, muscle, w)] = 1.0
    if height:
        mix["macrodetails/height/%s-%s-%s-%s-%s" % (sex, age, muscle, w, "maxheight" if height > 0 else "minheight")] = abs(height)
    for s in "lr":
        mix["eyes/%s-eye-scale-incr" % s] = eyes
    mix.update(morphs or {})
    have = load("targets")[0]["targets"]
    for t, k in mix.items():
        if t not in have:
            raise KeyError(t)
        i, d = target(t)
        np.add.at(p, i, d * k)
    # the head grows round the top of the neck; the weights of the skin make the join soft
    hw = _head_weight()
    c = _joint(p, "neck03____tail") if "neck03____tail" in b["joints"] else _joint(p, "head____head")
    p += (p - c) * ((head - 1.0) * hw)[:, None]
    return p


def _joint(p, name):
    return p[load("base")[0]["joints"][name]].mean(0)


def _kids(bones, top):
    out = {top}
    for _ in range(12):
        out |= {b["name"] for b in bones if b["parent"] in out}
    return out


def _weights():
    if "_w" not in _CACHE:
        b, a = load("base")
        n, nb = b["vertexCount"], len(b["bones"])
        W = np.zeros((n, nb), np.float32)
        off = a["wOff"].astype(int)
        rows = np.repeat(np.arange(n), np.diff(off))
        np.add.at(W, (rows, a["wBone"].astype(int)), a["wVal"])
        s = W.sum(1)
        root = [x["name"] for x in b["bones"]].index("head")
        W[s > 0] /= s[s > 0, None]
        W[s <= 0, root] = 0
        _CACHE["_w"] = W
    return _CACHE["_w"]


def _head_weight():
    if "_hw" not in _CACHE:
        b, a = load("base")
        names = [x["name"] for x in b["bones"]]
        ks = [names.index(k) for k in _kids(b["bones"], "head")]
        w = _weights()[:, ks].sum(1)
        p = a["positions"].reshape(-1, 3)
        # helper points (what the hair and the hats hang on) carry no skin weight: everything above the chin follows the head
        chin = _joint(p, "head____head")[1]
        free = _weights().sum(1) < 0.5
        w = np.where(free, np.clip((p[:, 1] - chin) / 0.5, 0, 1), w)
        _CACHE["_hw"] = w.astype(np.float64)
    return _CACHE["_hw"]


def fit(p, a, m):
    """the points of a garment / hair / eye proxy on the body p"""
    r, w = a["refs"].reshape(-1, 3).astype(int), a["weights"].reshape(-1, 3).astype(np.float64)
    q = (p[r] * w[:, :, None]).sum(1)
    if "offsets" in a and m.get("scale"):
        sc = np.array([abs(p[i][k] - p[j][k]) / d for k, (i, j, d) in enumerate(m["scale"])])
        q = q + a["offsets"].reshape(-1, 3) * sc
    return q


def _zup(p):
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1) * 0.1


# ------------------------------------------------------------------ meshes
def _mesh(name, co, sizes, fv, fu, uvs, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    sizes = np.asarray(sizes, np.int32)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(int(sizes.sum())); me.loops.foreach_set("vertex_index", np.asarray(fv, np.int32))
    me.polygons.add(len(sizes)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    if uvs is not None:
        me.uv_layers.new(name="uv").data.foreach_set("uv", np.asarray(uvs).reshape(-1, 2)[np.asarray(fu, int)].astype(np.float32).ravel())
    me.update(calc_edges=True); me.validate()
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    return ob


def _faces(fv, fu, keep):
    """quads (triangles repeat their last corner) with only wanted points"""
    f, u = np.asarray(fv).reshape(-1, 4).astype(int), np.asarray(fu).reshape(-1, 4).astype(int)
    ok = keep[f].all(1)
    f, u = f[ok], u[ok]
    tri = (f[:, 3] == f[:, 2]) | (f[:, 3] == f[:, 0])
    sizes = np.where(tri, 3, 4)
    m = np.ones_like(f, bool); m[tri, 3] = False
    return sizes, f[m], u[m]


# ------------------------------------------------------------------ expressions
_U = "expression/units/caucasian/"
FACE = {
    "blink": {"eye-left-closure": 1, "eye-right-closure": 1},
    "wide": {"eye-left-opened-up": 1, "eye-right-opened-up": 1, "eyebrows-left-up": 0.8, "eyebrows-right-up": 0.8},
    "smile": {"mouth-corner-puller": 1.0, "eye-left-slit": 0.35, "eye-right-slit": 0.35},
    "sad": {"mouth-depression": 0.9, "eyebrows-left-inner-up": 1, "eyebrows-right-inner-up": 1},
    "angry": {"eyebrows-left-down": 1, "eyebrows-right-down": 1, "mouth-compression": 0.6},
    "open": {"mouth-open": 1.0},
    "oo": {"mouth-pursing": 0.8, "mouth-open": 0.25},
    "squint": {"eye-left-slit": 1, "eye-right-slit": 1},
}


def face_offsets(name, scale):
    n = load("base")[0]["vertexCount"]
    d = np.zeros((n, 3))
    have = load("targets")[0]["targets"]
    for t, k in FACE[name].items():
        if _U + t in have:
            i, v = target(_U + t)
            np.add.at(d, i, v * k)
    return d * scale


# ------------------------------------------------------------------ the character
class Human:
    """h = Human("grandpa", sex, age, outfit=..., hair=...); h.rig is the armature; h.parts the meshes.
    h.pose(...) sets joints by name, h.face(...) the expression, both keyframed when t is given."""

    def __init__(self, name, sex="male", age="old", height=1.75, head=1.30, eyes=0.9, morphs=None, weight=None, skin="old_caucasian_male",
                 outfit=None, outfit_tint=None, shoes="shoes06", hair=None, hair_col=None, brow_col=None, eye="brown", shape_kw=None, outfit_kw=None):
        from . import mat as M
        self.name = name
        self.hand, self.elbow = {}, {}
        b, a = load("base")
        self.p = p = shape(sex, age, head, eyes, weight, morphs, **(shape_kw or {}))
        reg = a["regions"]
        body = reg != 255
        lo = p[body][:, 1].min()
        self.k = height / ((p[body][:, 1].max() - lo) * 0.1)
        self.lo = lo
        self.head_scale = head
        self._rig(b, p)
        self.keys = {k: face_offsets(k, head) for k in FACE}
        hide = np.zeros(len(p), bool)
        self.parts = {}
        W = _weights()
        for kind, idn, tint in (("outfit", outfit, outfit_tint), ("shoes", shoes, None)):
            if not idn:
                continue
            m, q = load("proxies/%s_%s" % (kind, idn))
            hide[q["deleteVerts"].astype(int)] = True
            mm = m["material"]
            mt = M.tex("%s_%s" % (name, kind), mm["diffuse"], mm.get("normal"), tint=M.srgb_id(tint) if tint else None, rough=0.75, sheen=0.25, soft=0.7,
                       **((outfit_kw or {}) if kind == "outfit" else {}))
            self.parts[kind] = self._proxy(kind, m, q, mt)
        keep = body & ~hide
        sz, fv, fu = _faces(a["faceVerts"], a["faceUVs"], keep)
        sk = M.tex(name + "_skin", "skin_%s.jpg" % skin, soft=1.6, sat=0.98, rough=0.5, sss=0.18, sssr=0.012)
        sk.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.18)
        self.parts["body"] = ob = _mesh(name + "_body", self.world(p), sz, fv, fu, a["uvs"], sk)
        self._bind(ob, W)
        self._shape_keys(ob, lambda d: d)
        for kind, idn, col in (("eyebrows", "eyebrow010" if sex == "male" else "eyebrow006", brow_col), ("eyelashes", "eyelashes02", None), ("hair", hair, hair_col)):
            if idn:
                m, q = load("proxies/%s_%s" % (kind, idn))
                f = m["material"]["diffuse"]
                self.parts[kind] = self._proxy(kind, m, q, M.tex("%s_%s" % (name, kind), f, tint=M.srgb_id(col) if col else None, soft=0.6, rough=0.55, alpha=True, sheen=0.2))
        m, q = load("proxies/eyes_high-poly")
        self.parts["eyes"] = self._proxy("eyes", m, q, M.tex(name + "_eyes", "eyes_%s.png" % eye, soft=0, sat=1.0, k=1.15, rough=0.08, coat=1.0, alpha=True))

    def world(self, p):
        q = p.copy(); q[:, 1] -= self.lo
        return _zup(q) * self.k

    def trim(self, part, keep):
        """drop the points of a part that a hat hides; keep(co in rest space) -> bool"""
        me = self.parts[part].data
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context="VERTS")
        bm.to_mesh(me); bm.free()

    def _rig(self, b, p):
        ad = bpy.data.armatures.new(self.name + "_rig")
        self.rig = rg = bpy.data.objects.new(self.name, ad)
        bpy.context.scene.collection.objects.link(rg)
        bpy.context.view_layer.objects.active = rg
        bpy.ops.object.mode_set(mode="EDIT")
        co = {k: self.world(p[v].mean(0)[None])[0] for k, v in b["joints"].items()}
        for x in b["bones"]:
            e = ad.edit_bones.new(x["name"])
            e.head, e.tail = co[x["head"]], co[x["tail"]]
            if (e.tail - e.head).length < 1e-4:
                e.tail = e.head + Vector((0, 0, 0.01))
        for x in b["bones"]:
            if x["parent"]:
                ad.edit_bones[x["name"]].parent = ad.edit_bones[x["parent"]]
        bpy.ops.object.mode_set(mode="OBJECT")
        self.bones = [x["name"] for x in b["bones"]]
        self.rest = {x.name: x.matrix_local.copy() for x in ad.bones}
        for q in rg.pose.bones:
            q.rotation_mode = "QUATERNION"

    def _bind(self, ob, W):
        ob.parent = self.rig
        for j, n in enumerate(self.bones):
            w = W[:, j]
            i = np.nonzero(w > 0.004)[0]
            if len(i):
                g = ob.vertex_groups.new(name=n)
                for v in np.unique(np.round(w[i], 2)):
                    if v > 0:
                        g.add([int(q) for q in i[np.round(w[i], 2) == v]], float(v), "REPLACE")
        m = ob.modifiers.new("rig", "ARMATURE"); m.object = self.rig; m.use_deform_preserve_volume = True
        s = ob.modifiers.new("sub", "SUBSURF"); s.levels = 0; s.render_levels = 1

    def _shape_keys(self, ob, fn):
        ob.shape_key_add(name="Basis")
        base = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", base)
        for k, d in self.keys.items():
            v = fn(d)
            if np.abs(v).max() < 1e-4:
                continue
            sk = ob.shape_key_add(name=k); sk.value = 0.0
            sk.data.foreach_set("co", (base.reshape(-1, 3) + np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * 0.1 * self.k).astype(np.float32).ravel())

    def _proxy(self, kind, m, q, mt):
        n = len(q["refs"]) // 3
        sz, fv, fu = _faces(q["faceVerts"], q["faceUVs"], np.ones(n, bool))
        ob = _mesh("%s_%s" % (self.name, kind), self.world(fit(self.p, q, m)), sz, fv, fu, q["uvs"], mt)
        r, w = q["refs"].reshape(-1, 3).astype(int), np.clip(q["weights"].reshape(-1, 3), 0, None)
        W0 = _weights()
        if kind in ("hair", "eyebrows", "eyelashes"):
            W = np.zeros((n, W0.shape[1]), np.float32); W[:, self.bones.index("head")] = 1
        else:
            W = (W0[r] * w[:, :, None]).sum(1)
            s = W.sum(1, keepdims=True)
            W = np.where(s > 1e-4, W / np.maximum(s, 1e-4), 0)
        self._bind(ob, W.astype(np.float32))
        if kind in ("eyebrows", "eyelashes"):
            self._shape_keys(ob, lambda d: (d[r] * w[:, :, None]).sum(1))
        return ob

    # -------------------------------------------------------------- acting
    # Every setter writes the value; while human.FRAME is a number it also sets a key there, so motion blur sees the move.
    def _q(self, bone, q):
        pb = self.rig.pose.bones[bone]
        r = self.rest[bone].to_3x3()
        pb.rotation_quaternion = (r.inverted() @ q @ r).to_quaternion()
        if FRAME is not None:
            pb.keyframe_insert("rotation_quaternion", frame=FRAME)

    def turn(self, bone, x=0.0, y=0.0, z=0.0):
        """turn a joint by degrees about the figure's own axes at rest: x = nod (+ bends forward), y = tilt, z = turn"""
        self._q(bone, _R(z, "Z") @ _R(y, "Y") @ _R(x, "X"))

    def head(self, x=0.0, y=0.0, z=0.0):
        """nod / tilt / turn shared by the neck and the head"""
        self.turn("neck01", x * 0.3, y * 0.3, z * 0.3); self.turn("neck02", x * 0.2, y * 0.2, z * 0.25); self.turn("head", x * 0.5, y * 0.5, z * 0.45)

    def spine(self, x=0.0, y=0.0, z=0.0):
        for b in ("spine04", "spine03", "spine02"):
            self.turn(b, x / 3, y / 3, z / 3)

    def arm(self, side, down=48.0, fwd=0.0, out=0.0, elbow=18.0, twist=0.0, wrist=0.0):
        """down: from the A pose to the body; fwd swings the arm forward; elbow bends it forward"""
        s = 1 if side == "L" else -1
        d = (self.rest["lowerarm01." + side].translation - self.rest["upperarm01." + side].translation).normalized()
        self._q("shoulder01." + side, _R(-fwd * 0.08, "X"))
        self._q("upperarm01." + side, _R(-fwd, "X") @ _R(s * (down - out), "Y"))
        ax = d.cross(Vector((0, -1, 0)))
        self._q("lowerarm01." + side, Matrix.Rotation(math.radians(elbow), 3, ax) @ Matrix.Rotation(math.radians(s * twist), 3, d))
        self._q("wrist." + side, Matrix.Rotation(math.radians(wrist), 3, ax))

    def leg(self, side, hip=0.0, knee=0.0, foot=0.0, out=0.0):
        """hip: thigh forward, knee: bend, foot: toes down"""
        s = 1 if side == "L" else -1
        self._q("upperleg01." + side, _R(-hip, "X") @ _R(-s * out, "Y"))
        self.turn("lowerleg01." + side, x=knee); self.turn("foot." + side, x=foot)

    def fist(self, side, k=1.0, thumb=None):
        """close the fingers: 0 open, 1 a fist"""
        for f in range(1, 6):
            for j in range(1, 4):
                b = "finger%d-%d.%s" % (f, j, side)
                r = self.rest[b]
                d = r.to_3x3() @ Vector((0, 1, 0))
                ax = d.cross(Vector((0, 0, -1))) if f > 1 else d.cross(Vector((0, -0.6, -0.8)))
                a = (58 if f > 1 else 24) * (k if f > 1 or thumb is None else thumb)
                self._q(b, Matrix.Rotation(math.radians(a), 3, ax.normalized()))

    def ik(self, side, on=True):
        """the hand follows an empty (self.hand[side]); the elbow points to self.elbow[side]"""
        if side in self.hand:
            return self.hand[side]
        e, q = bpy.data.objects.new("%s_h%s" % (self.name, side), None), bpy.data.objects.new("%s_e%s" % (self.name, side), None)
        for o in (e, q):
            bpy.context.scene.collection.objects.link(o)
        s = 1 if side == "L" else -1
        q.parent = self.rig; q.location = (s * 0.75, 0.45, 0.75)
        c = self.rig.pose.bones["lowerarm02." + side].constraints.new("IK")
        c.target, c.pole_target, c.chain_count = e, q, 4
        c.pole_angle = math.radians(IKA[side])
        for b in ("upperarm02.", "lowerarm02."):
            pb = self.rig.pose.bones[b + side]
            pb.lock_ik_x = pb.lock_ik_y = pb.lock_ik_z = True
        self.hand[side], self.elbow[side] = e, q
        return e

    def place(self, x=None, y=None, z=0.0, rot=None):
        o = self.rig
        if x is not None:
            o.location = (x, y, z)
        if rot is not None:
            o.rotation_euler = (0, 0, math.radians(rot))
        if FRAME is not None:
            o.keyframe_insert("location", frame=FRAME); o.keyframe_insert("rotation_euler", frame=FRAME)

    def walk(self, ph, k=1.0, run=0.0):
        """one frame of a walk (run=1: a run); ph counts steps pairs. Returns how much the hips drop"""
        a = 2 * math.pi * ph
        amp = (26 + 18 * run) * k
        for s, o in (("L", 0.0), ("R", math.pi)):
            w = math.sin(a + o)
            lift = max(0.0, math.cos(a + o))
            hip = amp * w + (6 + 16 * run) * k
            kn = (10 + 12 * run) * k + (48 + 45 * run) * k * lift ** 1.3 + 6 * k * max(0, -w)
            self.leg(s, hip, kn, foot=(-10 * w + 14 * lift) * k)
            self.arm(s, 50 - 10 * run, fwd=-(22 + 16 * run) * w * k - 8 * run, elbow=20 + 58 * run)
        self.spine(x=(3 + 13 * run) * k, z=7 * k * math.sin(a), y=2 * k * math.cos(a))
        return (0.012 + 0.02 * run) * k * (1 + math.cos(2 * a)) * self.rig.scale[2]

    def sit(self, spread=8.0, knee=88.0, hip=86.0):
        for s in "LR":
            self.leg(s, hip, knee, 0, spread)

    def breathe(self, t, k=1.0, seed=0.0):
        self.turn("spine02", x=-1.4 * k * math.sin(t * 1.7 + seed)); self.turn("spine01", x=0.8 * k * math.sin(t * 1.7 + seed + 0.4))

    def blinks(self, t, seed=0.0, extra=0.0):
        """0..1 lid closure of natural blinks"""
        p = (t * 0.37 + seed * 0.618) % 1.0 / 0.37
        return max(extra, max(0.0, 1 - abs(p - 0.09) / 0.085))

    def face(self, **kw):
        for ob in self.parts.values():
            sk = ob.data.shape_keys
            for k, v in kw.items():
                if sk and k in sk.key_blocks:
                    sk.key_blocks[k].value = v
                    if FRAME is not None:
                        sk.key_blocks[k].keyframe_insert("value", frame=FRAME)

    def look(self, x=0.0, z=0.0):
        """eyes: x down +, z to his left +"""
        for s in "LR":
            self.turn("eye." + s, x=x, z=z)

    def head_attach(self, ob):
        """hang an object (given in the figure's rest space) on the head"""
        ob.parent = self.rig; ob.parent_type = "BONE"; ob.parent_bone = "head"
        b = self.rig.data.bones["head"]
        ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
        return ob
