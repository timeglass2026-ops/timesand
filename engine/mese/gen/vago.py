"""Lays the finished clips (utomunka.py) under the shots of the film: frames <shot>_0000.jpg for anim/plate.py.
python vago.py CUTS.json OUT_DIR [shot ...]      CUTS.json: {"0": {"dur": 4.1, "clips": [["a.mp4", 2.77, 0], ["b.mp4", 1.33, 0.2]]}}
clip = file, seconds shown, seconds skipped at its start. PRE frames before second 0 and POST after the end run on for the way in and out."""
import json
import os
import sys

import cv2

PRE, POST = 60, 75


def frames(path):
    v, out = cv2.VideoCapture(path), []
    while True:
        ok, f = v.read()
        if not ok:
            return out
        out.append(cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 93])[1].tobytes())


def swing(i, n):
    """past the ends a clip plays backwards, slowly fading movement never stops dead"""
    return -i if i < 0 else 2 * (n - 1) - i if i >= n else i


def main():
    cuts, out, only = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    for shot, c in cuts.items():
        if only and shot not in only:
            continue
        seq, end = [], 0.0
        for k, (path, dur, skip) in enumerate(c["clips"]):
            fr, a = frames(path), int(round(end * 60)); end += dur; b = int(round(end * 60)); s = int(round(skip * 60))
            lo, hi = (-PRE if k == 0 else 0), b - a + (POST if k == len(c["clips"]) - 1 else 0)
            if s + b - a > len(fr) + 1:
                print(f"shot {shot}: {os.path.basename(path)} is {(s + b - a - len(fr)) / 60:.2f} s short")
            seq += [fr[max(0, min(len(fr) - 1, swing(s + i, len(fr))))] for i in range(lo, hi)]
        if abs(end - c["dur"]) > .02:
            print(f"shot {shot}: clips last {end:.2f} s, the shot {c['dur']}")
        for i, f in enumerate(seq):
            open(f"{out}/{shot}_{i:04d}.jpg", "wb").write(f)
        print(shot, len(seq), "frames")


if __name__ == "__main__":
    main()
