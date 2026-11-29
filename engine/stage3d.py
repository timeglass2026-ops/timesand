"""TimeGlass 3D stage (Blender / bpy, headless, free).

Renders ONE cine story scene of a grandpa_engine script as PNG frames, plus meta.json with the screen position of
every actor's head and right hand per frame (the 2D engine draws captions, bubbles, tags and hourglasses on top).

    python3 stage3d.py job.json                                       # with `pip install bpy` (Python 3.13)
    Blender -b --python stage3d.py -- job.json                        # with the Blender app (e.g. on a Mac)

job.json: {"scene": {...cine scene...}, "dur": 2.5, "out": "dir", "fps": 30, "res": 0.5, "samples": 8, "seed": 0,
           "device": "CPU" | "METAL" | "CUDA" | "OPTIX", "idx": 3}

Look: everyone is a smooth black silhouette (the TimeGlass style), the sets are real 3D places with depth, light and
shadow. BACK THEN ("era": "then") is lit warm and vivid; TODAY is dark, cold, lit by screens.
Motion is continuous (all poses are smooth functions of time) with motion blur, so nothing looks choppy.
"""
import bpy, math, sys, os, json, random, time
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

W, H = 1080, 1920
CAM_D = 5.6            # camera distance
VIS_W = CAM_D * (30 * 1080 / 1920) / 30   # metres visible across the screen at the actors' line (y = 0)

def sm(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u
def px2x(px): return (px - 540) / 1080 * VIS_W

# ------------------------------------------------------------------ scene helpers
MATS = {}
def mat(name, col, emit=0.0, rough=0.6, metal=0.0, spec=0.5, alpha=1.0, trans=0.0):
    key = (name, tuple(col), emit, rough)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    try: b.inputs["Specular IOR Level"].default_value = spec
    except Exception: pass
    if trans:
        try: b.inputs["Transmission Weight"].default_value = trans
        except Exception: pass
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    MATS[key] = m
    return m

def _fin(o, m=None, parent=None, smooth=True):
    if m is not None:
        o.data.materials.clear(); o.data.materials.append(m)
    if parent is not None: o.parent = parent
    if smooth and o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = True
    return o

def box(loc, size, m, rot=(0, 0, 0), parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size
    if bevel:
        bpy.ops.object.transform_apply(scale=True)
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2
    return _fin(o, m, parent, smooth=bool(bevel))

def cyl(loc, r, depth, m, rot=(0, 0, 0), parent=None, verts=24, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=depth, vertices=verts, location=loc, rotation=rot)
    return _fin(bpy.context.object, m, parent)

def sphere(loc, r, m, scale=(1, 1, 1), parent=None, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.scale = scale
    return _fin(o, m, parent)

def plane(loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = (size[0], size[1], 1)
    return _fin(o, m, smooth=False)

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e

# ------------------------------------------------------------------ people
class Person:
    """Smooth silhouette person built from rounded segments on a joint hierarchy. Faces +X at yaw 0."""
    BUILD = {  # height, head radius factor, shoulder half-width, extras
        "dad": dict(h=1.80, head=0.115, sh=0.20, w=1.0),
        "mom": dict(h=1.68, head=0.112, sh=0.17, w=0.85, hair="pony", dress=True),
        "teen": dict(h=1.70, head=0.112, sh=0.18, w=0.85, hair="mop"),
        "child": dict(h=1.18, head=0.135, sh=0.14, w=0.80, hair="tuft"),
        "grandma": dict(h=1.60, head=0.11, sh=0.17, w=0.95, hair="bun", dress=True),
        "grandpa": dict(h=1.74, head=0.115, sh=0.19, w=1.0, cap=True, beard=True),
    }
    def __init__(s, name, who, M):
        b = dict(Person.BUILD.get(who, Person.BUILD["dad"])); s.b = b; s.who = who
        k = b["h"] / 1.75; s.k = k; w = b["w"]
        if who == "child":
            legk = 0.86      # shorter legs, bigger head
        else:
            legk = 1.0
        s.leg = 0.46 * k * legk
        s.hip_h = 2 * s.leg + 0.05 * k
        s.root = empty(name)
        s.hip = empty(name + "_hip", (0, 0, s.hip_h), s.root)
        torso_len = (b["h"] - s.hip_h - 2 * b["head"] * (1.0 if who != "child" else 0.95) - 0.06 * k)
        s.torso_len = torso_len
        sphere((0, 0, torso_len * 0.5), 0.5, M, scale=(0.27 * k * w, 2 * b["sh"] * 0.95, torso_len * 1.08), parent=s.hip)
        sphere((0, 0, 0.02), 0.5, M, scale=(0.25 * k * w, 2 * b["sh"] * 0.9, 0.24 * k), parent=s.hip)   # pelvis
        if b.get("dress"):
            cyl((0, 0, -0.22 * k), 0.15 * k, 0.5 * k, M, parent=s.hip, r2=0.29 * k)
            o = bpy.context.object; o.rotation_euler = (math.pi, 0, 0); o.location = (0, 0, -0.2 * k)
        s.chest = empty(name + "_ch", (0, 0, torso_len * 0.92), s.hip)
        sphere((0, 0, 0), 0.5, M, scale=(0.2 * k, 2 * b["sh"] + 0.05 * k, 0.14 * k), parent=s.chest)          # shoulders
        s.neck = empty(name + "_nk", (0, 0, 0.04 * k), s.chest)
        cyl((0, 0, 0.04 * k), 0.045 * k, 0.1 * k, M, parent=s.neck, verts=16)
        hr = b["head"] * (1.18 if who != "child" else 1.2)
        s.head = empty(name + "_hd", (0, 0, 0.1 * k + hr * 0.95), s.neck)
        s.head_r = hr
        sphere((0, 0, 0), hr, M, scale=(1.05, 0.92, 1.08), parent=s.head)
        sphere((hr * 0.95, 0, -hr * 0.12), hr * 0.18, M, scale=(1.2, 0.8, 1.2), parent=s.head, seg=12)       # nose
        if b.get("cap"):
            cyl((0.01, 0, hr * 0.62), hr * 1.05, hr * 0.35, M, parent=s.head)
            cyl((hr * 0.7, 0, hr * 0.5), hr * 0.65, hr * 0.08, M, parent=s.head)                            # brim
            bpy.context.object.scale = (1.0, 0.95, 1)
        if b.get("beard"):
            sphere((hr * 0.55, 0, -hr * 0.62), hr * 0.62, M, scale=(1.0, 1.1, 1.05), parent=s.head)
        hair = b.get("hair")
        if hair == "pony":
            sphere((-hr * 1.05, 0, hr * 0.15), hr * 0.42, M, scale=(1, 0.8, 1.5), parent=s.head)
            sphere((-hr * 0.2, 0, hr * 0.35), hr * 1.02, M, scale=(1.05, 1.0, 0.85), parent=s.head)
        elif hair == "bun":
            sphere((-hr * 0.6, 0, hr * 0.75), hr * 0.45, M, parent=s.head)
        elif hair == "mop":
            sphere((-hr * 0.1, 0, hr * 0.35), hr * 1.07, M, scale=(1.08, 1.04, 0.85), parent=s.head)
        elif hair == "tuft":
            sphere((hr * 0.3, 0, hr * 0.85), hr * 0.35, M, scale=(1.4, 1, 0.8), parent=s.head)
        s.L = {}
        for side, sg in (("L", 1), ("R", -1)):
            sh = empty(name + "sh" + side, (0, sg * b["sh"], -0.02 * k), s.chest)
            ua = 0.29 * k * (0.92 if who == "child" else 1)
            la = 0.27 * k * (0.92 if who == "child" else 1)
            s._seg(name + "ua" + side, ua, 0.062 * k * w, M, sh)
            el = empty(name + "el" + side, (0, 0, -ua), sh)
            s._seg(name + "la" + side, la, 0.052 * k * w, M, el)
            hand = empty(name + "hn" + side, (0, 0, -la - 0.04 * k), el)
            sphere((0, 0, 0), 0.05 * k, M, scale=(1.1, 0.8, 1.3), parent=hand, seg=12)
            hp = empty(name + "hp" + side, (0, sg * 0.1 * k, 0), s.hip)
            s._seg(name + "th" + side, s.leg, 0.1 * k * w, M, hp)
            kn = empty(name + "kn" + side, (0, 0, -s.leg), hp)
            s._seg(name + "sn" + side, s.leg, 0.072 * k * w, M, kn)
            ft = empty(name + "ft" + side, (0, 0, -s.leg), kn)
            sphere((0.07 * k, 0, -0.035 * k), 0.5, M, scale=(0.25 * k, 0.1 * k, 0.08 * k), parent=ft, seg=16)
            s.L[side] = dict(sh=sh, el=el, hand=hand, hp=hp, kn=kn, ft=ft)
        s.props = {}

    def _seg(s, name, length, r, M, parent):
        cyl((0, 0, -length / 2), r, length, M, parent=parent, verts=16)
        sphere((0, 0, 0), r, M, parent=parent, seg=16)
        sphere((0, 0, -length), r * 0.95, M, parent=parent, seg=16)

    def joints(s):
        out = [s.root, s.hip, s.chest, s.neck, s.head]
        for L in s.L.values(): out += [L["sh"], L["el"], L["hp"], L["kn"], L["ft"]]
        return out

    def apply(s, P, frame):
        """P: pose dict (see neutral()). Inserts keyframes so motion blur sees the movement."""
        s.root.location = (P["x"], P["y"], P["z"]); s.root.rotation_euler = (0, 0, P["yaw"])
        s.hip.rotation_euler = (P.get("hip_roll", 0), P.get("hip_pitch", 0), P.get("hip_yaw", 0))
        s.chest.rotation_euler = (P.get("roll", 0), P.get("lean", 0), P.get("twist", 0))
        s.neck.rotation_euler = (0, P.get("neck", 0), 0)
        s.head.rotation_euler = (P.get("head_roll", 0), P.get("head", 0), P.get("head_yaw", 0))
        for side, sg in (("L", 1), ("R", -1)):
            L = s.L[side]
            L["sh"].rotation_euler = (sg * P[side + "abd"], P[side + "arm"], 0)
            L["el"].rotation_euler = (0, P[side + "elb"], 0)
            L["hp"].rotation_euler = (sg * P.get(side + "legabd", 0), P[side + "leg"], 0)
            L["kn"].rotation_euler = (0, P[side + "knee"], 0)
            L["ft"].rotation_euler = (0, P.get(side + "foot", 0), 0)
        for o in s.joints():
            o.keyframe_insert("rotation_euler", frame=frame)
        s.root.keyframe_insert("location", frame=frame)

def neutral(x=0.0, y=0.0, yaw=0.0):
    P = dict(x=x, y=y, z=0.0, yaw=yaw, lean=0.0, roll=0.0, twist=0.0, head=0.0, neck=0.0)
    for sd in "LR":
        P.update({sd + "abd": 0.08, sd + "arm": 0.05, sd + "elb": -0.15, sd + "leg": 0.0, sd + "knee": 0.02})
    return P

# ---- motion library: every function is smooth in t -------------------------------------------------
def gait(P, ph, amp, knee, arm, elb, bob, k, run=False):
    s = math.sin(ph)
    for sd, sg in (("L", 1), ("R", -1)):
        sw = s * sg
        P[sd + "leg"] = -amp * sw
        # knee bends while the leg swings forward (back half of the cycle)
        P[sd + "knee"] = knee * max(0.0, math.sin(ph + sg * 0 - (0 if sg > 0 else math.pi) - 0.9)) + 0.1
        P[sd + "foot"] = 0.25 * max(0, -sw) if run else 0.1 * max(0, -sw)
        P[sd + "arm"] = arm * sw
        P[sd + "elb"] = -elb - (0.25 * max(0, sw) if run else 0.1 * max(0, sw))
        P[sd + "abd"] = 0.1
    P["z"] += bob * abs(math.cos(ph)) * k - (0.02 * k if run else 0.0)
    P["roll"] = 0.04 * math.sin(ph)
    P["twist"] = -0.12 * s if run else -0.06 * s

def sit_pose(P, k, seat_h, hip_h):
    P["z"] = seat_h - hip_h + 0.02
    for sd in "LR":
        P[sd + "leg"] = -1.45; P[sd + "knee"] = 1.45; P[sd + "foot"] = 0.0
    P["lean"] = 0.05

def ball_path(a, b, u, height):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u) + height * 4 * u * (1 - u))

# ------------------------------------------------------------------ sets
DAY = {"park_day", "beach_day", "garden_day", "living_day", "kitchen_morning", "school_stage"}
SUNSET = {"park_sunset", "beach_sunset", "city_dusk"}
NIGHT = {"living_evening", "office_night", "city_rain", "hospital_night", "bedroom_dawn"}
OUTDOOR = {"park_day", "park_sunset", "beach_day", "beach_sunset", "garden_day", "city_dusk", "city_rain"}

SKIES = {   # bottom (horizon) -> top
    "day": [(0.0, (1.0, 0.85, 0.6)), (0.05, (1.0, 0.9, 0.75)), (0.14, (0.68, 0.82, 1.0)), (0.32, (0.4, 0.62, 0.98)), (0.5, (0.3, 0.5, 0.92))],
    "sunset": [(0.0, (1.0, 0.62, 0.18)), (0.05, (1.0, 0.42, 0.16)), (0.13, (0.88, 0.26, 0.32)), (0.26, (0.42, 0.16, 0.45)), (0.5, (0.12, 0.07, 0.28))],
    "dusk": [(0.0, (0.95, 0.45, 0.35)), (0.07, (0.55, 0.28, 0.45)), (0.2, (0.18, 0.14, 0.35)), (0.5, (0.05, 0.05, 0.14))],
    "night": [(0.0, (0.12, 0.16, 0.26)), (0.12, (0.05, 0.07, 0.15)), (0.5, (0.01, 0.015, 0.04))],
    "dawn": [(0.0, (1.0, 0.7, 0.5)), (0.08, (0.6, 0.55, 0.7)), (0.25, (0.25, 0.3, 0.5)), (0.5, (0.1, 0.12, 0.25))],
}

def world(kind, strength=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(sep.outputs[2], cr.inputs[0])
    stops = SKIES[kind]; el = cr.color_ramp.elements
    el[0].position = stops[0][0]; el[0].color = (*stops[0][1], 1)
    el[1].position = stops[-1][0]; el[1].color = (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    nt.links.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength

def sun(rot, energy, color, angle=2.0):
    bpy.ops.object.light_add(type="SUN", rotation=rot); o = bpy.context.object
    o.data.energy = energy; o.data.color = color; o.data.angle = math.radians(angle)
    return o

def point(loc, energy, color, r=0.1):
    bpy.ops.object.light_add(type="POINT", location=loc); o = bpy.context.object
    o.data.energy = energy; o.data.color = color; o.data.shadow_soft_size = r
    return o

def area(loc, rot, energy, color, size=2.0):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); o = bpy.context.object
    o.data.energy = energy; o.data.color = color; o.data.size = size
    return o

def ground(col, rough=0.9, size=400):
    return plane((0, 60, 0), (size, size), mat("ground", col, rough=rough))

def tree(x, y, s, M_trunk, M_leaf, rng):
    cyl((x, y, 1.4 * s), 0.18 * s, 2.8 * s, M_trunk, r2=0.12 * s, verts=10)
    for j in range(4):
        sphere((x + rng.uniform(-0.9, 0.9) * s, y + rng.uniform(-0.6, 0.6) * s, (3.2 + rng.uniform(0, 1.1)) * s),
               rng.uniform(1.0, 1.5) * s, M_leaf, scale=(1, 1, 0.85), seg=14)

def clouds(rng, col, emit, n=7):
    m = mat("cloud", col, emit=emit, rough=1.0)
    for i in range(n):
        x = rng.uniform(-40, 40); y = rng.uniform(60, 110); z = rng.uniform(16, 34)
        for j in range(5):
            sphere((x + j * 2.6 - 5, y + rng.uniform(-1, 1), z + rng.uniform(-0.6, 1.4) - abs(j - 2) * 0.6), rng.uniform(2.2, 3.4), m, scale=(1.3, 1, 0.8), seg=14)

def fairy_lights(x0, x1, y, z, sag, M=None, n=18, col=(1.0, 0.75, 0.4), light=True):
    bulb = mat("fairy", col, emit=14)
    wire = mat("wire", (0.02, 0.02, 0.02))
    for i in range(n + 1):
        u = i / n; x = lerp(x0, x1, u); zz = z - sag * 4 * u * (1 - u)
        sphere((x, y, zz - 0.05), 0.035, bulb, seg=8)
    if light:
        point(((x0 + x1) / 2, y - 0.3, z - sag), 25, col, 1.0)

def flowers(rng, x0, x1, y0, y1, n=80):
    cols = [(1.0, 0.35, 0.45), (1.0, 0.8, 0.25), (0.75, 0.5, 1.0), (1, 1, 1), (1.0, 0.55, 0.2)]
    ms = [mat("fl%d" % i, c, rough=0.6, emit=0.15) for i, c in enumerate(cols)]
    for i in range(n):
        sphere((rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0.06, 0.16)), rng.uniform(0.05, 0.08), rng.choice(ms), seg=8)

def bush(x, y, s, M, rng):
    for j in range(3):
        sphere((x + rng.uniform(-0.5, 0.5) * s, y, rng.uniform(0.25, 0.45) * s), rng.uniform(0.4, 0.6) * s, M, seg=12)

def lamp_post(x, y, M, light_col=None, energy=0):
    cyl((x, y, 1.75), 0.05, 3.5, M, verts=10)
    box((x + 0.25, y, 3.45), (0.6, 0.08, 0.06), M)
    if light_col:
        sphere((x + 0.5, y, 3.35), 0.12, mat("bulb", light_col, emit=30), seg=12)
        point((x + 0.5, y, 3.2), energy, light_col, 0.2)

def bench(x, y, M, yaw=0):
    box((x, y, 0.45), (1.6, 0.45, 0.06), M, rot=(0, 0, yaw))
    box((x, y + 0.2, 0.75), (1.6, 0.06, 0.4), M, rot=(0, 0, yaw))
    for dx in (-0.7, 0.7):
        box((x + dx, y, 0.22), (0.06, 0.4, 0.45), M)

def goal(x, y, M):
    for yy in (-1.6, 1.6):
        cyl((x, y + yy, 1.0), 0.05, 2.0, M, verts=12)
    cyl((x, y, 2.0), 0.05, 3.2, M, rot=(math.radians(90), 0, 0), verts=12)
    net = mat("net", (0.9, 0.9, 0.9), rough=0.8)
    for i in range(9):
        cyl((x + 0.5, y - 1.6 + i * 0.4, 1.0), 0.008, 2.2, net, rot=(0, math.radians(-14), 0), verts=6)

def house_wall(x0, x1, y, h, M_wall, M_win, M_frame, windows=()):
    box(((x0 + x1) / 2, y, h / 2), (x1 - x0, 0.3, h), M_wall)
    for wx, wz, ww, wh in windows:
        box((wx, y - 0.16, wz), (ww, 0.02, wh), M_win)
        box((wx, y - 0.18, wz), (ww + 0.12, 0.03, 0.08), M_frame)
        box((wx, y - 0.18, wz), (0.06, 0.03, wh), M_frame)

def room(back_y, width, height, M_wall, M_floor, M_ceiling, window=None, M_glass=None, M_frame=None):
    """interior: floor, back wall with a window opening (x, z, w, h), side walls and ceiling"""
    plane((0, back_y / 2, 0), (width + 6, back_y + 16), M_floor)
    plane((0, back_y / 2, height), (width + 6, back_y + 16), M_ceiling, rot=(math.pi, 0, 0))
    for sx in (-1, 1):
        box((sx * width / 2, back_y / 2, height / 2), (0.2, back_y + 16, height), M_wall)
    if window:
        wx, wz, ww, wh = window
        # wall pieces around the opening
        box((0, back_y, (wz - wh / 2) / 2), (width, 0.2, wz - wh / 2), M_wall)
        box((0, back_y, (height + wz + wh / 2) / 2), (width, 0.2, height - wz - wh / 2), M_wall)
        lw = wx - ww / 2 + width / 2; rw = width / 2 - (wx + ww / 2)
        box((-width / 2 + lw / 2, back_y, wz), (lw, 0.2, wh), M_wall)
        box((width / 2 - rw / 2, back_y, wz), (rw, 0.2, wh), M_wall)
        for dz in (-wh / 2, 0, wh / 2):
            box((wx, back_y - 0.05, wz + dz), (ww, 0.12, 0.07), M_frame)
        for dx in (-ww / 2, 0, ww / 2):
            box((wx + dx, back_y - 0.05, wz), (0.07, 0.12, wh), M_frame)
    else:
        box((0, back_y, height / 2), (width, 0.2, height), M_wall)

def skyline(y0, rng, M_bld, lit_col, n=26, lit=0.35, x_span=40, hmin=6, hmax=26, emit=6):
    win = mat("win_lit", lit_col, emit=emit)
    for i in range(n):
        x = -x_span / 2 + i * x_span / n + rng.uniform(-0.5, 0.5)
        h = rng.uniform(hmin, hmax); wdt = x_span / n * rng.uniform(0.8, 1.0); y = y0 + rng.uniform(0, 8)
        box((x, y, h / 2), (wdt, 4, h), M_bld)
        for r_ in range(int(h / 2.2)):
            for c in range(max(1, int(wdt / 1.4))):
                if rng.random() < lit:
                    box((x - wdt / 2 + 0.7 + c * 1.4, y - 2.02, 1.5 + r_ * 2.2), (0.7, 0.02, 0.9), win)

def sofa(x, y, M, yaw=0, w=2.0):
    box((x, y, 0.25), (w, 0.85, 0.5), M, bevel=0.08)
    box((x, y + 0.38, 0.65), (w, 0.2, 0.8), M, bevel=0.08)
    for sx in (-1, 1):
        box((x + sx * (w / 2 - 0.1), y, 0.45), (0.22, 0.85, 0.5), M, bevel=0.06)

def table(x, y, M, w=1.6, d=0.9, h=0.75):
    box((x, y, h), (w, d, 0.06), M, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((x + sx * (w / 2 - 0.08), y + sy * (d / 2 - 0.08), h / 2), (0.06, 0.06, h), M)

def chair(x, y, M, face=1):
    box((x, y, 0.45), (0.45, 0.45, 0.05), M)
    box((x - face * 0.22, y, 0.75), (0.05, 0.45, 0.6), M)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((x + sx * 0.19, y + sy * 0.19, 0.22), (0.04, 0.04, 0.45), M)

def armchair(x, y, M, face=1):
    box((x, y, 0.25), (0.9, 0.85, 0.45), M, bevel=0.1)
    box((x - face * 0.4, y, 0.7), (0.2, 0.85, 0.9), M, bevel=0.08)
    for sy in (-1, 1):
        box((x, y + sy * 0.38, 0.5), (0.9, 0.16, 0.35), M, bevel=0.06)

def desk(x, y, face, M, screen_col=(0.55, 0.75, 1.0), emit=6):
    """desk in front of a seated person facing `face` (+1 = +X); monitor glows"""
    dx = x + face * 0.62
    box((dx, y, 0.74), (0.75, 1.3, 0.05), M)
    for sy in (-1, 1):
        box((dx, y + sy * 0.6, 0.37), (0.7, 0.04, 0.74), M)
    box((dx + face * 0.22, y, 1.08), (0.04, 0.62, 0.38), M)
    box((dx + face * 0.195, y, 1.08), (0.012, 0.56, 0.32), mat("screen", screen_col, emit=emit))
    point((dx + face * 0.0, y, 1.15), 25, screen_col, 0.3)

# ------------------------------------------------------------------ build one set
class Stage:
    pass

def build_set(name, era, rng, football=False):
    st = Stage(); st.seat_h = 0.45; st.seat = "chair"; st.floor_items = []
    then = era == "then"
    SIL_DAY = (0.07, 0.04, 0.05)          # warm plum-brown storybook silhouettes
    st.sil = mat("sil", SIL_DAY if name in DAY else (0.012, 0.007, 0.012), rough=0.85, spec=0.2)
    dark = mat("dark", (0.02, 0.02, 0.025), rough=0.8)
    if name in ("park_day", "park_sunset", "garden_day"):
        sunset = name == "park_sunset"
        world("sunset" if sunset else "day", 1.3 if sunset else 1.0)
        g_col = (0.07, 0.08, 0.02) if sunset else (0.2, 0.4, 0.06)
        ground(g_col)
        leaf = mat("leaf", (0.04, 0.04, 0.04) if sunset else (0.16, 0.4, 0.07), rough=0.9)
        trunk = mat("trunk", (0.04, 0.03, 0.02) if sunset else (0.18, 0.11, 0.06), rough=0.9)
        if not sunset:
            sun((math.radians(-78), 0, math.radians(12)), 2.2, (1, 0.72, 0.45), 4)      # warm rim light from behind
        if sunset:
            sphere((3, 160, 7), 10, mat("sunm", (1.0, 0.72, 0.35), emit=22))
            sun((math.radians(-84), 0, math.radians(-4)), 4.5, (1, 0.6, 0.32), 3)
        else:
            sun((math.radians(-66), 0, math.radians(-35)), 4.2, (1, 0.82, 0.6), 3)
        if name == "garden_day":
            wall = mat("wall", (0.85, 0.72, 0.55), rough=0.8)
            house_wall(-9, 1.5, 7.5, 5.5, wall, mat("glass", (0.55, 0.7, 0.85), rough=0.1, spec=0.8),
                       mat("frame", (0.95, 0.95, 0.92)), windows=[(-5.5, 2.2, 1.4, 1.6), (-1.8, 2.2, 1.4, 1.6)])
            box((-3.8, 7.3, 1.1), (1.0, 0.1, 2.2), mat("door", (0.45, 0.2, 0.1)))
            box((-4, 7.4, 5.8), (11.5, 3.5, 0.3), mat("roof", (0.55, 0.18, 0.1)), rot=(math.radians(-18), 0, 0))
            fence = mat("fence", (0.92, 0.88, 0.8), rough=0.8)
            for i in range(30):
                box((1.8 + i * 0.32, 6.0, 0.55), (0.14, 0.05, 1.1), fence)
            box((6.5, 5.97, 0.8), (9.6, 0.04, 0.1), fence); box((6.5, 5.97, 0.3), (9.6, 0.04, 0.1), fence)
            fl = [mat("f%d" % i, c, rough=0.6) for i, c in enumerate([(0.95, 0.2, 0.25), (1.0, 0.75, 0.1), (0.9, 0.4, 0.8), (1, 1, 1)])]
            for i in range(60):
                sphere((rng.uniform(-8, 8), rng.uniform(4.2, 5.6), rng.uniform(0.15, 0.4)), 0.09, rng.choice(fl), seg=8)
            for i in range(7):
                bush(-8 + i * 2.6, 5.4, 0.8, leaf, rng)
            tree(5.5, 12, 1.3, trunk, leaf, rng); tree(-12, 14, 1.4, trunk, leaf, rng)
            # clothesline
            for xx in (2.0, 7.5):
                cyl((xx, 3.5, 1.1), 0.04, 2.2, dark if sunset else trunk, verts=8)
            cyl((4.75, 3.5, 2.1), 0.01, 5.5, mat("rope", (0.9, 0.9, 0.9)), rot=(0, math.radians(90), 0), verts=6)
            for i, c in enumerate([(0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (1, 0.9, 0.3), (1, 1, 1)]):
                box((2.8 + i * 1.2, 3.5, 1.75), (0.7, 0.02, 0.65), mat("cloth%d" % i, c, rough=0.9))
        else:
            for i in range(26):
                x = rng.uniform(-30, 30); y = rng.uniform(16, 45)
                tree(x, y, rng.uniform(0.9, 1.4), trunk, leaf, rng)
            for i in range(6):
                bush(rng.uniform(-14, 14), rng.uniform(8, 12), 1.0, leaf, rng)
            path = mat("path", (0.75, 0.62, 0.45) if not sunset else (0.25, 0.15, 0.1), rough=0.95)
            plane((0, 6.5, 0.005), (80, 1.6), path)
            bench(-4.2, 7.2, mat("bench", (0.4, 0.25, 0.12) if not sunset else (0.05, 0.03, 0.02)))
            lamp_post(5.5, 7.6, dark, (1, 0.8, 0.5) if sunset else None, 60)
            lamp_post(-9, 7.6, dark, (1, 0.8, 0.5) if sunset else None, 60)
            hill = mat("hill", (0.08, 0.2, 0.06) if not sunset else (0.08, 0.04, 0.08), rough=1)
            for i in range(5):
                sphere((-60 + i * 30, 120, -18), 32, hill, scale=(1.6, 1, 1), seg=24)
            flowers(rng, -6, 6, 3.0, 9, n=90)
            fairy_lights(-6.5, -2.0, 7.6, 2.9, 0.5, light=sunset)
            if football:
                goal(2.3, 2.2, mat("white", (0.95, 0.95, 0.95), rough=0.4) if not sunset else dark)
        clouds(rng, (1.0, 0.97, 0.93) if not sunset else (1.0, 0.55, 0.55), 0.6 if not sunset else 0.8)
        if name == "garden_day":
            fairy_lights(1.8, 7.5, 5.9, 2.4, 0.5, light=False)
        st.outdoor = True
    elif name in ("beach_day", "beach_sunset"):
        sunset = name == "beach_sunset"
        world("sunset" if sunset else "day", 1.3 if sunset else 1.0)
        ground((0.5, 0.36, 0.18) if not sunset else (0.3, 0.17, 0.12), rough=1.0)
        sea = mat("sea", (0.01, 0.12, 0.25) if not sunset else (0.12, 0.06, 0.12), rough=0.15, spec=0.6)
        plane((0, 105, 0.03), (600, 196), sea)
        plane((0, 6.6, 0.02), (600, 0.5), mat("foam", (0.95, 0.95, 0.95), rough=0.6))
        if sunset:
            sphere((-4, 170, 5), 11, mat("sunm", (1.0, 0.7, 0.32), emit=25))
            sun((math.radians(-85), 0, math.radians(4)), 4.5, (1, 0.58, 0.3), 3)
        else:
            sun((math.radians(-66), 0, math.radians(30)), 4.2, (1, 0.84, 0.62), 3)
            sun((math.radians(-78), 0, math.radians(-12)), 2.2, (1, 0.72, 0.45), 4)
        isl = mat("isl", (0.15, 0.3, 0.25) if not sunset else (0.1, 0.04, 0.1), rough=1)
        sphere((-35, 140, -6), 14, isl, scale=(2.2, 1, 0.9)); sphere((40, 150, -8), 12, isl, scale=(2.5, 1, 0.9))
        pole = mat("pole", (0.9, 0.9, 0.9))
        cyl((-5.2, 5.0, 1.2), 0.035, 2.4, pole, verts=8)
        cyl((-5.2, 5.0, 2.35), 1.3, 0.45, mat("umb", (0.95, 0.25, 0.25) if not sunset else (0.08, 0.02, 0.03), rough=0.7), r2=0.05)
        box((-4.1, 4.6, 0.04), (1.0, 1.8, 0.04), mat("towel", (0.2, 0.55, 0.95) if not sunset else (0.05, 0.03, 0.06)))
        # palm
        tr = mat("palm", (0.3, 0.2, 0.1) if not sunset else (0.02, 0.01, 0.02))
        lf = mat("palmleaf", (0.1, 0.45, 0.1) if not sunset else (0.02, 0.01, 0.02))
        for i in range(8):
            cyl((7.5 + i * 0.08, 6.0, 0.4 + i * 0.75), 0.17 - i * 0.008, 0.8, tr, rot=(0, math.radians(6), 0), verts=10)
        for a in range(7):
            ang = a / 7 * 2 * math.pi
            o = sphere((8.1 + 1.0 * math.cos(ang), 6.0 + 1.0 * math.sin(ang), 6.1), 0.5, lf, scale=(2.6, 0.5, 0.12), seg=12)
            o.rotation_euler = (0, math.radians(18), ang)
        clouds(rng, (1.0, 0.97, 0.93) if not sunset else (1.0, 0.55, 0.55), 0.6 if not sunset else 0.8)
        st.outdoor = True
    elif name in ("city_dusk", "city_rain"):
        rain = name == "city_rain"
        world("dusk" if not rain else "night", 0.9 if not rain else 0.5)
        ground((0.02, 0.02, 0.025), rough=0.25 if rain else 0.6)
        plane((0, 2.2, 0.08), (300, 3.2), mat("walk", (0.08, 0.08, 0.09) if not rain else (0.04, 0.045, 0.06), rough=0.3 if rain else 0.8))
        bld = mat("bld", (0.03, 0.03, 0.045), rough=0.8)
        skyline(22, rng, bld, (1.0, 0.75, 0.45) if not rain else (0.75, 0.85, 1.0), n=22, lit=0.3, emit=5, hmin=10, hmax=34)
        wins = [(-10 + c * 2.6, 1.5 if r_ == 0 else 4.6 + (r_ - 1) * 2.6, 1.6 if r_ == 0 else 1.0, 1.8 if r_ == 0 else 1.2) for c in range(9) for r_ in range(1) if rng.random() < 0.85]
        house_wall(-30, 30, 11.0, 3.6, mat("shop", (0.05, 0.05, 0.06), rough=0.7), mat("shopwin", (1.0, 0.7, 0.4) if not rain else (0.55, 0.75, 1.0), emit=1.1),
                   mat("sframe", (0.02, 0.02, 0.02)), windows=wins)
        lc = (1.0, 0.7, 0.4) if not rain else (0.7, 0.85, 1.0)
        for xx in (-4.5, 3.2, 11):
            lamp_post(xx, 4.2, dark, lc, 160)
        plane((0, 1.0, 0.004), (300, 0.12), mat("line", (0.7, 0.65, 0.5), rough=0.6))
        if not rain:
            sphere((14, 170, 2), 8, mat("sunm", (1.0, 0.45, 0.3), emit=12))
        sun((math.radians(-80), 0, math.radians(-10)), 0.8 if not rain else 0.25, (1, 0.5, 0.35) if not rain else (0.6, 0.7, 1.0), 3)
        # parked car silhouettes
        car = mat("car", (0.02, 0.02, 0.03), rough=0.3, spec=0.9)
        for cx in (-10, 8.5):
            box((cx, -0.6 + 3.6, 0.55), (4.2, 1.8, 0.8), car, bevel=0.2); box((cx - 0.3, 3.0, 1.15), (2.2, 1.6, 0.6), car, bevel=0.2)
        st.outdoor = True; st.rain = rain
    else:
        # ---------------- interiors
        st.outdoor = False
        W_, BY, HT = 9.0, 3.4, 2.9
        if name in ("living_day", "kitchen_morning", "school_stage"):
            world("day", 1.0)
            wall = mat("wallp", (0.92, 0.78, 0.6) if name == "living_day" else (0.95, 0.9, 0.78), rough=0.85)
            floor = mat("wood", (0.45, 0.26, 0.13), rough=0.45)
            room(BY, W_, HT, wall, floor, mat("ceil", (0.95, 0.93, 0.9)), window=(1.2, 1.55, 2.6, 1.6),
                 M_frame=mat("wframe", (0.98, 0.98, 0.96)))
            plane((1.2, BY + 6, 1.5), (30, 12), mat("outside", (0.7, 0.85, 1.0), emit=1.3), rot=(math.radians(90), 0, 0))
            tree(-1.5, BY + 5, 1.0, mat("trunk", (0.25, 0.15, 0.08)), mat("leaf", (0.15, 0.45, 0.1)), rng)
            sun((math.radians(-62), 0, math.radians(-160)), 5.0, (1, 0.88, 0.7), 1.5)
            area((1.2, BY - 0.4, 1.6), (math.radians(90), 0, 0), 90, (1, 0.9, 0.75), 2.6)
            area((0, -2, 2.6), (0, 0, 0), 120, (1, 0.9, 0.75), 4)
            fairy_lights(-4.2, 4.2, BY - 0.15, HT - 0.15, 0.35, n=26)
            if name == "living_day":
                sofa(-2.4, 2.4, mat("sofa", (0.75, 0.25, 0.2), rough=0.9), w=2.2)
                box((2.9, 2.9, 0.45), (0.9, 0.4, 0.9), mat("shelf", (0.5, 0.3, 0.15)))
                for i, c in enumerate([(0.9, 0.3, 0.2), (0.2, 0.5, 0.9), (0.95, 0.8, 0.2)]):
                    box((-3.2 + i * 0.9, BY - 0.12, 2.0), (0.6, 0.04, 0.45), mat("pic%d" % i, c))
                cyl((3.0, 3.0, 1.2), 0.18, 0.3, mat("lampsh", (1, 0.9, 0.7), emit=1.5), r2=0.1)
                cyl((-1.4, 2.0, 0.5), 0.12, 0.3, mat("plant", (0.6, 0.35, 0.2)))
                sphere((-1.4, 2.0, 0.85), 0.35, mat("leafi", (0.15, 0.45, 0.1)))
                box((0.2, 1.2, 0.01), (3.2, 2.0, 0.02), mat("rug", (0.85, 0.55, 0.25), rough=1))
            elif name == "kitchen_morning":
                cab = mat("cab", (0.35, 0.6, 0.55), rough=0.6)
                box((-2.7, BY - 0.35, 0.45), (3.2, 0.6, 0.9), cab); box((-2.7, BY - 0.35, 0.92), (3.3, 0.65, 0.05), mat("top", (0.9, 0.88, 0.85), rough=0.3))
                box((-2.7, BY - 0.2, 2.2), (3.2, 0.35, 0.7), cab)
                table(0.6, 1.6, mat("tablew", (0.6, 0.38, 0.2)), w=1.8, d=1.0)
                for i, c in enumerate([(0.95, 0.4, 0.2), (1, 1, 1), (0.95, 0.85, 0.3)]):
                    cyl((0.1 + i * 0.5, 1.6, 0.83), 0.07, 0.12, mat("cup%d" % i, c))
                cyl((0.6, 1.6, 2.4), 0.25, 0.25, mat("pend", (1, 0.85, 0.6), emit=4), r2=0.05)
                point((0.6, 1.6, 2.2), 60, (1, 0.8, 0.55), 0.2)
                sphere((-3.6, BY - 0.35, 1.05), 0.12, mat("fruit", (0.95, 0.5, 0.1)))
            else:
                curtain = mat("curtain", (0.65, 0.05, 0.08), rough=0.9)
                for sx in (-1, 1):
                    box((sx * 3.8, BY - 0.5, 1.5), (1.6, 0.2, 3.0), curtain)
                box((0, 1.0, 0.25), (8, 4.5, 0.5), mat("stage", (0.4, 0.22, 0.1), rough=0.5))
                st.floor_z = 0.5
        elif name in ("living_evening", "bedroom_dawn", "hospital_night", "office_night"):
            dawn = name == "bedroom_dawn"
            world("dawn" if dawn else "night", 0.4 if dawn else 0.25)
            wall = mat("wallp", (0.12, 0.13, 0.17), rough=0.85)
            floor = mat("wood", (0.06, 0.05, 0.05), rough=0.4)
            room(BY, W_, HT, wall, floor, mat("ceil", (0.1, 0.1, 0.12)), window=(1.6, 1.55, 2.4, 1.6),
                 M_frame=mat("wframe", (0.05, 0.05, 0.06)))
            rngw = random.Random(7)
            skyline(BY + 14, rngw, mat("bld", (0.02, 0.02, 0.035)), (1.0, 0.78, 0.45), n=18, lit=0.35, x_span=30, hmin=4, hmax=16, emit=4)
            if dawn:
                plane((1.6, BY + 40, 2), (120, 40), mat("dawnsky", (0.9, 0.6, 0.5), emit=1.2), rot=(math.radians(90), 0, 0))
            area((1.6, BY - 0.4, 1.6), (math.radians(90), 0, 0), 40 if dawn else 18, (0.55, 0.65, 1.0) if not dawn else (1, 0.7, 0.55), 2.4)
            point((-3.0, 2.6, 2.0), 12, (1, 0.62, 0.35), 0.4)     # a little warm light remains
            if name == "living_evening":
                sofa(-1.0, 2.5, mat("sofa", (0.08, 0.08, 0.1), rough=0.9), w=2.6)
                box((3.1, 1.5, 0.3), (0.5, 1.6, 0.6), dark)
                box((3.25, 1.5, 1.1), (0.05, 1.5, 0.85), mat("tv", (0.4, 0.6, 1.0), emit=5))
                point((2.8, 1.5, 1.1), 60, (0.45, 0.6, 1.0), 0.4)
                cyl((-3.0, 2.8, 1.3), 0.16, 0.26, mat("lampsh", (1, 0.7, 0.4), emit=1.2), r2=0.1)
                point((-3.0, 2.8, 1.2), 8, (1, 0.6, 0.35), 0.1)
                st.seat = "sofa"; st.seat_h = 0.5
            elif name == "office_night":
                for row in range(3):
                    for c in range(4):
                        x = -3.4 + c * 2.3; y = 2.2 + row * 2.2
                        if row == 0 and abs(x) < 1.8: continue
                        box((x, y, 0.74), (1.4, 0.8, 0.05), dark)
                        box((x, y + 0.3, 1.05), (0.6, 0.04, 0.38), dark)
                        if rng.random() < 0.6:
                            box((x, y + 0.28, 1.05), (0.54, 0.01, 0.32), mat("screen2", (0.5, 0.7, 1.0), emit=3))
                for i in range(3):
                    box((-2 + i * 2, 3.5, HT - 0.03), (1.2, 0.3, 0.03), mat("panel", (0.75, 0.85, 1.0), emit=1.2))
                st.seat = "office"
            elif name == "bedroom_dawn":
                bed = mat("bed", (0.15, 0.15, 0.2), rough=0.9)
                box((-2.2, 2.4, 0.3), (2.0, 1.6, 0.6), bed, bevel=0.1); box((-3.2, 2.4, 0.75), (0.12, 1.6, 0.9), dark)
                box((-1.4, 2.3, 0.65), (0.5, 0.8, 0.12), mat("pillow", (0.5, 0.5, 0.6)), bevel=0.05)
                st.seat = "bed"; st.seat_h = 0.6
            else:
                box((-2.2, 2.4, 0.45), (2.0, 0.9, 0.2), mat("hbed", (0.6, 0.7, 0.75)))
                box((2.8, 2.8, 1.3), (0.5, 0.2, 0.4), mat("monitor", (0.3, 1.0, 0.6), emit=3))
                point((2.6, 2.6, 1.3), 30, (0.4, 1.0, 0.7), 0.3)
    return st

# ------------------------------------------------------------------ main
def main(job):
    t0 = time.time()
    scene_def = job["scene"]; dur = float(job.get("dur", scene_def.get("duration", 2.5)))
    fps = int(job.get("fps", 30)); nfr = max(1, int(math.ceil(dur * fps)) + 1)
    out = job["out"]; os.makedirs(out, exist_ok=True)
    seed = int(job.get("seed", 0)) + int(job.get("idx", 0)) * 101
    rng = random.Random(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = fps
    name = scene_def.get("set", "park_day")
    era = scene_def.get("era") or ("then" if name in DAY else "today")
    actors = scene_def.get("actors", [])
    narr = (scene_def.get("narration", "") or "").lower()
    toss = scene_def.get("toss")
    outdoor_ball = name in ("park_day", "park_sunset", "garden_day", "beach_day", "beach_sunset")
    football = bool(toss) and (name in ("park_day", "park_sunset", "garden_day") or "football" in narr or "soccer" in narr)
    st = build_set(name, era, rng, football=football)
    floor_z = getattr(st, "floor_z", 0.0)
    M = st.sil
    n = len(actors)
    people = []
    for i, a in enumerate(actors):
        p = Person("p%d" % i, a.get("who", "dad"), M); people.append(p)
    # props per action (furniture, phones, cane, desks)
    def default_x(i, n):
        return {1: [560], 2: [380, 720], 3: [260, 560, 840]}.get(n, [540] * 4)[min(i, 2)]
    lay = []
    for i, a in enumerate(actors):
        act = a.get("action", "stand"); d = a.get("dir", 1 if i == 0 and n > 1 else -1)
        x = px2x(a.get("x", default_x(i, n)))
        y = [0.0, 0.35, -0.3][i % 3] if n > 1 else 0.0
        lay.append((x, y, d))
        p = people[i]
        if act in ("sit_phone", "look_up", "sit_armchair", "narrate"):
            if act == "sit_armchair" or act == "narrate":
                armchair(x - d * 0.05, y, mat("chair", (0.25, 0.12, 0.08) if era == "then" else (0.05, 0.05, 0.06), rough=0.9), face=d)
            elif st.seat == "sofa":
                pass
            elif st.seat == "bed":
                pass
            elif st.outdoor:
                bench(x, y + 0.15, mat("bench2", (0.03, 0.03, 0.03)))
            else:
                chair(x, y, mat("chair2", (0.04, 0.04, 0.05)), face=d)
        if act in ("sit_phone", "look_up"):
            ph = box((0, 0, 0), (0.1, 0.05, 0.16), mat("phone", (0.6, 0.8, 1.0), emit=14), parent=p.L["R"]["hand"])
            ph.location = (0.03, 0.04, -0.02)
            lt = point((0, 0, 0), 6, (0.55, 0.75, 1.0), 0.05); lt.parent = p.L["R"]["hand"]; lt.location = (0.12, 0.0, 0.05)
        if act == "sit_desk":
            chair(x, y, mat("chair2", (0.03, 0.03, 0.04)), face=d)
            desk(x, y, d, mat("desk", (0.03, 0.03, 0.035)))
        if a.get("who") == "grandpa" and act in ("stand", "stand_cane", "walk_in", "walk_out"):
            c = cyl((0.0, 0, -0.42 * p.k), 0.018, 0.86 * p.k, M, parent=p.L["R"]["hand"], verts=8)
    # ball
    ball = None
    if toss or any(a.get("action") == "hold_ball" or a.get("hold") == "ball" for a in actors) or "ball" in scene_def.get("props", []):
        bm = mat("ball", (0.96, 0.96, 0.94), rough=0.4) if football else mat("ball", (1.0, 0.25, 0.2), rough=0.35)
        ball = sphere((0, 0, 0.12), 0.11 if football else 0.13, bm, seg=24)
        if football:
            for k in range(5):
                ang = k / 5 * 2 * math.pi
                sphere((0.1 * math.cos(ang), 0.1 * math.sin(ang), 0.02), 0.03, mat("patch", (0.02, 0.02, 0.02)), parent=ball, seg=8)
    # ------------------------------------------------ animate
    def toss_state(t):
        """which actor has the ball / flight progress. Returns (holder, flying(u), from, to, period)."""
        per = 1.05 if football else 1.2
        i0, i1 = toss
        kk = int(t // per); u = (t % per) / per
        a_, b_ = (i0, i1) if kk % 2 == 0 else (i1, i0)
        return a_, b_, u, per
    pos_hist = {}
    for f in range(nfr):
        t = f / fps; frame = f + 1
        for i, (a, p) in enumerate(zip(actors, people)):
            act = a.get("action", "stand"); x, y, d = lay[i]; k = p.k
            yaw = 0.0 if d > 0 else math.pi
            P = neutral(x, y, yaw); P["z"] = floor_z
            br = math.sin(t * 2.2 + i)
            if act in ("stand", "stand_cane", "hold_ball"):
                P["lean"] = 0.02 * br + (0.12 if a.get("who") == "grandpa" else 0)
                P["head"] = 0.05 * math.sin(t * 0.9 + i); P["Larm"] = 0.05 + 0.03 * br; P["Rarm"] = 0.05 - 0.03 * br
                P["Lleg"] = 0.03; P["Rleg"] = -0.03
                if a.get("who") == "grandpa" or act == "stand_cane":
                    P["Rarm"] = -0.3; P["Relb"] = -0.25; P["neck"] = 0.15
                if act == "hold_ball":
                    for sd in "LR": P[sd + "arm"] = -0.9; P[sd + "elb"] = -0.6; P[sd + "abd"] = 0.25
            elif act in ("walk_in", "walk_out", "run"):
                frm = a.get("from"); to = a.get("to")
                if act == "walk_in":
                    frm = frm if frm is not None else (-150 if d > 0 else W + 150); to = to if to is not None else a.get("x", default_x(i, n))
                    wt = a.get("walk_time", min(2.2, dur * 0.6)); u = sm(t / wt)
                elif act == "walk_out":
                    frm = frm if frm is not None else a.get("x", default_x(i, n)); to = to if to is not None else (W + 150 if d > 0 else -150)
                    wt = a.get("walk_time", min(2.2, dur * 0.6)); u = sm((t - (dur - wt)) / wt)
                else:
                    frm = frm if frm is not None else (-150 if d > 0 else W + 150); to = to if to is not None else (W + 150 if d > 0 else -150)
                    wt = a.get("walk_time", dur * 0.9); uu = max(0.0, min(1.0, (t - a.get("at", 0.0)) / wt))
                    u = uu if 0.0 < uu < 1.0 else uu
                xa, xb = px2x(frm), px2x(to)
                X = lerp(xa, xb, u); P["x"] = X
                P["yaw"] = 0.0 if xb >= xa else math.pi
                dist = abs(X - xa)
                moving = 0.0 < u < 1.0
                if act == "run":
                    ph = dist / (2.4 * k) * 2 * math.pi + i
                    if moving:
                        gait(P, ph, 0.85, 1.6, 0.95, 1.45, 0.07, k, run=True); P["lean"] = 0.2; P["head"] = -0.12
                else:
                    ph = dist / (1.45 * k) * 2 * math.pi
                    if moving:
                        gait(P, ph, 0.42, 0.55, 0.38, 0.25, 0.025, k)
                        if a.get("who") == "grandpa": P["lean"] = 0.12
                if not moving and a.get("who") == "grandpa": P["Rarm"] = -0.3; P["Relb"] = -0.25
            elif act == "jump":
                per = 0.85; u = ((t + i * 0.3) % per) / per
                if u < 0.25:   # crouch
                    c = math.sin(u / 0.25 * math.pi / 2); air = 0
                elif u < 0.8:
                    c = 0; air = math.sin((u - 0.25) / 0.55 * math.pi)
                else:
                    c = math.sin((1 - (u - 0.8) / 0.2) * math.pi / 2) * 0.7; air = 0
                P["z"] += air * 0.42 * k - c * 0.12 * k
                for sd in "LR":
                    P[sd + "leg"] = -0.8 * c - 0.35 * air; P[sd + "knee"] = 1.5 * c + 0.6 * air; P[sd + "foot"] = -0.3 * c
                    P[sd + "arm"] = lerp(0.6 * c, -2.9, air); P[sd + "abd"] = 0.2 + 0.4 * air; P[sd + "elb"] = -0.2
                P["lean"] = 0.35 * c - 0.1 * air; P["head"] = -0.2 * air
            elif act == "cheer":
                pump = 0.5 + 0.5 * math.sin(t * 9 + i)
                hop = abs(math.sin(t * 4.5 + i))
                P["z"] += 0.06 * k * hop
                for sd in "LR":
                    P[sd + "arm"] = -2.6; P[sd + "abd"] = 0.55; P[sd + "elb"] = -0.2 - 0.9 * pump
                    P[sd + "knee"] = 0.25 * (1 - hop); P[sd + "leg"] = -0.12 * (1 - hop)
                P["head"] = -0.25; P["lean"] = -0.05
            elif act == "dance":
                b = t * 2 * math.pi * 1.05 + i * 1.3
                P["x"] = x + 0.18 * math.sin(b / 2); P["z"] += 0.04 * k * abs(math.sin(b))
                P["yaw"] = yaw + 0.45 * math.sin(b / 2); P["hip_roll"] = 0.12 * math.sin(b)
                P["roll"] = -0.15 * math.sin(b); P["head_roll"] = 0.15 * math.sin(b)
                P["Larm"] = -1.6 + 0.8 * math.sin(b); P["Rarm"] = -1.6 - 0.8 * math.sin(b)
                P["Labd"] = 0.9 + 0.3 * math.cos(b); P["Rabd"] = 0.9 - 0.3 * math.cos(b)
                P["Lelb"] = -0.9 - 0.4 * math.sin(b); P["Relb"] = -0.9 + 0.4 * math.sin(b)
                P["Lleg"] = -0.25 * max(0, math.sin(b)); P["Rleg"] = -0.25 * max(0, -math.sin(b))
                P["Lknee"] = 0.5 * max(0, math.sin(b)) + 0.1; P["Rknee"] = 0.5 * max(0, -math.sin(b)) + 0.1
            elif act == "laugh":
                c = 0.5 + 0.5 * math.sin(t * 2.6 + i)          # leans back ... bends forward
                shake = math.sin(t * 28 + i) * 0.03
                P["lean"] = lerp(-0.3, 0.45, c) + shake; P["head"] = lerp(-0.45, 0.2, c)
                P["z"] += -0.05 * k * c
                for sd in "LR": P[sd + "knee"] = 0.35 * c; P[sd + "leg"] = -0.2 * c
                P["Larm"] = -0.7; P["Lelb"] = -1.6; P["Labd"] = 0.15            # hand on belly
                P["Rarm"] = lerp(-0.5, 0.25, c); P["Relb"] = lerp(-1.8, -0.2, c); P["Rabd"] = 0.25   # slaps the knee
            elif act in ("throw", "catch"):
                if toss and i in toss:
                    holder, recv, u, per = toss_state(t)
                    me_throw = holder == i
                    other = toss[1] if i == toss[0] else toss[0]
                    ox = lay[other][0]
                    P["yaw"] = 0.0 if ox >= x else math.pi
                    if football:
                        # kicker swings the right leg through at the start of the pass; receiver traps it at the end
                        if me_throw:
                            kk = sm(u / 0.22); back = math.sin(min(1, u / 0.22) * math.pi)
                            P["Rleg"] = lerp(0.7, -1.1, kk) * (1 - sm((u - 0.3) / 0.3)); P["Rknee"] = 0.9 * back + 0.1
                            P["Lknee"] = 0.25; P["lean"] = -0.12 * kk + 0.1
                            P["Larm"] = -0.6 * back; P["Labd"] = 0.6; P["Rarm"] = 0.5 * back; P["Rabd"] = 0.5
                        else:
                            jog = t * 2 * math.pi * 1.8 + i
                            gait(P, jog, 0.18, 0.5, 0.3, 0.9, 0.02, k, run=True)
                            if u > 0.7:
                                c2 = sm((u - 0.7) / 0.3); P["Lleg"] = -0.5 * c2; P["Lknee"] = 0.3; P["lean"] = 0.2 * c2
                            P["x"] = x + 0.12 * math.sin(jog / 3)
                    else:
                        if me_throw:
                            kk = sm(u / 0.25)
                            P["Rarm"] = lerp(-2.6, -1.2, kk); P["Relb"] = lerp(-1.6, -0.1, kk); P["lean"] = lerp(-0.15, 0.2, kk)
                            P["Larm"] = -0.9 * (1 - kk); P["Lleg"] = -0.3; P["Rleg"] = 0.2
                        else:
                            reach = sm((u - 0.55) / 0.35)
                            P["Larm"] = lerp(-0.2, -1.9, reach); P["Rarm"] = lerp(-0.2, -1.9, reach)
                            P["Lelb"] = P["Relb"] = -0.3; P["Labd"] = P["Rabd"] = 0.25
                            P["z"] += 0.05 * k * sm((u - 0.8) / 0.2) * (1 - sm((u - 0.95) / 0.05))
                else:
                    sw = math.sin(t * 5 + i)
                    P["Rarm"] = -1.8 + 0.8 * sw; P["Relb"] = -0.6
            elif act in ("sit_phone", "look_up", "sit_armchair", "narrate", "sit_desk"):
                seat = 0.5 if st.seat == "sofa" else (0.6 if st.seat == "bed" else 0.45)
                if act in ("sit_armchair", "narrate"): seat = 0.45
                sit_pose(P, k, seat + floor_z, p.hip_h)
                if act in ("sit_phone", "look_up"):
                    up = sm((t - a.get("at", dur * 0.5)) / 0.8) if act == "look_up" else 0.0
                    P["lean"] = lerp(0.35, 0.05, up); P["head"] = lerp(0.45, -0.1, up) + 0.03 * math.sin(t * 1.5)
                    for sd in "LR": P[sd + "arm"] = -0.55; P[sd + "elb"] = -1.55; P[sd + "abd"] = 0.12
                    P["Relb"] += 0.04 * math.sin(t * 7)          # thumb scrolling
                elif act == "sit_desk":
                    P["lean"] = 0.18; P["head"] = 0.05
                    for sd, sg in (("L", 1), ("R", -1)):
                        P[sd + "arm"] = -0.55; P[sd + "elb"] = -1.1 + 0.07 * math.sin(t * 17 + sg); P[sd + "abd"] = 0.12
                else:
                    P["lean"] = 0.15 + 0.02 * br; P["head"] = 0.05
                    for sd in "LR": P[sd + "arm"] = -0.4; P[sd + "elb"] = -1.2; P[sd + "abd"] = 0.2
            p.apply(P, frame)
            pos_hist.setdefault(i, []).append(P)
        if ball is not None:
            if toss and len(people) > max(toss):
                holder, recv, u, per = toss_state(t)
                if football:
                    fa = people[holder]; fb = people[recv]
                    pa = Vector((lay[holder][0], lay[holder][1], 0)); pb = Vector((lay[recv][0], lay[recv][1], 0))
                    dirv = (pb - pa).normalized() if (pb - pa).length > 0 else Vector((1, 0, 0))
                    a0 = pa + dirv * 0.35; b0 = pb - dirv * 0.35
                    hgt = 0.6 if (int(t // per) % 3 == 1) else 0.0     # every third pass is lofted
                    uu = sm(min(1.0, max(0.0, (u - 0.12) / 0.82)))
                    bp = ball_path((a0.x, a0.y, 0.11 + floor_z), (b0.x, b0.y, 0.11 + floor_z), uu, hgt)
                    ball.location = bp; ball.rotation_euler = (0, t * 14, 0)
                else:
                    sc_ = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
                    ha = people[holder].L["R"]["hand"].matrix_world.translation.copy()
                    hb = people[recv].L["R"]["hand"].matrix_world.translation.copy()
                    pa_ = (lay[holder][0], lay[holder][1], people[holder].hip_h * 1.25)
                    pb_ = (lay[recv][0], lay[recv][1], people[recv].hip_h * 1.25)
                    uu = sm(min(1.0, max(0.0, (u - 0.18) / 0.72)))
                    ball.location = ball_path(pa_, pb_, uu, 1.1)
                    ball.rotation_euler = (t * 6, t * 9, 0)
            else:
                hp = [i for i, a in enumerate(actors) if a.get("action") == "hold_ball" or a.get("hold") == "ball"]
                if hp:
                    Pq = pos_hist[hp[0]][-1]; dd = 1 if abs(Pq["yaw"]) < 1 else -1
                    ball.location = (Pq["x"] + dd * 0.32 * people[hp[0]].k, Pq["y"], people[hp[0]].hip_h * 1.3 + Pq["z"])
                else:
                    ball.location = (px2x(scene_def.get("ball_x", 700)), -0.2, 0.12)
            ball.keyframe_insert("location", frame=frame); ball.keyframe_insert("rotation_euler", frame=frame)
    # ------------------------------------------------ camera
    cd = bpy.data.cameras.new("cam"); cd.lens = 30; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 30
    cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    camtype = scene_def.get("cam", "auto")
    idx = int(job.get("idx", 0))
    if camtype == "auto":
        camtype = ["push", "truck_r", "crane", "truck_l", "orbit"][idx % 5]
    if scene_def.get("hook"): camtype = "push"
    runners = [i for i, a in enumerate(actors) if a.get("action") in ("run", "walk_in", "walk_out")]
    eye_h = 1.05 + floor_z
    for f in range(nfr):
        t = f / fps; u = sm(t / max(dur, 0.1)); frame = f + 1
        cx = 0.0; cz = eye_h; cy = -CAM_D; yaw = 0.0
        if camtype in ("push", "zoom_in"): cy = -CAM_D + 1.3 * u
        elif camtype == "zoom_out": cy = -CAM_D + 1.3 * (1 - u)
        elif camtype in ("truck_r", "pan_right"): cx = -0.7 + 1.4 * u
        elif camtype in ("truck_l", "pan_left"): cx = 0.7 - 1.4 * u
        elif camtype == "crane": cz = eye_h - 0.35 + 0.8 * u; cy = -CAM_D + 0.6 * u
        elif camtype == "orbit": yaw = math.radians(-8 + 16 * u)
        if runners:   # follow the action
            xs = [pos_hist[i][f]["x"] for i in runners]
            cx = 0.45 * (sum(xs) / len(xs)) + cx * 0.5
        cx += 0.025 * math.sin(t * 1.7 + idx) + 0.012 * math.sin(t * 4.3)
        cz += 0.018 * math.sin(t * 2.1 + idx)
        ox = cx + math.sin(yaw) * -cy; oy = cy * math.cos(yaw)
        cam.location = (cx + math.sin(yaw) * CAM_D, cy, cz)
        cam.location = (cx - math.sin(yaw) * CAM_D * 0.6, cy, cz)
        tgt = Vector((cx, 0.0, eye_h + 0.12 + (cz - eye_h) * 0.35))
        dv = tgt - cam.location
        cam.rotation_euler = dv.to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=frame); cam.keyframe_insert("rotation_euler", frame=frame)
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6; cd.dof.focus_distance = CAM_D - 0.3
    # ------------------------------------------------ render settings
    r = sc.render
    eng = job.get("engine", "CYCLES").upper()
    r.engine = "BLENDER_EEVEE" if eng.startswith("EEVEE") or eng == "BLENDER_EEVEE" else "CYCLES"
    if r.engine == "BLENDER_EEVEE":
        ee = sc.eevee
        for attr, val in (("taa_render_samples", int(job.get("samples", 32))), ("use_shadows", True), ("shadow_ray_count", 2),
                          ("shadow_step_count", 8), ("use_raytracing", True), ("ray_tracing_method", "SCREEN"),
                          ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("use_fast_gi", True), ("volumetric_tile_size", "8"),
                          ("motion_blur_steps", 1), ("use_overscan", True)):
            try: setattr(ee, attr, val)
            except Exception: pass
    res = float(job.get("res", 0.5))
    r.resolution_x = W; r.resolution_y = H; r.resolution_percentage = int(round(res * 100))
    sc.frame_start = 1; sc.frame_end = nfr
    dev = job.get("device", "CPU")
    cy_ = sc.cycles
    if dev != "CPU":
        try:
            pr = bpy.context.preferences.addons["cycles"].preferences
            pr.compute_device_type = dev; pr.get_devices()
            for dd in pr.devices: dd.use = True
            cy_.device = "GPU"
        except Exception as e:
            print("GPU not available, CPU:", e)
    cy_.samples = int(job.get("samples", 8)); cy_.use_denoising = True
    try: cy_.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    cy_.use_adaptive_sampling = True; cy_.adaptive_threshold = 0.05
    cy_.max_bounces = 3; cy_.diffuse_bounces = 2; cy_.glossy_bounces = 1; cy_.transmission_bounces = 1
    cy_.sample_clamp_indirect = 4.0
    r.use_motion_blur = True; r.motion_blur_shutter = 0.5
    r.use_persistent_data = True
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast" if era == "then" else "AgX - Base Contrast"
        sc.view_settings.exposure = (0.15 if era == "then" else -0.1) - (0.25 if (name in DAY and not st.outdoor) else 0) - (0.2 if name == "beach_day" else 0)
    except Exception:
        pass
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"
    r.filepath = os.path.join(out, "f_")
    # ------------------------------------------------ meta: screen positions for the 2D overlays
    meta = {"frames": nfr, "fps": fps, "actors": []}
    heads = [[] for _ in actors]; hands = [[] for _ in actors]; radii = [[] for _ in actors]
    for f in range(nfr):
        sc.frame_set(f + 1)
        for i, p in enumerate(people):
            hw = p.head.matrix_world.translation
            top = hw + Vector((0, 0, p.head_r * 1.15))
            v = world_to_camera_view(sc, cam, top); v2 = world_to_camera_view(sc, cam, hw)
            heads[i].append((round(v.x * W, 1), round((1 - v.y) * H, 1)))
            radii[i].append(round(abs((v.y - v2.y) * H), 1))
            hv = world_to_camera_view(sc, cam, p.L["R"]["hand"].matrix_world.translation)
            hands[i].append((round(hv.x * W, 1), round((1 - hv.y) * H, 1)))
    for i in range(len(actors)):
        meta["actors"].append({"head": heads[i], "rhand": hands[i], "R": radii[i]})
    print("build+anim %.1fs, %d frames" % (time.time() - t0, nfr))
    t1 = time.time()
    if job.get("preview"):
        fr = job.get("preview_frame", nfr // 2)
        sc.frame_set(fr); r.filepath = os.path.join(out, "preview.png"); bpy.ops.render.render(write_still=True)
        print("preview", time.time() - t1); return
    bpy.ops.render.render(animation=True)
    meta["render_s"] = round(time.time() - t1, 1)
    meta["s_per_frame"] = round((time.time() - t1) / nfr, 2)
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"))
    print("rendered %d frames in %.1fs (%.2f s/frame)" % (nfr, time.time() - t1, (time.time() - t1) / nfr))

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(json.load(open(args[0])))
