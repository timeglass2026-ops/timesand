"""One worker's share of a film: python3 -m mese.batch TIMING PART PARTS OUT [--fps 60] [--pct 50] [--spp 6]
Renders its run of frames, finishes them and writes OUT/PART.mp4 (nearly lossless, no sound)."""
import argparse
import json
import os
import subprocess
import tempfile
import time

import bpy
import cv2


def main():
    a = argparse.ArgumentParser()
    for n in ("timing", "part", "parts", "out"):
        a.add_argument(n)
    a.add_argument("--fps", type=int, default=60); a.add_argument("--pct", type=int, default=50); a.add_argument("--spp", type=int, default=6); a = a.parse_args()
    from . import evenings as E
    from . import kit as K
    from .sharpen import finish
    T = json.load(open(a.timing)); shots = dict(E.SHOTS); todo = []
    for s in T["order"]:
        if s in shots and s not in E.LIVING:
            todo += [(s, i) for i in range(round(T["shots"][s]["dur"] * a.fps))]
    p, n = int(a.part), int(a.parts); todo = todo[len(todo) * p // n: len(todo) * (p + 1) // n]; os.makedirs(a.out, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", os.path.join(a.out, "%02d.mp4" % p)], stdin=subprocess.PIPE)
    cur = None; tmp = os.path.join(tempfile.mkdtemp(), "f.png")
    for s, i in todo:
        c = time.time()
        if s != cur:
            bpy.ops.wm.read_factory_settings(use_empty=True); d = T["shots"][s]; m = d.get("mouth"); say = E.mouth_at(m, T.get("fps", 24)); sc = K.setup(1080, 1920, a.spp, a.fps); sc.render.resolution_percentage = a.pct
            sc.view_settings.look = "AgX - High Contrast"; sc.view_settings.exposure = 0.45; f = shots[s](d["dur"], say); cur = s
        f(i / a.fps); sc.cycles.seed = i; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); ff.stdin.write(finish(cv2.imread(tmp)).tobytes()); print("FRAME", s, i, round(time.time() - c, 1), flush=True)
    ff.stdin.close(); ff.wait(); json.dump(todo, open(os.path.join(a.out, "%02d.json" % p), "w"))


if __name__ == "__main__":
    main()
