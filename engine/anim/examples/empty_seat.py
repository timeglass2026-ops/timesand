"""The whole film "Why was one seat empty at her school play?" with the figures of anim/alive.py (2026-12-24).
Times are strings relative to the voice ("v0", "v1", "d"), so it follows any voice.

  python3 engine/anim/examples/empty_seat.py out.mp4
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

KID = {"yaw": -38, "nod": -8, "lx": -.070, "ly": .215, "rx": .066, "ry": .225, "body": -18, "face": "neutral"}
HUG = {"lx": -.170, "ly": .165, "rx": .170, "ry": .165}
LIPS = {"lx": -.150, "ly": .052}      # capo.LIPS: the cigar hand at his lips
PHONE = {"rx": .150, "ry": -.095}


def shot(name, narration, gold, mood, set_, cam, text=(), **kw):
    return dict({"name": name, "narration": narration, "sub_gold": gold, "mood": mood, "keep": True, "set": dict({"len": 9}, **set_),
                 "grain": .012, "vignette": .55, "cine": False, "vfx": [], "camera": {"drift": .5, "keys": cam}, "text": list(text)}, **kw)


SHOTS = [
    shot("punch", "One seat stayed empty. It was mine.", ["empty."], "gruff",
         # from the side: he looks at her photograph / the photograph itself / face to face: "It was mine."
         {"name": "hearth", "gp_blinks": [1.5], "photo": 1,
          "gp": [[-1, {"rx": .250, "ry": .17, "hold": 1, "lx": -.20, "ly": .17, "face": "sad", "yaw": 52, "nod": -4, "slump": 0, "body": 52, "tilt": 0}],
                 [-.05, {"rx": .300, "ry": .115, "yaw": 66, "nod": 9, "slump": .35}, .7], [.75, {"nod": 14, "tilt": 3, "rx": .290, "ry": .135}, .5]],
          "cuts": [{"t": 1.45, "gp_waves": [],
                    "gp": [[-1, {"rx": .120, "ry": .285, "hold": 1, "stroke": 1, "lx": -.24, "ly": .19, "face": "sad", "yaw": 14, "nod": 24, "slump": .5, "body": 8, "tilt": 5}],
                           [1.5, {"rx": .108, "ry": .268}, .8]]},
                   {"t": "v1-0.95",
                    "gp": [[-1, dict(LIPS, rx=.300, ry=.235, face="sad", yaw=10, nod=22, slump=.5, tilt=4, drag=1)],
                           ["v1-1.15", {"nod": -3, "yaw": 0, "tilt": 0, "slump": 0, "drag": 0, "lx": -.205, "ly": .150}, .4], ["v1-0.35", {"nod": 7, "tilt": -5}, .25], ["v1+0.1", {"nod": 3, "yaw": 8}, .4]]}],
          "kid": [[-1, dict(KID, tilt=5)], ["v1-1.2", {"face": "worried", "nod": -4}]]},
         [[0, [455, 905], 2.10], [1.44, [470, 900], 2.24, "sine_inout"], [1.45, [440, 1092], 3.75], ["v1-0.96", [434, 1086], 4.25, "sine_inout"],
          ["v1-0.95", [372, 900], 2.55], ["d", [385, 925], 2.10, "sine_out"]],
         [{"t": "v0+0.2", "dur": "d-0.3", "box": "ONE EMPTY SEAT.", "gold": ["EMPTY"]}], voice_at=.12),
    shot("question", "Want to know what I was doing instead?", ["instead?"], "neutral",
         # over the child's shoulder, then the whole room for the star
         {"name": "hearth", "star": ["v1+0.60", "v1+2.30"], "ots": True,
          "gp": [[-1, {"lx": -.215, "ly": .17, "face": "neutral", "yaw": 4, "nod": 8, "slump": .2, "body": 0}],
                 [.05, {"yaw": 24, "nod": 4, "lean": 6, "body": 14, "face": "smirk", "slump": 0, "tilt": 5}, .35], [.55, {"palm": 1, "rx": .262, "ry": .075}, .4], ["v1-0.75", {"tilt": -3, "nod": 9, "lean": 3}, .3],
                 ["v1-0.35", {"palm": 0, "rx": .300, "ry": .235}, .4]],
          "cuts": [{"t": "v1-0.12",
                    "gp": [[-1, {"yaw": 24, "nod": 4, "lean": 6, "body": 14, "face": "smirk", "lx": -.215, "ly": .17}], ["v1-0.55", dict(LIPS, yaw=8, nod=2, lean=-3, tilt=-3, body=4), .4], ["v1-0.05", {"drag": 1}, .3], ["v1+0.35", {"drag": 0}, .2],
                           ["v1+0.36", {"lx": -.215, "ly": .165, "yaw": 34, "nod": -10, "lean": -5, "face": "cool", "tilt": 3}, .35], ["v1+0.60", {"blow": 1}, .12],
                           ["v1+1.05", {"blow": 0, "face": "smirk", "nod": -8}, .25]]}],
          "kid": [[-1, dict(KID, face="worried", tilt=5)], [.35, {"face": "hopeful", "nod": -12, "tilt": -4, "yaw": -42, "lean": -6}], [.75, {"nod": 6}, .12], [.95, {"nod": -10}, .12], [1.15, {"nod": 6}, .12], [1.35, {"nod": -10}, .12],
                  ["v1+0.85", {"face": "surprised", "open": .35, "nod": -22, "yaw": -24, "lean": 0, "body": -6, "up": 0}, .25],
                  ["v1+1.25", {"face": "grin", "eye": 1.25, "open": .45, "lx": -.205, "ly": -.235, "rx": .165, "ry": .03, "nod": -24, "lean": -8, "dip": -.02}, .3],
                  ["v1+2.27", {"face": "surprised", "ly": -.10, "ry": -.06, "rx": .20, "lean": 4}, .15]]},
         [[0, [535, 985], 1.62], ["v1-0.13", [510, 975], 1.74, "sine_inout"], ["v1-0.12", [560, 1010], 1.13], ["v1+0.8", [585, 1000], 1.10, "sine_inout"], ["d", [655, 900], 1.38, "sine_inout"], ["d+1.0", [668, 800], 2.3, "sine_in"]],
         [{"t": "v0+0.15", "dur": 1.9, "box": "WHAT WAS I DOING?", "gold": ["DOING?"]}], hold=2.2, sfx=[["v1-0.1", "draw", .6], ["v1+0.55", "blow", .6], ["v1+1.35", "sparkle", .5], ["v1+2.27", "sparkle", .7]]),
    shot("the play", "Nineteen eighty-one. Her first school play.", ["first"], "tender",
         {"name": "school_play", "curtain": [[0, .02], [.25, .02], [2.05, 1, "inout"]], "spot": [[0, 0], [1.0, 0], [1.4, 1, "out"]], "flash": ["v1-0.25"],
          "act": [[-1, dict(HUG, face="scared", eye=0.0, open=0.0, shrug=.8, yaw=-8, nod=10, dip=.012)],
                  [1.35, {"eye": 1.0, "yaw": 10, "nod": 4, "tilt": 5}],
                  [1.85, {"face": "hopeful", "yaw": -16, "shrug": .25, "lx": -.20, "ly": .12, "tilt": -2, "rx": .185, "ry": .15}],
                  [2.52, {"face": "grin", "yaw": 0, "tilt": -7, "eye": 1.0, "rx": .225, "ry": -.20, "lx": -.21, "ly": .17, "up": .022, "shrug": 0, "px": -.012, "lean": -4, "dip": 0}],
                  ["d-0.35", {"face": "hopeful", "yaw": -20, "nod": 14, "gx": -1, "up": 0, "tilt": 2, "rx": .20, "ry": -.09, "lean": 0}]],
          "waves": [["r", 2.72, "d+0.3", 1.9, .070]], "blinks": [1.68, 3.62]},
         [[0, [540, 905], 1.04], ["d", [540, 985], 1.30, "sine_inout"]],
         [{"t": .95, "dur": 1.75, "big": "1981", "sub": "SHE WAS SEVEN", "y": 520, "size": 150}],
         trans={"type": "smoke", "style": "fill", "dur": 1.0}, voice_at=.75, dur=4.1, vignette=.5, sfx=[["v1-0.27", "click", .5], [.3, "whoosh", .12]]),
    shot("the deal", "I was closing a deal. Twenty minutes, I said.", ["Twenty", "minutes,"], "cold",
         {"name": "deal_office", "clock": [[0, 6.95], ["v1-1.5", 7.0], ["d-0.05", 8.75, "inout"]], "focus": [[0, 0], ["v1-0.55", 0], ["v1+0.1", 1, "inout"]],
          "blinks": [.75, 2.5],
          "act": [[-1, dict(PHONE, face="focused", yaw=-12, nod=12, lx=-.16, ly=.235)],
                  [.45, {"face": "smirk", "yaw": 10, "nod": 1, "tilt": -4, "lx": -.20, "ly": .10}],
                  [1.25, {"yaw": 24, "nod": -8, "tilt": -2, "face": "focused", "lx": -.17, "ly": .20}],
                  ["v1-1.75", {"face": "grin", "yaw": -4, "nod": 2, "tilt": 5, "lx": -.235, "ly": .015, "open": .1}],
                  ["v1-1.5", {"open": .5}, .08], ["v1-1.33", {"open": .15}, .08], ["v1-1.15", {"open": .5}, .08], ["v1-0.98", {"open": .1}, .08],
                  ["v1-0.8", {"face": "smirk", "open": 0, "lx": -.17, "ly": .21, "yaw": -16, "nod": 13}]],
          "waves": [["l", "v1-1.7", "v1-0.85", 2.4, .035]]},
         [[0, [500, 1085], 1.42], ["v1-1.2", [530, 1120], 1.20, "sine_inout"], ["d", [600, 1270], 1.42, "sine_inout"]],
         [{"t": "v1-0.35", "dur": 1.6, "counter": [20, 105], "suffix": " MINUTES", "y": 560, "size": 118}],
         trans={"type": "whip", "dur": .35, "dir": 1}, hold=.7, sub_y=1410, sfx=[["v1-1.4", "tick", .3], ["v1-1.1", "tick", .3], ["v1-0.8", "tick", .35], ["v1-0.5", "tick", .35], ["v1-0.2", "tick", .4]]),
    shot("she looks", "She looked at that seat the whole play.", ["the", "whole"], "sad",
         {"name": "school_play", "curtain": 1, "spot": 1, "focus": [[0, 0], ["v0+1.2", 0], ["v1+0.05", 1, "inout"]], "crowd": {"mom": [[0, 0], [1.35, 0], [2.1, 1]]},
          "act": [[-1, {"face": "hopeful", "yaw": -20, "nod": 14, "gx": -1, "tilt": 2, "rx": .20, "ry": -.09, "lx": -.21, "ly": .17}],
                  [.12, {"yaw": 14, "gx": 1, "nod": 12}], [.62, {"yaw": 0, "gx": 0, "gy": 6, "nod": 22, "tilt": 4}],
                  [1.05, {"face": "sad", "open": 0, "rx": .215, "ry": .08}, .4],
                  [1.45, {"slump": 1.0, "rx": .175, "ry": .245, "lx": -.175, "ly": .245, "nod": 27, "tilt": 9, "dip": .012}, .5]],
          "waves": [["r", -.6, .75, 1.7, .045]], "blinks": [[.60, .17], [1.62, .30]],
          "kids": {"tree": [[-1, {"face": "smile", "yaw": 34, "lx": -.31, "ly": .03, "rx": .31, "ry": .03}], [1.5, {"face": "worried", "nod": 8, "yaw": 42}]],
                   "moon": [[-1, {"face": "smile", "yaw": -6, "tilt": 6}], [1.7, {"yaw": -36, "face": "worried"}]]}},
         [[0, [540, 985], 1.62], [1.0, [540, 1000], 1.66, "sine_in"], ["d", [540, 1042], 1.77, "sine_out"]],
         [{"t": "v1-0.5", "dur": "d-0.05", "box": "SHE KEPT LOOKING.", "gold": ["LOOKING."]}], hold=.35),
    shot("the drive", "I drove like a madman. Too late.", ["Too", "late."], "hot",
         {"name": "night_drive", "speed": [[0, 1.5], ["v1-0.75", 1.5], ["v1-0.25", 0, "out"]], "stop": "v1-0.7",
          "steer": [[0, -16], [.55, 18], [1.1, -14], ["v1-0.8", 6], ["v1-0.4", 0]], "blinks": [["v1+0.05", .3]],
          "act": [[-1, {"face": "worried", "yaw": 0, "nod": 4, "lx": -.13, "ly": .16, "rx": .13, "ry": .16, "slump": -.2}],
                  [.35, {"yaw": -14, "tilt": 5, "ly": .13, "ry": .19}], [.9, {"yaw": 12, "tilt": -5, "ly": .19, "ry": .13, "face": "scared", "open": 0}],
                  ["v1-0.7", {"lean": 0, "nod": 16, "ly": .16, "ry": .16, "tilt": 0, "yaw": 0}, .12],
                  ["v1-0.2", {"face": "sad", "nod": 24, "slump": 1.0, "open": 0, "tilt": 4}, .4]]},
         [[0, [540, 1080], 1.02], ["v1-0.9", [560, 1040], 1.16, "sine_in"], ["d", [630, 880], 1.75, "sine_out"]],
         [{"t": "v1-0.5", "dur": "d-0.05", "box": "TOO LATE.", "gold": ["LATE."]}],
         trans={"type": "whip", "dur": .3, "dir": -1}, hold=.35, sub_y=1530, sfx=[[.1, "whoosh", .3], ["v1-0.65", "whoosh", .35], ["v1-0.4", "thud", .4]]),
    shot("lights off", "The lights were already off.", ["off."], "sad",
         {"name": "school_play", "after": True, "curtain": 1, "spot": [[0, 1], ["v1-0.35", 1], ["v1-0.27", 0]], "focus": [[0, .45], ["d", 1]],
          "late": [[.15, 0], [1.35, 1, "out"]], "bow": [["v1-0.1", 0], ["v1+0.7", 1]]},
         [[0, [560, 1075], 1.24], ["d", [600, 1125], 1.58, "sine_inout"]],
         [{"t": "v1+0.05", "dur": "d-0.05", "box": "THE SEAT STAYED EMPTY.", "gold": ["EMPTY."]}],
         trans={"type": "fade", "dur": .45}, hold=.95, sub_y=1560, sfx=[[.3, "step", .3], [.75, "step", .3], [1.15, "step_soft", .3], ["v1-0.35", "click", .7], ["v1+0.3", "heart", .35]]),
    shot("she remembers", "She's fifty-two now. She still remembers that seat.", ["remembers"], "sad",
         # from the side he takes his glasses off, then close: for the first time we see his eyes
         {"name": "hearth", "off": "v0+0.85", "gp_blinks": [["v0+1.3", .22]],
          "gp": [[-1, {"yaw": 24, "nod": 4, "face": "sad", "tilt": 3, "lean": 0, "slump": .3, "rx": .275, "ry": .20, "lx": -.21, "ly": .18, "body": 6}],
                 ["v0+0.20", {"rx": .115, "ry": -.060, "yaw": 10, "nod": 10}, .35],
                 ["v0+0.95", {"rx": .215, "ry": .175, "nod": 18, "slump": .6, "tilt": -4}, .4]],
          "cuts": [{"t": "v1-1.75", "gp_blinks": [["v1-0.75", .40]],
                    "gp": [[-1, {"yaw": -16, "nod": 16, "face": "sad", "tilt": -4, "slump": .6, "rx": .215, "ry": .175, "lx": -.21, "ly": .18}],
                           ["v1-1.55", {"yaw": 16, "nod": 6, "tilt": 4, "gx": 5}, .5], ["v1-0.45", {"nod": 13, "tilt": 7, "gx": 0, "gy": 5}, .4]]}],
          "kid": [[-1, dict(KID, face="worried", nod=-4)], ["v0+1.2", {"yaw": -36, "nod": -14, "tilt": 6, "face": "sad"}]]},
         [[0, [560, 1020], 1.18], ["v1-1.76", [500, 1000], 1.38, "sine_inout"], ["v1-1.75", [372, 908], 2.75], ["d", [378, 912], 3.05, "sine_inout"]],
         [{"t": "v1-1.7", "dur": "d-0.1", "box": "SHE STILL REMEMBERS.", "gold": ["REMEMBERS."]}],
         trans={"type": "unsmoke", "style": "fill", "dur": 1.0}, voice_at=.7),
    shot("kicker", "The deal? I forgot it. Be in the seat.", ["Be", "seat."], "neutral",
         {"name": "hearth", "gp_blinks": [2.2],
          "gp": [[-1, {"yaw": 30, "nod": 6, "face": "cool", "slump": .1, "body": 14}],
                 [.25, {"nod": -4, "tilt": -6, "yaw": 34, "lx": -.235, "ly": .10, "shrug": .6, "palm": 1, "rx": .31, "ry": .12}, .3],
                 ["v0+1.15", {"nod": 10, "yaw": 22, "tilt": 3, "lx": -.215, "ly": .18, "shrug": 0, "palm": 0, "rx": .30, "ry": .22}, .3],
                 ["v1-1.55", {"rx": .355, "ry": .175, "lean": 6, "body": 12, "yaw": 26}, .4], ["v1-0.95", {"yaw": 0, "nod": 5, "tilt": 4}, .3],
                 ["v1-0.35", {"nod": 14}, .15], ["v1-0.1", {"nod": 4}, .2], ["v1+0.2", {"face": "smirk", "tilt": -5}]],
          "kid": [[-1, dict(KID, face="worried", nod=-8)], [1.2, {"tilt": 5}], ["v1-1.0", {"yaw": -30, "nod": -6, "lean": -10, "tilt": -8, "px": -.03, "face": "hopeful"}, .35], ["v1-0.1", {"yaw": 0, "face": "smile", "nod": 12}, .2], ["v1+0.3", {"nod": -2}, .2]]},
         [[0, [560, 1030], 1.16], ["v1-1.4", [555, 1010], 1.24, "sine_inout"], ["v1-0.2", [575, 975], 1.44, "sine_inout"], ["d", [580, 970], 1.50]],
         [{"t": "v1-1.1", "dur": "d-0.05", "box": "BE IN THE SEAT.", "gold": ["SEAT."]}], tail=1.25),
]
SPEC = {"format": "film", "title": "Why was one seat empty at her school play?", "seed": 41, "palette": "rose", "voice": "oldmoney",
        "opener": False, "cine": False, "turn_sfx": False, "shots": SHOTS}

if __name__ == "__main__":
    from anim import film
    film.render(SPEC, sys.argv[1] if len(sys.argv) > 1 else "empty_seat.mp4", crf=15)
