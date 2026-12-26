"""anim.film: the editor. A film = shots on a timeline, transitions between them, voice + foley + ambience,
rendered in parallel with optional motion blur, encoded like the rest of the studio (1080x1920, H.264, two audio
tracks: 0 = full mix, 1 = voice + effects only).

    from anim.film import render
    info = render(spec, "out.mp4", voice=True, cache="/tmp/hang")

Film spec (JSON):
{
  "format": "film", "title": "...", "fps": 60, "seed": 3,
  "turn": 3,                        # index of the shot where the story turns (TikTok drop sync), or a time in s
  "aspect": "9:16",                 # or "16:9" = 1920x1080 long video (render() switches process by itself)
  "wide_zoom": 0.68,                # 16:9 only: camera zooms x this (1.0 = zooms already written for 16:9)
  "tight": true,                    # narrated shots last exactly line + natural pause (no dead air)
  "palette": "golden",              # colour palette (fx.PALETTES), default picked from the title
  "punch_in": true,                 # editor's punch-in on the strongest word of long talking shots (default: 16:9)
  "captions": "vintage",            # caption look: vintage (old Hollywood / art deco, default) or modern (Poppins)
  "shots": [
    {"set": {"name": "den", "fire": true},   # + story props: "empty_chair", "coat", "lamp_out", "phone" + "ring"
                                    # (anim/README.md "Story props"); the set plays their sounds itself
     "dur": 3.4,                    # length of a shot without narration; with narration only for the turn shot,
                                    # the last shot and "keep": true shots (then it is a minimum)
     "narration": "At twenty-five, I didn't have a dime.",
     "voice_at": 0.06,              # line starts this long after the cut (negative = J-cut), "pause", "hold", "mood"
     "actors": [ {actor spec, see anim/acts.py} ],
     "camera": {camera spec, see anim/camera.py},
     "text": [ {"t": 0.3, "dur": 2.6, "box": "BROKE AT 25.", "gold": ["25."]} ],
     "trans": {"type": "bubble", "dur": 0.9},     # how this shot comes in (bubble: cloud over Grandpa's head)
     "fx": {"smoke": true},
     "sfx": [[1.2, "boom", 0.6]], "beds": [["fire", 0.12]],   # names: audio.NAMES / audio.BEDS
     "grade": "den", "mblur": 1, "speed": 1.0,
     "beats": true,                 # the speaker nods / leans / marks the stressed words with his hand (default on)
     "punch_in": false}             # this shot only
  ]
}
Transitions: cut, fade, flash, whip, iris, zoom, bubble (story grows out of a thought cloud over Grandpa's head),
unbubble (the story shrinks back into the cloud), smoke (the way into the story out of Grandpa's cigar smoke),
unsmoke (the way back). A bubble / unbubble next to a shot where Grandpa holds a cigar is played as smoke / unsmoke
(owner 2026-12-15); "style": "cloud" in the trans keeps the cloud.
smoke / unsmoke (owner 2026-12-21: "ahogy kifújja a füstöt fel néz és ott jelenik meg a füstfelhőben a történet és
onnan van vágás a történetre"): Grandpa pulls on the cigar, tips his head back, looks up and blows the smoke up; it
billows into a cloud over his head, the story appears in the cloud, the camera rises into it, then a hard cut to the
story (2.15 s; the story's line starts at 1.05 s, over the cloud). The way back: a cut to Grandpa still looking up at
the fading cloud, his eyes come down to the kid (1.35 s; his line at 0.9 s). "style": "fill" = the first version
(the smoke fills the whole frame, the story forms in it). anim/smoke.py, acts blow_up / look_back.
Grandpa coughs now and then (owner 2026-12-15): a shot's "cough": "before" | "after" puts a smoker's cough before or
after its line (the voice waits for it); with none written, about every second film gets one by itself.
"""
import hashlib
import json
import math
import os
import shutil
import subprocess
import tempfile
import time

import cairo
import numpy as np

from .core import W, H, WIDE, TS, ASPECT, map_xy, clamp, lerp, ease, smoothstep, rand, noise, Track
from . import lux
from . import thread, fx, sets, text, audio, smoke
from . import rig
from .acts import Actor
from .camera import Camera
from . import cine, vfx
from .frame import Frame, new_surfaces, clear
from . import boss

boss.register()


def is_grandpa_look(lk):
    return isinstance(lk, str) and lk.startswith("grandpa") and lk != "grandpa_young"

FPS = 60          # owner 2026-12-14: smoother motion (a spec may still ask for 30 with "fps_lock": true)


class Shot:
    def __init__(self, spec, idx, seed=0, fps=FPS):
        self.spec = spec
        self.idx = idx
        self.fps = fps
        self.set = sets.make(spec.get("set", "den"), seed)
        self.actors = {}
        for a in spec.get("actors", []):
            a = self._resolve(a)
            act = Actor(a, ground=self._ground, seed=seed + idx)
            self.actors[act.id] = act
        if getattr(self.set, "hosts", False):        # the office paints Grandpa front-on itself (anim/boss.py)
            for act in self.actors.values():
                act.hidden = True
                if is_grandpa_look(act.spec.get("look")) and self.set.host is None:
                    self.set.host = act
                elif act.spec.get("look") == "kid" and self.set.kid is None and self.set.opt("kid", True):
                    self.set.kid = act
            self.set.shot = self
        self.dur = float(spec.get("dur", 3.0))
        self.voice = None
        self.texts = spec.get("text", [])
        self.trans = spec.get("trans") or {"type": "cut"}
        if isinstance(self.trans, str):
            self.trans = {"type": self.trans}
        self.fx = spec.get("fx", {})
        self.grade = fx.GRADES.get(spec.get("grade", self.set.grade))
        self.mblur = int(spec.get("mblur", 1))
        self.cam = None
        self.speed = Track.of(spec.get("speed", 1.0), default_ease="sine_inout")
        self._tmap = None

    def _ground(self, x, t=None):
        return self.set.ground(x, t)

    def _resolve(self, a):
        """set-relative shortcuts in actor specs: "seat": "chair" = the set's armchair (Grandpa's wingback),
        hand rest on its armrest, armrest drawn over his hips"""
        a = json.loads(json.dumps(a))
        seats = self.set.seats() if hasattr(self.set, "seats") else {}
        for item in a.get("do", []):
            nm = item.get("seat")
            if item.get("do") == "lie" and isinstance(item.get("at"), str):
                nm = item.pop("at")                   # "lie" "at": "bed" = in the hospital bed (pelvis on the mattress)
            if isinstance(nm, str):
                sp = seats.get(nm)
                if sp is None:
                    raise ValueError("set %s has no seat %r (has %s)" % (self.set.name, nm, ", ".join(seats) or "none"))
                if item.get("do") == "lie":
                    item.pop("seat", None)
                    item["at"] = list(sp["seat"])
                    if sp.get("f"):
                        a.setdefault("f", sp["f"])
                    a.setdefault("x", item["at"][0])
                    if hasattr(self.set, "occupied"):
                        self.set.occupied.add(nm)
                    continue
                item["seat"] = list(sp["seat"])
                if sp.get("rest"):
                    item.setdefault("rest", list(sp["rest"]))
                if sp.get("desk"):
                    item.setdefault("desk", list(sp["desk"]))
                if sp.get("style") and item.get("style") in (None, "idle"):
                    item["style"] = sp["style"]        # the car's driver seat: hands on the wheel ("drive")
                if sp.get("car"):
                    item["car"] = True
                if sp.get("front"):
                    a["in_chair"] = nm
                if sp.get("f"):
                    a.setdefault("f", sp["f"])          # the chair decides which way its sitter faces
                a.setdefault("x", item["seat"][0])
                if hasattr(self.set, "occupied"):
                    self.set.occupied.add(nm)
        return a

    def finalize(self, dur):
        self.dur = dur
        if hasattr(self.set, "talk"):                # sets that paint Grandpa themselves (hearth): his lips follow the voice
            self.set.talk = self.talk_at
        boss.fix_auto_camera(self, self.idx, 0)
        cs = dict(self.spec.get("camera") or {})
        if WIDE and getattr(self, "wide_zoom", None) is not None:
            cs.setdefault("wide_zoom", self.wide_zoom)
        self.cam = Camera(cs, dur + 2.0, self.fps, self.actors)
        mv = cine.parse(self.spec["move"]) if "move" in self.spec else getattr(self, "auto_move", [])
        if mv and not self.cam.follow and self.spec.get("cine", getattr(self, "film_cine", True)) is not False:
            self.cam.cine = cine.Moves(mv, dur)      # Higgsfield-style director's moves (anim/cine.py)
        # time remap (slow motion / speed ramps for edits): shot time = integral of speed
        n = int((dur + 3.5) * self.fps) + 2
        tm, acc = [], 0.0
        for i in range(n):
            tm.append(acc)
            acc += self.speed(i / self.fps) / self.fps
        self._tmap = tm

    def local(self, t):
        if self._tmap is None:
            return t
        f = t * self.fps
        i = int(clamp(math.floor(f), 0, len(self._tmap) - 2))
        u = f - i
        return self._tmap[i] + (self._tmap[i + 1] - self._tmap[i]) * u

    # ------------------------------------------------------------------ painting
    def paint(self, surf, gsurf, t_out, gt=0.0, post=True, overlay=True):
        t = self.local(t_out)
        clear(surf, (0, 0, 0))
        clear(gsurf, (0, 0, 0, 0))
        self.set._t = t
        F = Frame(surf, gsurf, self.cam, t, self, gt)
        F.lux = lux.settings(self)                  # owner 2026-12-21: shadows, rim light, soft backgrounds, smoky air
        F.dof_r = float(self.spec.get("dof", lux.dof_radius(F, F.lux))) if F.lux else 0.0
        if F.lux and self.spec.get("rack"):
            F.dof_r = cine.rack(self.spec, t, F.dof_r)
        self.set.back(F)
        order = sorted(self.actors.values(), key=lambda a: float(a.spec.get("z", 0)))
        drawn = []
        with F.layer(1.0) as (c, g):
            for a in order:
                if getattr(a, "hidden", False):
                    continue
                if a.spec.get("behind_front", True):
                    ap = float(Track.of(a.spec.get("alpha", 1.0))(t))
                    if self.spec.get("vfx"):
                        ap *= vfx.actor_alpha(self, a, t)
                    ex = self._extra(a, t)
                    # a sitter fading away (a memory, a ghost): the chair stays solid, its arm is drawn after her
                    front = ex.pop("before_near_arm", None) if ap < 0.999 else None
                    if ap > 0.01:
                        J, p, ex = self._draw_lit(F, c, g, a, t, ap, ex)
                        drawn.append((a, J, p, ex))
                    if front is not None:
                        front(c)
        self.set.front(F)
        with F.layer(1.0) as (c, g):
            for a in order:
                if not a.spec.get("behind_front", True) and not getattr(a, "hidden", False):
                    J, p, ex = self._draw_lit(F, c, g, a, t, 1.0, self._extra(a, t))
                    drawn.append((a, J, p, ex))
            for a, J, p, ex in drawn:
                self._smoke(c, g, a, t, ex)
            if self.spec.get("vfx"):
                vfx.world(F, c, g, self, t, drawn)        # an actor's ash or halo (anim/vfx.py)
        if self.spec.get("threads"):                 # ROPE: the gold thread between hands (anim/thread.py)
            with F.layer(1.0) as (c, g):
                thread.paint(c, g, self, t, drawn)
        self.set.light(F)
        lux.air(F, F.lux)
        with F.layer(1.0) as (c, g):
            for item in self.fx.get("sparks", []):
                fx.sparks(c, g, t, *item)
        if self.fx.get("coins"):
            with F.screen() as (c, g):
                for item in self.fx["coins"]:
                    it = item if isinstance(item, dict) else {"t": item}
                    fx.coins(c, g, t, float(it.get("t", 0)), n=int(int(it.get("n", 40)) * max(1.0, W / 1350.0)),
                             dur=float(it.get("dur", 2.4)), seed=float(it.get("seed", 1.0)), size=float(it.get("size", 42)) * TS)
        vfx.screen(F, self, t)                       # motes, embers, snow, petals, money rain
        if post:
            fx.bloom(surf, gsurf, strength=float(self.spec.get("bloom", getattr(self.set, "bloom", 1.0))), flash=F.flash,
                     exposure=float(Track.of(self.spec.get("exposure", 1.0))(t)))
            if self.spec.get("cine", getattr(self, "film_cine", True)) is not False:
                cine.lens(surf, gsurf, flare=float(self.spec.get("flare", 1.3)),
                          rays=float(self.spec.get("rays", cine.RAYS.get(self.set.name, 0.6))))
                if self.cam.cine is not None:
                    cine.zoom_blur(surf, self.cam.cine.snap(t))
            if self.grade:
                self.grade.apply(surf)
            vfx.post(surf, self, t)                  # light leak, film burn, flashes, glitch, frost
            c = cairo.Context(surf)
            fx.vignette(c, float(self.spec.get("vignette", 0.62)))
            if self.spec.get("letterbox"):
                fx.letterbox(c, float(Track.of(self.spec["letterbox"])(t)))
            fx.grain(surf, t + self.idx * 3.1, float(self.spec.get("grain", 0.018)))
        if overlay:
            self.overlay(surf, t_out, subs=overlay != "texts")
        return F

    GRANDPA_LOOKS = ("grandpa", "grandpa_cane", "grandpa_free", "grandpa_bare")

    def _draw_lit(self, F, c, g, a, t, ap, ex):
        """an actor with the light pass (anim/lux.py): cast shadow, contact shadow, rim light"""
        if F.lux is None or a.spec.get("lux") is False:
            return a.draw(c, t, glow=g, alpha=ap, extra=ex)
        contact = None
        try:
            J = rig.fk(a.body, a.pose_at(t))
            low = max(("l_toe", "r_toe", "l_ankle", "r_ankle"), key=lambda k: J[k][1])
            x = (J["l_toe"][0] + J["r_toe"][0]) * 0.5
            gy = self.set.ground(x, t)
            if gy is not None and abs(J[low][1] - gy) < a.body.h * 0.12:
                contact = (x, gy, a.body.h * 0.30)
        except Exception:
            contact = None
        return lux.lit(F, c, g, lambda cc: a.draw(cc, t, glow=g, alpha=ap, extra=ex), F.lux, contact=contact)

    def speaker(self):
        """who moves his lips to the narration in this shot: an actor with "talks": true, else old Grandpa when
        he is on screen (never in a voice-over shot: "voiceover": true)"""
        if getattr(self, "_spk", 0) != 0:
            return self._spk
        self._spk = None
        if self.spec.get("narration") and not self.spec.get("voiceover"):
            for a in self.actors.values():
                if a.spec.get("talks"):
                    self._spk = a.id
                    break
            else:
                for a in self.actors.values():
                    if a.spec.get("look") in self.GRANDPA_LOOKS and a.spec.get("talks") is not False:
                        self._spk = a.id
                        break
        return self._spk

    def setup_beats(self, seed=0):
        """the speaker moves with his words (owner 2026-12-14: lifelike): beats on the stressed words from the
        voice's word times (evenly spread when there is no voice). "beats": false in a shot turns it off."""
        spk = self.speaker()
        if not spk or self.spec.get("beats") is False or spk not in self.actors:
            return
        words = str(self.spec.get("narration") or "").split()
        if not words:
            return
        wt = self.word_times if self.word_times and len(self.word_times) == len(words) else None
        if wt is None:
            vl = self.voice_len or max(1.2, len(words) * 0.33)
            step = vl / len(words)
            wt = [(w, i * step, (i + 1) * step) for i, w in enumerate(words)]
        beats = talk_beats(wt, self.spec.get("sub_gold", ()), seed=seed * 31 + self.idx)
        va = self.v_at
        a = self.actors[spk]
        a.set_beats([(va + t0, s, k) for (t0, s, k) in beats], speak=(va + float(wt[0][1]), va + float(wt[-1][2])))
        self._auto_cut_in(a, [(va + t0, s) for (t0, s, k) in beats])

    def _auto_cut_in(self, a, beats):
        """an editor's punch-in on the strongest word of a long talking shot (16:9 by default, where talking shots
        run longer and the wide frame needs it; "punch_in": true/false in a shot or the film overrides): one hard
        cut to a 16% tighter frame on the speaker's head, never in the first 1.3 s or the last 1.1 s, never on a
        follow camera or a shot that already zooms a lot"""
        want = self.spec.get("punch_in", self.film_punch_in)
        if want is None:
            want = WIDE
        if not want or not beats or self.cam is None or self.cam.follow or self.cam.cutins:
            return
        zs = [self.cam.z(t) for t in (0.0, self.dur * 0.5, self.dur)]
        if max(zs) / max(1e-6, min(zs)) > 1.3 or self.dur < 3.8:
            return
        ok = [(s, -tb, tb) for tb, s in beats if 1.3 <= tb <= self.dur - 1.1]
        if not ok:
            return
        s, _, tb = max(ok)
        if getattr(a, "hidden", False) and hasattr(self.set, "head_world"):
            hx, hy = self.set.head_world(tb)
            self.cam.cutins = [(tb - 0.04, 0.16, (hx, hy + 40))]
            return
        J = rig.fk(a.body, a.pose_at(tb))
        hx, hy = J["head"]
        self.cam.cutins = [(tb - 0.04, 0.16, (hx, hy + a.body.head_r * 0.6))]

    film_punch_in = None
    film_lux = None

    talk_env = None

    def talk_at(self, t):
        """mouth opening 0..1 from the voice envelope (100 Hz), shot time"""
        env = self.talk_env
        if env is None:
            return 0.0
        i = (t - self.v_at) * 100.0
        if i < 0 or i >= len(env) - 1:
            return 0.0
        k = int(i)
        u = i - k
        return float(env[k] * (1 - u) + env[k + 1] * u)

    def _extra(self, a, t=None):
        """per-actor painter hooks: a sitter "in_chair" gets the chair's armrest drawn between body and near arm;
        the speaker's mouth follows the voice"""
        ex = {}
        if t is not None and self.speaker() == a.id:
            ex["talk"] = self.talk_at(t)
        nm = a.spec.get("in_chair")
        if nm:
            sp = (self.set.seats() if hasattr(self.set, "seats") else {}).get(nm if isinstance(nm, str) else "chair")
            if sp and sp.get("front"):
                ex["before_near_arm"] = sp["front"]
        return ex

    def overlay(self, surf, t_out, texts=True, subs=True):
        c = cairo.Context(surf)
        if texts:
            text.draw_items(c, [x for x in self.texts if "say" not in x], t_out)
            for x in self.texts:                  # speech bubbles over a speaker's head (silent films)
                if "say" in x:
                    self._say(c, x, t_out)
        if subs and self.spec.get("narration") and self.spec.get("subtitles", True):
            words = self.spec["narration"].split()
            va = self.v_at
            vd = self.voice_len if self.voice_len else max(1.2, len(words) * 0.33)
            wt = self.word_times if self.word_times and len(self.word_times) == len(words) else None
            if WIDE:      # 16:9: low on the frame like film subtitles, a little bigger, wider lines
                y = map_xy(540, self.spec["sub_y"])[1] if "sub_y" in self.spec else H - 112
                text.subtitle(c, words, t_out - va, vd, y=y, size=48, max_w=1500, lead=0.0,
                              gold=self.spec.get("sub_gold", ()), times=wt)
            else:
                text.subtitle(c, words, t_out - va, vd, y=float(self.spec.get("sub_y", 1462)), lead=0.0,
                              gold=self.spec.get("sub_gold", ()), times=wt)

    def _say(self, c, it, t_out):
        t0, d = float(it.get("t", 0.0)), float(it.get("dur", 2.4))
        if not t0 <= t_out <= t0 + d or self.cam is None:
            return
        lt = self.local(t_out)
        at = it.get("at")
        if isinstance(at, str) and at in self.actors:
            a = self.actors[at]
            J = rig.fk(a.body, a.pose_at(lt))
            x, y = self.cam.to_screen(lt, J["head"][0], J["head"][1] - a.body.head_r * 1.2)
        elif isinstance(at, str) and any(at in h.actors for h in getattr(self, "halves", [])):
            j = next(k for k, h in enumerate(self.halves) if at in h.actors)
            h = self.halves[j]
            a = h.actors[at]
            J = rig.fk(a.body, a.pose_at(lt))
            x, y = h.cam.to_screen(lt, J["head"][0], J["head"][1] - a.body.head_r * 1.2)
            y = y - H / 4 + j * H / 2
        elif isinstance(at, (list, tuple)):
            x, y = self.cam.to_screen(lt, float(at[0]), float(at[1]))
        else:
            x, y = W / 2, H * 0.4
        text.bubble(c, it["say"], t_out - t0, d, x, y, size=float(it.get("size", 34)) * TS)

    voice_len = 0.0
    v_at = 0.25
    word_times = None

    def _smoke(self, c, g, a, t, ex):
        props = a.props_at(t)
        has = any(v in ("cigar", "cigar_mouth") for v in props.values())
        if has and self.fx.get("smoke", True):
            def src(tb):
                return cigar_tip(a, tb)
            fx.smoke(c, t, None, t_from=-3.0, rate=7.0, life=3.4, rise=62, spread=22, size=a.body.h * 0.022,
                     a=0.13, seed=a.seed, src_fn=src, wind=5.0)
        for (te, name, data) in a.events:
            if name == "exhale" and te - 0.1 <= t <= te + 3.3:
                p = a.pose_at(te)
                J = rig.fk(a.body, p)
                m = rig.mouth(a.body, J, p.get("f", 1))
                fx.puff(c, t, te, m, direction=p.get("f", 1), n=18, a=0.2, seed=te, size=a.body.h * 0.03)
            elif name == "cough_burst" and has and te - 0.05 <= t <= te + 3.3:     # a smoker coughs out smoke
                p = a.pose_at(te + 0.03)
                J = rig.fk(a.body, p)
                m = rig.mouth(a.body, J, p.get("f", 1))
                amp = float(data.get("amp", 1.0))
                fx.puff(c, t, te + 0.02, m, direction=p.get("f", 1), n=9, a=0.15 * amp, seed=te * 3.1,
                        size=a.body.h * 0.021)
        a.pose_at(t)


def cigar_tip(a, tb):
    p = a.pose_at(tb)
    J = rig.fk(a.body, p)
    f = p.get("f", 1)
    s = a.body.h / 320.0
    props = a.props_at(tb)
    if "cigar_mouth" in props.values():
        mx, my = rig.mouth(a.body, J, f)
        return mx + f * 30 * s, my + 6 * s
    side = "r" if props.get("r") == "cigar" else "l"
    hx, hy = J[side + "_hand"]
    ang = p.get("_cig_angle", -25.0) * math.pi / 180
    cx_, cy_ = hx + f * 4 * s, hy - 3 * s
    return cx_ + f * math.cos(ang) * 36 * s, cy_ + math.sin(ang) * 36 * s


# ------------------------------------------------------------------ transitions
def cloud_path(ctx, cx, cy, r):
    """a thought cloud: a ring of puffs"""
    n = 9
    ctx.new_path()
    for i in range(n):
        a = i / n * 2 * math.pi
        px, py = cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.62
        pr = r * (0.36 + 0.06 * math.sin(i * 2.3))
        ctx.new_sub_path(); ctx.arc(px, py, pr, 0, 2 * math.pi)
    ctx.new_sub_path(); ctx.arc(cx, cy, r * 0.8, 0, 2 * math.pi)


def composite(out, A, B, kind, u, spec, t_in):
    """mix outgoing frame A and incoming frame B into out. u = 0..1 progress."""
    if kind in ("smoke", "unsmoke"):                # owner 2026-12-15: the story comes out of the cigar smoke
        if spec.get("style") == "exhale" and spec.get("cloud"):     # 2026-12-21: blown up, the cloud, the cut
            smoke.exhale_composite(out, A, B, kind, u, spec)
        else:
            smoke.composite(out, A, B, kind, u, spec)
        return
    c = cairo.Context(out)
    c.set_operator(cairo.OPERATOR_SOURCE)
    if kind == "fade":
        c.set_source_surface(A); c.paint()
        c.set_operator(cairo.OPERATOR_OVER); c.set_source_surface(B); c.paint_with_alpha(ease("sine_inout", u))
    elif kind == "flash":
        src = A if u < 0.5 else B
        c.set_source_surface(src); c.paint()
        k = 1 - abs(u - 0.5) * 2
        c.set_operator(cairo.OPERATOR_OVER); c.set_source_rgba(1, 0.97, 0.9, ease("quad_in", k) * 0.95); c.paint()
    elif kind == "whip":
        d = int(spec.get("dir", 1))
        e = ease("cubic_inout", u)
        for k in range(6):
            off = (e + (k - 2.5) * 0.035) * W * d
            c.set_operator(cairo.OPERATOR_SOURCE if k == 0 else cairo.OPERATOR_OVER)
            c.save(); c.translate(-off, 0); c.set_source_surface(A); c.paint_with_alpha(1.0 if k == 0 else 0.35); c.restore()
            c.save(); c.translate(W * d - off, 0); c.set_source_surface(B); c.paint_with_alpha(1.0 if k == 0 else 0.35); c.restore()
    elif kind == "iris":
        at = spec.get("at", [W / 2, H / 2])
        c.set_source_surface(A); c.paint()
        r = ease("cubic_inout", u) * math.hypot(W, H)
        c.set_operator(cairo.OPERATOR_OVER)
        c.arc(at[0], at[1], max(1.0, r), 0, 2 * math.pi); c.clip()
        c.set_source_surface(B); c.paint()
        c.reset_clip()
        c.arc(at[0], at[1], max(1.0, r), 0, 2 * math.pi)
        c.set_source_rgba(1, 0.85, 0.55, 0.6 * (1 - u)); c.set_line_width(6); c.stroke()
    elif kind == "zoom":
        at = spec.get("at", [W / 2, H / 2])
        e = ease("expo_in", clamp(u * 1.6)) if u < 0.6 else 1.0
        c.save(); c.translate(at[0], at[1]); s = 1 + e * 2.5; c.scale(s, s); c.translate(-at[0], -at[1])
        c.set_source_surface(A); c.paint(); c.restore()
        if u > 0.35:
            v = clamp((u - 0.35) / 0.65)
            c.save(); c.translate(W / 2, H / 2); s = lerp(0.6, 1.0, ease("expo_out", v)); c.scale(s, s); c.translate(-W / 2, -H / 2)
            c.set_operator(cairo.OPERATOR_OVER); c.set_source_surface(B); c.paint_with_alpha(ease("sine_out", v)); c.restore()
    elif kind in ("bubble", "unbubble"):
        # bubble: A = Grandpa (keeps playing), B = the memory growing out of a cloud over his head.
        # unbubble: A = the memory shrinking back into the cloud, B = Grandpa.
        at = spec.get("at", [W * 0.42, H * 0.36])
        base, inner = (A, B) if kind == "bubble" else (B, A)
        k = ease("cubic_inout", u if kind == "bubble" else 1 - u)
        c.set_source_surface(base); c.paint()
        c.set_operator(cairo.OPERATOR_OVER)
        # thought dots rising from the head
        hd = spec.get("head", [at[0] - 60, at[1] + 260])
        for i in range(3):
            v = clamp((u if kind == "bubble" else 1 - u) * 4 - i * 0.5)
            if v > 0 and k < 0.6:
                px = lerp(hd[0], at[0], (i + 1) / 4.0); py = lerp(hd[1], at[1] + 140, (i + 1) / 4.0)
                c.arc(px, py, 10 + 7 * i, 0, 2 * math.pi)
                c.set_source_rgba(1, 1, 1, 0.9 * v * (1 - k)); c.fill()
        r0, r1 = 150.0, 2.2 * math.hypot(W, H)
        r = r0 * smoothstep(0.0, 0.25, k) + (r1 - r0) * ease("expo_in", clamp((k - 0.25) / 0.75))
        cx = lerp(at[0], W / 2, ease("sine_inout", clamp((k - 0.2) / 0.8)))
        cy = lerp(at[1], H / 2, ease("sine_inout", clamp((k - 0.2) / 0.8)))
        if r > 2:
            if k < 0.97:
                # the outline first: the picture covers its inner half, so only the cloud's silhouette shows
                cloud_path(c, cx, cy, r)
                c.set_source_rgba(1, 1, 1, 0.9 * (1 - k)); c.set_line_width(14); c.stroke()
            c.save()
            cloud_path(c, cx, cy, r)
            c.clip()
            s = lerp(0.55, 1.0, ease("sine_out", k))
            c.translate(cx, cy); c.scale(s, s); c.translate(-W / 2, -H / 2)
            c.set_source_surface(inner); c.paint()
            c.restore()
    else:
        c.set_source_surface(B); c.paint()


# ------------------------------------------------------------------ the film
TIME_RE = None
_NO_TIME_KEYS = {"narration", "box", "big", "label", "title", "sign", "name", "say", "words", "gold", "sub_gold",
                 "caption", "line", "kind", "do", "look", "style", "seat", "type", "voice", "mood", "id", "ease"}


def resolve_times(obj, ctx, key=None):
    """shot-relative time strings -> seconds: "v0" (the line starts), "v1" (the line ends), "d" (the shot ends),
    each with an optional offset ("v1-0.3", "v0+0.2", "d-0.5"), or "40%" of the shot. Lets a script say
    "point when he finishes the sentence" without knowing how long the voice will be."""
    import re
    global TIME_RE
    if TIME_RE is None:
        TIME_RE = re.compile(r"^(v0|v1|d)([+-]\d*\.?\d+)?$|^(\d*\.?\d+)%$")
    if isinstance(obj, dict):
        return {k: (v if k in _NO_TIME_KEYS and isinstance(v, str) else resolve_times(v, ctx, k)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_times(v, ctx, key) for v in obj]
    if isinstance(obj, str) and key not in _NO_TIME_KEYS:
        m = TIME_RE.match(obj.strip())
        if m:
            if m.group(3) is not None:
                return round(ctx["d"] * float(m.group(3)) / 100.0, 4)
            return round(ctx[m.group(1)] + float(m.group(2) or 0.0), 4)
    return obj


def talk_envelope(a, sr=24000):
    """lip-sync curve at 100 Hz from a raw line: loud syllables open the mouth, quick open, softer close"""
    a = np.asarray(a, np.float64)
    hop = sr // 100
    n = len(a) // hop
    if n < 2:
        return None
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1))
    ref = np.percentile(rms, 90) or 1.0
    o = np.clip((rms / ref - 0.12) / 0.88, 0, 1) ** 0.8
    out = np.zeros(n)
    v = 0.0
    for i in range(n):
        v = o[i] if o[i] > v else v + (o[i] - v) * 0.35
        out[i] = v
    return np.concatenate([out * 0.62, [0.0, 0.0]])


_STOP = set("a an the and or but so to of in on at for with by from is am are was were be been it its it's i i'm "
            "me my you you're your he she we they them his her our their this that these those than then as if not "
            "no do does did don't have has had just will would can could there here what when who".split())
_NUMW = set("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
            "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion "
            "half double every never always nobody everything nothing".split())


def talk_beats(times, gold=(), seed=0):
    """the stressed words of a line -> beats [(t, strength, kind)], t from the start of the line.
    times = [(word, t0, t1)]. Stress: the gold subtitle words, numbers and absolutes, long words, a word that opens
    a phrase or ends a question; never two beats closer than 0.85 s, and no stretch of speech longer than ~1.8 s
    without one (a speaker who stops moving looks dead). Kinds vary: nod, up (chin + brows), lean."""
    gold = {str(g).lower().strip(".,!?;:\"'") for g in (gold or ())}
    cand = []
    prev_end = True
    for i, (w, t0, t1) in enumerate(times):
        c = w.lower().strip(".,!?;:\"'()…—-")
        wt = 0.0
        if c in gold:
            wt += 2.0
        if any(ch.isdigit() for ch in c) or c in _NUMW or w.startswith("$"):
            wt += 1.5
        wt += 1.0 if len(c) >= 6 else 0.4 if len(c) >= 4 else 0.0
        if c in _STOP:
            wt -= 1.5
        if prev_end:
            wt += 0.5
        if w.endswith(("!", "?")):
            wt += 0.6
        if t1 - t0 >= 0.38:
            wt += 0.5
        cand.append((wt, float(t0), i))
        prev_end = w.endswith((".", ",", "!", "?", ";", ":", "…", "—", "-"))
    picked = []
    for wt, t0, i in sorted(cand, key=lambda c: (-c[0], c[1])):
        if wt < 0.9:
            break
        if all(abs(t0 - p[1]) >= 0.85 for p in picked):      # a cool boss: deliberate, never a bobblehead
            picked.append((wt, t0, i))
    if times:
        # fill long stretches with a soft beat on the best word inside
        edges = [float(times[0][1]) - 0.9] + sorted(p[1] for p in picked) + [float(times[-1][2]) + 0.9]
        for a, b in zip(edges, edges[1:]):
            if b - a > 2.4:
                inner = [c for c in cand if a + 0.6 <= c[1] <= b - 0.6 and c[0] > -0.5]
                if inner:
                    picked.append(max(inner, key=lambda c: c[0]))
    picked.sort(key=lambda p: p[1])
    out, last, run = [], None, 0
    for k, (wt, t0, i) in enumerate(picked):
        w = times[i][0]
        if w.endswith("?"):
            kind = "up"
        elif wt >= 3.0:
            kind = "lean"
        else:
            kind = "nod" if rand(k, seed * 1.7 + 0.3) < 0.62 else "up"
        if kind == last == "up":
            kind = "nod"
        run = run + 1 if kind == last else 1
        if kind == "nod" and run > 2:
            kind, run = "up", 1
        out.append((t0, clamp(0.5 + 0.2 * wt, 0.5, 1.15), kind))
        last = kind
    return out


def _grandpa_index(shot):
    """index of old Grandpa (any grandpa* look) among a shot's actors, or None"""
    for k, a in enumerate(shot.get("actors") or []):
        lk = a.get("look")
        if isinstance(lk, str) and lk.startswith("grandpa") and lk != "grandpa_young":
            return k
    return None


def _cigar_grandpa(shot):
    """is Grandpa in this shot holding a cigar (at its start)?"""
    k = _grandpa_index(shot)
    if k is None:
        return False
    pr = (shot["actors"][k].get("props") or {})
    return any(v in ("cigar", "cigar_mouth") for v in pr.values())


def _place_cough(s):
    """put the planned cough into Grandpa's timeline, in time order (its time is a number by now)"""
    item = s.get("_cough_item")
    if not item:
        return s
    s = dict(s)
    item = dict(item)
    k = item.pop("_actor")
    actors = [dict(a) for a in s.get("actors", [])]
    a = actors[k]
    do = [dict(it) for it in (a.get("do") or [])]
    t = float(item["t"])
    pos = len(do)
    for j, it in enumerate(do):
        if isinstance(it.get("t"), (int, float)) and float(it["t"]) > t:
            pos = j
            break
    from . import audio
    t_end = t + float(audio.cough_pattern(item.get("variant", 0))["len"]) + 0.3
    for it in do[pos:]:                      # what he was going to do during the fit waits until it is over
        if isinstance(it.get("t"), (int, float)) and float(it["t"]) < t_end:
            it["t"] = t_end
    a["do"] = do[:pos] + [item] + do[pos:]
    actors[k] = a
    s["actors"] = actors
    s.pop("_cough_item", None)
    return s


def _place_blow(s, d):
    """the way into the story: Grandpa's pull + look up + blow ("blow_up") starts at the end of his shot (the cut,
    shot length d); the way back: "look_back" at the start of his shot. What he was going to do in that time waits."""
    tail, head = s.get("_blow_tail"), s.get("_blow_head")
    if not tail and not head:
        return s
    s = {k: v for k, v in s.items() if k not in ("_blow_tail", "_blow_head")}
    gi = _grandpa_index(s)
    if gi is None:
        return s
    from . import smoke as _sm
    actors = [dict(a) for a in s.get("actors", [])]
    a = actors[gi]
    do = [dict(it) for it in (a.get("do") or [])]
    items = []
    if head:
        k = float(head.get("k", 1.0))
        items.append(({"t": 0.0, "do": "look_back", "k": k}, _sm.BACK_DUR * 0.75 * k))
    if tail:
        k = float(tail.get("k", 1.0))
        items.append(({"t": float(d), "do": "blow_up", "k": k, "draw": bool(tail.get("draw", True))},
                      (_sm.BLOW_DUR + 0.45) * k))
    for item, ln in items:
        t = float(item["t"])
        pos = len(do)
        for j, it in enumerate(do):
            if isinstance(it.get("t"), (int, float)) and float(it["t"]) > t:
                pos = j
                break
        for it in do[pos:]:
            if isinstance(it.get("t"), (int, float)) and float(it["t"]) < t + ln:
                it["t"] = t + ln
        do = do[:pos] + [item] + do[pos:]
    a["do"] = do
    actors[gi] = a
    s["actors"] = actors
    return s


def _grandpa_actor(sh):
    for a in sh.actors.values():
        if is_grandpa_look(a.spec.get("look")):
            return a
    return None


def _grandpa_head(sh, t):
    """old Grandpa's head in shot sh at local time t: (x, y, radius) in world units, or None"""
    if getattr(sh.set, "hosts", False):
        hx, hy = sh.set.head_world(t)
        return hx, hy, float(getattr(sh.set, "head_r", 118.0))
    a = _grandpa_actor(sh)
    if a is None:
        return None
    J = rig.fk(a.body, a.pose_at(t))
    hx, hy = J["head"]
    return hx, hy, a.body.head_r


def _grandpa_mouth(sh, t):
    if getattr(sh.set, "hosts", False):
        return sh.set.mouth_world(t)
    a = _grandpa_actor(sh)
    if a is None:
        return None
    p = a.pose_at(t)
    J = rig.fk(a.body, p)
    return rig.mouth(a.body, J, p.get("f", 1))


def _blow_geom(sh, t):
    """the way into / back from the story in Grandpa's shot sh (world units, his head at local time t): the cloud
    over his head (cx, cy, rx, ry), the framing that holds him and the cloud and the push into the cloud (x, y,
    zoom in portrait units). In the office the cloud hangs over his head a little to his right (screen left);
    side-on (the den rig) it hangs over his head, toward where he looks."""
    hd = _grandpa_head(sh, t)
    if hd is None:
        return None
    hx, hy, r0 = hd
    if getattr(sh.set, "hosts", False):
        lean = -1.0
        draw = True
        r = r0
    else:                       # side-on the head is small for the body: a bigger cloud, a wider frame
        a = _grandpa_actor(sh)
        lean = float(a.pose_at(t).get("f", 1)) if a else 1.0
        draw = any(v in ("cigar", "cigar_mouth") for v in (a.props_at(t).values() if a else ()))
        r = r0 * 1.32
    cx = hx + lean * (0.34 if getattr(sh.set, "hosts", False) else 0.9) * r
    cy = hy - 3.55 * r
    rx, ry = (4.1 * r, 1.95 * r) if WIDE else (2.55 * r, 1.82 * r)
    # the framing: the cloud in the top ~40% of the picture, his face under it at ~55% (so the subtitles at ~72%
    # sit on his suit, not on his beard); the push zooms about the cloud's heart (it grows, he sinks a little)
    zf = 1.42 * 118.0 / max(10.0, r)
    zp = 1.62 * 118.0 / max(10.0, r)
    fx_, fy_ = (cx + hx) * 0.5, cy + 2.95 * r
    frame = (fx_, fy_, zf)
    push = (cx + (fx_ - cx) * zf / zp, cy + (fy_ - cy) * zf / zp, zp)
    return {"cloud": (cx, cy, rx, ry), "head": (hx, hy, r0), "frame": frame, "push": push, "draw": draw}


class SplitShot(Shot):
    """owner 2026-12-21 "make the comparison videos, the wordless ones": two lives on one screen. "split": [top, bottom]
    - each half is a shot of its own (set, actors, camera, vfx, move) painted full frame, and the middle band of each
    (the frame's rows H/4..3H/4) is laid in the top / bottom half, with a thin gold rule between them. "labels":
    ["TONY", "ME"] are small art deco plates in each half. Camera centres: put the subject at y 960 of its half's
    world as usual - the band shows the middle of the frame. The shot's own "text" items draw over both halves."""

    def __init__(self, spec, idx, seed=0, fps=FPS):
        halves = spec["split"]
        base = dict(spec)
        base.pop("split")
        base["set"] = halves[0].get("set", "den")
        base["actors"] = []
        super().__init__(base, idx, seed, fps)
        self.spec = spec
        self.halves = []
        for j, h in enumerate(halves[:2]):
            hs = dict(h)
            hs.setdefault("dur", spec.get("dur", 3.0))
            hs.pop("text", None)
            self.halves.append(Shot(hs, idx * 10 + j, seed + 17 * j, fps))
        self.labels = list(spec.get("labels") or [])
        self._bufs = None

    def finalize(self, dur):
        super().finalize(dur)
        for j, h in enumerate(self.halves):
            h.film_lux = getattr(self, "film_lux", None)
            h.film_cine = getattr(self, "film_cine", True)
            if "move" not in h.spec:
                h.auto_move = [{"name": ("dolly_in", "arc_right")[j % 2], "amt": 0.1 if j % 2 == 0 else 60}]
            vfx.auto(h.spec, 1, 3)
            h.finalize(dur)
            if self.grade is not None and h.grade is None:
                h.grade = self.grade

    def paint(self, surf, gsurf, t_out, gt=0.0, post=True, overlay=True):
        if self._bufs is None:
            self._bufs = [new_surfaces() for _ in self.halves]
        for h, (s2, g2) in zip(self.halves, self._bufs):
            h.palette_grade = getattr(self, "palette_grade", None)
            h.paint(s2, g2, t_out, gt, post=post, overlay=False)
        clear(surf, (0, 0, 0))
        clear(gsurf, (0, 0, 0, 0))
        c = cairo.Context(surf)
        hh = H / 2
        for j, (s2, g2) in enumerate(self._bufs):
            c.save()
            c.rectangle(0, j * hh, W, hh)
            c.clip()
            c.set_source_surface(s2, 0, j * hh - H / 4)
            c.paint()
            c.restore()
        # the gold rule between the two lives, with a small diamond
        c.set_source_rgba(0.0, 0.0, 0.0, 0.55); c.rectangle(0, hh - 7, W, 14); c.fill()
        c.set_source_rgb(0.86, 0.70, 0.38); c.rectangle(0, hh - 2.5, W, 5); c.fill()
        c.save(); c.translate(W / 2, hh); c.rotate(math.pi / 4)
        c.rectangle(-13, -13, 26, 26); c.fill(); c.restore()
        for j, lab in enumerate(self.labels[:2]):
            if lab:
                text.box(c, str(lab), 1.0, 99.0, y=j * hh + 70 + (40 if j == 0 else 0), size=34 * TS)
        if overlay:
            self.overlay(surf, t_out, subs=overlay != "texts")
        return None

    def local(self, t):
        return t


class Film:
    """Shot lengths follow the voice (owner 2026-12-14: "a hang ... darabos"): the lines sit on ONE track,
    one after the other with natural pauses (anim.voice.pause_after), and a cut comes just before each new line
    (or a little after it with a negative "voice_at" = J-cut). A shot is never shorter than its "dur";
    "hold" adds time after the line for an action beat. The whole narration goes through one voice chain."""

    def __init__(self, spec, voice=True, cache=None, fps=None, voice_fn=None):
        self.spec = spec
        if spec_aspect(spec) != ASPECT:
            raise RuntimeError("this film is %s but anim was imported for %s: use film.render() (it switches by itself) "
                               "or set ANIM_ASPECT=%s before importing anim" % (spec_aspect(spec), ASPECT, spec_aspect(spec)))
        self.fps = int(fps or (spec.get("fps", FPS) if spec.get("fps_lock") else max(int(spec.get("fps", FPS)), FPS)))
        self.seed = int(spec.get("seed", 1))
        text.set_style(spec.get("captions", "vintage"))      # owner 2026-12-15: old-style captions like Grandpa
        raw = list(spec["shots"])
        # owner 2026-12-11: EVERY video opens with Grandpa's funny line, the swear word BLEEPED + masked (engine/nyito.py)
        self.opener = None
        if not spec.get("silent"):    # 9:16 Shorts and the long 16:9 films; a silent film (no narration) has none
            try:
                import nyito
                self.opener = nyito.film_opener(spec)
            except ImportError:
                self.opener = None
        if self.opener:
            raw = [self.opener["shot"]] + raw
            if isinstance(spec.get("turn"), int):
                spec = dict(spec, turn=spec["turn"] + 1)
                self.spec = spec
            spec = dict(spec, shots=raw)
            self.spec = spec
        self.cache = cache or (tempfile.mkdtemp(prefix="anim-hang-") if voice else None)
        if self.cache:
            os.makedirs(self.cache, exist_ok=True)
        self.vpreset = spec.get("voice")
        self.lines = [None] * len(raw)
        self.words = [None] * len(raw)
        self.has_voice = False
        if voice:
            self._make_lines()
        if self.opener:
            self._opener_line(raw, voice)
        raw = boss.to_office(raw, spec)          # front-on office only with "office": true (owner 2026-12-21 10:18)
        raw = self._smoke_trans(raw)
        raw = self._coughs(raw)
        plan = self._plan(raw)
        self.shots = []
        for i, (s, (d, va, vl)) in enumerate(zip(raw, plan)):
            s2 = resolve_times(s, {"v0": va, "v1": va + vl, "d": d})
            s2 = _place_cough(s2)
            s2 = _place_blow(s2, d)
            sh = (SplitShot if s2.get("split") else Shot)(s2, i, self.seed, self.fps)
            sh.v_at, sh.voice_len = va, vl
            self.shots.append(sh)
        self.durs = [d for d, _, _ in plan]
        self.palette = self._palette()
        prev = None
        for sh, d in zip(self.shots, self.durs):
            sh.wide_zoom = spec.get("wide_zoom")
            sh.film_punch_in = spec.get("punch_in")
            sh.film_lux = spec.get("lux")
            sh.film_cine = spec.get("cine", True)
            if spec.get("cine", True) is not False:
                vfx.auto(sh.spec, sh.idx, len(self.shots))     # effects that fit the shot (anim/vfx.py)
            if "move" not in sh.spec:
                sh.auto_move = cine.auto(sh.spec, sh.idx, len(self.shots), self.seed, prev)
            prev = (sh.spec.get("move") if isinstance(sh.spec.get("move"), str) else
                    (getattr(sh, "auto_move", None) or [{}])[0].get("name"))
            sh.finalize(d)
            if self.palette and "palette" not in sh.spec:
                sh.grade = sh.grade.then(fx.PALETTES[self.palette]) if sh.grade else fx.PALETTES[self.palette]
            elif sh.spec.get("palette") in fx.PALETTES and fx.PALETTES[sh.spec["palette"]]:
                pg = fx.PALETTES[sh.spec["palette"]]
                sh.grade = sh.grade.then(pg) if sh.grade else pg
            if self.lines[sh.idx] is not None:
                sh.talk_env = talk_envelope(self.lines[sh.idx])
            sh.word_times = self.words[sh.idx]
            sh.setup_beats(self.seed)
        self.starts = list(np.cumsum([0.0] + self.durs[:-1]))
        self.total = float(sum(self.durs))
        self._exhale_setup()
        tv = spec.get("turn")
        if isinstance(tv, int) and 0 <= tv < len(self.shots):
            self.turn_time = self.starts[tv] + float(self.shots[tv].spec.get("turn_at", 0.0))
        elif isinstance(tv, float):
            self.turn_time = tv
        else:
            self.turn_time = next((self.starts[i] + float(s.spec.get("turn_at", 0.0)) for i, s in enumerate(self.shots)
                                   if s.spec.get("turn")), None)

    def _smoke_trans(self, raw):
        """owner 2026-12-15 ("a cigi füstből menjen az a kép a storyba"): a thought-cloud transition next to a
        shot where Grandpa holds a cigar becomes the smoke one (bubble -> smoke, unbubble -> unsmoke). "style":
        "cloud" keeps the cloud; "smoke": false on the film = never.
        owner 2026-12-21 ("ahogy kifújja a füstöt fel néz és ott jelenik meg a füstfelhőben a történet és onnan van
        vágás a történetre"): smoke / unsmoke are played the "exhale" way when Grandpa is in the shot on his side
        of the cut: he pulls on the cigar, looks up and blows the smoke up, the story appears in the cloud over his
        head, then the cut (anim/smoke.py). The story's line waits until his lips are closed (_voice_min), and his
        moves are put into his timeline once the shot lengths are known (_place_blow). "style": "fill" = the first
        version (the smoke fills the frame)."""
        if self.spec.get("smoke") is False:
            return raw
        out = list(raw)
        for i in range(1, len(out)):
            tr = out[i].get("trans")
            if not tr:
                continue
            tr = {"type": tr} if isinstance(tr, str) else dict(tr)
            kind = tr.get("type")
            if kind in ("bubble", "unbubble") and tr.get("style") != "cloud":
                if _cigar_grandpa(out[i - 1] if kind == "bubble" else out[i]):
                    tr["type"] = kind = "smoke" if kind == "bubble" else "unsmoke"
                    tr["dur"] = max(float(tr.get("dur", 0.9)), 1.25 if kind == "smoke" else 1.05)
            if kind not in ("smoke", "unsmoke"):
                continue
            gshot = out[i - 1] if kind == "smoke" else out[i]
            if tr.get("style", "exhale") == "exhale" and _grandpa_index(gshot) is not None:
                base = smoke.BLOW_DUR if kind == "smoke" else smoke.BACK_DUR
                d = float(tr.get("dur", base))
                d = d if d >= base else base
                d = min(d, base * 1.4)
                k = d / base
                tr.update(style="exhale", dur=round(d, 4), k=k)
                if kind == "smoke":
                    out[i - 1] = dict(out[i - 1], _blow_tail={"k": k, "draw": _cigar_grandpa(gshot)})
                    out[i] = dict(out[i], trans=tr, _voice_min=smoke.VOICE_IN * k)
                else:
                    out[i] = dict(out[i], trans=tr, _voice_min=smoke.VOICE_BACK * k, _blow_head={"k": k})
            else:
                if tr.get("style") == "exhale":
                    tr["style"] = "fill"
                out[i] = dict(out[i], trans=tr)
        return out

    def _coughs(self, raw):
        """owner 2026-12-15 ("köhögjön is néha a papa, hogy még életű legyen"): Grandpa coughs now and then.
        A shot with "cough": "before" (or true) / "after" gets an old smoker's cough fit (anim.audio.COUGHS)
        before / after its line, and the voice waits for it. With no cough written anywhere, about every second
        film gets one by itself: in the first den shot that comes back from the story (after the opener and the
        hook, never the turn or the last shot), before the line. "cough": false on the film = none."""
        from . import audio
        fc = self.spec.get("cough", "auto")
        if fc is False:
            return raw
        out = [dict(s) for s in raw]
        key = str(self.spec.get("title") or self.spec.get("slug") or self.seed)
        h = int(hashlib.sha1(("cough|" + key).encode()).hexdigest(), 16)
        marked = [i for i, s in enumerate(out) if s.get("cough")]
        if not marked and fc in ("auto", True) and (h % 2 == 0 or fc is True):
            for i, s in enumerate(out):
                tr = s.get("trans")
                kind = tr.get("type") if isinstance(tr, dict) else tr
                if (i >= 3 and not s.get("turn") and i < len(out) - 1 and kind in ("unbubble", "unsmoke")
                        and (s.get("narration") or "").strip() and _grandpa_index(s) is not None):
                    out[i]["cough"] = "before"
                    marked = [i]
                    break
        for i in marked:
            s = out[i]
            gi = _grandpa_index(s)
            mode = "after" if s.get("cough") == "after" else "before"
            if gi is None or not (s.get("narration") or "").strip():
                continue
            v = int(s.get("cough_variant", (h >> 8) % len(audio.COUGHS)))
            L = float(audio.cough_pattern(v)["len"])
            if mode == "before":
                tr = s.get("trans")
                td = float(tr.get("dur", 0.0)) if isinstance(tr, dict) and tr.get("type", "cut") != "cut" else 0.0
                s["_pre"] = L + 0.18
                s["_after_trans"] = max(0.0, td - 0.15)
                s["_cough_item"] = {"t": "v0-%.3f" % (L + 0.18), "do": "cough", "variant": v, "_actor": gi}
            else:
                s["_post"] = L + 0.3
                s["_cough_item"] = {"t": "v1+0.15", "do": "cough", "variant": v, "_actor": gi}
        return out

    def _opener_line(self, raw, voice):
        """the opener shot: its narration was left empty so the swear word is never synthesised; now put in the
        bleeped line (pre + BEEP + post, channel voice) and the masked text for the captions and the .srt"""
        import nyito
        op = self.opener
        a = None
        if voice:
            try:
                from . import voice as V
                a, words, beep_t = nyito.film_bleeped_line(op, V, self.vpreset, cache=self.cache)
                self.lines[0] = a
                self.words[0] = words
                self.has_voice = True
            except Exception as e:
                print("nyitó hang kihagyva:", repr(e))
                a = None
        raw[0] = dict(op["shot"], narration=op["text"])     # rebuilt with the real bleep time
        if a is None:                      # no voice: the bleep comes from the effects track
            raw[0] = dict(raw[0], sfx=list(raw[0].get("sfx", [])) + [["v0+%.2f" % op["beep_est"], "bleep", 0.5]])

    def _palette(self):
        """the film's own colour (spec "palette"), else one picked from the title so films differ"""
        p = self.spec.get("palette")
        if p in fx.PALETTES:
            return p if fx.PALETTES[p] else None
        if p is None:
            names = sorted(k for k in fx.PALETTES if fx.PALETTES[k] is not None)
            key = str(self.spec.get("title") or self.spec.get("slug") or self.seed)
            return names[int(hashlib.sha1(key.encode()).hexdigest(), 16) % len(names)]
        return None

    def _make_lines(self):
        try:
            from . import voice as V
        except Exception as e:
            print("nincs hang (anim.voice):", e)
            return
        shots = self.spec["shots"]
        if hasattr(V, "lines") and not any((sh.get("voice") or {}) for sh in shots):
            # the voice thread's lines(): a sentence that runs across shots is spoken as ONE utterance, then cut
            try:
                got = V.lines([(sh.get("narration") or "").strip() for sh in shots], preset=self.vpreset,
                              moods=[sh.get("mood") for sh in shots], cache=self.cache)
                self.lines = [None if a is None or len(a) == 0 else a for a in got]
                self.has_voice = any(a is not None for a in self.lines)
                wd = getattr(got, "words", None)        # [(word, t0, t1), ...] per clip: word-synced subtitles
                if wd and len(wd) == len(shots):
                    self.words = [list(w) if w else None for w in wd]
                return
            except Exception as e:
                print("lines() nem ment, soronként:", repr(e))
        for i, sh in enumerate(shots):
            txt = (sh.get("narration") or "").strip()
            if not txt:
                continue
            o = sh.get("voice") or {}
            try:
                self.lines[i] = V.line(txt, o.get("preset", self.vpreset), sh.get("mood"), o.get("speed"),
                                       cache=self.cache, seed=i)
                self.has_voice = True
            except Exception as e:
                print("hang hiba (%d. snitt): %r" % (i + 1, e))
                self.lines[i] = None

    def _plan(self, raw):
        """[(dur, voice_at, voice_len)] per shot"""
        try:
            from .voice import pause_after, KSR
        except Exception:
            KSR = 24000
            def pause_after(t, nxt=None):
                return 0.3
        out = []
        n = len(raw)
        lens = []
        for i, s in enumerate(raw):
            txt = (s.get("narration") or "").strip()
            if self.lines[i] is not None:
                lens.append(len(self.lines[i]) / KSR)
            elif txt:
                lens.append(max(0.9, len(txt.split()) * 0.34))      # no voice (preview): a speaking-rate estimate
            else:
                lens.append(0.0)
        cut = 0.0
        prev_end = -1e9          # when the previous line (and its pause) is over, film time
        # tight (default): a narrated shot lasts as long as its line and the natural pause after it, so the voice
        # never stops for dead air (owner 2026-12-14: "darabos"). "dur" then only counts for shots without a
        # line, for the turn shot (the drop needs its beat) and for shots marked "keep": true (an action that
        # has to finish). "tight": false on the film = the old rule (dur is a minimum everywhere).
        tight = bool(self.spec.get("tight", True))
        for i, s in enumerate(raw):
            txt = (s.get("narration") or "").strip()
            mind = float(s.get("dur", 1.4 if txt else 2.0))
            if txt and tight and not (s.get("keep") or s.get("turn") or i == n - 1):
                mind = min(mind, 1.0)
            if txt:
                va = float(s.get("voice_at", 0.3 if i == 0 else 0.06))
                vmin = float(s.get("_voice_min", 0.0))      # the way into / back from the story (smoke "exhale")
                va = max(va, vmin)
                pre = float(s.get("_pre", 0.0))
                if pre > 0:                           # Grandpa coughs first: the fit starts when the voice is free
                    start = max(cut + va, prev_end, cut + float(s.get("_after_trans", 0.0))) + pre
                elif "voice_at" in s or i == 0 or vmin > 0:
                    start = max(cut + va, prev_end)   # never on top of the previous line
                else:                                 # J-cut: after a long action beat the line may start up to
                    start = max(cut + va - 0.25, prev_end)    # 0.25 s before its cut, so the air never goes dead
                va = start - cut
                vl = lens[i]
                pause = float(s.get("pause", pause_after(txt))) + float(s.get("_post", 0.0))
                prev_end = start + vl + pause
                if i + 1 < n and (raw[i + 1].get("narration") or "").strip():
                    nva = float(raw[i + 1].get("voice_at", 0.06))
                    need = prev_end - nva - cut           # the next cut comes just before the next line
                else:
                    need = va + vl + (float(s.get("tail", 0.9)) + float(s.get("_post", 0.0)) if i == n - 1 else pause + 0.25)
                d = max(mind, need + float(s.get("hold", 0.0)))
            else:
                va, vl = 0.0, 0.0
                d = mind
            out.append((round(d, 4), va, vl))
            cut += d
        return out

    # ------------------------------------------------------------------ frames
    def shot_at(self, gt):
        k = 0
        for i, s in enumerate(self.starts):
            if gt >= s - 1e-9:
                k = i
        return k

    def render_frame(self, fi, bufs):
        """paint frame fi into bufs['out'] (a cairo surface); returns it"""
        gt = fi / self.fps
        k = self.shot_at(gt)
        sh = self.shots[k]
        t = gt - self.starts[k]
        out = bufs["out"]
        tr = sh.trans
        td = float(tr.get("dur", 0.0)) if tr.get("type", "cut") != "cut" else 0.0
        sub = max(1, sh.mblur)
        if k > 0 and td > 0 and t < td and tr.get("style") == "exhale" and tr.get("_geo"):
            # the way into the story (smoke: A = Grandpa blowing the smoke up, B = the story in the cloud) or back
            # (unsmoke: A = the story fading in the cloud, B = Grandpa looking up). The picture in the cloud has its
            # texts but no subtitles; the incoming shot's subtitles go on top, full size.
            prev = self.shots[k - 1]
            ta = self.durs[k - 1] + t
            way_in = tr.get("type") == "smoke"
            self._paint_mb(prev, bufs["a"], bufs["ga"], ta, gt, sub, bufs, overlay=True if way_in else "texts")
            self._paint_mb(sh, bufs["b"], bufs["gb"], t, gt, sub, bufs, overlay="texts" if way_in else False)
            spec = self._exhale_spec(prev if way_in else sh, ta if way_in else t, tr, t)
            composite(out, bufs["a"], bufs["b"], tr.get("type"), t / td, spec, t)
            sh.overlay(out, t, texts=not way_in, subs=True)
        elif k > 0 and td > 0 and t < td:
            prev = self.shots[k - 1]
            ta = self.durs[k - 1] + t
            self._paint_mb(prev, bufs["a"], bufs["ga"], ta, gt, sub, bufs)
            self._paint_mb(sh, bufs["b"], bufs["gb"], t, gt, sub, bufs)
            if tr.get("type") in ("bubble", "unbubble"):
                tr = self._cloud_spec(prev if tr.get("type") == "bubble" else sh,
                                      ta if tr.get("type") == "bubble" else t, tr)
            elif tr.get("type") in ("smoke", "unsmoke"):
                tr = self._smoke_spec(prev if tr.get("type") == "smoke" else sh,
                                      ta if tr.get("type") == "smoke" else t, tr)
            composite(out, bufs["a"], bufs["b"], tr.get("type"), t / td, tr, t)
        else:
            self._paint_mb(sh, out, bufs["g"], t, gt, sub, bufs)
        return out

    def _cloud_spec(self, sh, t, tr):
        """the thought cloud grows out of Grandpa's real head: "head" (screen point) follows him from the camera,
        and "at" (the cloud's centre) defaults to above and beside his head. Spec values win; "at" in a spec is
        in portrait screen units and is mapped for 16:9."""
        tr = dict(tr)
        hd = None
        if getattr(sh.set, "hosts", False):
            lt = sh.local(t)
            hx, hy = sh.set.head_world(lt)
            hd = sh.cam.to_screen(lt, hx, hy - 110)
        for a in ([] if hd is not None else sh.actors.values()):
            if a.spec.get("look") in Shot.GRANDPA_LOOKS:
                try:
                    lt = sh.local(t)
                    J = rig.fk(a.body, a.pose_at(lt))
                    hx, hy = J["head"]
                    hd = sh.cam.to_screen(lt, hx, hy - a.body.head_r * 0.9)
                except Exception:
                    hd = None
                break
        if "at" in tr:
            tr["at"] = list(text.map_xy(*tr["at"]))
        elif hd is not None:
            side = 1 if hd[0] < W * 0.55 else -1
            tr["at"] = [clamp(hd[0] + side * W * 0.2, W * 0.28, W * 0.72), clamp(hd[1] - H * 0.2, H * 0.17, H * 0.40)]
        if "head" in tr and not isinstance(tr["head"], str):
            tr["head"] = list(text.map_xy(*tr["head"]))
        elif hd is not None:
            tr["head"] = [hd[0], hd[1]]
        return tr

    def _smoke_spec(self, sh, t, tr):
        """where the smoke comes from: the tip of Grandpa's cigar on screen (his head if he has none in hand,
        the middle of the frame if he is not in the picture)"""
        tr = dict(tr)
        src = None
        if getattr(sh.set, "hosts", False):
            lt = sh.local(t)
            p = sh.set.cigar_world(lt) or sh.set.head_world(lt)
            src = sh.cam.to_screen(lt, p[0], p[1])
        elif hasattr(sh.set, "tip_world"):
            lt = sh.local(t)
            src = sh.cam.to_screen(lt, *sh.set.tip_world(lt))
        for a in ([] if src is not None else sh.actors.values()):
            if a.spec.get("look") in Shot.GRANDPA_LOOKS:
                try:
                    lt = sh.local(t)
                    if any(v in ("cigar", "cigar_mouth") for v in a.props_at(lt).values()):
                        x, y = cigar_tip(a, lt)
                    else:
                        J = rig.fk(a.body, a.pose_at(lt))
                        x, y = J["head"]
                    src = sh.cam.to_screen(lt, x, y)
                except Exception:
                    src = None
                break
        if src is None or not (-0.05 * W < src[0] < 1.05 * W and -0.05 * H < src[1] < 1.05 * H):
            src = (W * 0.42, H * 0.55)
        tr["src"] = [clamp(src[0], W * 0.04, W * 0.96), clamp(src[1], H * 0.04, H * 0.96)]
        tr["seed"] = (self.seed * 7 + sh.idx * 13) % 97
        return tr

    def _exhale_setup(self):
        """the way into / back from the story ("style": "exhale"): where the cloud hangs over Grandpa (world units,
        from his head in the shot), and the camera moves that hold him and the cloud: the Grandpa shot's camera
        rises with the smoke as he looks up and drifts into the cloud before the cut (way in); the way back starts
        on that framing and eases into the shot's own camera"""
        for k, sh in enumerate(self.shots):
            tr = sh.trans
            if k == 0 or tr.get("style") != "exhale" or tr.get("type") not in ("smoke", "unsmoke"):
                continue
            way_in = tr["type"] == "smoke"
            g = self.shots[k - 1] if way_in else sh
            kk = float(tr.get("k", 1.0))
            td = float(tr.get("dur", smoke.BLOW_DUR if way_in else smoke.BACK_DUR))
            d0 = self.durs[k - 1] if way_in else 0.0
            geo = _blow_geom(g, g.local(d0 + (1.0 * kk if way_in else 0.0)))
            if geo is None:
                tr["style"] = "fill"
                continue
            tr["_geo"] = geo
            fxw, fyw, fz = geo["frame"]
            if way_in:
                g.cam.add_override(d0, d0 + 0.95 * kk, fxw, fyw, fz, "in", "sine_inout")
                px, py, pz = geo["push"]
                g.cam.add_override(d0 + 1.3 * kk, d0 + td, px, py, pz, "in", "sine_in")
            else:
                g.cam.add_override(0.0, 0.92 * kk, fxw, fyw, fz, "out", "sine_inout")

    def _exhale_spec(self, g, t_out, tr, t):
        """screen geometry of one frame of the way in / back: the cloud, his lips, his head (shot g at t_out)"""
        lt = g.local(t_out)
        geo = tr["_geo"]
        cam = g.cam
        z = cam.at(lt)[2]
        cx, cy, rx, ry = geo["cloud"]
        sx, sy = cam.to_screen(lt, cx, cy)
        hx, hy, r = _grandpa_head(g, lt) or (geo["head"][0], geo["head"][1], geo["head"][2])
        hs = cam.to_screen(lt, hx, hy)
        mw = _grandpa_mouth(g, lt)
        ms = cam.to_screen(lt, *mw) if mw else (hs[0], hs[1] + 0.7 * r * z)
        spec = dict(tr)
        spec.update(cloud=[sx, sy, rx * z, ry * z], mouth=[ms[0], ms[1]], head=[hs[0], hs[1], r * z], t=t,
                    seed=(self.seed * 7 + g.idx * 13) % 97)
        return spec

    def _paint_mb(self, sh, surf, gsurf, t, gt, sub, bufs, overlay=True):
        if sub <= 1:
            sh.paint(surf, gsurf, t, gt, overlay=overlay)
            return
        acc = None
        shutter = 0.5 / self.fps
        for k in range(sub):
            tt = t - shutter / 2 + shutter * k / max(1, sub - 1)
            sh.paint(surf, gsurf, tt, gt, overlay=False)
            a = fx.surf_rgb(surf)[:, :, :3].astype(np.uint16)
            acc = a if acc is None else acc + a
        m = fx.surf_rgb(surf)
        m[:, :, :3] = (acc // sub).astype(np.uint8)
        surf.mark_dirty()
        if overlay:
            sh.overlay(surf, t, subs=overlay != "texts")

    # ------------------------------------------------------------------ sound
    def soundtrack(self, wav_mix, wav_dry):
        n = int((self.total + 0.5) * audio.SR)
        voice = np.zeros(n)
        foley = np.zeros(n)
        amb = np.zeros(n)
        coughs = []                                   # Grandpa's coughs go through his voice chain (same mic, room)
        for sh, st, d in zip(self.shots, self.starts, self.durs):
            for a in sh.actors.values():
                for (te, name, data) in a.events:
                    if name == "cough" and te <= d + 0.05:
                        coughs.append((st + te, int(data.get("variant", 0))))
        if self.has_voice:
            from . import voice as V
            tr = np.zeros(int((self.total + 0.5) * V.KSR), np.float32)
            for sh, st in zip(self.shots, self.starts):
                a = self.lines[sh.idx]
                if a is None:
                    continue
                i0 = int(round((st + sh.v_at) * V.KSR))
                m = min(len(a), len(tr) - i0)
                if m > 0:
                    tr[i0:i0 + m] += a[:m]
            for (T, v) in coughs:
                x = audio.resample(audio.make("cough", v), V.KSR) * 0.82
                i0 = int(round(T * V.KSR))
                m = min(len(x), len(tr) - i0)
                if m > 0 and i0 >= 0:
                    tr[i0:i0 + m] += x[:m].astype(np.float32)
            y = V.chain(tr, self.vpreset)
            m = min(n, len(y))
            voice[:m] = y[:m]
        for sh, st, d in zip(self.shots, self.starts, self.durs):
            # foley from what the actors do
            for a in sh.actors.values():
                for (te, name, data) in a.events:
                    tt = sh.local(te)
                    if te > d + 0.05:
                        continue
                    T = st + te
                    if name == "step":
                        audio.play(foley, T, "step", 0.22 if data.get("gait") != "run" else 0.3, seed=te)
                    elif name == "impact":
                        audio.play(foley, T, "thud", 0.55, seed=te)
                    elif name == "exhale":                  # owner 2026-12-15: the cigar is heard
                        audio.play(foley, T, "exhale", 0.78, seed=te)
                    elif name == "puff":
                        audio.play(foley, T, "puff", 0.88, seed=te)
                    elif name == "cough" and not self.has_voice:
                        audio.play(foley, T, "cough", 0.9, seed=int(data.get("variant", 0)))
                    elif name == "place":
                        audio.play(foley, T, "place", 0.30, seed=te)
                    elif name == "bounce":                  # a ball hitting the floor
                        audio.play(foley, T, "thud", 0.22, seed=te)
                    elif name == "whoosh_s":                # a throw
                        audio.play(foley, T, "whoosh", 0.18, seed=te)
                    elif name == "grab":
                        audio.play(foley, T, "step_soft", 0.2, seed=te)
            # transitions
            tr = sh.trans.get("type", "cut")
            if sh.idx > 0 and tr in ("whip", "bubble", "unbubble", "zoom", "iris"):
                audio.play(foley, st - 0.1, "whoosh", 0.35, seed=st)
            elif sh.idx > 0 and tr in ("smoke", "unsmoke") and sh.trans.get("style") == "exhale":
                kk = float(sh.trans.get("k", 1.0))
                if tr == "smoke":                         # a pull on the cigar, the smoke blown up, the cloud
                    if sh.trans.get("_geo", {}).get("draw", True):
                        audio.play(foley, st + 0.1 * kk, "draw", 0.85, seed=st)
                    audio.play(foley, st + 0.5 * kk, "blow", 0.62, seed=st)
                    audio.play(foley, st + 0.72 * kk, "smoke", 0.45, seed=st + 1)
                else:                                     # the cloud thinning away over him
                    audio.play(foley, st - 0.1, "smoke", 0.35, seed=st)
            elif sh.idx > 0 and tr == "smoke":            # the cigar smoke swells into the story
                audio.play(foley, st - 0.12, "smoke", 0.95, seed=st)
            elif sh.idx > 0 and tr == "unsmoke":          # the story drawn back into the cigar
                audio.play(foley, st - 0.35, "smoke_in", 0.95, seed=st)
            if tr == "flash":
                audio.play(foley, st, "boom", 0.45, seed=st)
            # caption pops
            for it in sh.texts:
                if "box" in it:
                    audio.play(foley, st + float(it.get("t", 0)), "pop", 0.25, seed=st)
            # set sounds
            setn = sh.set.name
            if setn == "den" and sh.set.fire_on:
                audio.bed(amb, st, st + d, "fire", 0.10, fade=0.3, seed=1)
            if setn == "apartment":
                audio.bed(amb, st, st + d, "rain", 0.20 * float(sh.set.opt("rain", 0.8)), fade=0.3, seed=2)
                audio.bed(amb, st, st + d, "tv", 0.05, fade=0.3, seed=3)
            if setn == "stairs":
                storm = sh.set.storm
                avg = np.mean([storm(x) for x in np.linspace(0, d, 8)])
                if avg > 0.05:
                    audio.bed(amb, st, st + d, "rain", 0.35 * avg, fade=0.4, seed=4)
                if sh.set.sky(d * 0.5) > 0.6:
                    audio.bed(amb, st, st + d, "wind", 0.10, fade=0.6, seed=5)
                for i, ts in enumerate(sh.set.strikes):
                    t0 = ts if not isinstance(ts, (list, tuple)) else ts[0]
                    audio.play(foley, st + sh.local(t0) + 0.05, "thunder", 0.75, seed=i + st)
                for (tb, first, cnt) in sh.set.breaks:
                    audio.play(foley, st + tb, "crumble", 0.45, seed=tb)
                g = sh.set.grow
                prev = int(g(0))
                for j in range(1, int(d * 30)):
                    cur = int(g(j / 30.0))
                    if cur > prev:
                        audio.play(foley, st + j / 30.0, "place", 0.16, seed=j)
                    prev = cur
            for item in sh.fx.get("coins", []):
                tc = float(item.get("t", 0)) if isinstance(item, dict) else float(item)
                for j in range(6):
                    audio.play(foley, st + tc + 0.12 + j * 0.27, "clink", 0.16, seed=tc + j)
                audio.play(foley, st + tc, "sparkle", 0.25, seed=tc)
            for (t0, name, gain) in sh.set.sounds(d):      # lamp clicks, a dying bulb, a ringing phone
                audio.play(foley, st + float(t0), name, float(gain), seed=t0)
            for (name, gain) in sh.set.ambience(d):        # birds in the park, the surf, a diner's murmur
                audio.bed(amb, st, st + d, name, float(gain), fade=0.3, seed=11)
            for (t0, name, gain) in sh.spec.get("sfx", []):
                audio.play(foley, st + float(t0), name, float(gain), seed=t0)
            for b in sh.spec.get("beds", []):
                audio.bed(amb, st, st + d, b[0], float(b[1]), seed=7)
        if self.turn_time is not None and self.spec.get("turn_sfx", True):
            audio.play(foley, self.turn_time - 2.0, "riser", 0.18, seed=9)
            audio.play(foley, self.turn_time, "boom", 0.4, seed=9)
        # duck the ambience under the voice
        env = np.convolve((np.abs(voice) > 0.01).astype(float), np.ones(audio.SR // 5) / (audio.SR // 5), "same")
        duck = 1 - 0.45 * np.clip(env * 2, 0, 1)
        mix = voice * 1.0 + foley * 0.9 + amb * duck
        audio.write_wav(wav_mix, mix)
        audio.write_wav(wav_dry, mix)
        audio.loudnorm(wav_mix)
        audio.loudnorm(wav_dry)

    # ------------------------------------------------------------------ output
    def srt(self, path):
        def ts(s):
            h, r = divmod(s, 3600); m, r = divmod(r, 60)
            return "%02d:%02d:%02d,%03d" % (h, m, int(r), int((r - int(r)) * 1000))
        k = 1
        with open(path, "w") as f:
            for sh, st, d in zip(self.shots, self.starts, self.durs):
                if sh.spec.get("narration"):
                    a = st + sh.v_at
                    f.write("%d\n%s --> %s\n%s\n\n" % (k, ts(a), ts(a + sh.voice_len + 0.15), sh.spec["narration"]))
                    k += 1


def _bufs():
    out, g = new_surfaces()
    a, ga = new_surfaces()
    b, gb = new_surfaces()
    return {"out": out, "g": g, "a": a, "ga": ga, "b": b, "gb": gb}


_FILM = None


def _worker(args):
    ci, f0, f1, path, crf = args
    film = _FILM
    bufs = _bufs()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "%dx%d" % (W, H),
           "-r", str(film.fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-tune", "animation",
           "-threads", "2", "-g", str(film.fps * 2), "-pix_fmt", "yuv420p",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-color_range", "tv", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last = None
    for fi in range(f0, f1):
        try:
            s = film.render_frame(fi, bufs)
        except Exception as e:                       # a cairo surface in an error state: fresh buffers, try again
            print("képkocka %d hiba: %r - újra" % (fi, e))
            bufs = _bufs()
            try:
                s = film.render_frame(fi, bufs)
            except Exception as e2:
                if last is None:
                    raise
                print("képkocka %d kihagyva (az előző ismétlődik): %r" % (fi, e2))
                p.stdin.write(last)
                continue
        s.flush()
        last = bytes(s.get_data())
        p.stdin.write(last)
    p.stdin.close()
    p.wait()
    return path


def spec_aspect(spec):
    return "16:9" if str(spec.get("aspect", "9:16")).strip().lower() in ("16:9", "wide", "landscape") else "9:16"


def _render_other_aspect(spec, out_mp4, aspect, **kw):
    """W / H are fixed when anim is imported, so a film in the other aspect renders in a child process"""
    import sys
    tmpd = tempfile.mkdtemp(prefix="anim-asp-")
    sp, ip = os.path.join(tmpd, "spec.json"), os.path.join(tmpd, "info.json")
    with open(sp, "w") as f:
        json.dump(spec, f)
    env = dict(os.environ, ANIM_ASPECT=aspect)
    try:                        # the lifelike voice model (~9 GB) must not sit in this process while the child loads it
        from . import voice_qwen
        voice_qwen.release()
    except Exception:
        pass
    eng = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env["PYTHONPATH"] = eng + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    code = ("import json, sys\nfrom anim import film\n"
            "kw = json.loads(sys.argv[3])\n"
            "info = film.render(json.load(open(sys.argv[1])), sys.argv[2], **kw)\n"
            "json.dump(info, open(sys.argv[4], 'w'))\n")
    subprocess.run([sys.executable, "-c", code, sp, os.path.abspath(out_mp4), json.dumps(kw), ip], env=env, check=True)
    with open(ip) as f:
        info = json.load(f)
    shutil.rmtree(tmpd, ignore_errors=True)
    return info


def render(spec, out_mp4, voice=True, cache=None, workers=None, crf=16, preview=False, voice_fn=None, frames=None):
    """render a film spec to out_mp4 (+ .srt). Returns info for the studio pipeline.
    "aspect": "16:9" in the spec renders a 1920x1080 long-video film (in a child process when needed)."""
    global _FILM
    want = spec_aspect(spec)
    if want != ASPECT:
        if voice_fn is not None:
            raise ValueError("voice_fn can't cross into the %s render process" % want)
        return _render_other_aspect(spec, out_mp4, want, voice=voice, cache=cache, workers=workers, crf=crf,
                                    preview=preview, frames=frames)
    text.ensure_fonts()
    t0 = time.time()
    film = Film(spec, voice=voice, cache=cache, voice_fn=voice_fn)
    _FILM = film
    nfr = int(round(film.total * film.fps))
    if frames:
        nfr = min(nfr, frames)
    workers = workers or max(1, min(8, (os.cpu_count() or 2)))
    tmpd = tempfile.mkdtemp(prefix="anim-")
    chunks = []
    per = int(math.ceil(nfr / workers))
    for ci in range(workers):
        f0, f1 = ci * per, min(nfr, (ci + 1) * per)
        if f1 > f0:
            chunks.append((ci, f0, f1, os.path.join(tmpd, "c%02d.mp4" % ci), crf))
    if workers > 1 and len(chunks) > 1:
        import multiprocessing as mp
        ctx = mp.get_context("fork")
        with ctx.Pool(len(chunks)) as pool:
            parts = pool.map(_worker, chunks)
    else:
        parts = [_worker(c) for c in chunks]
    lst = os.path.join(tmpd, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write("file '%s'\n" % p)
    vid = os.path.join(tmpd, "v.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
    wav, dry = os.path.join(tmpd, "a.wav"), os.path.join(tmpd, "d.wav")
    film.soundtrack(wav, dry)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", wav, "-i", dry,
                    "-map", "0:v", "-map", "1:a", "-map", "2:a", "-disposition:a:0", "default", "-disposition:a:1", "0",
                    "-metadata:s:a:0", "title=mix", "-metadata:s:a:1", "title=zene nelkul",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
                    out_mp4], check=True)
    film.srt(os.path.splitext(out_mp4)[0] + ".srt")
    shutil.rmtree(tmpd, ignore_errors=True)
    took = time.time() - t0
    print("film kész: %.1f s, %d képkocka, %.0f s alatt (%d szál)" % (film.total, nfr, took, len(chunks)))
    return dict(path=out_mp4, duration=film.total, scene_durations=film.durs, zone_hits=[], look={"anim": True},
                aspect=ASPECT, size=[W, H],
                turn_time=None if film.turn_time is None else round(float(film.turn_time), 2),
                timeline=[dict(type="film", name=str(sh.spec.get("name") or i + 1), set=sh.set.name, dur=round(d, 2),
                               words=len(str(sh.spec.get("narration") or "").split()), hook=i == 0,
                               turn=bool(sh.spec.get("turn"))) for i, (sh, d) in enumerate(zip(film.shots, film.durs))])


TRANSITIONS = ("cut", "fade", "flash", "whip", "iris", "zoom", "bubble", "unbubble", "smoke", "unsmoke")
TRANS_STYLES = {"smoke": ("exhale", "fill"), "unsmoke": ("exhale", "fill"), "bubble": ("cloud",), "unbubble": ("cloud",)}
GESTURES = ("point", "wave_off", "lean_in", "open", "count")
SIT_STYLES = ("idle", "write", "type", "slump", "phone", "boss", "floor", "floor_phone", "laugh", "drive")
PROPS = ("phone", "cigar", "cigar_mouth", "glass", "bottle", "book", "block", "briefcase", "suitcase", "ball", "cup", None)
TEXT_KEYS = ("box", "counter", "year", "big", "say")


# story props for sad beats (sets.py): which sets have them
STORY_OPTS = {"den": ("empty_chair", "coat", "phone", "ring", "lamp", "lamp_out", "lamp_on", "lamp_off"),
              "apartment": ("empty_chair", "coat", "phone", "ring", "bulb", "bulb_out", "bulb_on", "bulb_off",
                            "lamp", "lamp_out", "lamp_on", "lamp_off")}
PHONES = ("rotary", "wall", "mobile")


def _set_problems(where, name, opts):
    out = []
    opts = resolve_times(opts, {"v0": 0.5, "v1": 2.5, "d": 3.0})     # "v1-0.3" etc. are fine in set options too
    from . import places
    have = STORY_OPTS.get(name, ()) + tuple(places.OPTIONS.get(name, ()))
    every = set(STORY_OPTS["apartment"]) | set(STORY_OPTS["den"])
    out += ["%s: %s" % (where, x) for x in places.problems(name, opts)]
    for k in opts:
        if k in every and k not in have and name not in places.OPTIONS:
            out.append("%s: set %s has no %r (story props: den %s; apartment %s)"
                       % (where, name, k, ", ".join(STORY_OPTS["den"]), ", ".join(STORY_OPTS["apartment"])))
    ph = opts.get("phone")
    if ph not in (None, False, True) and ph not in PHONES:
        out.append("%s: phone %r (want true or one of %s)" % (where, ph, ", ".join(PHONES)))
    if opts.get("ring") is not None and not ph:
        out.append("%s: \"ring\" needs \"phone\" in the set" % where)
    for k in ("lamp_out", "lamp_on", "lamp_off", "bulb_out", "bulb_on", "bulb_off"):
        if k in opts and not isinstance(opts[k], (int, float)):
            out.append("%s: %s must be a time in seconds (shot time)" % (where, k))
    try:
        sets.ring_spans(opts.get("ring"))
        sets.make(opts)
    except Exception as e:
        out.append("%s: set %s options: %s" % (where, name, e))
    return out


def validate(spec):
    """problems of a film script (empty list = renderable). Checks names, required fields and the house rules:
    Grandpa (boss look) on screen, a punch line first, a turn for the TikTok drop, 25-60 s of narration."""
    from .acts import ACTIONS
    out = []
    shots = spec.get("shots") or []
    long_film = spec_aspect(spec) == "16:9"          # 16:9 = the long YouTube video (5-8 min)
    lo, hi = (40, 90) if long_film else (4, 16)
    if not lo <= len(shots) <= hi:
        out.append("film: %d shots (want %d-%d)" % (len(shots), lo, hi))
    if spec.get("captions") not in (None,) + text.STYLES:
        out.append("film: unknown captions %r (have %s)" % (spec.get("captions"), ", ".join(text.STYLES)))
    words = 0
    grandpa = False
    for i, sh in enumerate(shots):
        where = "shot %d" % (i + 1)
        st = sh.get("set", "den")
        st = st.get("name") if isinstance(st, dict) else st
        if st not in sets.SETS:
            out.append("%s: unknown set %r (have %s)" % (where, st, ", ".join(sets.SETS)))
        elif isinstance(sh.get("set"), dict):
            out += _set_problems(where, st, sh["set"])
        out += ["%s: %s" % (where, e) for e in cine.problems(sh) + vfx.problems(sh)]
        tr = sh.get("trans") or "cut"
        sty = tr.get("style") if isinstance(tr, dict) else None
        tr = tr.get("type") if isinstance(tr, dict) else tr
        if tr not in TRANSITIONS:
            out.append("%s: unknown transition %r" % (where, tr))
        elif sty is not None and sty not in TRANS_STYLES.get(tr, ()):
            out.append("%s: transition %s has no style %r (styles: %s)" % (where, tr, sty, ", ".join(TRANS_STYLES.get(tr, ())) or "none"))
        if sh.get("cough") not in (None, False, True, "before", "after"):
            out.append("%s: \"cough\" must be \"before\" or \"after\" (Grandpa coughs before / after the line)" % where)
        elif sh.get("cough") and _grandpa_index(sh) is None:
            out.append("%s: \"cough\" needs Grandpa on screen" % where)
        n = len(str(sh.get("narration") or "").split())
        words += n
        if n > 16:
            out.append("%s: narration %d words (max 16 per shot: split it)" % (where, n))
        for a in sh.get("actors", []):
            lk = a.get("look", "hero")
            if isinstance(lk, str) and lk not in rig.LOOKS:
                out.append("%s: unknown look %r" % (where, lk))
            if isinstance(lk, str) and lk.startswith("grandpa"):
                grandpa = True
            if a.get("kind", "adult") not in rig.Body.KINDS:
                out.append("%s: unknown body kind %r" % (where, a.get("kind")))
            for side, pr in (a.get("props") or {}).items():
                if pr not in PROPS:
                    out.append("%s: unknown prop %r" % (where, pr))
            fe = a.get("feel")
            for nm in ([fe] if isinstance(fe, str) else [k[1] for k in fe] if isinstance(fe, list) else []):
                if nm not in Actor.FEELS:
                    out.append("%s: actor %s: unknown feel %r (have %s)" % (where, a.get("id"), nm, ", ".join(Actor.FEELS)))
            for it in a.get("do", []):
                d = it.get("do", "idle")
                if d not in ACTIONS:
                    out.append("%s: actor %s: unknown action %r" % (where, a.get("id"), d))
                if d == "gesture" and it.get("kind", "point") not in GESTURES:
                    out.append("%s: unknown gesture %r" % (where, it.get("kind")))
                if d == "sit" and it.get("style", "idle") not in SIT_STYLES:
                    out.append("%s: unknown sit style %r" % (where, it.get("style")))
                spot = it.get("seat") if isinstance(it.get("seat"), str) else (it.get("at") if d == "lie" and isinstance(it.get("at"), str) else None)
                if spot is not None:
                    cls = sets.SETS.get(st)
                    so = resolve_times(sh.get("set"), {"v0": 0.5, "v1": 2.5, "d": 3.0}) if isinstance(sh.get("set"), dict) else {}
                    names = list(cls(so).seats()) if cls and hasattr(cls, "seats") else []
                    if spot not in names:
                        out.append("%s: seat %r does not exist in %s (seats: %s)" % (where, spot, st, ", ".join(names) or "none"))
        for tx in sh.get("text", []):
            if not any(k in tx for k in TEXT_KEYS):
                out.append("%s: text item needs one of %s" % (where, TEXT_KEYS))
            if "box" in tx and len(tx["box"]) > 26:
                out.append("%s: caption box %r too long (max 26 characters)" % (where, tx["box"]))
        for item in sh.get("sfx", []):
            if not isinstance(item, (list, tuple)) or len(item) != 3 or item[1] not in audio.NAMES:
                out.append("%s: sfx %r: want [t, sound, gain], sounds: %s" % (where, item, ", ".join(audio.NAMES)))
        for item in sh.get("beds", []):
            if not isinstance(item, (list, tuple)) or len(item) != 2 or item[0] not in audio.BEDS:
                out.append("%s: bed %r: want [sound, gain], beds: %s" % (where, item, ", ".join(audio.BEDS)))
    if spec.get("silent"):          # owner 2026-12-21: wordless comparisons / metaphor films (refs: moneyinmono...)
        tot = sum(float(s.get("dur", 0) or 0) for s in shots)
        if words:
            out.append("silent film: no narration (%d words found) - tell it with pictures, captions, bubbles" % words)
        if not 14 <= tot <= 45:
            out.append("silent film: every shot needs \"dur\"; total %.1f s (want 14-45)" % tot)
        for i, sh in enumerate(shots):
            for j, half in enumerate(sh.get("split") or []):
                if not isinstance(half, dict) or half.get("set", {"name": "den"}) is None:
                    out.append("shot %d: split half %d must be a dict with set/actors/camera" % (i + 1, j + 1))
                    continue
                hs = half.get("set", "den"); hs = hs.get("name") if isinstance(hs, dict) else hs
                if hs not in sets.SETS:
                    out.append("shot %d: split half %d: unknown set %r" % (i + 1, j + 1, hs))
                for a in half.get("actors", []):
                    if str(a.get("look", "")).startswith("grandpa"):
                        grandpa = True
                    for it in a.get("do", []):
                        if it.get("do", "idle") not in ACTIONS:
                            out.append("shot %d: split half %d: unknown action %r" % (i + 1, j + 1, it.get("do")))
        if not grandpa:
            out.append("Grandpa must be on screen (owner: Grandpa in every video)")
        return out
    if shots:
        first = len(str(shots[0].get("narration") or "").split())
        if not 2 <= first <= 9:
            out.append("shot 1 is the punch: 2-9 words (now %d)" % first)
        if not grandpa:
            out.append("Grandpa (look grandpa / grandpa_cane) must be on screen (owner: Grandpa in every video)")
        if spec.get("turn") is None and not any(s.get("turn") for s in shots):
            out.append("no turn: set \"turn\" (shot index) for the TikTok drop sync")
    if long_film and not 600 <= words <= 1100:
        out.append("narration %d words in total (want 600-1100 for a long film, about 5-8 min)" % words)
    elif not long_film and not 45 <= words <= 140:
        out.append("narration %d words in total (want 45-140, about 25-60 s)" % words)
    return out


def still(spec, shot, t, path, voice=False):
    """one frame of one shot as a PNG (fast look while writing a film)"""
    text.ensure_fonts()
    film = Film(spec, voice=voice)
    bufs = _bufs()
    fi = int((film.starts[shot] + t) * film.fps)
    s = film.render_frame(fi, bufs)
    s.write_to_png(path)
    return path
