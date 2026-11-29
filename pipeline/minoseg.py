"""Quality rules for every story, so each video stops the scroll and is watched to the end.
Used by the scheduled Claude task (CLAUDE_FELADAT.md step 3) and logged by the daily run.

    python3 pipeline/minoseg.py forgatokonyvek/*.json     # prints the problems, exit 1 if any

The rules come from the viewer-panel review (tesztek/nezoi-panel.md):
1. HOOK (scene 1, the first 2 seconds): text is on screen from the very first frame, the hourglass is
   already visible (almost empty, red), the narration is a short shock/curiosity line, not a question yet.
2. The "What if..." question comes right after, as scene 2.
3. Fast: every scene short, 9-12 scenes, 30-45 s in total.
4. One TURNING POINT ("turn": true) in the second half: a small planning act (a calendar entry, blocked time,
   tomorrow planned in five minutes) changes everything, shown as a green tag over his head ("SUN: DAD").
   This is what the future time-planner/calendar app will offer, so the videos prepare the audience for it,
   without ever naming or selling an app.
5. One happy bright-day scene, and a final scene with big lines (the lesson).
"""
import json, re, sys

DAY = {"park_day", "beach_day", "garden_day", "living_day", "school_stage"}


def words(t):
    return len(re.findall(r"[A-Za-z0-9']+", t or ""))


def problems(v):
    out = []
    s = v.get("script", {})
    sc = s.get("scenes", [])
    if not 9 <= len(sc) <= 12:
        out.append(f"{len(sc)} scenes (want 9-12)")
    if not sc:
        return out + ["no scenes"]
    h = sc[0]
    ls = h.get("lines") or []
    if not ls or min(l.get("at", 0) for l in ls) > 0.05:
        out.append("hook: text must be on screen from the first frame (lines with at 0)")
    if len(ls) > 3 or any(len(l.get("text", "").replace("*", "")) > 22 for l in ls):
        out.append("hook: max 3 lines, max 22 characters each")
    if h.get("duration", 9) > 2.5:
        out.append("hook: duration max 2.5")
    if not any(a.get("glass") is not None or a.get("tag") or a.get("count") for a in h.get("actors", [])):
        out.append("hook: show the hourglass (actor glass) in the first scene")
    n0 = words(h.get("narration"))
    if not 4 <= n0 <= 10:
        out.append(f"hook: narration {n0} words (want 4-10)")
    if (h.get("narration") or "").strip().lower().startswith("what if"):
        out.append("hook: start with the shock/curiosity line, the 'What if' question goes in scene 2")
    if len(sc) > 1 and not (sc[1].get("narration") or "").lower().startswith("what if"):
        out.append("scene 2 should be the 'What if...' question")
    for i, x in enumerate(sc[1:], 2):
        nw = words(x.get("narration"))
        if nw > 14:
            out.append(f"scene {i}: narration {nw} words (max 14)")
    total = sum(words(x.get("narration")) for x in sc)
    if not 60 <= total <= 125:
        out.append(f"{total} narration words in total (want 60-125, about 30-45 s)")
    if not any(x.get("set") in DAY for x in sc):
        out.append("no bright day scene for the happy turn")
    turns = [x for x in sc if x.get("turn")]
    if len(turns) != 1:
        out.append(f"mark exactly one turning point scene with \"turn\": true (found {len(turns)})")
    else:
        t = turns[0]
        if sc.index(t) < len(sc) // 2 - 1:
            out.append("turning point comes too early (put it in the second half)")
        if not re.search(r"calendar|plan|schedul|block|wrote it|write it|put it", (t.get("narration") or "").lower()):
            out.append("turning point: the change must come from a small planning act (calendar, plan, blocked time)")
        if not any(a.get("tag") and a.get("tag_color") == "green" for a in t.get("actors", [])):
            out.append("turning point: show the calendar entry as a green actor tag, e.g. \"SUN: DAD\"")
    if not sc[-1].get("lines"):
        out.append("last scene: put the lesson in big lines")
    if not 4 <= len(v.get("hashtags", [])) <= 6:
        out.append("hashtags: 4-6")
    if len(v.get("title", "")) > 60:
        out.append("title max 60 characters")
    return out


if __name__ == "__main__":
    bad = 0
    for p in sys.argv[1:]:
        try:
            pr = problems(json.load(open(p, encoding="utf-8")))
        except Exception as e:
            pr = [f"unreadable: {e}"]
        if pr:
            bad += 1
            print(p)
            for x in pr:
                print("   -", x)
    print("minőség hibás:", bad)
    sys.exit(1 if bad else 0)
