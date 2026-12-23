"""python3 -m mese.render SHOT --t 0.5 [--pct 40] [--spp 5] [--out x.png]     one frame
   python3 -m mese.render SHOT --frames 0:48 --out dir                        a run of frames"""
import argparse
import json
import os
import time

import bpy


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("shot"); ap.add_argument("--t", type=float); ap.add_argument("--frames"); ap.add_argument("--pct", type=int, default=100)
    ap.add_argument("--spp", type=int, default=8); ap.add_argument("--out", required=True); ap.add_argument("--timing"); ap.add_argument("--fps", type=int, default=24); ap.add_argument("--step", type=int, default=1)
    a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from . import evenings as E
    from . import kit as K
    T = json.load(open(a.timing)) if a.timing else {}
    dur = T.get(a.shot, {}).get("dur", E.DUR[a.shot]); mo = T.get(a.shot, {}).get("mouth")
    say = (lambda t: tuple(mo[min(len(mo) - 1, max(0, int(t * a.fps)))])) if mo else (lambda t: (0.0, 0.0))
    s = K.setup(1080, 1920, a.spp, a.fps); s.render.resolution_percentage = a.pct; s.view_settings.look = "AgX - High Contrast"; s.cycles.seed = 1; s.view_settings.exposure = 0.45
    f = dict(E.SHOTS)[a.shot](dur, say)
    if a.t is not None:
        fr = [(a.t * dur, a.out)]
    else:
        os.makedirs(a.out, exist_ok=True); i, j = map(int, a.frames.split(":")); fr = [(n / a.fps, os.path.join(a.out, "%s_%04d.jpg" % (a.shot, n))) for n in range(i, j, a.step)]
        s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 96
    for t, p in fr:
        c = time.time(); f(t); s.cycles.seed = int(t * 1000) % 9999; s.render.filepath = p; bpy.ops.render.render(write_still=True); print("FRAME", p, round(time.time() - c, 1), flush=True)


if __name__ == "__main__":
    main()
