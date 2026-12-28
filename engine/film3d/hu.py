"""film3d.hu: the SAME 3D film for the Hungarian channel (owner 2026-12-21 / 2026-12-28: "csináljuk meg a magyar
oldalakat", the same videos in Hungarian). The pictures are not rendered again: only the voice, the captions and the
words on the plates change, so a Hungarian copy costs minutes next to the English film.

The translation sits next to the story: forgatokonyvek/3d/hu/<same name>.json (or a "hu" key inside the story):

    {"title": "...", "description": "...", "question": "...", "hashtags": [...],
           "lines": ["...", ...],                 # one per English line, same order, spoken at the same second
           "plates": {"SHE WASN'T": "NEM LOPOTT.", "MINUS $20": "MÍNUSZ 20 $", ...},   # English text -> Hungarian
           "patterns": [["^([\\d,]+) FRIDAYS$", "\\1 PÉNTEK"], ...]}                    # for counted words

1) voice:   FILM=theft python hu.py voice STORY.json voice-hu.pkl      (Piper hu_HU-imre, the "nagyapa_hu" preset)
            every line has to fit its window in cut.STARTS; a line that is too long is spoken a little faster
            (at most 1.3x) and reported if it still does not fit.
2) sound:   FILM=theft python hang.py voice-hu.pkl sound-hu.wav       (unchanged: the same sounds, the Hungarian voice)
3) picture: FILM=theft python hu.py comp STORY.json CLIPS ANCHORS voice-hu.pkl sound-hu.wav OUT-hu.mp4 [--still K:I ...]
            = comp.py with every plate text translated (whole strings: the same text is measured and drawn, so the
            plates size themselves to the Hungarian words). Text that is not in the table stays as it is and is listed
            at the end, so nothing English slips through unnoticed.
"""
import json
import os
import pickle
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.environ.get("ANIM", os.path.join(HERE, "..")))

CHANNEL = "NAGYFATER TUDJA"            # the Hungarian "GRANDPA KNOWS" (owner picks the name; config "hu_channel")
KSR = 24000


def story_hu(path):
    s = json.load(open(path, encoding="utf-8"))
    side = os.path.join(os.path.dirname(path), "hu", os.path.basename(path))     # forgatokonyvek/3d/hu/<same name>
    hu = s.get("hu") or (json.load(open(side, encoding="utf-8")) if os.path.exists(side) else None)
    if not hu or not hu.get("lines"):
        raise SystemExit("nincs magyar fordítás (\"hu\") ebben: %s" % path)
    if len(hu["lines"]) != len(s.get("lines", [])):
        raise SystemExit("a magyar sorok száma (%d) nem egyezik az angollal (%d)" % (len(hu["lines"]), len(s["lines"])))
    return s, hu


# ------------------------------------------------------------------ voice
def voice(story, out, cache=None):
    import numpy as np
    from anim import voice as V
    from anim.audio import resample
    import cut
    s, hu = story_hu(story)
    texts = [x if isinstance(x, str) else x.get("say", "") for x in hu["lines"]]
    starts = list(cut.STARTS)[:len(texts)]
    wins = [(starts[i + 1] if i + 1 < len(starts) else cut.END - .45) - starts[i] - .12 for i in range(len(texts))]
    clips, words, report = [], [], []
    for i, t in enumerate(texts):
        speed = None
        for _ in range(4):
            got = V.lines([t], preset="nagyapa_hu", cache=cache, speed=speed)
            a, w = got[0], got.words[0]
            L = len(a) / KSR if a is not None else 0.0
            if L <= wins[i] or (speed or V.PRESETS["nagyapa_hu"]["speed"]) >= 1.2:
                break
            speed = min(1.2, (speed or V.PRESETS["nagyapa_hu"]["speed"]) * L / wins[i] * 1.02)
        # the same mic and level as the films' voice chain, back at 24 kHz for hang.py
        y = V.chain(a, "nagyapa_hu")
        y = resample(np.asarray(y, float), KSR, 44100).astype(np.float32)[:len(a)]
        clips.append(y)
        words.append([(wd, float(t0), float(t1)) for wd, t0, t1 in w])
        report.append("%d. %.2f s / %.2f s%s  %s" % (i + 1, L, wins[i], "  TÚL HOSSZÚ" if L > wins[i] + .05 else "", t))
    pickle.dump({"a": clips, "words": words, "lang": "hu", "texts": texts}, open(out, "wb"))
    print("\n".join(report))
    return report


def voice_el(story, out, mp3, words_json):
    """the ElevenLabs voice (owner pick 12-28, "Nagypapa Tudja - magyar"): the whole film read in ONE take
    (mp3 + its word timings json [{"text","start","end"}]), cut into the film's lines at the word boundaries;
    a line longer than its window is sped up (ffmpeg atempo, max 1.38x)"""
    import json, subprocess, tempfile
    import numpy as np
    import cut
    s, hu = story_hu(story)
    texts = [x if isinstance(x, str) else x.get("say", "") for x in hu["lines"]]
    starts = list(cut.STARTS)[:len(texts)]
    wins = [(starts[i + 1] if i + 1 < len(starts) else cut.END - .45) - starts[i] - .12 for i in range(len(texts))]
    W = [w for w in json.load(open(words_json)) if w.get("type", "word") == "word"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-ac", "1", "-ar", str(KSR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32)
    n = [len(t.split()) for t in texts]
    if sum(n) != len(W):
        raise SystemExit("szószám nem egyezik: %d sor-szó, %d hang-szó" % (sum(n), len(W)))
    clips, words, report, j = [], [], [], 0
    for i, t in enumerate(texts):
        ws = W[j:j + n[i]]; j += n[i]
        prev = W[j - n[i] - 1]["end"] if j - n[i] > 0 else 0.0
        nxt = W[j]["start"] if j < len(W) else len(y) / KSR
        a = max(prev, ws[0]["start"] - .06); b = min(nxt, ws[-1]["end"] + .14)
        # pauses inside a line (between its sentences) are shortened first, so less speed-up is needed
        parts, wt, pos, cur = [], [], 0.0, a
        for q, w in enumerate(ws):
            s0 = w["start"] if q else a
            if q:
                g = w["start"] - ws[q - 1]["end"]
                s0 = ws[q - 1]["end"] + min(g, .16) * .5; cut0 = w["start"] - min(g, .16) * .5
                parts.append(y[int(cur * KSR):int(s0 * KSR)]); pos += s0 - cur; cur = cut0
            wt.append((w["text"], pos + (w["start"] - cur), pos + (w["end"] - cur)))
        parts.append(y[int(cur * KSR):int(b * KSR)])
        x = np.concatenate(parts).astype(np.float64)
        L = len(x) / KSR; f = 1.0
        if L > wins[i]:
            f = min(1.38, L / wins[i] * 1.01)
            with tempfile.NamedTemporaryFile(suffix=".f32") as tf:
                tf.write(x.astype(np.float32).tobytes()); tf.flush()
                x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(KSR), "-ac", "1", "-i", tf.name,
                                                  "-af", "atempo=%.4f" % f, "-f", "f32le", "-"], capture_output=True, check=True).stdout,
                                  np.float32).astype(np.float64)
        k = int(.012 * KSR); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k)
        x = x / (np.abs(x).max() + 1e-9) * .7
        clips.append(x.astype(np.float32))
        words.append([(t_, t0 / f, t1 / f) for t_, t0, t1 in wt])
        L2 = len(x) / KSR
        report.append("%d. %.2f s / %.2f s%s%s  %s" % (i + 1, L2, wins[i], "  (x%.2f)" % f if f > 1 else "", "  TÚL HOSSZÚ" if L2 > wins[i] + .05 else "", t))
    pickle.dump({"a": clips, "words": words, "lang": "hu", "texts": texts, "voice": "elevenlabs 6FHyhtHNB9gVCqbzkNK5"}, open(out, "wb"))
    print("\n".join(report))
    return report


# ------------------------------------------------------------------ plates
class Tr:
    def __init__(self, hu):
        self.table = {k.strip(): v for k, v in (hu.get("plates") or {}).items()}
        self.table.setdefault("GRANDPA KNOWS", hu.get("channel", CHANNEL))
        self.pats = [(re.compile(p), r) for p, r in (hu.get("patterns") or [])]
        self.missing = set()
        self.done = set(self.table.values())
        for v in list(self.table.values()) + [x if isinstance(x, str) else x.get("say", "") for x in hu.get("lines", [])]:
            self.done.update(v.split())                 # Hungarian words (captions, plates laid out word by word)

    def __call__(self, s):
        if not isinstance(s, str) or len(s.strip()) <= 1 or s in self.done:
            return s
        k = s.strip()
        if k in self.table:
            return s.replace(k, self.table[k])
        for p, r in self.pats:
            if p.search(k):
                out = re.sub(r"(\d),(\d{3})", r"\1 \2", p.sub(r, k)); self.done.add(out); return out
        if re.search(r"[A-Za-z]{2}", k) and not k.startswith("$"):
            self.missing.add(k)
        return s


class _Font:
    """a skia Font whose measureText sees the Hungarian text (so plates are sized for it)"""
    def __init__(self, f, tr):
        self._f, self._tr = f, tr

    def measureText(self, s, *a, **k):
        return self._f.measureText(self._tr(s), *a, **k)

    def __getattr__(self, n):
        return getattr(self._f, n)


class _Canvas:
    """the real canvas, but drawString draws the Hungarian text and takes our font wrapper"""
    def __init__(self, c, tr):
        self._c, self._tr = c, tr

    def drawString(self, s, x, y, f, *a, **k):
        return self._c.drawString(self._tr(s), x, y, f._f if isinstance(f, _Font) else f, *a, **k)

    def __getattr__(self, n):
        return getattr(self._c, n)


def install(comp, hu):
    """translate every plate of comp.over(); captions come from the Hungarian voice file already"""
    tr = Tr(hu)
    font0, line0, over0 = comp.font, comp.line, comp.over
    comp.font = lambda k, s: _Font(font0(k, s), tr)

    def line(c, s, x, y, f, *a, **k):              # tracked text is drawn letter by letter: translate first
        return line0(c, tr(s), x, y, f, *a, **k)
    comp.line = line

    def rows_tr(fn):                               # plates that lay out word by word get the rows already translated
        def w(*a, **k):
            a = [[tr(r) for r in x] if isinstance(x, (list, tuple)) and x and all(isinstance(r, str) for r in x)
                 else tr(x) if isinstance(x, str) else x for x in a]       # also small_plate's red word
            return fn(*a, **k)
        return w
    for name in ("title", "tag", "bubble", "small_plate"):
        if hasattr(comp, name):
            setattr(comp, name, rows_tr(getattr(comp, name)))
    title0 = comp.title

    def title(c, rows, y, t, end, size=92):        # longer Hungarian rows: the card shrinks to stay in the picture
        f = font0("deco", size); w = max(f.measureText(tr(r)) for r in rows) + 130
        return title0(c, rows, y, t, end, size * min(1.0, 900.0 / w))
    comp.title = title

    end = hu.get("endcard") or {}

    def over(c, k, i, A):
        if end and int(end.get("k", -1)) == k:      # an end title drawn letter by letter: drawn here in Hungarian
            return endcard(comp, c, end, i / comp.FPS, tr)
        return over0(c if isinstance(c, _Canvas) else _Canvas(c, tr), k, i, A)
    comp.over = over
    return tr


def endcard(comp, c, end, t, tr):
    """the gold end title that comes in letter by letter (the first film's shot 12), with the Hungarian rows"""
    import skia
    sm, P, gold, font, W = comp.sm, comp.P, comp.gold, comp.font, comp.W
    t *= float(end.get("speed", 1.7))
    rows = end["rows"]; f = font("deco", int(end.get("size", 122)))
    f = f._f if isinstance(f, _Font) else f
    while max(f.measureText(r) + 4 * (len(r) - 1) for r in rows) > 960 and f.getSize() > 60:
        f = skia.Font(f.getTypeface(), f.getSize() - 4)
    n = 0; y0 = int(end.get("y", 352))
    for r_, s in enumerate(rows):
        w = f.measureText(s) + 4 * (len(s) - 1); x = W / 2 - w / 2
        for ch in s:
            a = sm(.18 + n * .035, .40 + n * .035, t); y = y0 + r_ * 140 + 16 * (1 - a)
            c.drawString(ch, x, y + 5, f, P(0xFF000000, .75 * a, 14, blur=9))
            c.drawString(ch, x, y, f, P(0xFFFFFFFF, a, shader=gold(y - 92, y))); x += f.measureText(ch) + 4; n += 1
    u = sm(.75, 1.2, t)
    for sd in (-1, 1):
        c.drawRect(skia.Rect.MakeXYWH(W / 2 + sd * 24 - (330 * u if sd < 0 else 0), y0 + 206, 330 * u, 4),
                   P(0xFFFFFFFF, u, shader=gold(y0 + 200, y0 + 212)))
    comp.diamond(c, W / 2, y0 + 208, 15 * u, u)
    comp.line(c, tr("GRANDPA KNOWS"), W / 2, y0 + 268, font("sans", 38), comp.CREAM, sm(.95, 1.3, t), 7, None, 10)


def run_comp(story, argv):
    import comp
    s, hu = story_hu(story)
    tr = install(comp, hu)
    sys.argv = ["comp.py"] + argv
    clips, anchors, voice_pkl, sound, out = argv[:5]
    if "--still" in argv:
        import cv2
        import cut
        CH = comp.words(voice_pkl)
        for q in argv[argv.index("--still") + 1:]:
            k, i = map(int, q.split(":")); A = comp.anchors_of(anchors, k); path, first, step = comp.clip(clips, k)
            T = cut.when(k, i / comp.FPS)
            if os.path.exists(path):
                f = next(comp.frames(path, (i - first) // step, 1))
            else:
                f = cv2.cvtColor(cv2.resize(cv2.imread(os.path.join(clips, "s%d_%03d.jpg" % (k, i))), (comp.W, comp.H),
                                            interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB)
            cv2.imwrite("%s_%d_%03d.jpg" % (out, k, i), cv2.cvtColor(comp.paint(f, k, i, A, CH, -1 if T is None else T),
                                                                     cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    else:
        # comp.py's own parallel run, with the translation installed in every worker process too
        import subprocess
        import cut
        from multiprocessing import get_context
        tmp = out + ".parts"; os.makedirs(tmp, exist_ok=True)
        jobs = [(q, clips, anchors, voice_pkl, os.path.join(tmp, "p%02d.mp4" % j)) for j, q in enumerate(cut.FRAMES)]
        with get_context("spawn").Pool(4, initializer=_worker, initargs=(os.path.abspath(story),)) as pool:
            for k, miss in pool.imap_unordered(_one, jobs):
                tr.missing |= miss; print("kész", k, flush=True)
        open(os.path.join(tmp, "l.txt"), "w").write("".join("file 'p%02d.mp4'\n" % j for j in range(len(jobs))))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", os.path.join(tmp, "l.txt"), "-i", sound,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", out], check=True)
    if tr.missing:
        print("NINCS LEFORDÍTVA (angolul maradt):", "; ".join(sorted(tr.missing)))


_TR = None


def _worker(story):
    global _TR
    import comp
    _TR = install(comp, story_hu(story)[1])


def _one(job):
    import comp
    k = comp.one(job)
    return k, set(_TR.missing) if _TR else set()


def meta(story):
    """title, description, question, hashtags of the Hungarian post"""
    s, hu = story_hu(story)
    return {k: hu.get(k, s.get(k)) for k in ("title", "description", "question", "hashtags")}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "voice":
        voice(sys.argv[2], sys.argv[3], cache=os.environ.get("HU_CACHE"))
    elif cmd == "voice-el":                     # hu.py voice-el STORY OUT.pkl TAKE.mp3 WORDS.json
        voice_el(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    elif cmd == "comp":
        run_comp(sys.argv[2], sys.argv[3:])
    elif cmd == "meta":
        print(json.dumps(meta(sys.argv[2]), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
