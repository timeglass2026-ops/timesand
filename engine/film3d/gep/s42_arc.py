# s42 of film 4: three wives stand in one place, one is shown per decade. theft.py hides only the parts whose name starts with "wife0/1/2";
# eyes, nose, mouth, ears, brows and bun have plain names, so all three faces were seen at once. Here every part below a wife is switched with her.
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "film3d"))
import bpy
import film, theft
old = theft.shot42


def shot42(n):
    r = old(n); done = set(); left = []
    era = lambda i: min(8, int(i / 60 / theft.BEAT)) // 3
    for e in range(3):
        mine = set()
        for o in bpy.data.objects:
            if o.name.startswith("wife%d" % e):
                mine.add(o); mine.update(o.children_recursive)
        v = [0.0 if era(i) == e else 1.0 for i in range(n)]; c = 0
        for o in mine:
            if o.type in ("EMPTY", "ARMATURE") or o in done:
                continue
            theft.curve(o, "hide_render", 0, v); done.add(o); c += 1
        print("WIFE", e, c, "parts", flush=True)
    for o in bpy.data.objects:      # whatever else looks like a face part and belongs to nobody
        if o.type == "MESH" and o not in done and o.name.split(".")[0] in ("eye", "nose", "ear", "bun", "hair", "brow", "spark"):
            left.append(o.name)
    print("FACE PARTS NOT SWITCHED", left, flush=True)
    return r


film.SHOTS[42] = shot42; theft.F.SHOTS[42] = shot42
film.build(42)
