"""Renders a Blender scene written in code, picture by picture, under the temperature guard; a stopped run goes on where it was.

    python vontat.py SCENE.py FIRST LAST OUT_DIR [--fmt png|jpg] [--q 97] [--samples N] [--percent 100] [--step 1] [--tries 5] [--frames 60,100,200]

SCENE.py builds the whole scene when it is run (objects, lights, camera, engine, size, keyframes); it must not render.
It gets OUT_DIR in the environment as VONTAT_OUT; files beside it can be found through __file__.
Pictures: OUT_DIR/00001.png ... A picture gets its name only when it is complete, and pictures already there are skipped.
--step 10 draws every tenth first (a quick look); a later run without it fills in the rest.
--frames draws just the pictures named (FIRST and LAST are then not used).
After a crash Blender is started again as long as new pictures came; the guard's stop (90, 91) is final.
Messages: OUT_DIR/vontat.log, temperatures: OUT_DIR/orzo.log. Exit code 0 only if every picture is there."""
import argparse
import os
import sys
import time


def frames(a):
    return [int(x) for x in a.frames.split(",")] if a.frames else list(range(a.first, a.last + 1, a.step))


def name(a, f):
    return os.path.join(a.out, f"{f:05d}.{a.fmt}")


def ready(a, f):
    return os.path.exists(name(a, f)) and os.path.getsize(name(a, f)) > 0


def args(v):
    p = argparse.ArgumentParser()
    p.add_argument("scene")
    p.add_argument("first", type=int)
    p.add_argument("last", type=int)
    p.add_argument("out")
    p.add_argument("--fmt", choices=("png", "jpg"), default="png")
    p.add_argument("--q", type=int, default=97)
    p.add_argument("--samples", type=int)
    p.add_argument("--percent", type=int)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--frames")
    p.add_argument("--tries", type=int, default=5)
    a = p.parse_args(v)
    a.scene, a.out = os.path.abspath(a.scene), os.path.abspath(a.out)
    return a


def inside(a):
    """in Blender"""
    import runpy

    import bpy
    log = lambda *x: print(time.strftime("%H:%M:%S"), *x, flush=True)
    os.environ["VONTAT_OUT"] = a.out
    sys.path.insert(0, os.path.dirname(a.scene))
    t = time.time()
    runpy.run_path(a.scene, run_name="__main__")
    s = bpy.context.scene
    r = s.render
    r.image_settings.file_format = "PNG" if a.fmt == "png" else "JPEG"
    r.image_settings.color_mode = "RGB"
    if a.fmt == "png":
        r.image_settings.compression = 15
    else:
        r.image_settings.quality = a.q
    r.use_file_extension = False
    if a.percent:
        r.resolution_percentage = a.percent
    if a.samples:
        if r.engine == "CYCLES":
            s.cycles.samples = a.samples
        else:
            s.eevee.taa_render_samples = a.samples
    todo = [f for f in frames(a) if not ready(a, f)]
    log("scene ready in", round(time.time() - t, 1), "s |", r.engine, f"{r.resolution_x}x{r.resolution_y} {r.resolution_percentage}%", "| to do", len(todo))
    t0 = time.time()
    for i, f in enumerate(todo):
        t = time.time()
        s.frame_set(f)
        part = os.path.join(a.out, f"_part.{a.fmt}")
        r.filepath = part
        bpy.ops.render.render(write_still=True)
        os.replace(part, name(a, f))
        if i < 3 or i % 20 == 19 or i == len(todo) - 1:
            log(f"picture {f}: {time.time() - t:.1f} s | {i + 1}/{len(todo)} | left about {(time.time() - t0) / (i + 1) * (len(todo) - i - 1) / 60:.0f} min")


def outside(a, raw):
    import ctypes
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(a.out, exist_ok=True)
    env = dict(os.environ, BLENDER_USER_RESOURCES=os.path.join(here, "cache", "blender"), TEMP=os.path.join(here, "tmp"), TMP=os.path.join(here, "tmp"))
    os.makedirs(env["BLENDER_USER_RESOURCES"], exist_ok=True)
    if os.name == "nt":                                       # Windows must not fall asleep while this program runs; no setting is changed
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    count = lambda: sum(ready(a, f) for f in frames(a))
    need, code = len(frames(a)), 0
    for k in range(a.tries):
        had = count()
        if had == need:
            break
        code = subprocess.call([sys.executable, os.path.join(here, "engine", "mese", "gen", "orzo.py"), "--log", os.path.join(a.out, "orzo.log"),
                                sys.executable, os.path.join(here, "naploz.py"), os.path.join(a.out, "vontat.log"),
                                os.path.join(here, "blender", "blender.exe"), "-b", "--factory-startup", "--python-exit-code", "4",
                                "--python", os.path.abspath(__file__), "--", *raw], env=env)
        now = count()
        print(f"run {k + 1}: exit code {code}, pictures {now}/{need}", flush=True)
        if code in (90, 91) or now == had:
            break
    now = count()
    print("READY" if now == need else "NOT READY", f"{now}/{need}", a.out, flush=True)
    return 0 if now == need else code or 1


if __name__ == "__main__":
    if "--" in sys.argv:
        inside(args(sys.argv[sys.argv.index("--") + 1:]))
    else:
        v = sys.argv[1:]
        A = args(v)
        v[v.index(next(x for x in v if os.path.abspath(x) == A.scene))] = A.scene
        v[v.index(next(x for x in v if os.path.abspath(x) == A.out))] = A.out
        sys.exit(outside(A, v))
