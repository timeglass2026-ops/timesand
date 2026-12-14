"""anim.qa: check a finished video like an editor would - how much it moves, where it stands still, how often it cuts,
and a contact sheet to look at. Used after every render to compare against the reference videos.

    python -m anim.qa video.mp4 [ref1.mp4 ...]        # prints the motion report, writes video-sheet.png

Motion is measured on a small grey copy (135x240, 30 fps): mean absolute difference between frames.
Reference levels measured 2026-12-14 (owner's examples): "Who's pulling?" mean 2.5, 82% moving frames,
22 hard cuts in 37 s; "conveyor / DISCIPLINE" mean 5.1, 99% moving. Our old legend videos: 1.5, 63%.
"""
import json
import os
import subprocess
import sys

import numpy as np

TARGET = {"mean_diff": 2.5, "moving_frames": 0.80, "longest_still_s": 1.2}


def _gray(path, w=135, h=240, fps=30):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def motion(path, fps=30):
    """motion report of a video file"""
    a = _gray(path, fps=fps)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    still = d < 0.15
    best = cur = 0
    for s in still:
        cur = cur + 1 if s else 0
        best = max(best, cur)
    per_sec = [round(float(d[i * fps:(i + 1) * fps].mean()), 2) for i in range(len(d) // fps)]
    return {
        "dur": round(len(a) / fps, 2),
        "mean_diff": round(float(d.mean()), 3),
        "median": round(float(np.median(d)), 3),
        "moving_frames": round(float((d > 0.35).mean()), 3),
        "still_frames": round(float(still.mean()), 3),
        "longest_still_s": round(best / fps, 2),
        "hard_cuts": int((d > 12).sum()),
        "per_second": per_sec,
        "brightness": round(float(a.mean()), 1),
    }


def verdict(rep):
    """short list of problems against the reference targets"""
    out = []
    if rep["mean_diff"] < TARGET["mean_diff"]:
        out.append("too calm: mean motion %.2f < %.1f" % (rep["mean_diff"], TARGET["mean_diff"]))
    if rep["moving_frames"] < TARGET["moving_frames"]:
        out.append("too many still frames: %d%% moving < %d%%" % (rep["moving_frames"] * 100, TARGET["moving_frames"] * 100))
    if rep["longest_still_s"] > TARGET["longest_still_s"]:
        out.append("frozen for %.1f s somewhere" % rep["longest_still_s"])
    slow = [i for i, v in enumerate(rep["per_second"]) if v < 0.8]
    if slow:
        out.append("slow seconds: %s" % slow)
    return out


def sheet(path, out_png=None, n=24, cols=8, w=180):
    """contact sheet: n frames spread over the video"""
    from PIL import Image
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout.strip() or 0)
    h = int(w * 16 / 9)
    rows = (n + cols - 1) // cols
    im = Image.new("RGB", (w * cols, h * rows))
    for i in range(n):
        t = (i + 0.5) * dur / n
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1", "-vf",
                              f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        if len(raw) == w * h * 3:
            im.paste(Image.frombytes("RGB", (w, h), raw), ((i % cols) * w, (i // cols) * h))
    out_png = out_png or os.path.splitext(path)[0] + "-sheet.png"
    im.save(out_png)
    return out_png


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    reps = {}
    for p in argv:
        r = motion(p)
        reps[os.path.basename(p)] = r
        print(os.path.basename(p)[:44], json.dumps({k: v for k, v in r.items() if k != "per_second"}))
    first = argv[0]
    v = verdict(reps[os.path.basename(first)])
    print("verdict:", "OK" if not v else "; ".join(v))
    print("sheet:", sheet(first))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
