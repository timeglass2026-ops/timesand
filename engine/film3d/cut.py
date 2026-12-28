"""film3d.cut: the cut of the film. Which part of every shot is used and when every line is spoken.

One place for the timeline: hang.py (sound) and comp.py (picture, captions) both read it.
Owner's rules: at most 24 seconds, 6-8 short lines, a new open question after every line."""
import os

FPS = 60
FILMS = {                                                                     # FILM=dad python comp.py ... picks the film
    #        shot  from   seconds speed      (from = second inside the shot, speed 2 = every second picture); then the second every line starts
    "street": ([(1, 0.05, 1.80, 1), (10, 0.35, 1.60, 1), (2, 0.75, 2.20, 1), (3, 0.85, 3.20, 1), (4, 0.35, 1.45, 1), (5, 0.00, 2.10, 2), (6, 0.26, 2.45, 1), (7, 0.35, 2.25, 1), (8, 0.17, 3.65, 1), (9, 1.10, 1.95, 1), (12, 0.00, 1.35, 1)],
               [.03, 3.48, 5.80, 9.07, 12.23, 15.00, 17.22, 20.57]),
    "dad": ([(21, 0.00, 2.80, 1), (22, 0.05, 3.60, 1), (23, 0.15, 1.10, 1), (24, 0.10, 1.25, 1), (25, 0.05, 1.60, 1), (26, 0.10, 2.65, 1), (27, 0.10, 3.90, 1), (28, 0.25, 1.60, 1), (29, 0.20, 1.90, 1), (30, 0.10, 3.20, 1)],
            [.03, 3.08, 6.45, 10.42, 13.08, 14.95, 18.42]),
    "chairs": ([(31, 0.10, 3.35, 1), (32, 0.05, 3.10, 1), (33, 0.28, 1.80, 1), (34, 0.02, 2.85, 1), (35, 0.05, 3.00, 1), (39, 0.05, 1.20, 1), (36, 1.20, 3.85, 1), (37, 0.15, 1.65, 1), (38, 0.05, 3.10, 1)],
               [.03, 3.72, 6.05, 8.20, 11.25, 14.62, 20.45]),
    "theft": ([(41, 0.05, 3.15, 1), (42, 0.00, 3.10, 1), (43, 0.10, 2.60, 1), (44, 0.05, 3.10, 1), (45, 0.02, 2.40, 1), (46, 0.05, 4.65, 1), (47, 0.10, 1.90, 1), (48, 0.10, 3.05, 1)],
              [.03, 3.25, 6.38, 8.98, 12.06, 14.42, 21.02]),
    "lake": ([(51, 0.00, 2.70, 1), (52, 0.05, 2.10, 1), (53, 0.05, 1.90, 1), (54, 0.05, 3.00, 1), (55, 0.05, 2.85, 1), (56, 0.05, 3.65, 1), (57, 0.05, 3.30, 1), (58, 0.05, 4.10, 1)],
             [.03, 2.86, 6.84, 9.80, 12.85, 16.58, 19.56])}
FILM = os.environ.get("FILM", "street")
if FILM not in FILMS:                                                         # a film written as data: films/FILM.json
    import adat
    FILMS[FILM] = adat.cut_of(adat.read(FILM))
SHOTS, STARTS = FILMS[FILM]
START, t = {}, 0.0
FRAMES = []                                                                   # (shot, first picture of the shot, number of pictures, speed, first picture in the film)
for k, a, d, s in SHOTS:
    START[k] = t; FRAMES.append((k, round(a * FPS), round(d * FPS), s, round(t * FPS))); t += round(d * FPS) / FPS
END = t
SRC = {k: (a, a + d * s, s) for k, a, d, s in SHOTS}


def when(k, s):
    """second s of shot k -> second of the film (None if it was cut away)"""
    if k not in SRC:
        return None
    a, b, v = SRC[k]; return START[k] + (s - a) / v if a <= s < b else None


if __name__ == "__main__":
    [print("%2d  %6.2f - %6.2f   pictures %d-%d%s" % (k, st / FPS, (st + n) / FPS, a, a + (n - 1) * v, "  x%d" % v if v > 1 else "")) for k, a, n, v, st in FRAMES]; print("%.2f s" % END)
