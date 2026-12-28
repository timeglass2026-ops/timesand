# s46 of film 4 (kept scripts). The gold light sits inside the lion, right in the stream of flying notes: they cover and uncover it, so the wall blinks
# (wall above the lion 60 <-> 90 of 255 from one picture to the next). That one light gets no shadow here; everything else stays.
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "regi", "film3d_film4_kesz"))
import bpy
import film
film.build(46)
hit = [o for o in bpy.context.scene.objects if o.type == "LIGHT" and o.name.startswith("goldflash")]
if len(hit) != 1:
    raise SystemExit("gold light not found: %d" % len(hit))
hit[0].data.use_shadow = False
print("LIGHT", hit[0].name, "-> no shadow", flush=True)
