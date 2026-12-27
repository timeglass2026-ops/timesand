"""Finish of a rendered frame: a small line-art network redraws it four times larger, then it is scaled to full HD."""
import os

import cv2
import numpy as np

MODEL = os.environ.get("MESE_SR", "/tmp/b/sr/model.onnx")          # TheGuy444/Real-ESRGAN-ONNX on Hugging Face (BSD-3)
_S = None


def providers():
    """the fastest engine this computer has: NVIDIA (CUDA), any Windows card (DirectML), or the processor"""
    import onnxruntime as ort
    have = ort.get_available_providers()
    return [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "CPUExecutionProvider") if p in have]


def sr(im, T=96, P=16):
    global _S
    if _S is None:
        import onnxruntime as ort
        _S = ort.InferenceSession(MODEL, providers=providers())
    n = _S.get_inputs()[0].name; im = im[:, :, ::-1].astype(np.float32) / 255; H, W = im.shape[:2]; out = np.zeros((H * 4, W * 4, 3), np.float32)
    p = np.pad(im, ((P, T + 2 * P), (P, T + 2 * P), (0, 0)), "reflect")
    for y in range(0, H, T):
        for x in range(0, W, T):
            o = _S.run(None, {n: p[y:y + T + 2 * P, x:x + T + 2 * P].transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)[P * 4:(P + T) * 4, P * 4:(P + T) * 4]
            h, w = min(T, H - y) * 4, min(T, W - x) * 4; out[y * 4:y * 4 + h, x * 4:x * 4 + w] = o[:h, :w]
    return (out.clip(0, 1) * 255 + 0.5).astype(np.uint8)[:, :, ::-1]


def finish(im, W=1080, H=1920):
    big = cv2.resize(sr(im), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32); low = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    g = lambda a: cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H))
    out = (big + g(low) - g(big)) / 255                              # the tones stay those of the render
    b = cv2.resize(np.clip(out - 0.55, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA); out = out + 0.5 * cv2.resize(cv2.GaussianBlur(b, (0, 0), 13), (W, H))
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
