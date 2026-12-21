"""anim.frame: one frame being painted - the picture, the glow buffer, the camera and the clock."""
from contextlib import contextmanager

import cairo

from .core import W, H


class Frame:
    def __init__(self, surf, gsurf, cam, t, shot=None, gt=0.0):
        self.surf, self.gsurf = surf, gsurf
        self.ctx = cairo.Context(surf)
        self.glow = cairo.Context(gsurf)
        self.cam, self.t, self.shot, self.gt = cam, t, shot, gt
        self.flash = 0.0
        self.exposure = 1.0
        self.events = []
        self.lux = None              # anim.lux light settings of the shot (None = off)
        self.dof_r = 0.0             # depth of field: blur radius for the far layers
        self._dof_done = False

    @contextmanager
    def layer(self, depth=1.0):
        c, g = self.ctx, self.glow
        if depth >= 0.95 and not self._dof_done:     # the subject plane opens: the far layers go soft
            self._dof_done = True
            if self.dof_r > 0:
                from . import lux
                lux.dof(self, self.dof_r)
        c.save(); g.save()
        c.identity_matrix(); g.identity_matrix()
        self.cam.apply(c, self.t, depth)
        self.cam.apply(g, self.t, depth, scale=0.5)
        try:
            yield c, g
        finally:
            c.restore(); g.restore()

    @contextmanager
    def screen(self):
        """screen space (no camera) - for rain, captions, overlays"""
        c, g = self.ctx, self.glow
        c.save(); g.save()
        c.identity_matrix(); g.identity_matrix(); g.scale(0.5, 0.5)
        try:
            yield c, g
        finally:
            c.restore(); g.restore()


def new_surfaces():
    return (cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H), cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 2, H // 2))


def clear(surf, col=(0, 0, 0)):
    c = cairo.Context(surf)
    c.set_operator(cairo.OPERATOR_SOURCE)
    if len(col) == 4:
        c.set_source_rgba(*col)
    else:
        c.set_source_rgb(*col)
    c.paint()
