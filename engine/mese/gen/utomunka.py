"""Finishes a moving shot: the colours of its still, full HD line art, 60 frames a second.
python utomunka.py FRAME_DIR STILL OUT.mp4 [first frame]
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


def main():
    src = sorted(glob.glob(sys.argv[1] + "/*.png"))[int(sys.argv[4]) if len(sys.argv) > 4 else 3:]; fr = [cv2.imread(f) for f in src]; h, w = fr[0].shape[:2]
    still = cv2.resize(cv2.imread(sys.argv[2]), (w, h), interpolation=cv2.INTER_AREA); L = lambda im: cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    A = np.concatenate([L(f)[::4, ::4].reshape(-1, 3) for f in fr[:8]]); B = L(still)[::4, ::4].reshape(-1, 3); q = np.linspace(0, 100, 33)     # one gentle colour curve for the whole shot
    lut = [(np.percentile(A[:, k], q), np.percentile(B[:, k], q)) for k in range(3)]; out = []
    for f in fr:
        l = L(f); c = np.dstack([np.interp(l[..., k], np.maximum.accumulate(lut[k][0]) + np.arange(33) * 1e-4, lut[k][1]).astype(np.float32) for k in range(3)]); l = l * 0.15 + c * 0.85
        f = (cv2.cvtColor(l, cv2.COLOR_LAB2BGR).clip(0, 1) * 255 + 0.5).astype(np.uint8); big = sr(f); k = max(W / big.shape[1], H / big.shape[0]); big = cv2.resize(big, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        y, x = (big.shape[0] - H) // 2, (big.shape[1] - W) // 2; out.append(big[y:y + H, x:x + W])
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "60", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", sys.argv[3]], stdin=subprocess.PIPE)
    n = int((len(out) - 1) * STEP) + 1
    for i in range(n):
        s = i / STEP; k = int(s); t = s - k; ff.stdin.write((out[k] if t < 0.02 else between(out[k], out[k + 1], t)).tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    main()
