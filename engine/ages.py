"""AGES format (owner 2026-11-30, "make one like this" after a 2.5M-view short): the SAME shot repeated across the
years. Grandpa in his rocking chair, the grandchild on the floor next to him, a chapter title "AGE 6", "AGE 10" ...
In each beat one asks, the other answers in a speech bubble; the child grows, drifts to the phone and further away,
the room gets colder. Silence in one beat is the gut punch, then a small planning act brings them back.
Repetition with variation: the viewer predicts the next answer, and that builds the feeling. No narration needed.

Scene: {"type": "ages", "duration": 4.5, "chapter": "AGE 6", "chapter_sub": "FINN & GRANDPA", "age": 6,
        "talk": [{"who": "kid", "text": "GRANDPA, TELL ME AGAIN!", "at": 0.5},
                 {"who": "grandpa", "text": "COME SIT, KIDDO.", "at": 2.0}],
        "phone": false, "phone_down": false, "gap": 0, "tone": "warm" | "neutral" | "cool" | "cold",
        "caption": "*He stopped asking.*", "tag": "SUN: GRANDPA", "understand": false, "laugh": false}
"""
import math
import cairo
import tellroom as ROOM

W, H = 1080, 1920
TYPES = ("ages",)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def child_scale(age):
    return 0.74 + 0.38 * clamp((float(age) - 5) / 13.0)


def grade(ctx, mood, a=1.0):
    if mood == "warm":
        g = cairo.RadialGradient(560, 900, 50, 560, 900, 900)
        g.add_color_stop_rgba(0, 1, 0.8, 0.45, 0.16 * a); g.add_color_stop_rgba(1, 1, 0.6, 0.3, 0)
        ctx.set_source(g); ctx.paint()
        return
    k = {"cool": 0.55, "cold": 1.0}.get(mood, 0.0) * a
    if k <= 0:
        return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)          # colour drains out of the room
    ctx.set_source_rgba(0.5, 0.5, 0.5, 0.85 * k); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
    ctx.set_source_rgba(0.45, 0.58, 0.95, 0.9 * k); ctx.paint(); ctx.restore()
    ctx.set_source_rgba(0.01, 0.02, 0.06, 0.32 * k); ctx.paint()


def draw(ctx, scene, t, dur, style, gt, hp):
    """hp: helpers from grandpa_engine (bubble, rich_line, ease, accent)."""
    ease, bubble, rich_line = hp["ease"], hp["bubble"], hp["rich_line"]
    if getattr(style, "room_bg", None) is None:
        style.room_bg = ROOM.background()
    mood = scene.get("tone", "warm")
    talk_g = 0.0
    for b in scene.get("talk", []):
        if b.get("who") == "grandpa" and b.get("at", 0) < t < b.get("at", 0) + 1.3:
            talk_g = 0.5 + 0.5 * math.sin(gt * 12) * math.sin(gt * 3.3)
    ph = 1.0 if scene.get("phone") else 0.0
    if scene.get("phone_at") is not None:
        ph = ease((t - scene["phone_at"]) / 0.4)
    if scene.get("phone_down"):
        ph = 1 - ease((t - scene.get("down_at", 0.6)) / 0.5)
    und = ease((t - scene.get("understand_at", 1.0)) / 0.8) if scene.get("understand") else 0.0
    gap = float(scene.get("gap", 0))
    if "stage" in hp:          # owner 2026-11-30: same stage look as every other scene
        who = "child" if float(scene.get("age", 8)) < 12 else "teen"
        (gx, gy), (cx, cy) = hp["stage"](ctx, t, dur, style, gt, max(0.0, talk_g), 1.0 - ph, ph, "zoom_in", who, (750 if who == "child" else 820) + gap)
        hp["understand"](ctx, (cx, cy), gt, und)
        cy += 30
    else:
        z = 1.0 + 0.035 * ease(t / max(dur, 0.1))
        ctx.save(); ctx.translate(W / 2, 1200); ctx.scale(z, z); ctx.translate(-W / 2, -1200)
        ctx.set_source_surface(style.room_bg); ctx.paint()
        ghead = ROOM.grandpa_rocking(ctx, gt, max(0.0, talk_g))
        s = child_scale(scene.get("age", 8))
        ctx.save(); ctx.translate(ROOM.CX + gap, ROOM.FLOOR); ctx.scale(s, s); ctx.translate(-ROOM.CX, -ROOM.FLOOR)
        chead = ROOM.child_listening(ctx, gt, und, ph, bool(scene.get("phone_down")) and ph < 0.5)
        ctx.restore()
        ctx.restore()
        cx, cy = ROOM.CX + gap + (chead[0] - ROOM.CX) * s * z, 1200 + ((ROOM.FLOOR + (chead[1] - ROOM.FLOOR) * s) - 1200) * z
        gx, gy = W / 2 + (ghead[0] - W / 2) * z, 1200 + (ghead[1] - 1200) * z
    grade(ctx, mood)
    # chapter title on top
    a = 1.0 if scene.get("hook") else ease((t - 0.15) / 0.4)     # hook: the title is on frame 0
    top = cairo.LinearGradient(0, 0, 0, 560)
    top.add_color_stop_rgba(0, 0, 0, 0, 0.6); top.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(top); ctx.paint()
    if scene.get("chapter"):
        rich_line(ctx, scene["chapter"], W / 2, 250 + (1 - a) * 14, 104, (0.98, 0.95, 0.9), style.accent, a, spacing=0.08)
    if scene.get("chapter_sub"):
        rich_line(ctx, scene["chapter_sub"], W / 2, 335, 42, (1, 0.8, 0.45), style.accent, a * 0.9, spacing=0.2)
    # the green calendar tag over the child (the small plan that brings them back)
    if scene.get("tag"):
        ta = ease((t - scene.get("tag_at", 0.4)) / 0.35)
        if ta > 0:
            ctx.select_font_face(hp.get("font", "Inter Display Black"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(40); txt = scene["tag"]; tw = ctx.text_extents(txt).x_advance
            bx, by = cx - tw / 2 - 26, cy - 330 - (1 - ta) * 20
            ctx.set_source_rgba(0.2, 0.75, 0.42, 0.95 * ta); hp["rounded"](ctx, bx, by, tw + 52, 64, 32); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, ta); ctx.move_to(bx + 26, by + 45); ctx.show_text(txt)
    # speech bubbles: ask, then answer
    for b in scene.get("talk", [])[:2]:
        at = b.get("at", 0.4); until = b.get("until", dur - 0.25)
        u = (t - at) / 0.25
        if u <= 0 or t > until + 0.2:
            continue
        al = ease(u) * (1 - ease((t - until) / 0.2))
        pop = min(1.0, 1.08 * ease(u) if u < 1 else 1.0)
        hx, hy = (gx + 40, gy - 10) if b.get("who") == "grandpa" else (cx, cy + 40)
        if scene.get("hook") and at < 0.5 and t < at + 0.25:
            al, pop = 1.0, 1.0                                         # hook: first line already up on frame 0
        bubble(ctx, b["text"].upper(), hx, hy, al, pop)
    if scene.get("laugh"):
        la = ease((t - scene.get("laugh_at", 1.0)) / 0.3)
        if la > 0:
            bubble(ctx, "HA HA!", cx + 30, cy + 40, la, la)
            bubble(ctx, "HO HO!", gx + 40, gy - 10, la, la)
    if scene.get("caption"):
        ca = ease((t - scene.get("caption_at", 0.8)) / 0.6)
        if ca > 0:
            rich_line(ctx, scene["caption"], W / 2, 1640, 66, (0.98, 0.95, 0.9), style.accent, ca, spacing=0.04)
    # dip to black between the years
    if scene.get("dip", True):
        d = max(0.0 if scene.get("hook") else 1 - t / 0.3, (t - (dur - 0.3)) / 0.3)
        if d > 0:
            ctx.set_source_rgba(0, 0, 0, clamp(d)); ctx.paint()
