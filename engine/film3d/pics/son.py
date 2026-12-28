"""dad's cards: pics/son0.jpg (the back) and son1..son4.jpg, in his careful pencil hand"""
import os, runpy, sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, "cetli.py")).read().split("\na = paper(1)")[0]; exec(compile(src, os.path.join(HERE, "cetli.py"), "exec"))
INK, RED2 = (38, 40, 62), (176, 40, 30)
for i, (top, a, b) in enumerate((("SON,", "HOW WAS", "SCHOOL?"), ("SON,", "ARE YOU", "HAPPY?"), ("SON,", "ARE YOU MAD", "AT ME?"), ("SON,", "I AM PROUD", "OF YOU."))):
    p = paper(20 + i); p = crayon(p, word(top, 330, 250, 230, 30 + i, 2.5, 8), RED2, 40 + i); p = crayon(p, word(a, W / 2, 470, 190 if len(a) < 9 else 165, 50 + i, 2.5, 4), INK, 60 + i); p = crayon(p, word(b, W / 2, 660, 190, 70 + i, 2.5, 4), INK, 80 + i); cv2.imwrite(os.path.join(HERE, "son%d.jpg" % (i + 1)), p[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
p = paper(30); cv2.imwrite(os.path.join(HERE, "son0.jpg"), p[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 80])
