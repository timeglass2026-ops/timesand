"""Stage kit: furniture (CC0 Poly Haven models from the npm package "fitout-assets", unpacked by tools/), simple solids,
surfaces, lights, Grandpa's accessories and the story's props (evening jars, the hourglass, coins)."""
import glob
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from . import human as H
from . import mat as M

FURN = os.environ.get("MESE_FURN", "/tmp/b/f2")
R = math.radians


def link(ob, parent=None):
    if ob.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def empty(name="e", loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    o.location, o.rotation_euler = loc, [R(v) for v in rot]
    return link(o, parent)


def obj(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False, bevel=0.0, sub=0, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location, o.rotation_euler = loc, [R(v) for v in rot]
    if mat:
        me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 2
    if sub:
        s = o.modifiers.new("s", "SUBSURF"); s.levels = 0; s.render_levels = sub
    return link(o, parent)


def box(name, size, loc, mat, rot=(0, 0, 0), bevel=0.006, parent=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    uv = bm.loops.layers.uv.new("uv")                       # one texture tile per metre
    for f in bm.faces:
        a = max(range(3), key=lambda i: abs(f.normal[i])); i, j = [k for k in range(3) if k != a]
        for l in f.loops:
            l[uv].uv = (l.vert.co[i], l.vert.co[j])
    return obj(name, bm, mat, loc, rot, bevel=bevel, parent=parent)


def lathe(name, prof, mat, loc=(0, 0, 0), n=40, rot=(0, 0, 0), sub=0, parent=None):
    """turn [(radius, z), ...] round the Z axis"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * i / n), max(r, 1e-4) * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, mat, loc, rot, smooth=True, sub=sub, parent=parent)


def ball(name, r, loc, mat, scale=(1, 1, 1), parent=None, seg=32):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    o = obj(name, bm, mat, loc, smooth=True, parent=parent); o.scale = scale
    return o


def tube(name, pts, r, mat, parent=None, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    s = cu.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    s.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cu); cu.materials.append(mat)
    return link(o, parent)


_FURN = {}


def furn(name, loc=(0, 0, 0), rot=0.0, scale=1.0, parent=None, tint=None):
    """a furniture model, standing on loc and turned by rot degrees; copies share their mesh"""
    if name not in _FURN:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(FURN, name + ".glb"))
        new = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        _FURN[name] = [(o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]
        for o in new:
            bpy.data.objects.remove(o)
    e = empty(name, loc, (0, 0, rot), parent); e.scale = (scale,) * 3
    for me, m in _FURN[name]:
        o = bpy.data.objects.new(name, me); link(o, e); o.matrix_local = m
        if tint:
            o.data = me.copy()
            o.data.materials.clear(); o.data.materials.append(tint)
    return e


def surface(name, tile=1.0, tint=None, k=1.0):
    """a scanned material (floor.walnut, wall.plaster-clay, fabric.velvet ...), "tile" metres per repeat"""
    key = "%s_%s_%s_%s" % (name, tile, tint, k)
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    before = set(bpy.data.objects); mats = set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=os.path.join(FURN, name + ".glb"))
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o)
    m = [x for x in bpy.data.materials if x not in mats][0]; m.name = key
    N, L = m.node_tree.nodes, m.node_tree.links
    uv = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3
    L.new(uv.outputs["UV"], mp.inputs[0])
    for n in N:
        if n.type == "TEX_IMAGE":
            L.new(mp.outputs[0], n.inputs[0])
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    if tint or k != 1:
        s = b.inputs["Base Color"]
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
        c = M.srgb(tint) if tint else (1, 1, 1)
        mx.inputs[7].default_value = (*[v * k for v in c], 1)
        if s.is_linked:
            L.new(s.links[0].from_socket, mx.inputs[6])
        L.new(mx.outputs[2], s)
    return m


# ------------------------------------------------------------------ light, camera, render
def light(kind, loc, energy, col="#ffd9a0", size=0.5, to=None, spot=60, blend=0.6, parent=None):
    l = bpy.data.lights.new(kind, kind); l.energy = energy; l.color = M.srgb(col)
    if kind == "AREA":
        l.size = size
    elif kind == "SUN":
        l.angle = R(size)
    else:
        l.shadow_soft_size = size
    if kind == "SPOT":
        l.spot_size, l.spot_blend = R(spot), blend
    o = bpy.data.objects.new(kind, l); o.location = loc
    if to is not None:
        o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return link(o, parent)


def world(col="#20263a", k=0.4, top=None):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    b = N["Background"]; b.inputs[0].default_value = (*M.srgb(col), 1); b.inputs[1].default_value = k
    if top:
        tc, sx, r = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
        stops = [(0.48, col)] + (list(top) if isinstance(top, list) else [(0.75, top)])
        for i, (u, c) in enumerate(stops):
            e = r.color_ramp.elements[i] if i < 2 else r.color_ramp.elements.new(u)
            e.position, e.color = u, (*M.srgb(c), 1)
        ma = N.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.5
        L.new(tc.outputs["Generated"], sx.inputs[0]); L.new(sx.outputs[2], ma.inputs[0]); L.new(ma.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs[0])
    return w


def camera(loc, to, lens=35, focus=None, f=2.0):
    c = bpy.data.cameras.new("cam"); o = link(bpy.data.objects.new("cam", c)); o.location = loc
    c.lens, c.sensor_width, c.sensor_fit = lens, 24, "HORIZONTAL"
    aim(o, to)
    c.dof.use_dof = True; c.dof.aperture_fstop = f
    c.dof.focus_distance = (Vector(focus if focus is not None else to) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o


def aim(o, to, roll=0.0):
    o.rotation_euler = ((Vector(to) - o.location).to_track_quat("-Z", "Y") @ Euler((0, 0, R(roll))).to_quaternion()).to_euler()


def setup(w=1080, h=1920, samples=12, fps=24):
    s = bpy.context.scene
    s.render.engine = "CYCLES"; s.render.resolution_x, s.render.resolution_y = w, h; s.render.fps = fps
    c = s.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.05; c.use_denoising = True
    c.denoising_quality = "BALANCED"; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 10
    c.transmission_bounces = 2; c.sample_clamp_indirect = 3.0; c.caustics_reflective = c.caustics_refractive = False
    c.use_light_tree = True; s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
    s.render.image_settings.file_format = "PNG"
    return s


# ------------------------------------------------------------------ people's things
def _face_pts(h):
    p, b = h.p, H.load("base")[0]["joints"]
    g = lambda n: p[b[n]].mean(0)
    return {"eyeL": g("eye.L____head"), "eyeR": g("eye.R____head"), "head": g("head____head"), "top": g("head____tail"), "jaw": g("jaw____tail"),
            "lip": g("oris05____tail"), "chin": g("jaw____tail")}


def on_head(h, ob_pts_mat):
    h.head_attach(ob_pts_mat)
    return ob_pts_mat


def _W(h, q):
    return h.world(np.asarray(q, float).reshape(-1, 3))


def head_box(h):
    reg = H.load("base")[1]["regions"]
    q = _W(h, h.p[reg == 0])
    return q.min(0), q.max(0)


def flat_cap(h, col="#4b3a2c", dark=0.55):
    lo, hi = head_box(h); c, d = (lo + hi) / 2, hi - lo
    m = M.plain("tweed_" + h.name, col, rough=0.95, var=0.35, scale=90, bump=0.5, sheen=0.4)
    n, rings = 48, []
    line = hi[2] - 0.26 * d[2]
    if "hair" in h.parts:
        h.trim("hair", lambda q: q.z < line + 0.05 * d[2])
    # crown: puffed, leaning forward over the peak
    bm = bmesh.new()
    prof = [(1.00, 0.00), (1.03, 0.05), (1.14, 0.14), (1.15, 0.22), (0.98, 0.31), (0.60, 0.36), (0.02, 0.38)]
    for k, (r, z) in enumerate(prof):
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            fr = max(0.0, -math.sin(a))                        # 1 at the front (-Y)
            x, y = math.cos(a) * d[0] * 0.535 * r, math.sin(a) * d[1] * 0.525 * (r + 0.10 * fr * (z > 0.02))
            zz = z * (1 - 0.40 * fr * min(1.0, r)) + 0.10 * max(0.0, math.sin(a)) * (0.3 if z else 0)
            ring.append(bm.verts.new((x, y, zz * d[2] * 0.95)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    base = Vector((c[0], c[1] + 0.01 * d[1], hi[2] - 0.275 * d[2]))
    cap = obj(h.name + "_cap", bm, m, smooth=True, sub=1); cap.location = base; cap.rotation_euler = (R(-4), 0, 0)
    so = cap.modifiers.new("so", "SOLIDIFY"); so.thickness = 0.004
    bm = bmesh.new(); g = []                                   # peak
    for j in range(6):
        v = j / 5
        g.append([bm.verts.new((math.sin(t) * d[0] * (0.52 - 0.05 * v), -math.cos(t) * d[1] * (0.50 + 0.24 * v) , -d[2] * (0.005 + 0.055 * v ** 1.4) + 0.02 * d[2] * math.cos(t) * (1 - v)))
                  for t in np.linspace(-1.05, 1.05, 21)])
    for a, b in zip(g, g[1:]):
        for i in range(20):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    pk = obj(h.name + "_peak", bm, m, smooth=True, sub=1); pk.location = base + Vector((0, 0, 0.012)); so = pk.modifiers.new("so", "SOLIDIFY"); so.thickness = 0.008
    bt = ball(h.name + "_btn", 0.009, base + Vector((0, 0.01, 0.36 * d[2])), m)
    for o in (cap, pk, bt):
        bpy.context.view_layer.update(); mw = o.matrix_world.copy(); h.head_attach(o); o.matrix_basis = mw
    return cap


def shades(h, col="#0c0c10"):
    f = _face_pts(h); L, Rr = _W(h, f["eyeL"])[0], _W(h, f["eyeR"])[0]
    w = abs(L[0] - Rr[0]); lo, hi = head_box(h)
    fr, ln = M.plain("frame_" + h.name, col, rough=0.18, coat=1.0), M.plain("lens_" + h.name, "#15100d", rough=0.05, coat=1.0, spec=0.9)
    y = min(L[1], Rr[1]) - w * 0.47
    out = []
    for q in (L, Rr):
        s = 1 if q[0] > 0 else -1
        pts = []
        for i in range(40):
            a = 2 * math.pi * i / 40
            ca, sa = math.cos(a), math.sin(a)
            sq = (abs(ca) ** 3.2 + abs(sa) ** 3.2) ** (-1 / 3.2)
            pts.append((q[0] * 1.02 + ca * sq * w * 0.44, y + 0.16 * w * max(0.0, ca * s) ** 2, q[2] + sa * sq * w * (0.33 if sa > 0 else 0.35) + 0.02 * w * ca * s))
        out.append(tube(h.name + "_fr", pts, w * 0.030, fr, cyclic=True))
        bm = bmesh.new(); bm.faces.new([bm.verts.new((a_, b_ + 0.001, c_)) for a_, b_, c_ in pts]); out.append(obj(h.name + "_ln", bm, ln))
        out.append(tube(h.name + "_arm", [pts[0] if s > 0 else pts[20], (s * (hi[0] - lo[0]) * 0.435, y + w * 0.7, q[2] + 0.05 * w), (s * (hi[0] - lo[0]) * 0.445, L[1] + w * 1.55, q[2] + 0.02 * w)], w * 0.024, fr))
    out.append(tube(h.name + "_br", [(-w * 0.10, y, L[2] + 0.06 * w), (0, y - 0.004, L[2] + 0.10 * w), (w * 0.10, y, L[2] + 0.06 * w)], w * 0.030, fr))
    for o in out:
        h.head_attach(o)
    return out


def beard(h, col="#ece7dc", full=1.0, stache=True):
    """a full white beard grown out of the jaw: the face's own skin, pushed out and combed, so it moves with the mouth"""
    b, a = H.load("base"); p = h.p; reg = a["regions"]
    f = _face_pts(h); eye = (f["eyeL"] + f["eyeR"]) / 2
    q = a["faceVerts"].reshape(-1, 4).astype(int)
    q = q[(reg[q] <= 1).all(1)]
    c = p[q].mean(1)
    e = eye[1] - f["lip"][1]                                    # eyes to mouth: the unit of the face
    ew = abs(f["eyeL"][0] - f["eyeR"][0])
    dy = (c[:, 1] - f["lip"][1]) / e; dx = np.abs(c[:, 0]) / ew; dz = (c[:, 2] - eye[2]) / e
    jaw = (dy > -1.30) & (dy < np.where(dx > 0.62, np.clip((dx - 0.62) * 2.6, 0, 0.75) + 0.06, -0.20)) & (dz > np.where(dy > -0.25, -1.05, -1.65))
    mo = (dy > 0.13) & (dy < 0.42) & (dx < 0.62) & (dz > -0.3)
    keep = jaw | (mo if stache else False)
    q = q[keep]
    ids, inv = np.unique(q, return_inverse=True); inv = inv.reshape(-1, 4)
    P = p[ids]
    nr = np.zeros((len(p), 3)); al = a["faceVerts"].reshape(-1, 4).astype(int); al = al[(reg[al] <= 1).all(1)]
    fn = np.cross(p[al[:, 2]] - p[al[:, 0]], p[al[:, 3]] - p[al[:, 1]])
    for k in range(4):
        np.add.at(nr, al[:, k], fn)
    nr /= np.maximum(np.linalg.norm(nr, axis=1), 1e-9)[:, None]
    cnt = np.zeros(len(ids)); np.add.at(cnt, inv.ravel(), 1)    # rim points stay on the skin
    rim = cnt < 4
    y = (P[:, 1] - f["lip"][1]) / e
    th = np.where(y > 0.05, 0.10 + 0.05 * (np.abs(P[:, 0]) / ew < 0.45), 0.16 + 0.20 * np.clip(-y, 0, 1)) * e * full
    th[rim] = 0.012 * e
    Q = P + nr[ids] * th[:, None]
    Q[:, 1] -= np.clip(-y - 0.25, 0, 1) * 0.38 * e * full * ~rim
    rng = np.random.default_rng(5)
    Q += (np.sin(P[:, [0]] * 5 + P[:, [1]] * 2.2) * 0.012 + rng.normal(0, 0.003, (len(ids), 1))) * e * nr[ids] * (~rim)[:, None]
    name = "beard_" + h.name
    m = M.plain(name, col, rough=0.8, sheen=0.5, sss=0.1)
    N, L = m.node_tree.nodes, m.node_tree.links
    if "Wave Texture" not in N:
        tc, mp, w, bu, rp = (N.new("ShaderNode" + x) for x in ("TexCoord", "Mapping", "TexWave", "Bump", "ValToRGB"))
        bs = next(n for n in N if n.type == "BSDF_PRINCIPLED")
        mp.inputs["Scale"].default_value = (1, 0.55, 0.13); w.inputs["Scale"].default_value = 75; w.inputs["Distortion"].default_value = 9; w.inputs["Detail"].default_value = 3
        w.bands_direction = "X"
        L.new(tc.outputs["Object"], mp.inputs[0]); L.new(mp.outputs[0], w.inputs[0]); L.new(w.outputs[1], bu.inputs["Height"]); bu.inputs["Strength"].default_value = 0.7; bu.inputs["Distance"].default_value = 0.004
        cc = M.srgb(col); rp.color_ramp.elements[0].color = (*[v * 0.62 for v in cc], 1); rp.color_ramp.elements[1].color = (*cc, 1); rp.color_ramp.elements[1].position = 0.6
        L.new(w.outputs[1], rp.inputs[0]); L.new(rp.outputs[0], bs.inputs["Base Color"]); L.new(bu.outputs[0], bs.inputs["Normal"])
    ob = H._mesh(name, h.world(Q), np.full(len(q), 4), inv.ravel(), None, None, m)
    h._bind(ob, H._weights()[ids]); h._shape_keys(ob, lambda d: d[ids])
    ob.modifiers["sub"].render_levels = 2
    h.parts["beard"] = ob
    return ob


def hold(h, ob, side="R", loc=(0, 0, 0), rot=(0, 0, 0)):
    """put an object in a hand: loc is in the hand bone's own axes (y along the hand)"""
    ob.parent = h.rig; ob.parent_type = "BONE"; ob.parent_bone = "metacarpal2." + side
    ob.location, ob.rotation_euler = loc, [R(v) for v in rot]
    return ob


def grandpa(name="grandpa", glasses=True, **kw):
    a = dict(sex="male", age="old", height=1.72, head=1.46, eyes=1.7, outfit="toigo_male_double-breasted_suit", outfit_tint="#24242c", hair="short02",
             hair_col="#e9e5dc", brow_col="#f0ece4", morphs={"nose/nose-volume-incr": 0.6, "nose/nose-scale-vert-incr": 0.3, "head/head-fat-incr": 0.35}, shoes="shoes02")
    a.update(kw)
    h = H.Human(name, **a)
    beard(h); flat_cap(h)
    if glasses:
        shades(h)
    return h


# ------------------------------------------------------------------ animated setters (keys while the acting is written)
def move(o, loc=None, rot=None, scale=None):
    f = H.FRAME
    if loc is not None:
        o.location = loc
        if f is not None:
            o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [R(v) for v in rot]
        if f is not None:
            o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        if f is not None:
            o.keyframe_insert("scale", frame=f)


def val(block, path, v):
    """set block.path (a light's energy, a socket's default_value ...)"""
    setattr(block, path, v)
    if H.FRAME is not None:
        block.keyframe_insert(path, frame=H.FRAME)


def cam(o, loc, to, lens=None, roll=0.0, focus=None):
    o.location = loc; aim(o, to, roll)
    o.data.dof.focus_distance = (Vector(focus if focus is not None else to) - Vector(loc)).length
    if lens:
        o.data.lens = lens
    if H.FRAME is not None:
        f = H.FRAME
        o.rotation_mode = "XYZ"
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        o.data.dof.keyframe_insert("focus_distance", frame=f)
        if lens:
            o.data.keyframe_insert("lens", frame=f)


def mix(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b)) if hasattr(a, "__len__") else a + (b - a) * u


def ss(a, b, t):
    """smoothstep"""
    u = min(1.0, max(0.0, (t - a) / max(1e-6, b - a)))
    return u * u * (3 - 2 * u)
