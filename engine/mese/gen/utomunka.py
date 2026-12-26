"""Finishes a moving shot: the colours of its still, full HD line art, 60 frames a second.
python utomunka.py FRAME_DIR STILL OUT.mp4 [first frame]
LEN=seconds stretches or tightens the shot to that length; TWOS=1 for rajzfilm.py.
MESE_SR: the line-art enlarger (TheGuy444/Real-ESRGAN-ONNX); MESE_RIFE: in-between frames (t9749/rife-4.25-lite-onnx, MIT)"""
import glob
import os
import subprocess
import sys

import cv2
import numpy as np
import onnxruntime as ort

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from mese.sharpen import sr

W, H = 1080, 1920
STEP = 60 / float(os.environ.get("FPS_IN", 24))                 # shown frames for one drawn frame (rajzfilm.py draws 16 a second)
R = ort.InferenceSession(os.environ.get("MESE_RIFE", "/tmp/b/rife/rife_v425lite.onnx"), providers=["CPUExecutionProvider"])


def between(a, b, t):
    p = lambda f: cv2.copyMakeBorder(f, 0, 0, 4, 4, cv2.BORDER_REPLICATE)[:, :, ::-1].astype(np.float32).transpose(2, 0, 1)[None] / 255
    o = R.run(None, {"img0": np.ascontiguousarray(p(a)), "img1": np.ascontiguousarray(p(b)), "timestep": np.full((1, 1, 1, 1), t, np.float32)})[0][0]
    return (o.transpose(1, 2, 0)[:, 4:4 + W, ::-1].clip(0, 1) * 255 + 0.5).astype(np.uint8)


def drawings(files, whole=False):
    """The anime model draws on twos and may stand still at first: the frames that are really new drawings, with their time (in frames)."""
    g = [cv2.imread(f, 0).astype(np.float32) for f in files]; d = np.array([np.abs(b - a).mean() for a, b in zip(g, g[1:])]); on = np.nonzero(d > max(2.5, .35 * d.max()))[0]
    a = max(0, int(on[0]) - 2) if len(on) and not whole else 0; keep = [a]
    for i in range(a, len(d)):
        near = max(d[max(a, i - 1):i + 2]);
        if d[i] >= .55 * near and i + 1 - keep[-1] >= 1: keep.append(i + 1)
        elif i + 1 - keep[-1] >= 3: keep.append(i + 1)
    if keep[-1] != len(files) - 1 and len(files) - 1 - keep[-1] > 1: keep.append(len(files) - 1)
    return keep


def times(files, at):
    """when each drawing is shown: where the figure only waits, the time runs faster"""
    g = [cv2.imread(f, 0).astype(np.float32) for f in files]; v = np.array([np.abs(b - a).mean() / (j - i) for a, b, i, j in zip(g, g[1:], at, at[1:])]); lim = .4 * np.percentile(v, 80)
    return [0.0] + list(np.cumsum([(j - i) * (1 if q >= lim else max(.25, q / lim)) for q, i, j in zip(v, at, at[1:])]))


def main():
    src = sorted(glob.glob(sys.argv[1] + "/*.png"))[int(sys.argv[4]) if len(sys.argv) > 4 else 3:]; at = drawings(src, len(sys.argv) > 5 or len(sys.argv) > 4 and int(sys.argv[4]) > 0) if os.environ.get("TWOS") else list(range(len(src))); src = [src[i] for i in at]; at = times(src, at) if os.environ.get("TWOS") else at; fr = [cv2.imread(f) for f in src]; h, w = fr[0].shape[:2]
    still = cv2.resize(cv2.imread(sys.argv[2]), (w, h), interpolation=cv2.INTER_AREA); L = lambda im: cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    A = np.concatenate([L(f)[::4, ::4].reshape(-1, 3) for f in fr[:8]]); B = L(still)[::4, ::4].reshape(-1, 3); q = np.linspace(0, 100, 33)     # one gentle colour curve for the whole shot
    lut = [(np.percentile(A[:, k], q), np.percentile(B[:, k], q)) for k in range(3)]; out = []
    for f in fr:
        l = L(f); c = np.dstack([np.interp(l[..., k], np.maximum.accumulate(lut[k][0]) + np.arange(33) * 1e-4, lut[k][1]).astype(np.float32) for k in range(3)]); l = l * 0.15 + c * 0.85
        f = (cv2.cvtColor(l, cv2.COLOR_LAB2BGR).clip(0, 1) * 255 + 0.5).astype(np.uint8); big = sr(f); k = max(W / big.shape[1], H / big.shape[0]); big = cv2.resize(big, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        y, x = (big.shape[0] - H) // 2, (big.shape[1] - W) // 2; out.append(big[y:y + H, x:x + W])
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "60", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", sys.argv[3]], stdin=subprocess.PIPE)
    n = int(float(os.environ["LEN"]) * 60) if os.environ.get("LEN") else int(at[-1] * STEP) + 1; step = (n - 1) / at[-1]      # LEN: seconds the shot has to last in the film
    for i in range(n):
        s = min(at[-1], i / step); k = min(len(at) - 2, int(np.searchsorted(at, s, 'right')) - 1); t = (s - at[k]) / (at[k + 1] - at[k]); ff.stdin.write((out[k] if t < 0.02 else out[k + 1] if t > .98 else between(out[k], out[k + 1], t)).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main()
