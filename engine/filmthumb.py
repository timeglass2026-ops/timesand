"""Clickbait thumbnails for long 16:9 films (owner 2026-12-15: "the long videos need a good, clickbait picture, max effort").

Layout (YouTube 1280x720, readable at phone size):
  boss Grandpa big on the left, pointing right (his own den, rendered fresh with anim.film.still)
  -> two tilted photo cards on the right (BEFORE / AFTER of the story, each with a red age/number badge, a red arrow
  between them) -> 1-3 giant ALL-CAPS words at the bottom right (Anton, white with a black outline, one word gold).
Spec: film["thumb"] = {"text": ["WOKE UP", "AT 80."], "gold": ["80."],
                       "cards": [{"shot": {...one film shot...}, "t": 1.0, "badge": "30"}, {..., "badge": "80"}]}
Each card shot is rendered alone (no narration, no captions), so write it like a film shot: set, actors, camera.
"""
import os, sys, json, math, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
W, H = 1920, 1080
GOLD = (255, 197, 61)
RED = (230, 32, 40)

GRANDPA_SHOT = {"name": "thumb-gp", "set": {"name": "den", "fire": True}, "dur": 3.0,
                "actors": [{"id": "gp", "kind": "old", "h": 540, "look": "grandpa", "props": {"r": "cigar"},
                            "do": [{"t": -4, "do": "sit", "style": "boss", "seat": "chair"},
                                   {"t": 0.2, "do": "gesture", "kind": "point", "at": [700, 1050], "dur": 3}]}],
                "camera": {"keys": [[0, [470, 1110], 2.5]]}}


def _stills(jobs):
    """render [(shot, t, path)] as 16:9 stills in a child process (anim reads its frame size at import)"""
    code = ("import os,sys,json;os.environ['ANIM_ASPECT']='16:9';sys.path.insert(0,%r)\n"
            "from anim import film\n"
            "for shot,t,p in json.load(open(sys.argv[1])):\n"
            "    s=dict(shot,beats=False,punch_in=False);s.pop('narration',None);s.pop('text',None);s.pop('trans',None)\n"
            "    film.still({'format':'film','aspect':'16:9','wide_zoom':1.0,'title':'t','fps':30,'seed':5,'shots':[s]},0,t,p)\n") % HERE
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(jobs, f)
    env = dict(os.environ, ANIM_ASPECT="16:9")
    subprocess.run([sys.executable, "-c", code, f.name], check=True, env=env, timeout=600)
    os.unlink(f.name)


def _font(size):
    return ImageFont.truetype(FONT, size)


def _card(img, w, badge, angle):
    """photo card: white frame, drop shadow, red badge in the corner, tilted"""
    h = int(w * 9 / 16)
    ph = img.resize((w, h), Image.LANCZOS)
    ph = ImageEnhance.Contrast(ph).enhance(1.15)
    b = 12
    card = Image.new("RGBA", (w + 2 * b, h + 2 * b), (255, 255, 255, 255))
    card.paste(ph, (b, b))
    if badge:
        d = ImageDraw.Draw(card)
        f = _font(int(h * 0.36))
        tw = d.textlength(badge, font=f)
        bw, bh = int(tw + 60), int(h * 0.42)
        d.rounded_rectangle([b + 18, b + 18, b + 18 + bw, b + 18 + bh], radius=22, fill=RED)
        d.text((b + 18 + bw / 2, b + 18 + bh / 2), badge, font=f, fill="white", anchor="mm")
    card = card.rotate(angle, resample=Image.BICUBIC, expand=True)
    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 170), mask=card.split()[3])
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    return card, shadow


def _arrow(d, p0, p1, width=26):
    """a fat red curved arrow from p0 to p1"""
    (x0, y0), (x1, y1) = p0, p1
    cx, cy = (x0 + x1) / 2, min(y0, y1) - 120
    pts = []
    for i in range(41):
        u = i / 40
        x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1
        y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1
        pts.append((x, y))
    for k, col, wd in ((0, (0, 0, 0), width + 14), (1, RED, width)):
        d.line(pts[:-3], fill=col, width=wd, joint="curve")
    ang = math.atan2(y1 - pts[-6][1], x1 - pts[-6][0])
    L = width * 2.6
    tip = (x1, y1)
    a = (x1 - L * math.cos(ang - 0.55), y1 - L * math.sin(ang - 0.55))
    b = (x1 - L * math.cos(ang + 0.55), y1 - L * math.sin(ang + 0.55))
    d.polygon([tip, a, b], fill=RED, outline=(0, 0, 0), width=6)


def _text(img, lines, gold, x_right, y_bottom):
    d = ImageDraw.Draw(img)
    size = 230 if max(len(l) for l in lines) <= 8 else 190 if max(len(l) for l in lines) <= 11 else 150
    f = _font(size)
    lh = int(size * 1.02)
    y = y_bottom - lh * len(lines)
    goldset = {g.upper() for g in gold}
    for line in lines:
        words = line.upper().split()
        widths = [d.textlength(w, font=f) for w in words]
        sp = d.textlength(" ", font=f)
        total = sum(widths) + sp * (len(words) - 1)
        x = x_right - total
        for w, ww in zip(words, widths):
            col = GOLD if w in goldset else (255, 255, 255)
            # hard shadow, then a thick black outline, then the fill
            d.text((x + 10, y + 12), w, font=f, fill=(0, 0, 0))
            d.text((x, y), w, font=f, fill=col, stroke_width=14, stroke_fill=(0, 0, 0))
            x += ww + sp
        y += lh


def make(film, out_png, work=None):
    th = film.get("thumb") or {}
    work = work or tempfile.mkdtemp(prefix="thumb-")
    gp = os.path.join(work, "gp.png")
    cards = th.get("cards", [])[:2]
    jobs = [[th.get("grandpa", GRANDPA_SHOT), th.get("grandpa_t", 1.4), gp]]
    for i, c in enumerate(cards):
        jobs.append([c["shot"], c.get("t", 1.0), os.path.join(work, "card%d.png" % i)])
    _stills(jobs)

    base = Image.open(gp).convert("RGB").resize((W, H), Image.LANCZOS)
    base = ImageEnhance.Color(base).enhance(1.25)
    base = ImageEnhance.Contrast(base).enhance(1.12)
    # darken the right side so the cards and the words pop
    grad = Image.linear_gradient("L").rotate(90).resize((W, H))      # 0 left -> 255 right
    dark = Image.new("RGB", (W, H), (8, 4, 2))
    base = Image.composite(dark, base, grad.point(lambda v: int(v * 0.78)))
    img = base.convert("RGBA")

    pos = [(930, 70, -5), (1370, 250, 4)] if len(cards) == 2 else [(1150, 90, -3)]
    cw = 520 if len(cards) == 2 else 680
    centers = []
    for (x, y, ang), c, i in zip(pos, cards, range(2)):
        card, shadow = _card(Image.open(os.path.join(work, "card%d.png" % i)).convert("RGB"), cw, c.get("badge"), ang)
        img.alpha_composite(shadow, (x + 14, y + 22))
        img.alpha_composite(card, (x, y))
        centers.append((x + card.size[0] / 2, y + card.size[1] / 2, card.size))
    d = ImageDraw.Draw(img)
    if len(centers) == 2:
        (ax, ay, asz), (bx, by, bsz) = centers
        _arrow(d, (ax + asz[0] * 0.22, ay - asz[1] * 0.42), (bx - bsz[0] * 0.05, by - bsz[1] * 0.52))
    _text(img, th.get("text", ["WHAT IF?"]), th.get("gold", []), W - 60, H - 40)
    # vignette
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse([-W * 0.25, -H * 0.3, W * 1.25, H * 1.3], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(160))
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    img = Image.composite(img, black, vig)
    img = img.convert("RGB").resize((1280, 720), Image.LANCZOS)
    img.save(out_png, quality=95)
    return out_png


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    spec = spec.get("long_script", spec.get("script", spec))
    print(make(spec, sys.argv[2]))
