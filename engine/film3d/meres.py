"""film3d.meres: where does the time of one picture go?   blender -b --python meres.py -- OUT SHOT FIRST   (or plain python)

Builds a shot once and renders a few neighbouring pictures with every setting; prints one line per setting."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

import film

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
out, shot, first = a[0], int(a[1]), int(a[2]); N = int(a[3]) if len(a) > 3 else 4
os.makedirs(out, exist_ok=True); t = time.time(); film.build(shot, 1080, 1920, 24); s = bpy.context.scene; e = s.eevee; r = s.render; e.shadow_resolution_scale = .7; print("MERES build %.1f" % (time.time() - t), flush=True)
t = time.time(); [s.frame_set(first + i) for i in range(8)]; print("MERES frame_set %.2f s/picture" % ((time.time() - t) / 8), flush=True)
BASE = dict(spp=24, blur=True, rt=True, rs="2", gi=True, tile="4", vs=64, rays=2, steps=6, pct=100)
TESTS = [("alap", {}), ("elmosas_nelkul", dict(blur=False)), ("16minta", dict(spp=16)), ("12minta", dict(spp=12)), ("para8", dict(tile="8", vs=48)), ("tukor4", dict(rs="4")), ("tukor_nelkul", dict(rt=False)), ("gi_nelkul", dict(gi=False)), ("arnyek1", dict(rays=1, steps=4)), ("80szazalek", dict(pct=80)),
         ("gyors1", dict(spp=16, tile="8", vs=48, rs="4", rays=1)), ("gyors2", dict(spp=12, tile="8", vs=48, rt=False, rays=1)), ("gyors3", dict(spp=12, tile="8", vs=48, rs="4", rays=1, pct=80))]


def put(q):
    e.taa_render_samples = q["spp"]; r.use_motion_blur = q["blur"]; e.use_raytracing = q["rt"]; e.ray_tracing_options.resolution_scale = q["rs"]; e.use_fast_gi = q["gi"]; e.volumetric_tile_size = q["tile"]; e.volumetric_samples = q["vs"]; e.shadow_ray_count = q["rays"]; e.shadow_step_count = q["steps"]; r.resolution_percentage = q["pct"]


for name, d in TESTS:
    put({**BASE, **d}); ts = []
    for i in range(N):
        t = time.time(); s.frame_set(first + i); r.filepath = os.path.join(out, "%s_%d_%d.jpg" % (name, shot, i)); bpy.ops.render.render(write_still=True); ts.append(time.time() - t)
    print("MERES s%d %-16s %6.2f s/picture   (first %.2f)" % (shot, name, sum(ts[1:]) / len(ts[1:]), ts[0]), flush=True)
