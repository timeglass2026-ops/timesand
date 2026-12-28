# s39 of film 3: same scene, but no snowflake comes nearer than 2.4 m to the lens (one fell right in front of the brother's face)
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "film3d_5"))
import film, props, chairs
real = props.snow
kept = []


def shot39(n):
    props.snow = lambda *a, **k: kept.append(a) or []
    try:
        r = chairs.shot36(n, True)
    finally:
        props.snow = real
    if len(kept) != 1:
        raise SystemExit("snow calls: %d" % len(kept))
    real(*kept[0][:8], chairs.F.cam["p"], 2.4)     # the camera path is known only now
    print("SNOW near 2.4", flush=True)
    return r


film.SHOTS[39] = shot39; chairs.F.SHOTS[39] = shot39
film.build(39)
