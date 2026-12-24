"""anim.plate: a set that shows ready-made frames (anim/living_still.py), so that captions, voice, sounds and the way in and
out of the shot stay those of every other film. Options: dir, take (name of the frames "<take>_0000.jpg"), pre (frames
before second 0), beds [(name, gain)]."""
import os

import cairo
import cv2
import numpy as np

from .sets import Set


class Plate(Set):
    name = "plate"
    grade = "none"
    bloom = 0.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.talk = lambda t: 0.0
        d, k = str(self.opt("dir", "")), str(self.opt("take", ""))
        self.path = os.path.join(d, k + "_%04d.jpg")
        self.pre = int(self.opt("pre", 60))
        self.n = len([f for f in os.listdir(d) if f.startswith(k + "_")]) if os.path.isdir(d) else 0
        self.last = None

    def ambience(self, dur):
        return [tuple(b) for b in self.opt("beds") or []]

    def back(self, F):
        i = max(0, min(self.n - 1, int(round(F.t * 60)) + self.pre))
        if self.last is None or self.last[0] != i:
            im = cv2.imread(self.path % i)
            self.last = i, None if im is None else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]).copy()
        if self.last[1] is None:
            return
        a = self.last[1]
        s = cairo.ImageSurface.create_for_data(a, cairo.FORMAT_RGB24, a.shape[1], a.shape[0])
        c = F.ctx
        c.save()
        c.identity_matrix()
        c.scale(F.ctx.get_target().get_width() / a.shape[1], F.ctx.get_target().get_height() / a.shape[0])
        c.set_source_surface(s, 0, 0)
        c.paint()
        c.restore()


from .sets import SETS  # noqa: E402

SETS["plate"] = Plate
