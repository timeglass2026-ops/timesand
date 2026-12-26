"""Lip-sync for a drawn shot whose figure already talks: every frame gets the mouth of the frame that is as open as the voice
is loud at that moment; the mouth runs along its own drawn motion, so it never jumps.
python -m mese.gen.szaj CLIP.mp4 VOICE.wav SECONDS_OF_THE_VOICE_IN_THE_CLIP X0,Y0,X1,Y1 OUT.mp4 [NX0,NY0,NX1,NY1 [NEAR]]
NEAR (0.002-0.01): for a shot whose light changes, take the mouths from about the same moment
X0..Y1: the mouth with moustache and chin; NX0..: a still part of the face (nose, eyes) that keeps the head in place"""
import subprocess
import sys

import cv2
import numpy as np
import soundfile as sf

from ..timing import mouth

FPS = 60


def openness(p):
    """how much dark and red the mouth shows, and how far the chin is down"""
    h = cv2.cvtColor(p, cv2.COLOR_BGR2HSV); b = p.astype(np.int16); H, W = p.shape[:2]; c = np.s_[int(H * .12):int(H * .80), int(W * .2):int(W * .8)]
    dark = (h[..., 2] < 60)[c]; red = ((b[..., 2] - b[..., 1] > 45) & (h[..., 2] < 210) & (h[..., 1] > 90))[c]
    return float(dark.mean() + 2.2 * red.mean())


def path(o, want, reach=4, jump=0.35, hold=0.02, near=0.0):
    """the cheapest walk through the drawn mouths: want[t] is met by o[path[t]]; near keeps to frames of the same moment (light)"""
    n, T = len(o), len(want); C = np.full(n, 0.0); B = np.zeros((T, n), np.int32); d = np.abs(np.arange(n)[:, None] - np.arange(n)[None]); S = np.where(d <= reach, hold * np.abs(d - 1.5), jump + 0.002 * d)
    for t in range(T):
        A = C[:, None] + S; B[t] = A.argmin(0); C = A.min(0) + np.abs(o - want[t]) ** 1.5 + near * np.abs(np.arange(n) - t)
    i = int(C.argmin()); out = []
    for t in range(T - 1, -1, -1):
        out.append(i); i = int(B[t][i])
    return out[::-1]


def main():
    clip, wav, at, box, out = sys.argv[1:6]; at = float(at); x0, y0, x1, y1 = map(int, box.split(",")); nb = list(map(int, sys.argv[6].split(","))) if len(sys.argv) > 6 else [x0, y0 - (y1 - y0), x1, y0]
    near = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0
    c = cv2.VideoCapture(clip); F = []
    while True:
        ok, f = c.read()
        if not ok:
            break
        F.append(f)
    g = [cv2.cvtColor(f[nb[1]:nb[3], nb[0]:nb[2]], 6).astype(np.float32) for f in F]; pos = [np.zeros(2)]; win = cv2.createHanningWindow(g[0].shape[::-1], cv2.CV_32F)
    for a, b in zip(g, g[1:]):
        s, r = cv2.phaseCorrelate(a, b, win); pos.append(pos[-1] + (np.array(s) if r > 0.15 and np.hypot(*s) < 12 else 0))
    pos = np.array(pos); cut = lambda i, m=0: cv2.warpAffine(F[i], np.float32([[1, 0, -pos[i][0] - x0 + m], [0, 1, -pos[i][1] - y0 + m]]), (x1 - x0 + 2 * m, y1 - y0 + 2 * m), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    o = np.array([openness(cut(i)) for i in range(len(F))]); lo, hi = np.percentile(o, 4), np.percentile(o, 94); o = np.clip((o - lo) / (hi - lo), 0, 1); o = cv2.GaussianBlur(o[None], (0, 0), 1.0)[0]
    x, sr = sf.read(wav); w = np.array([mouth(x, sr, i / FPS - at)[0] if 0 <= i / FPS - at < len(x) / sr else 0.0 for i in range(len(F))]); w = cv2.GaussianBlur(w[None], (0, 0), 1.6)[0]; w = np.clip(w / max(1e-3, np.percentile(w, 97)), 0, 1)
    if near:                                                   # silent before and after the line: the figure's own mouth
        end = at + len(x) / sr; k = np.array([np.clip((i / FPS - end - .12) / .3, 0, 1) for i in range(len(F))]); w = w * (1 - k) + o * k
    p = path(o, w, near=near); got = o[p]; print("frames", len(F), "match", round(float(np.corrcoef(got, w)[0, 1]), 2), "before", round(float(np.corrcoef(o, w)[0, 1]), 2), "jumps", int((np.abs(np.diff(p)) > 4).sum()), flush=True)
    m = 30; h0, w0 = y1 - y0 + 2 * m, x1 - x0 + 2 * m; Y, X = np.mgrid[0:h0, 0:w0].astype(np.float32); q = ((np.abs(X - w0 / 2) / (w0 / 2)) ** 3 + (np.abs(Y - h0 / 2) / (h0 / 2)) ** 3) ** (1 / 3); M = np.clip((1 - q) / 0.22, 0, 1)[..., None]; M = M * M * (3 - 2 * M)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{F[0].shape[1]}x{F[0].shape[0]}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for t, f in enumerate(F):
        a = cut(p[t], m).astype(np.float32); base = cut(t, m).astype(np.float32); e = M[..., 0] < 0.25; a = a + (base[e].mean(0) - a[e].mean(0)) * 0.7; T = np.float32([[1, 0, pos[t][0] + x0 - m], [0, 1, pos[t][1] + y0 - m]]); size = (f.shape[1], f.shape[0])
        A = cv2.warpAffine(a, T, size, flags=cv2.INTER_LINEAR); K = cv2.warpAffine(M, T, size)[..., None]; f = f * (1 - K) + A * K; ff.stdin.write((f.clip(0, 255) + .5).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main()
