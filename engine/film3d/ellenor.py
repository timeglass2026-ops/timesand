"""film3d.ellenor: looks for the faults a viewer would see.

python ellenor.py klip  s22.mp4 ...                 rendered shots: blinking light, frozen or doubled pictures, black pictures
python ellenor.py kep   a601.json [p_601_040.jpg]   the plan of a shot (kit's report in the anchors file): faces, hands, props where they should be; with a picture: light on the faces
python ellenor.py film  film.mp4 [FILM]             the finished film: length, 60 pictures/s, size, loudness, silence, words on time
Prints one line per fault ("HIBA") or "OK"; the exit code is the number of faults."""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def small(path, w=54, h=96):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=%d:%d:flags=area" % (w, h), "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE); b = p.stdout.read(); return np.frombuffer(b, np.uint8).reshape(-1, h, w).astype(np.float32)


def blinks(v, k=6, limit=3.0, share=.72):
    """light that jumps and comes back within a few pictures: nearly every point of a field (6 x 4 of them) gets brighter or darker together,
    which a thing that flies past does not do; (picture, field, how much)"""
    n = len(v); H, W = v.shape[1:]; f = v[:, :H // k * k, :W // 4 * 4].reshape(n, k, H // k, 4, W // 4).transpose(0, 1, 3, 2, 4).reshape(n, k * 4, -1); out = []
    for i in range(1, n - 3):
        for g in (1, 2):                                                     # one or two pictures that do not fit between their neighbours
            a, b, c = f[i - 1], f[i + g], f[i:i + g].mean(0); d = c - (a + b) / 2; still = np.abs(a - b) < np.abs(d) * .6; up = ((d > limit * .5) & still).mean(1); lo = ((d < -limit * .5) & still).mean(1); m = np.abs(np.median(d, 1)); q = np.where((np.maximum(up, lo) > share) & (m > limit), m, 0); j = int(q.argmax())
            if q[j] > 0:
                out.append((i, j, round(float(np.median(d[j])), 1)))
    return out


def clip(path):
    v = small(path); n = len(v); bad = []; d = np.abs(np.diff(v, axis=0)).mean((1, 2)); m = v.mean((1, 2)); b = blinks(v)
    if b:
        bad.append("villogas: " + ", ".join("%d. kep %+.1f" % (i, x) for i, _, x in b[:6]))
    same = [i + 1 for i in range(len(d)) if d[i] < .010]
    if len(same) > max(2, n * .03):
        bad.append("alló vagy dupla képek: %d db, az elso a(z) %d." % (len(same), same[0]))
    if (m < 6).any():
        bad.append("fekete kep: %d." % int(np.argmax(m < 6)))
    j = [i + 1 for i in range(len(d)) if d[i] > 14 and d[i] > 5 * np.median(d)]
    if j:
        bad.append("ugras a képben: %s" % j[:6])
    if m.mean() < 22:
        bad.append("nagyon sotet: %.0f" % m.mean())
    return bad, dict(n=n, light=round(float(m.mean()), 1), move=round(float(np.median(d)), 2))


def film(path, name=None):
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path], capture_output=True, text=True).stdout); s = {x["codec_type"]: x for x in q["streams"]}; bad = []; T = float(q["format"]["duration"]); v = s["video"]
    if T > 24.3:
        bad.append("hosszu: %.1f mp (legfeljebb 24)" % T)
    if (v["width"], v["height"]) != (1080, 1920) or v["r_frame_rate"] != "60/1":
        bad.append("meret vagy kepszam: %sx%s %s" % (v["width"], v["height"], v["r_frame_rate"]))
    if abs(int(v.get("nb_frames", 0)) - T * 60) > 6:
        bad.append("hianyzo kepek: %s" % v.get("nb_frames"))
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true,silencedetect=n=-48dB:d=0.5", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr; L = float(e.rsplit("I:", 1)[1].split("LUFS")[0]); pk = float(e.rsplit("Peak:", 1)[1].split("dBFS")[0]); q_ = [float(x.split(":")[1].split()[0]) for x in e.splitlines() if "silence_start" in x]
    if not -16.5 < L < -12.5:
        bad.append("hangero: %.1f LUFS (jo: -14 korul)" % L)
    if pk > -.3:
        bad.append("torzit: csucs %.1f dB" % pk)
    if [x for x in q_ if x < T - .8]:
        bad.append("nema resz: %s" % [round(x, 1) for x in q_])
    if name:
        os.environ["FILM"] = name; sys.path.insert(0, HERE); import cut
        if abs(cut.END - T) > .1:
            bad.append("a vagas %.2f mp, a film %.2f" % (cut.END, T))
        if cut.STARTS[0] > .15:
            bad.append("az elso szo kesik: %.2f" % cut.STARTS[0])
    return bad, dict(T=round(T, 2), LUFS=L, peak=pk)


def layout(rep, s):
    """kit's report of a shot (faces and things on the screen, 1080 x 1920) -> faults, remarks, in words that say what to change"""
    bad, note = list(rep.get("notes", [])), []; o = {x[0] for x in s.get("over", [])}; top = 385 if o & {"plate", "count", "title", "end", "big", "strike"} else 300 if "say" in o else 175; F = {w: [q for q in v if q["dist"] > 0] for w, v in rep.get("faces", {}).items()}; spec = {c["who"]: c for c in s.get("cast", [])}; ov = rep.get("move") == "shoulder"
    for w, v in F.items():
        m = [q for q in v if q["main"]]; n = len(m)
        if not n:
            continue
        P = lambda f: sum(1 for q in m if f(q)) / n
        if P(lambda q: q["x"] - q["half"] * .8 < 20 or q["x"] + q["half"] * .8 > 1060) > .3:
            bad.append("%s kilog a kep szelen (x %s): nagyobb kepkivagas (medium/full) vagy camera on: csak az egyik szereplo" % (w, [q["x"] for q in m]))
        if P(lambda q: q["top"] + q["half"] * .35 < top) > .3 and not ov:
            bad.append("%s feje a felso szoveg ala er (teteje %s, hatar %d)" % (w, [q["top"] for q in m], top))
        if P(lambda q: q["bottom"] > 1460) > .3:
            bad.append("%s arca a mondat felirata moge kerul (alja %s)" % (w, [q["bottom"] for q in m]))
        if P(lambda q: q["half"] < 46) > .5:
            (bad if rep.get("size") != "wide" else note).append("%s arca tul kicsi (%d keppont szeles): kozelebb kell" % (w, 2 * m[n // 2]["half"]))
        if P(lambda q: q["behind"]) > .3:
            bad.append("%s-t eltakarja: %s (mas camera from, vagy mas hely)" % (w, next(q["behind"] for q in m if q["behind"])))
        if P(lambda q: q["front"] < .22) > .5 and not spec.get(w, {}).get("profile") and not ov:
            bad.append("%s hatat vagy bare profilt mutat (%s): face, look vagy camera from modositasa" % (w, [q["front"] for q in m]))
        if P(lambda q: q.get("mask", 0) > .45) > .5:
            bad.append("%s arcat a sajat keze vagy a targy takarja (%s): a targy path allapota legyen low/in/show, a kez mas" % (w, [q.get("mask") for q in m]))
    N = [w for w in F if any(q["main"] for q in F[w])]
    for a in N:
        for b in N:
            if a < b:
                h = sum(1 for p, q in zip(F[a], F[b]) if abs(p["x"] - q["x"]) < .75 * (p["half"] + q["half"]) and p["top"] < q["bottom"] and q["top"] < p["bottom"])
                if h > .3 * len(F[a]) and "hug" not in str(spec.get(a, {}).get("do")) + str(spec.get(b, {}).get("do")):
                    bad.append("%s es %s feje egymas elott van: mas camera from, vagy tavolabb egymastol" % (a, b))
    for w, v in rep.get("things", {}).items():
        n = len(v)
        if sum(1 for q in v if not (40 < q["x"] < 1040 and 150 < q["y"] < 1480)) > .4 * n:
            bad.append("a(z) %s targy kiszalad a kepbol (%s)" % (w, [(q["x"], q["y"]) for q in v]))
        if sum(1 for q in v if q["behind"]) > .4 * n:
            bad.append("a(z) %s targyat eltakarja: %s" % (w, next(q["behind"] for q in v if q["behind"])))
        if rep.get("size") == "thing" and max(q["half"] for q in v) < 110:
            note.append("a(z) %s targy kicsi a kepen (%d keppont): camera on csak ra" % (w, 2 * max(q["half"] for q in v)))
    far = {}
    for w, side, t, d in rep.get("hands", []):
        far.setdefault((w, side), []).append((t, d))
    for (w, side), v in far.items():
        if len(v) >= 2 or max(d for _, d in v) > 1.35:
            bad.append("%s %s keze nem er el odaig (%.1f mp-nel, %d%% kellene): kozelebb a targyhoz vagy a masik emberhez" % (w, "bal" if side == "L" else "jobb", v[0][0], 100 * max(d for _, d in v)))
    return bad, note


def lit(path, rep):
    """is there light on the faces?  (a picture of the shot, any size)"""
    a = cv2.imread(path); bad = []; H, W = a.shape[:2]; g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY); i = int(os.path.splitext(path)[0].split("_")[-1].strip("p") or 0); out = {}
    for w, v in rep.get("faces", {}).items():
        v = [q for q in v if q["main"]]
        if not v:
            continue
        q = min(v, key=lambda q: abs(q["i"] - i)); x, y, h = q["x"] * W / 1080, (q["top"] * .35 + q["bottom"] * .65) * H / 1920, q["half"] * .55 * W / 1080; c = g[int(max(0, y - h)):int(y + h) + 1, int(max(0, x - h)):int(x + h) + 1]
        if c.size:
            m = float(np.percentile(c, 75)); out[w] = round(m)
            if m < 62:
                bad.append("%s arca sotet (%d/255): mas ido vagy helyszin, vagy fx glow" % (w, m))
            if m > 249:
                bad.append("%s arca kiegett (%d/255)" % (w, m))
    if g.mean() < 17:
        bad.append("az egesz kep nagyon sotet (%d/255)" % g.mean())
    return bad, out


if __name__ == "__main__":
    n = 0
    if sys.argv[1] == "klip":
        for p in sys.argv[2:]:
            b, i = clip(p); n += len(b); print(os.path.basename(p), i, "OK" if not b else "HIBA: " + " | ".join(b))
    elif sys.argv[1] == "kep":
        sys.path.insert(0, HERE); import adat; r = json.load(open(sys.argv[2]))["_"]; b, m = layout(r, adat.of(r["shot"])[1]); q = [lit(p, r) for p in sys.argv[3:]]; b += [x for y, _ in q for x in y]; n = len(b); print(r["shot"], [y for _, y in q] or "", "OK" if not b else "HIBA: " + " | ".join(b), " | ".join(m))
    else:
        b, i = film(*sys.argv[2:4]); n = len(b); print(i, "OK" if not b else "HIBA: " + " | ".join(b))
    sys.exit(min(n, 99))
