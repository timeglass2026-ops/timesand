"""OPENER (owner 2026-12-11): every video starts with Grandpa snapping a funny, attention-grabbing line with a
swear word in it - the swear word is BLEEPED in the audio and MASKED in the captions (sh*t, f*ck, d*mn...).

  "Egy szókimondó nagypapa legyen, aki kemény, nyers nagyon - de olykor érzékeny, amikor kell."

Rules (YouTube advertiser-friendly guidelines: bleeped/muted profanity is fine, unbleeped profanity in the first
seconds, the title or the thumbnail limits ads):
  - the word is never synthesised: the voice is pre + BEEP + post (grandpa_voice.grandpa_bleeped)
  - on screen and in the .srt the word is always masked (letters -> *)
  - never in the title, caption/description, hashtags or the thumbnail (minoseg.py checks titles stay clean)
  - the opener line rotates: never one of the last 8 used (anti-repetition, demonetisation risk)

Script top level (optional; napi.py picks one from LINES when it is missing):
  "opener": {"pre": "Oh, for", "word": "f*ck's", "post": "sake. Put the phone down, kid.", "kind": "time"}
  "opener": false     -> no opener in this video
The engine adds it as the first scene {"type": "opener", ...} (2.4-3.6 s), before the hook.
"""
import math
import re
import zlib
import cairo
import mono as M
import legend as LEGEND

W, H, FLOOR = M.W, M.H, M.FLOOR
TYPES = ("opener",)
# owner 2026-12-23: "nem kell a csúnya beszéd az elejére" - NO swear opener any more. Off = no opener is added by
# any engine and every script's "opener" is ignored. The 30 lines stay here only for the record.
ENABLED = False
FORMATS = ("film", "rope", "mono", "legend", "drama", "house", "quad", "escape", "pulse", "whatif", "ages")   # the new-graphics formats
RED = (0.93, 0.18, 0.2)

# kind: time / money / any. Short (max ~12 words), funny, Grandpa-voiced, leads into the story.
LINES = [
    {"pre": "Oh, for", "word": "f*ck's", "post": "sake. Put the phone down, kid.", "kind": "time"},
    {"pre": "Holy", "word": "sh*t,", "post": "it's 2 a.m. You've been scrolling since dinner!", "kind": "time"},
    {"pre": "What the", "word": "h*ll", "post": "is a 'story'? In my day we just talked.", "kind": "time"},
    {"pre": "Son of a", "word": "b*tch...", "post": "you spent HOW much on coffee?", "kind": "money"},
    {"pre": "Well,", "word": "sh*t.", "post": "Nobody told me life goes this fast.", "kind": "time"},
    {"pre": "That's a load of", "word": "b*llsh*t.", "post": "'I don't have time.' Sit down.", "kind": "time"},
    {"pre": "Don't give me that", "word": "cr*p.", "post": "'Next year.' I heard that for forty years.", "kind": "any"},
    {"pre": "Ah,", "word": "d*mn it,", "post": "the Wi-Fi is down. Good. Now we talk.", "kind": "time"},
    {"pre": "Who the", "word": "h*ll", "post": "pays six bucks for a coffee?", "kind": "money"},
    {"pre": "Bloody", "word": "h*ll,", "post": "kid. Your phone's been on longer than me today.", "kind": "time"},
    {"pre": "Get your", "word": "a*s", "post": "off that couch. I've got a story.", "kind": "any"},
    {"pre": "Holy", "word": "cr*p.", "post": "Eight hours of screen time? Eight?!", "kind": "time"},
    {"pre": "That's", "word": "b*llsh*t", "post": "and you know it. Nobody's 'too busy'.", "kind": "time"},
    {"pre": "Ah,", "word": "sh*t,", "post": "you again? Good. Sit. This one matters.", "kind": "any"},
    {"pre": "What the", "word": "f*ck", "post": "is a 'subscription'? You pay every month for WHAT?", "kind": "money"},
    {"pre": "", "word": "D*mn", "post": "kids. Forty dollars on snacks?", "kind": "money"},
    {"pre": "Pay attention, you little", "word": "sh*t.", "post": "This'll save you ten years.", "kind": "any"},
    {"pre": "Oh", "word": "h*ll", "post": "no. Not 'five more minutes' again.", "kind": "time"},
    {"pre": "Hey!", "word": "Sh*t!", "post": "Did you just say you're BORED? At your age?", "kind": "time"},
    {"pre": "Your boss doesn't give a", "word": "d*mn", "post": "about you. Your kids do.", "kind": "time"},
    {"pre": "Holy", "word": "sh*t,", "post": "look at your bank app. Sit. Let me teach you.", "kind": "money"},
    {"pre": "Christmas", "word": "cr*p", "post": "on credit again? Oh, kid.", "kind": "money"},
    {"pre": "What the", "word": "h*ll", "post": "are you saving for? 'Later'? Later's a liar.", "kind": "money"},
    {"pre": "Oh, for", "word": "sh*t's", "post": "sake. Another 'quick' meeting?", "kind": "time"},
    {"pre": "You bet I'm", "word": "p*ssed.", "post": "I wasted ten years. You won't.", "kind": "any"},
    {"pre": "Stop that", "word": "cr*p", "post": "and look at me. I'm eighty. Listen.", "kind": "any"},
    {"pre": "Holy", "word": "f*ck,", "post": "a thousand bucks for a phone? Sit down.", "kind": "money"},
    {"pre": "Well, I'll be", "word": "d*mned.", "post": "You actually looked up. Stay. This is good.", "kind": "any"},
    {"pre": "", "word": "Sh*t,", "post": "kid, I was you once. Then I blinked.", "kind": "time"},
    {"pre": "Who gives a", "word": "sh*t", "post": "about likes? Your mother called. Twice.", "kind": "time"},
]
SWEARS = ("shit", "fuck", "damn", "hell", "bitch", "bullshit", "crap", "ass", "piss", "pissed", "bastard", "dick")


def mask(word):
    """f*ck -> f*ck (already masked); fuck -> f*ck; shit's -> sh*t's (vowels -> *)"""
    if "*" in word:
        return word
    return re.sub(r"(?i)\b(%s)" % "|".join(SWEARS), lambda m: m.group(0)[0] + re.sub("[aeiouAEIOU]", "*", m.group(0)[1:]), word)


def unmasked_swear(text):
    """True if the text holds a readable swear word (titles, captions, voiced lines must not)."""
    return bool(re.search(r"(?i)\b(%s)\b" % "|".join(SWEARS + ("shitty", "fucking", "goddamn")), text or ""))


def clean_parts(op):
    """pre/post are voiced: they must not hold a readable swear word (only `word` may, and it is bleeped)."""
    return not unmasked_swear(op.get("pre", "")) and not unmasked_swear(op.get("post", ""))


def line_text(op):
    return " ".join(x for x in (op.get("pre", ""), mask(op.get("word", "")), op.get("post", "")) if x).strip()


def pick(script, recent_lines=(), name=""):
    """An opener that fits the video (money / time) and is not one of the recent ones."""
    j = str(script).lower()
    money = '"prefix": "$"' in j or "'prefix': '$'" in j or any(w in j for w in ("invest", "money", "dollar", "$", "savings"))
    want = "money" if money else "time"
    used = set(recent_lines)
    pool = [l for l in LINES if l["kind"] in (want, "any") and line_text(l) not in used] or \
           [l for l in LINES if line_text(l) not in used] or LINES
    return dict(pool[zlib.crc32((name or str(script.get("title", ""))).encode()) % len(pool)])


def scene_from(op, voice_len=None, beep_at=None, beep_len=0.42):
    pre_w = len(op.get("pre", "").split())
    post_w = len(op.get("post", "").split())
    if beep_at is None:                                  # silent render: estimated speaking times
        beep_at = 0.25 + pre_w * 0.27
    if voice_len is None:
        voice_len = beep_at - 0.25 + beep_len + post_w * 0.27 + 0.2
    dur = max(2.4, min(4.2, 0.25 + voice_len + 0.25))
    return {"type": "opener", "duration": dur, "pre": op.get("pre", ""), "word": mask(op.get("word", "")),
            "post": op.get("post", ""), "beep_at": beep_at, "beep_len": beep_len, "voice_end": 0.25 + voice_len,
            "narration_srt": line_text(op)}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def _words(scene):
    """[(text, start_time, is_bleep)] in speaking order"""
    pre, post = scene.get("pre", "").split(), scene.get("post", "").split()
    b0, bl, end = scene["beep_at"], scene["beep_len"], scene["voice_end"]
    out = []
    for i, w in enumerate(pre):
        out.append((w, 0.18 + (b0 - 0.18) * i / max(1, len(pre)), False))
    out.append((scene["word"], b0, True))
    a = b0 + bl
    for i, w in enumerate(post):
        out.append((w, a + (end - a) * i / max(1, len(post)), False))
    return out


def _text(ctx, scene, t, shake):
    """the line, word by word as Grandpa says it; the bleeped word in a red censor box"""
    size = 70
    ctx.select_font_face(M.DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(size)
    words = _words(scene)
    sp = ctx.text_extents(" ").x_advance + 6
    rows, cur, cw = [], [], 0
    for w in words:
        ww = ctx.text_extents(w[0].upper()).x_advance + (34 if w[2] else 0)
        if cur and cw + sp + ww > 880:
            rows.append((cur, cw)); cur, cw = [], 0
        cur.append((w, ww)); cw += (sp if len(cur) > 1 else 0) + ww
    rows.append((cur, cw))
    y = 360 + shake[1] * 0.5
    for row, rw in rows:
        x = 540 - rw / 2 + shake[0] * 0.5
        for (txt, at, bl), ww in row:
            a = ease((t - at + 0.05) / 0.12)
            if a > 0:
                pop = 1 + 0.25 * (1 - ease((t - at) / 0.18)) if bl else 1.0
                ctx.save(); ctx.translate(x + ww / 2, y - size * 0.35); ctx.scale(pop, pop); ctx.translate(-(x + ww / 2), -(y - size * 0.35))
                if bl:
                    M.rrect(ctx, x, y - size * 0.86, ww, size * 1.12, 14)
                    ctx.set_source_rgba(*RED, 0.95 * a); ctx.fill()
                    ctx.move_to(x + 17, y); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(txt.upper())
                else:
                    ctx.move_to(x, y); ctx.text_path(txt.upper()); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                    ctx.set_line_width(size * 0.16); ctx.set_source_rgba(1, 1, 1, 0.10 * a); ctx.stroke()
                    ctx.move_to(x, y); ctx.set_source_rgba(*M.WHITE, a); ctx.show_text(txt.upper())
                ctx.restore()
                M.zone_check(ctx, x, y - size * 0.86, x + ww, y + size * 0.26, txt, a)
            x += ww + sp
        y += size * 1.22


def _grawlix(ctx, x, y, a, gt):
    """comic-book swearing: #@$%! in a spiky burst above Grandpa"""
    if a <= 0:
        return
    s = M.back(a)
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(-0.08 + 0.03 * math.sin(gt * 30))
    n = 14
    ctx.new_path()
    for i in range(n * 2):
        r = (120 if i % 2 == 0 else 84)
        ang = i * math.pi / n
        ctx.line_to(math.cos(ang) * r * 1.25, math.sin(ang) * r * 0.8)
    ctx.close_path()
    ctx.set_source_rgba(*RED, 0.92 * a); ctx.fill_preserve()
    ctx.set_line_width(5); ctx.set_source_rgba(1, 1, 1, a); ctx.stroke()
    ctx.select_font_face(M.DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(62)
    txt = "#@$%!"
    e = ctx.text_extents(txt)
    ctx.move_to(-e.x_advance / 2, 22); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(txt)
    ctx.restore()


def draw(ctx, scene, t, dur, style, gt):
    b0, bl = scene["beep_at"], scene["beep_len"]
    hit = clamp((t - b0) / 0.45)                       # 0 -> 1 after the bleep
    e = max(0.0, 1 - (t - b0) / 0.4) if t >= b0 else 0.0
    shake = (math.sin(gt * 63) * 18 * e, math.cos(gt * 57) * 12 * e)
    M.paint_bg(ctx, gt)
    z = 1.04 - 0.04 * ease(t / max(1.0, dur)) + 0.05 * e
    ctx.save(); ctx.translate(0, -M.LIFT); ctx.translate(W / 2 + shake[0], FLOOR - 340 + shake[1]); ctx.scale(z, z)
    ctx.translate(-W / 2, -(FLOOR - 340))
    M.spotlight(ctx, 400, 1.0, 60, 300)
    M.spotlight(ctx, 780, 0.7)
    M.floor_line(ctx, 1.0)
    talking = scene.get("voice_end", dur) > t > 0.2
    LEGEND.rocking_grandpa(ctx, 330, 1.28, 1.0, gt * (2.6 if t < b0 + 0.5 else 1.0), talk=talking)
    jump = math.sin(math.pi * clamp((t - b0) / 0.5)) * 70          # the kid jumps at the bleep, the phone drops
    ctx.save(); ctx.translate(0, -jump)
    LEGEND.sitting_child(ctx, 800, 1.15, 1.0, gt, phone=True, down=clamp((t - b0) / 0.6))
    ctx.restore()
    _grawlix(ctx, 470, FLOOR - 560, clamp((t - b0) / 0.18) * (1 - clamp((t - b0 - 1.1) / 0.3)), gt)
    ctx.restore()
    _text(ctx, scene, t, shake)
    # a short white flash on the bleep, like a TV censor cut
    if 0 <= t - b0 < 0.12:
        ctx.set_source_rgba(1, 1, 1, 0.18 * (1 - (t - b0) / 0.12)); ctx.paint()


def sfx_events(scene, dur, first=False, voiced=True):
    ev = [(0.0, "boom", 0.35)]
    if not voiced:               # silent render: the bleep comes from the effects track instead of the voice
        ev.append((scene["beep_at"], "bleep", 0.6))
    ev.append((scene["beep_at"] + 0.02, "pop", 0.3))
    return ev


# ---------------------------------------------------------------- the opener inside an anim film (owner 2026-12-14:
# all new videos are engine/anim films). Same lines, same rules; the shot is drawn with the film's own Grandpa.
def film_opener(spec):
    """{"op", "text", "beep_est", "shot"} for a 9:16 film, or None ("opener": false)."""
    op = spec.get("opener")
    if op is False or not ENABLED:
        return None
    if not isinstance(op, dict) or not op.get("word"):
        op = pick(spec, name=str(spec.get("title", "")))
    op = dict(op, word=mask(op["word"]))
    if not clean_parts(op):
        return None
    beep_est = len(op.get("pre", "").split()) * 0.3
    return {"op": op, "text": line_text(op), "beep_est": beep_est, "shot": film_opener_shot(op, beep_est)}


def film_opener_shot(op, beep_t):
    """Grandpa in the den with his cigar snaps the line; at the bleep the kid jumps, drops the phone, a #@$%! box
    pops and the camera punches in. Times are shot-relative to the line start (v0)."""
    B = lambda dt=0.0: "v0+%.2f" % max(0.0, beep_t + dt)
    w = op["word"]
    holds = op.get("kid", "phone")      # "kid": "ball" = the child already holds the story's object
    return {
        "name": "opener", "set": {"name": "den", "fire": True}, "narration": "", "mood": op.get("mood", "hot"), "sub_y": 1470,
        "voice_at": 0.2, "dur": 1.0, "pause": 0.25,
        "sub_gold": [w], "beats": True,
        "actors": [
            {"id": "gp", "kind": "old", "h": 540, "look": "grandpa", "props": {"r": "cigar"},
             "do": [{"t": -4, "do": "sit", "style": "boss", "seat": "chair"},
                    {"t": B(-0.05), "do": "gesture", "kind": "wave_off", "dur": 1.1}],
             "face": [[0, "cool"], [B(-0.1), "shout"], [B(0.6), "smirk"]]},
            {"id": "kid", "kind": "kid", "h": 300, "look": "kid", "x": 700, "f": -1, "props": {"r": holds},
             "face": [[0, "bored"], [B(0.02), "surprised"], [B(0.9), "scared"]],
             "do": [{"t": 0, "do": "sit", "style": "floor_phone" if holds == "phone" else "floor", "seat": [700, 1382]}],
             "neck_add": [[0, 0], [B(), 0], [B(0.12), -34, "back_out"], [B(0.7), -10]]},
        ],
        "camera": {"keys": [[0, [470, 1160], 1.25], [B(), [460, 1160], 1.3], [B(0.18), [470, 1145], 1.5, "expo_out"],
                            ["d", [470, 1140], 1.54]]},   # the kid stays whole in the frame
        "exposure": 0.92, "bloom": 0.45, "flare": 0.25,   # the floor lamp must not burn out the first picture
        "text": [{"t": B(0.02), "dur": 1.1, "box": "#@$%!", "gold": ["#@$%!"]}],
        "sfx": [[0.0, "boom", 0.35], [B(0.02), "pop", 0.4]],
    }


def film_bleeped_line(o, V, preset=None, cache=None):
    """24 kHz clip (before the film's voice chain): pre + BEEP + post. The word is never synthesised.
    Returns (clip, [(word, t0, t1)...] with the masked word, beep_t)."""
    import numpy as np
    op = o["op"]
    sr = V.KSR
    mood = op.get("mood", "hot")
    pre_t, post_t = op.get("pre", "").strip(), op.get("post", "").strip()
    pre = V.line(pre_t, preset, mood, cache=cache) if pre_t else np.zeros(0, np.float32)
    post = V.line(post_t, preset, mood, cache=cache, seed=1) if post_t else np.zeros(0, np.float32)
    n = len(op["word"].replace("*", "x").strip(".,!?'"))
    beep = 0.32 + 0.03 * min(n, 8)
    gap1 = np.zeros(int(0.03 * sr), np.float32) if len(pre) else np.zeros(0, np.float32)
    beep_t = (len(pre) + len(gap1)) / sr
    peak = float(max([np.abs(pre).max() if len(pre) else 0, np.abs(post).max() if len(post) else 0, 0.3]))
    tt = np.arange(int(beep * sr)) / sr
    tone = (np.sin(2 * np.pi * 1000 * tt) * np.clip(np.minimum(tt, beep - tt) / 0.008, 0, 1) * 0.5 * peak).astype(np.float32)
    gap2 = np.zeros(int(0.05 * sr), np.float32)
    clip = np.concatenate([pre, gap1, tone, gap2, post]).astype(np.float32)
    words = []
    pw = pre_t.split()
    for i, w_ in enumerate(pw):
        a = len(pre) / sr * i / len(pw); b = len(pre) / sr * (i + 1) / len(pw)
        words.append((w_, a, b))
    words.append((op["word"], beep_t, beep_t + beep))
    p0 = beep_t + beep + len(gap2) / sr
    qw = post_t.split()
    for i, w_ in enumerate(qw):
        a = p0 + len(post) / sr * i / len(qw); b = p0 + len(post) / sr * (i + 1) / len(qw)
        words.append((w_, a, b))
    o["beep_t"] = beep_t
    o["shot"] = film_opener_shot(op, beep_t)
    return clip, words, beep_t
