"""Real people's movement for our drawn figures: motion capture of the CMU Graphics Lab (mocap.cs.cmu.edu, free to use in
films too; created with funding from NSF EIA-0196217), read from the skeleton .glb files of codepawl/cmu-mocap-glb.

m = Take("take.glb"); m.head()          -> yaw, pitch, roll of the head, degrees, 60 a second
m.at("lhand")                           -> joint positions in metres, y up
m.flat(view)                            -> the skeleton seen by a camera (view: degrees round the person, 0 = face to face)"""
import json
import struct

import cv2
import numpy as np

COMP = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}
SIZE = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def q2m(q):
    x, y, z, w = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))


def smooth(v, s):
    """gauss over time, s in frames"""
    v = np.asarray(v, np.float32); sh = v.shape
    return cv2.GaussianBlur(v.reshape(len(v), -1), (1, 0), sigmaX=0.01, sigmaY=max(0.01, s), borderType=cv2.BORDER_REPLICATE).reshape(sh) if s > 0 and len(v) > 2 else v


class Take:
    def __init__(self, path, fps=60):
        d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; j = json.loads(d[20:20 + n]); b = d[28 + n:]

        def acc(i):
            a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); k = SIZE[a["type"]]
            return np.frombuffer(b, COMP[a["componentType"]], a["count"] * k, o).reshape(a["count"], k)
        N = j["nodes"]; A = j["animations"][0]; self.names = {x["name"]: i for i, x in enumerate(N)}; end = max(acc(s["input"])[-1, 0] for s in A["samplers"]); t = np.arange(0, end + 1e-6, 1 / fps); self.t, self.n, self.fps = t, len(t), fps
        R = [np.repeat(np.array(x.get("rotation", [0, 0, 0, 1]), np.float64)[None], len(t), 0) for x in N]; T = [np.repeat(np.array(x.get("translation", [0, 0, 0]), np.float64)[None], len(t), 0) for x in N]
        for c in A["channels"]:
            s = A["samplers"][c["sampler"]]; ti, v = acc(s["input"])[:, 0], acc(s["output"]).astype(np.float64); i = c["target"]["node"]
            if c["target"]["path"] == "rotation":
                g = np.cumprod(np.concatenate([[1], np.where((v[1:] * v[:-1]).sum(1) < 0, -1, 1)])); v = v * g[:, None]
            q = np.stack([np.interp(t, ti, v[:, k]) for k in range(v.shape[1])], 1); (R if c["target"]["path"] == "rotation" else T)[i] = q
        self.G, self.P = [None] * len(N), [None] * len(N)

        def walk(i, G, P):
            self.P[i] = P + np.einsum("nij,nj->ni", G, T[i]); self.G[i] = G @ q2m(R[i])
            for c in N[i].get("children", []):
                walk(c, self.G[i], self.P[i])
        I = np.repeat(np.eye(3)[None], len(t), 0)
        for r in j["scenes"][j.get("scene", 0)]["nodes"]:
            walk(r, I, np.zeros((len(t), 3)))

    def at(self, name):
        return self.P[self.names[name]]

    def body(self):
        """right, up, forward of the chest and of the hips at every moment (unit vectors)"""
        out = []
        for a, b, lo, hi in (("lhumerus", "rhumerus", "lowerback", "lowerneck"), ("lfemur", "rfemur", "root", "upperback")):
            l = self.at(a) - self.at(b); u = self.at(hi) - self.at(lo); l /= np.linalg.norm(l, axis=1)[:, None]; u -= (u * l).sum(1)[:, None] * l; u /= np.linalg.norm(u, axis=1)[:, None]; out.append(np.stack([l, u, np.cross(l, u)], 1))
        return out

    def turn(self, s=20):
        """which way the person faces: degrees round the vertical, slow part"""
        f = self.body()[1][:, 2]; return smooth(np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 2]))), s)

    def head(self, s=2.0):
        """yaw (+ = to the person's left), pitch (+ = down), roll (+ = to the person's left shoulder) of the head, degrees,
        against the slow heading of the body; the take's own average look counts as straight ahead"""
        a = np.radians(self.turn()); f = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); l = np.stack([np.cos(a), 0 * a, -np.sin(a)], 1); C = np.stack([l, np.repeat([[0.0, 1, 0]], self.n, 0), f], 1)
        M = C @ self.G[self.names["head"]]; u, _, v = np.linalg.svd(M.mean(0)); M = M @ (u @ v).T           # columns: where the head's left, up and front point
        F, L = M[:, :, 2], M[:, :, 0]
        return smooth(np.degrees(np.stack([np.arctan2(F[:, 0], F[:, 2]), -np.arcsin(np.clip(F[:, 1], -1, 1)), -np.arcsin(np.clip(L[:, 1], -1, 1))], 1)), s)

    def flat(self, view=0.0, follow=True):
        """{joint: (n, 2)} seen by a camera: x to the picture's right, y down, metres; z = nearer to the camera"""
        a = np.radians((self.turn() if follow else np.full(self.n, self.turn()[0])) + view); f = np.stack([np.sin(a), np.zeros_like(a), np.cos(a)], 1); r = np.stack([np.cos(a), np.zeros_like(a), -np.sin(a)], 1); o = smooth(self.at("root"), 25) * [1, 0, 1]
        out = {}
        for n, i in self.names.items():
            q = self.P[i] - o; out[n] = np.stack([(q * r).sum(1), -q[:, 1], (q * f).sum(1)], 1)
        return out
