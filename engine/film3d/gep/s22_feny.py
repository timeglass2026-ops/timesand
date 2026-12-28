# s22 of film 2 (kept scripts). The burst light above the jar sits in the path of the lid, the hand and the slips: they cover and uncover it, so the whole ground blinks.
# That one light gets no shadow here; everything else stays.
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "regi", "film3d_film2_kesz"))
import bpy
import film
film.build(22)
n = 0
for o in bpy.context.scene.objects:
    if o.type == "LIGHT":
        d = o.data; ani = bool(d.animation_data and d.animation_data.action); burst = ani and d.type == "POINT" and abs(o.location.x) < .1 and abs(o.location.y) < .1
        print("LIGHT", o.name, d.type, [round(v, 2) for v in o.location], round(d.energy, 2), "animated" if ani else "", "-> no shadow" if burst else "", flush=True)
        if burst:
            d.use_shadow = False; n += 1
if n != 1:
    raise SystemExit("burst light not found: %d" % n)
