"""Motion study: measures how a video moves, so that our own shots can move the same way (only the movement is taken).

python3 -m mese.mozgas VIDEO OUT_DIR
    OUT_DIR/mozgas.json: per shot the cut, camera path, shake, subject motion, impacts, light, and body poses
    OUT_DIR/lap.jpg:     three frames of every shot
Use in a film:
    M = load("mozgas.json"); c = camera(M["shots"][3], dur); x, y, zoom, roll = c(t)      camera path at second t of our shot
    c, base, k = fit(M["shots"][3], dur)                                               the same, safe for a finished picture
    move(im, x, y, zoom, roll)                                                         the same move on a finished picture
    words(M["shots"][3])                                                               the move in words, for the picture mover
    drive(figure, M["shots"][3], dur)(t)                                               the body pose on an ink.Egg figure"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np

MODEL = os.environ.get("MESE_POSE", "/tmp/b/pose_landmarker_heavy.task")     # storage.googleapis.com/mediapipe-models/pose_landmarker
NAMES = {0: "nose", 11: "sh_l", 12: "sh_r", 13: "el_l", 14: "el_r", 15: "wr_l", 16: "wr_r", 23: "hip_l", 24: "hip_r", 25: "kn_l", 26: "kn_r", 27: "an_l", 28: "an_r"}


def read(path, h=360):
    """every frame, small, without the black bars: (frames, fps, box)"""
    c = cv2.VideoCapture(path); fps = c.get(5) or 30; full, n = [], 0
    while True:
        ok, f = c.read()
        if not ok:
            break
        full.append(f if f.shape[0] <= 1080 else cv2.resize(f, None, fx=1080 / f.shape[0], fy=1080 / f.shape[0], interpolation=cv2.INTER_AREA))
    s = np.stack([cv2.cvtColor(f, 6) for f in full[::max(1, len(full) // 60)]]).astype(np.float32); live = s.std(0) > 6     # what never changes is a bar or a caption

    def band(v):                                                # the longest run of rows (columns) that live
        best, a = (0, len(v)), None; m = 0
        for i, k in enumerate(list(v) + [False]):
            if k and a is None:
                a = i
            if not k and a is not None:
                if i - a > m:
                    m, best = i - a, (a, i)
                a = None
        return best
    y0, y1 = band(live.mean(1) > 0.6); x0, x1 = band(live[y0:y1].mean(0) > 0.5); k = h / (y1 - y0)
    return [cv2.resize(f[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR) for f in full], fps, (x0, y0, x1, y1)


def cuts(fr, fps):
    """frame numbers where a new shot starts"""
    q = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2HSV), (48, 27), interpolation=cv2.INTER_AREA).astype(np.float32) for f in fr]; H = []
    for f in fr:
        v = cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [12, 6, 8], [0, 180, 0, 256, 0, 256]).flatten(); H.append(np.sqrt(v / v.sum()))
    d = np.array([0] + [np.abs(a[..., 2] - b[..., 2]).mean() / 60 + 2.0 * (1 - float((p * r).sum())) for a, b, p, r in zip(q, q[1:], H, H[1:])]); out = [0]
    for i in range(1, len(d)):
        near = np.concatenate([d[max(0, i - 8):i], d[i + 1:i + 9]]); base = np.percentile(near, 85) if len(near) else 0
        if d[i] > 0.42 and d[i] > 2.0 * base + 0.12 and i - out[-1] > fps * 0.25:
            out.append(i)
    return out


def track(a, b):
    """camera step between two grey frames: (dx, dy, zoom, roll) in picture heights, and the share of points it explains"""
    p = cv2.goodFeaturesToTrack(a, 400, 0.01, 7)
    if p is None or len(p) < 12:
        return (0, 0, 1, 0), 0.0
    q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, winSize=(21, 21), maxLevel=4); m = ok[:, 0] == 1
    if m.sum() < 12:
        return (0, 0, 1, 0), 0.0
    A, inl = cv2.estimateAffinePartial2D(p[m], q[m], method=cv2.RANSAC, ransacReprojThreshold=1.5)
    if A is None:
        return (0, 0, 1, 0), 0.0
    h, w = a.shape; z = math.hypot(A[0, 0], A[1, 0]); r = math.degrees(math.atan2(A[1, 0], A[0, 0])); c = A @ np.array([w / 2, h / 2, 1.0])
    return ((c[0] - w / 2) / h, (c[1] - h / 2) / h, z, r), float(inl.mean())


def smooth(v, s):
    v = np.asarray(v, np.float32)
    return cv2.GaussianBlur(v.reshape(-1, 1), (1, 0), sigmaX=0.01, sigmaY=max(0.01, s), borderType=cv2.BORDER_REPLICATE).ravel() if len(v) > 2 else v


class Pose:
    def __init__(self):
        self.ok = os.path.exists(MODEL)
        if self.ok:
            import mediapipe as mp
            from mediapipe.tasks.python import BaseOptions, vision
            self.mp = mp; self.v = vision; self.o = lambda: vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL), running_mode=vision.RunningMode.VIDEO, num_poses=1, min_pose_detection_confidence=0.5, min_tracking_confidence=0.5))

    def run(self, fr, fps):
        if not self.ok:
            return None
        out = []
        with self.o() as L:
            for i, f in enumerate(fr):
                r = L.detect_for_video(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(f[..., ::-1])), int(i * 1000 / fps))
                out.append({n: [round(float(x), 3) for x in (r.pose_world_landmarks[0][k].x, r.pose_world_landmarks[0][k].y, r.pose_world_landmarks[0][k].z, r.pose_landmarks[0][k].visibility)] for k, n in NAMES.items()} if r.pose_world_landmarks else None)
        return out


def study(fr, fps, a, b, pose):
    g = [cv2.cvtColor(f, 6) for f in fr[a:b]]; st, conf, act = [(0, 0, 1, 0)], [1.0], [0.0]
    for p, q in zip(g, g[1:]):
        s, c = track(p, q); still = np.abs(p.astype(np.int16) - q).mean() < 0.35; h, w = p.shape
        if still or c < 0.35:
            s = (0, 0, 1, 0)
        M = cv2.getRotationMatrix2D((w / 2, h / 2), -s[3], s[2]); M[0, 2] += s[0] * h; M[1, 2] += s[1] * h
        st.append(s); conf.append(c); act.append(float(np.abs(cv2.warpAffine(p, M, (w, h), borderMode=cv2.BORDER_REPLICATE).astype(np.int16) - q).mean()))
    S = np.array(st); x, y, r, z = np.cumsum(S[:, 0]), np.cumsum(S[:, 1]), np.cumsum(S[:, 3]), np.cumsum(np.log(np.clip(S[:, 2], .5, 2))); w = fps * 0.12
    path = np.stack([smooth(v, w) for v in (x, y, z, r)], 1); sh = np.hypot(x - path[:, 0], y - path[:, 1]); lum = np.array([q.mean() for q in g]); act = np.array(act)
    hold = float(np.mean([np.abs(p.astype(np.int16) - q).mean() < 0.6 for p, q in zip(g, g[1:])])) if len(g) > 1 else 0
    pk = [i for i in range(1, len(act) - 1) if act[i] >= act[i - 1] and act[i] > act[i + 1] and act[i] > 2.0 * np.median(act) + 2]
    fl = [i for i in range(2, len(lum)) if lum[i] - lum[i - 2] > 22]; mid = fr[(a + b) // 2]; hsv = cv2.cvtColor(mid, cv2.COLOR_BGR2HSV); m = (hsv[..., 1] > 120) & (hsv[..., 2] > 150)
    n = max(2, min(48, b - a)); at = np.linspace(0, b - a - 1, n); P = pose.run(fr[a:b], fps); seen = np.mean([p is not None for p in P]) if P else 0
    return dict(start=round(a / fps, 3), dur=round((b - a) / fps, 3), path=[[round(float(np.interp(t, np.arange(b - a), path[:, k])), 4) for k in range(4)] for t in at], shake=round(float(sh.mean()), 4), motion=round(float(act.mean()), 2), peak=round(float(act.max()), 2),
                impacts=[round(i / fps, 3) for i in pk][:12], flashes=[round(i / fps, 3) for i in fl][:12], hold=round(hold, 2), light=round(float(lum.mean() / 255), 3), glow=[int(v) for v in mid[m].mean(0)[::-1]] if m.mean() > 0.01 else None, cam_conf=round(float(np.mean(conf)), 2), body=round(float(seen), 2), pose=P if seen > 0.5 else None)


def analyse(path, out):
    os.makedirs(out, exist_ok=True); fr, fps, box = read(path); c = cuts(fr, fps) + [len(fr)]; pose = Pose(); shots = [study(fr, fps, a, b, pose) for a, b in zip(c, c[1:])]
    for s in shots:
        s["words"] = words(s)
    d = [s["dur"] for s in shots]; M = dict(source=os.path.basename(path), fps=round(fps, 2), box=box, total=round(len(fr) / fps, 2), median_shot=round(float(np.median(d)), 2), shots=shots); json.dump(M, open(os.path.join(out, "mozgas.json"), "w"))
    rows = []
    for a, b in zip(c, c[1:]):
        rows.append(np.vstack([cv2.resize(fr[int(a + (b - a - 1) * u)], (240, int(240 * fr[0].shape[0] / fr[0].shape[1]))) for u in (0.08, 0.5, 0.92)]))
    n = 8; rows += [rows[0] * 0] * (-len(rows) % n); cv2.imwrite(os.path.join(out, "lap.jpg"), np.vstack([np.hstack(rows[i:i + n]) for i in range(0, len(rows), n)])); return M


# ------------------------------------------------------------------ into our own films
def load(p):
    return json.load(open(p))


def camera(s, dur, k=1.0):
    """the shot's camera path stretched to our length: t -> (x, y, zoom, roll), x and y in picture heights"""
    P = np.array(s["path"]); u = np.linspace(0, dur, len(P)); P = P - P[len(P) // 2]
    return lambda t: (k * float(np.interp(t, u, P[:, 0])), k * float(np.interp(t, u, P[:, 1])), math.exp(k * float(np.interp(t, u, P[:, 2]))), k * float(np.interp(t, u, P[:, 3])))


def move(im, x, y, zoom, roll, base=1.12):
    h, w = im.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), -roll, base * zoom); M[0, 2] += x * h; M[1, 2] += y * h
    return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def fit(s, dur, margin=0.10):
    """camera() made safe for a finished picture: enlarged only as much as the path needs (at most by margin on each side),
    a wilder path is scaled down; a path the study was not sure of stays still. t -> (x, y, zoom, roll), enlargement, strength"""
    if s["cam_conf"] < 0.5:
        return (lambda t: (0.0, 0.0, 1.0, 0.0)), 1.0, 0.0

    def need(k):
        c = camera(s, dur, k); m = 1.0
        for t in np.linspace(0, dur, 60):                       # the enlargement that keeps every corner covered (9:16)
            x, y, z, r = c(t); a = math.radians(abs(r)); C, S = math.cos(a), math.sin(a); m = max(m, (C + S * 16 / 9 + 2 * abs(x) * 16 / 9) / z, (C + S * 9 / 16 + 2 * abs(y)) / z)
        return m
    k = 1.0
    while need(k) > 1 + 2 * margin and k > 0.03:
        k *= 0.93
    return camera(s, dur, k), need(k), k


def words(s):
    P = np.array(s["path"]); d = P[-1] - P[0]; o = []
    if abs(d[2]) > 0.08:
        o.append(("the camera pushes in " if d[2] > 0 else "the camera pulls back ") + ("fast" if abs(d[2]) / s["dur"] > 0.35 else "slowly"))
    if abs(d[0]) > 0.12:
        o.append("the camera " + ("whips " if abs(d[0]) / s["dur"] > 0.9 else "glides ") + ("left" if d[0] > 0 else "right"))
    if abs(d[1]) > 0.10:
        o.append("the camera " + ("rises" if d[1] > 0 else "sinks"))
    if abs(d[3]) > 5:
        o.append("the camera rolls")
    if s["shake"] > 0.006:
        o.append("handheld shake")
    return ", ".join(o + ["almost nothing moves" if s["motion"] < 2 else "gentle lively movement everywhere" if s["motion"] < 7 else "strong energetic movement"])


def drive(h, s, dur):
    """body pose of the studied shot on an ink.Egg figure (its hands follow the wrists, spine and head lean along)"""
    P = [p for p in s["pose"]]; last = next(p for p in P if p); Q = []
    for p in P:
        last = p or last; Q.append([last[n][:3] for n in NAMES.values()])
    Q = np.array(Q, np.float32); Q = np.stack([[smooth(Q[:, i, j], 1.6) for j in range(3)] for i in range(Q.shape[1])], 0).transpose(2, 0, 1); I = {n: i for i, n in enumerate(NAMES.values())}
    for a in "LR":
        h.ik(a)
    sh0 = {a: h.hand[a].location.copy() for a in "LR"}; L = float(np.median(np.linalg.norm(Q[:, I["sh_l"]] - Q[:, I["wr_l"]], axis=1)).clip(0.25)); u = np.linspace(0, dur, len(Q))

    def f(t):
        q = np.array([[np.interp(t, u, Q[:, i, j]) for j in range(3)] for i in range(Q.shape[1])]); mid = (q[I["sh_l"]] + q[I["sh_r"]]) / 2; hip = (q[I["hip_l"]] + q[I["hip_r"]]) / 2; up = hip - mid
        h.spine(x=math.degrees(math.atan2(-(mid - hip)[2], up[1])) * 0.6, y=math.degrees(math.atan2(up[0], up[1])) * 0.6); n = q[I["nose"]] - mid; h.head(x=math.degrees(math.atan2(-n[2], -n[1])) * 0.35, y=math.degrees(math.atan2(n[0], -n[1])) * 0.6)
        for a, b in (("L", "l"), ("R", "r")):
            v = (q[I["wr_" + b]] - Q[:, I["wr_" + b]].mean(0)) / L * 0.55; h.hand[a].location = sh0[a] + type(sh0[a])((float(v[0]), float(v[2]), float(-v[1])))
    return f


if __name__ == "__main__":
    m = analyse(sys.argv[1], sys.argv[2])
    print("%d shots, median %.2f s" % (len(m["shots"]), m["median_shot"]))
    for i, s in enumerate(m["shots"]):
        print(i, s["start"], s["dur"], "motion", s["motion"], "hold", s["hold"], "shake", s["shake"], "impacts", len(s["impacts"]), "body", s["body"], "|", s["words"])
