"""Quality rules for every story (concept from 2026-11-29 14:01: grandpa tells how it was BACK THEN, when he had time
for his mother, Grandma, family and friends, against TODAY, when phones and work eat the time; ONE big, easy calculation
at the end that the viewer can feel)., so each video stops the scroll and is watched to the end.
Used by the scheduled Claude task (CLAUDE_FELADAT.md step 3) and logged by the daily run.

    python3 pipeline/minoseg.py forgatokonyvek/*.json     # prints the problems, exit 1 if any

The rules come from the viewer-panel review (tesztek/nezoi-panel.md):
1. HOOK (scene 1, the first 2 seconds): text is on screen from the very first frame, the hourglass is
   already visible (almost empty, red), the narration is a short shock/curiosity line, not a question yet.
2. TELLING (scene 2, "type": "tell", "part": "open"): the all-black grandpa rocks in his rocking chair and tells his
   grandchild, who sits on the floor in front of him (e.g. "Grandpa Mark told his grandson what his phone almost cost
   him."). A thought cloud rises from his head and grows into the story. Needs only narration (6-12 words) + duration 3.
   LAST scene ("type": "tell", "part": "end"): back with grandpa and the grandchild; the grandchild UNDERSTANDS and
   draws the lesson, which is about planning time for what matters ("His grandson understood: plan time to play.
   They won't ask forever."), with the lesson in 2 big lines. This is what the future app helps with (never name it).
3. The "What if..." question comes right after, as scene 3 (the first scene inside the cloud).
4. Fast: every scene short, 11-14 scenes, 30-55 s in total.
5. One TURNING POINT ("turn": true) in the second half: a small planning act (a calendar entry, blocked time,
   tomorrow planned in five minutes) changes everything, shown as a green tag over his head ("SUN: DAD").
   This is what the future time-planner/calendar app will offer, so the videos prepare the audience for it,
   without ever naming or selling an app.
6. One happy bright-day scene, and a final scene with big lines (the lesson).
"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ismetles, nezoi, vegignezes, fejlodes, tortenetiro, helyszin, csapat, kivancsisag, ytcsapat

# owner 2026-11-30 (anti-repetition): these beats stay, but each may be worded many ways; never the same sentence
BACK = r"back then|when he was young|young days|long ago|in his day|years ago|at (his|her|your) age|before phones|when i was|old days|as a boy|as a young man|in (19|the )\d\d|once upon"
YOUTH = BACK + r"|when grandpa was young|grandpa was (twenty|thirty|young|a boy)|young grandpa"
WHATIF = r"(what if|imagine|picture|suppose|now imagine|but what if|here's the thing|now think)"
GOTIT = r"understood|understands|got it|realized|realised|looked up|put (the|his|her) phone down|nodded|smiled|knew|learned|decided"

DAY = {"park_day", "beach_day", "garden_day", "living_day", "school_stage", "campfire_night", "lake_day", "mountain_day", "playground_day", "cafe_evening",
       # owner 2026-11-29 23:26: every video somewhere else -> many more warm BACK THEN places
       "winter_snow", "fairground_night", "train_station", "harbour_sunset", "forest_trail", "farm_day", "rooftop_night",
       "stadium_night", "roadside_sunset", "market_day", "wedding_garden", "orchard_autumn", "birthday_party", "library_day",
       "classroom_day", "workshop_evening", "dinner_table"}
ACTIVE = {"walk_in", "walk_out", "run", "jump", "dance", "laugh", "cheer", "throw", "catch", "look_up", "sit_desk",
          "wave", "clap", "hug", "point", "read", "fish", "guitar", "kite", "dig", "cook", "paint", "sit_ground",
          "blow_candles", "skate", "bike"}
SUNNY = {"park_day", "beach_day", "garden_day", "living_day", "farm_day", "orchard_autumn", "wedding_garden", "market_day",
         "harbour_sunset", "forest_trail", "winter_snow", "playground_day", "lake_day", "mountain_day", "roadside_sunset",
         "birthday_party", "classroom_day", "library_day"}
OLD_PLACES = {"park_day", "garden_day", "living_day", "beach_day", "kitchen_morning", "living_evening"}   # used to death
OLD_ACTS = {"laugh", "jump", "cheer", "run", "dance", "throw", "catch", "walk_in", "walk_out", "stand", "stand_cane"}


def then_signature(v):
    sc = v.get("script", {}).get("scenes", [])
    return {x.get("set") for x in sc if x.get("type") == "cine" and x.get("era") == "then"}


def variety_problems(v, others):
    """owner 2026-11-29 23:26: "every video: different events, different places" """
    sc = v.get("script", {}).get("scenes", [])
    then = [x for x in sc if x.get("type") == "cine" and x.get("era") == "then"]
    if len(then) < 3:
        return []
    out = []
    sets = [x.get("set") for x in then]
    if len(set(sets)) < len(sets):
        out.append("variety: every BACK THEN scene in its own place (a set is used twice)")
    if sum(1 for s in set(sets) if s not in OLD_PLACES) < 2:
        out.append("variety: use at least 2 of the newer places (winter_snow, harbour_sunset, forest_trail, farm_day, market_day, "
                   "orchard_autumn, wedding_garden, fairground_night, train_station, library_day, birthday_party, ...)")
    acts = {a.get("action") for x in sc if x.get("type") == "cine" for a in x.get("actors", [])}
    if len(acts) < 5 or len(acts - OLD_ACTS - {"sit_phone", "sit_desk", "sit_armchair", "look_up"}) < 2:
        out.append("variety: at least 5 different actions, 2+ of them real activities (cook, dig, fish, read, guitar, kite, "
                   "paint, hug, wave, clap, bike, skate, blow_candles, sit_ground)")
    mine = then_signature(v)
    for o in others:
        if o is v or o.get("title") == v.get("title"):
            continue
        same = mine & then_signature(o)
        if len(same) >= 4:
            out.append(f"variety: shares {len(same)} BACK THEN places with \"{o.get('title')}\" ({', '.join(sorted(same))}): pick other places")
            break
    return out


def words(t):
    return len(re.findall(r"[A-Za-z0-9']+", t or ""))


def num(txt):
    m = re.search(r"[\d,.]+", str(txt).replace(",", ""))
    return float(m.group(0)) if m else None


def compare_problems(v):
    """10-15 s comparison video without narrator (user 2026-11-29 16:03): the same people, two choices side by side
    (top: phone / work wins, bottom: phone down, time together), hours together counting up, then the yearly result."""
    out = []
    s = v.get("script", {}); sc = s.get("scenes", [])
    if len(sc) != 3 or [x.get("type") for x in sc] != ["cine", "split", "result"]:
        return ["compare: scenes must be exactly [cine hook, split, result]"]
    total = sum(float(x.get("duration", 0)) for x in sc)
    if not 10 <= total <= 15:
        out.append(f"compare: {total:.1f} s (want 10-15)")
    if s.get("end_card", True):
        out.append('compare: set "end_card": false (the result card carries the slogan)')
    h = sc[0]
    ls = h.get("lines") or []
    if not h.get("hook") or not ls or min(l.get("at", 0) for l in ls) > 0.05 or len(ls) > 2:
        out.append("compare hook: \"hook\": true with 1-2 big lines at 0.0")
    if any(len(l.get("text", "").replace("*", "")) > 22 for l in ls):
        out.append("compare hook: max 22 characters per line")
    for x in sc:
        if x.get("narration"):
            out.append("compare: no narration (music only, the picture tells it)")
            break
    sp = sc[1]
    for half in ("top", "bottom"):
        hh = sp.get(half) or {}
        ms = hh.get("moments") or []
        if not 2 <= len(ms) <= 4:
            out.append(f"compare {half}: 2-4 moments")
        if "count" not in hh:
            out.append(f"compare {half}: count [0, hours per day]")
        if half == "bottom":
            for m in ms:
                if m.get("era") != "then" or not any(a.get("action") in ACTIVE for a in m.get("actors", [])):
                    out.append("compare bottom: every moment is bright (era then) and moving (play, laugh, dance...)")
                    break
        else:
            if any(m.get("era") != "today" for m in ms):
                out.append("compare top: every moment is era today (dark)")
    rows = sc[2].get("rows") or []
    if len(rows) != 2:
        out.append("compare result: exactly 2 rows (top, bottom)")
    else:
        days = sc[2].get("days", 365)
        for row, half in zip(rows, ("top", "bottom")):
            c = (sp.get(half) or {}).get("count", [0, 0])[1]
            want = round(c * days); got = num(row[1])
            if got is None or abs(got - want) > max(1, want * 0.01):
                out.append(f"compare result: {row[1]} should be {want:,} ({c} h a day x {days})")
    if words(v.get("caption", "")) < 4: out.append("caption missing")
    if not 4 <= len(v.get("hashtags", [])) <= 6: out.append("4-6 hashtags")
    if len(v.get("title", "")) > 60: out.append("title max 60 characters")
    return out


def allegory_problems(v):
    """~30 s allegory without narrator (user 2026-11-29 17:48 references): labelled traits race to what matters,
    one by one they stop for a distraction, only the glowing hero (PLAN / STARTED EARLY) reaches the reward."""
    out = []
    s = v.get("script", {}); sc = s.get("scenes", [])
    if s.get("format") != "allegory": out.append("allegory: script format must be allegory")
    if s.get("end_card", True): out.append("allegory: end_card must be false (slogan is in the goal scene)")
    race = s.get("race") or {}
    rs = race.get("runners", [])
    if not 3 <= len(rs) <= 4: out.append("allegory: 3-4 runners")
    if sum(1 for r in rs if r.get("hero")) != 1: out.append("allegory: exactly one hero")
    if not sc or sc[0].get("type") != "race" or not sc[0].get("title"): out.append("allegory: first scene is a race with a title hook")
    if not sc or sc[-1].get("type") != "goal" or not sc[-1].get("slogan"): out.append("allegory: last scene is the goal with the slogan")
    if not any(x.get("type") == "race" and x.get("tapes") for x in sc): out.append("allegory: needs a race scene with doubt tapes")
    if any(x.get("narration") for x in sc): out.append("allegory: no narration")
    tot = sum(float(x.get("duration", 4)) for x in sc)
    if not 24 <= tot <= 40: out.append(f"allegory: {tot:.1f} s (want 24-40)")
    ps = [x["p"] for x in sc if x.get("type") == "race"]
    if any(b[0] < a[1] - 1e-6 for a, b in zip(ps, ps[1:])): out.append("allegory: race progress must only go forward")
    if not 4 <= len(v.get("hashtags", [])) <= 6: out.append("allegory: 4-6 hashtags")
    if len(v.get("title", "")) > 60: out.append("allegory: title max 60")
    if not v.get("caption"): out.append("allegory: caption missing")
    return out


def metaphor_problems(v):
    """~25-35 s metaphor video without narrator (owner 2026-11-29 21:56): one spectacular visual metaphor (jars,
    snowball, towers, buckets, calendar, lanterns, marbles), live numbers, and the DIFFERENCE shown huge."""
    out = []
    s = v.get("script", {}); sc = s.get("scenes", []); m = s.get("metaphor") or {}
    its = m.get("items", [])
    if s.get("format") != "metaphor": out.append("metaphor: script format must be metaphor")
    if s.get("end_card", True): out.append("metaphor: end_card false (the m_end scene has the slogan)")
    if not sc or sc[0].get("type") != "m_world" or not sc[0].get("title"): out.append("metaphor: first scene is m_world with a title hook")
    if not sc or sc[-1].get("type") != "m_end" or not sc[-1].get("punch"): out.append("metaphor: last scene is m_end with punch lines")
    if len(its) >= 2:
        if sum(1 for i in its if i.get("hero")) != 1: out.append("metaphor: exactly one hero item")
        if not any(x.get("type") == "m_diff" for x in sc) and m.get("kind") != "lanterns":
            out.append("metaphor: show the difference with an m_diff scene")
    if any(x.get("narration") for x in sc): out.append("metaphor: no narration")
    tot = sum(float(x.get("duration", 4)) for x in sc)
    if not 20 <= tot <= 40: out.append(f"metaphor: {tot:.1f} s (want 20-40)")
    if any(i.get("curve") == "compound" for i in its):
        n = str(m.get("note", "")).upper()
        if "%" not in n or "EXAMPLE" not in n: out.append("metaphor money: note must give the example rate (EXAMPLE: 7% A YEAR, NOT PROMISED)")
        if not any(i.get("hero") and i.get("curve") == "compound" for i in its): out.append("metaphor money: the investor is the hero (we recommend investing)")
    if re.search(r"guarantee", json.dumps(v).lower()): out.append("never promise or guarantee returns")
    if not 4 <= len(v.get("hashtags", [])) <= 6: out.append("metaphor: 4-6 hashtags")
    if len(v.get("title", "")) > 60: out.append("metaphor: title max 60")
    if not v.get("caption"): out.append("metaphor: caption missing")
    return out


def summary_problems(v):
    """10-16 s summary video without narrator (user 2026-11-29 20:30): one simple fact in big words over 2-3 moving
    pictures, then one result card with the number and the slogan."""
    out = []
    s = v.get("script", {}); sc = s.get("scenes", [])
    if not 3 <= len(sc) <= 4 or sc[0].get("type") != "cine" or sc[-1].get("type") != "result" or any(x.get("type") != "cine" for x in sc[:-1]):
        return ["summary: scenes must be [cine hook, 1-2 cine beats, result]"]
    tot = sum(float(x.get("duration", 0)) for x in sc)
    if not 10 <= tot <= 16: out.append(f"summary: {tot:.1f} s (want 10-16)")
    if s.get("end_card", True): out.append('summary: set "end_card": false (the result card carries the slogan)')
    h = sc[0]; ls = h.get("lines") or []
    if not h.get("hook") or not ls or min(l.get("at", 0) for l in ls) > 0.05: out.append("summary hook: \"hook\": true with big lines at 0.0")
    for x in sc[:-1]:
        ls = x.get("lines") or []
        if not 1 <= len(ls) <= 2 or any(len(l.get("text", "").replace("*", "")) > 22 for l in ls):
            out.append("summary: every picture carries 1-2 big lines, max 22 characters"); break
    if any(x.get("narration") for x in sc): out.append("summary: no narration (music only)")
    if not any(x.get("era") == "then" and any(a.get("action") in ACTIVE for a in x.get("actors", [])) for x in sc):
        out.append("summary: one bright, moving picture (era then) of the good choice")
    rows = sc[-1].get("rows") or []
    if not 1 <= len(rows) <= 2: out.append("summary result: 1-2 rows")
    if not sc[-1].get("note"): out.append("summary result: note with the simple math (e.g. 365 H = 15.2 DAYS)")
    if re.search(r"guarantee", json.dumps(v).lower()): out.append("never promise or guarantee returns")
    if words(v.get("caption", "")) < 4: out.append("caption missing")
    if not 4 <= len(v.get("hashtags", [])) <= 6: out.append("4-6 hashtags")
    if len(v.get("title", "")) > 60: out.append("title max 60 characters")
    return out


def mono_problems(v):
    """MONO comparison videos (owner 2026-11-30 20:13): black stage, white line art, the same type in every video."""
    s = v.get("script", v); sc = s.get("scenes", []); out = []
    story = any(x.get("narration") for x in sc)          # MONO story: Grandpa narrates (owner 2026-11-30 21:41)
    lo, hi = (8, 14) if story else (4, 8)
    if not lo <= len(sc) <= hi: out.append(f"mono: {len(sc)} scenes (want {lo}-{hi})")
    if any(x.get("type") != "mono" for x in sc): out.append("mono: every scene is {\"type\": \"mono\"}")
    if sc and not (sc[0].get("hook") and sc[0].get("title")): out.append("mono: scene 1 is the hook (\"hook\": true + 2-line title)")
    if not any(f.get("who") == "grandpa" for f in (sc[-1].get("figures", []) if sc else [])):
        out.append("mono: the last scene shows Grandpa (figure who grandpa) with his line as title + the slogan")
    if sc and not sc[-1].get("slogan"): out.append("mono: last scene needs the slogan")
    if not any(x.get("counters") or x.get("chart") for x in sc): out.append("mono: show the difference as big numbers (counters or chart)")
    if not any(x.get("grid") or "plan" in json.dumps(x).lower() or "calendar" in json.dumps(x).lower() for x in sc):
        out.append("mono: the difference comes from a plan (a week grid or a planning caption)")
    total = sum(x.get("duration", 4) for x in sc)
    if not 16 <= total <= (55 if story else 36): out.append(f"mono: {total:.0f} s (want 16-{55 if story else 36})")
    # owner 2026-11-30 22:22: many locations, every sentence acted out, lots of action (sounds are automatic)
    places = {x.get("place") for x in sc if x.get("place")}
    if len(places) < 3: out.append("mono: use at least 3 different \"place\" values (kitchen, office, park, living, street, bedroom, cafe, bank, playground, beach)")
    if any(not x.get("place") for x in sc if not x.get("chart")): out.append("mono: every scene (except a chart scene) needs a \"place\"")
    moving = lambda x: x.get("fx") or any(("from" in f and "to" in f) or f.get("act") in ("run", "jump", "wave", "work", "cheer", "walk", "phone")
                                         for f in x.get("figures", []))
    still = sum(1 for x in sc if not moving(x) and not x.get("chart") and not x.get("grid") and not x.get("counters"))
    if still > 1: out.append(f"mono: {still} scenes where nothing moves: give each one action (figures walking/running in with from/to, act run/jump/wave/work, or an fx: rain, fly, float, stack, drain, burst, clock, kite)")
    out += race_problems(sc, story)
    return out


def _leader(items, key, win):
    vals = [it.get(key, it.get("to", 0)) for it in items]
    if len(set(vals)) < 2:
        return None
    return vals.index((min if win == "low" else max)(vals))


def race_problems(sc, story=False):
    """Owner refs 2026-12-02 (6 viral shorts): the number is on frame 0 and spins; comparisons are a RACE with a
    running scoreboard whose lead changes at least once, and a time counter (YEAR / MONTH / AGE) that keeps ticking.
    Our viewer data: comparisons lost people right before the one big number at the end -> keep numbers moving all along."""
    out = []
    if not sc:
        return out
    h = sc[0]
    num0 = any(c.get("at", 0.3) <= 0.1 for c in h.get("counters", [])) or (h.get("score") and h["score"].get("at", 0.2) <= 0.1) \
        or any(ch.isdigit() for ln in h.get("title", []) for ch in ln) or h.get("stamp")
    if not num0: out.append("hook: a specific NUMBER on frame 0 (counter at 0.0 with \"roll\": true, or a digit in the title)")
    if story:
        return out
    sco = [x["score"] for x in sc if x.get("score")]
    if len(sco) < 3: out.append("race: a running \"score\" (2 items under the two figures) in at least 3 scenes")
    elif _leader(sco[0]["items"], "to", sco[0].get("win")) == _leader(sco[-1]["items"], "to", sco[-1].get("win")):
        out.append("race: the lead must CHANGE at least once (the wrong choice leads first, the planner wins in the end)")
    if sum(1 for x in sc if x.get("tick")) < 2: out.append("race: a \"tick\" time counter (YEAR / MONTH / KID'S AGE) in 2+ scenes")
    return out


def ages_problems(v):
    """AGES format (owner 2026-11-30): the same shot across the years, Grandpa asks / the grandchild answers,
    the room gets colder, one silent beat, then a small plan brings them back."""
    out = []
    s = v.get("script", {}); sc = s.get("scenes", [])
    ag = [x for x in sc if x.get("type") == "ages"]
    if not 5 <= len(ag) <= 9: out.append("ages: 5-9 ages scenes (one per year)")
    if not sc or not sc[0].get("hook"): out.append('ages: first scene "hook": true (chapter + first bubble on frame 0)')
    nums = [x.get("age") for x in ag if isinstance(x.get("age"), (int, float))]
    if nums != sorted(nums): out.append("ages: the ages must go up")
    if not any(not x.get("talk") and x.get("caption") for x in ag): out.append("ages: one silent beat (no bubbles, only a caption)")
    if not any(x.get("tag") for x in ag): out.append('ages: the turn = a green calendar "tag" on the grandchild (e.g. "SUN: GRANDPA")')
    if not ({x.get("tone") for x in ag} >= {"warm", "cold"}): out.append('ages: "tone" goes from "warm" to "cold" and back to "warm"')
    if ag and ag[-1].get("tone") != "warm": out.append("ages: happy, warm ending")
    for x in ag:
        for b in x.get("talk", []):
            if len(b.get("text", "")) > 28: out.append(f"ages: bubble max 28 chars: {b.get('text')}")
    if s.get("host", True): out.append('ages: "host": false (Grandpa is already in every shot)')
    if not 4 <= len(v.get("hashtags", [])) <= 6: out.append("hashtags: 4-6")
    if len(v.get("title", "")) > 60: out.append("title max 60 characters")
    return out


def legend_problems(v):
    """LEGEND format (owner 2026-12-01): Grandpa tells a TRUE story of a remarkable person, fast like the reference
    short (a new picture every 2-4 s, kinetic words on top). Facts must be checkable: sources + fact list in the item."""
    s = v.get("script", v); sc = s.get("scenes", []); out = []
    if not 10 <= len(sc) <= 20: out.append(f"legend: {len(sc)} scenes (want 10-20: a new picture every 2-4 s; viewer data 2026-12-03: 30-40 s keeps more people)")
    if any(x.get("type") != "legend" for x in sc): out.append('legend: every scene is {"type": "legend"}')
    if sc and not sc[0].get("hook"): out.append("legend: scene 1 is the hook (the most surprising true fact first)")
    for i, x in enumerate(sc):
        if not x.get("narration"): out.append(f"legend: scene {i + 1} needs narration (the voice drives the kinetic words)")
        if not 2.0 <= float(x.get("duration", 3)) <= 4.8: out.append(f"legend: scene {i + 1} duration 2-4.8 s")
        if not x.get("hl"): out.append(f"legend: scene {i + 1} needs hl (1-3 key words drawn in the accent colour)")
        if not (x.get("figures") or x.get("things") or x.get("name") or x.get("year") or x.get("route") or x.get("stack") or x.get("counters")):
            out.append(f"legend: scene {i + 1} shows nothing: every sentence gets a picture")
    g = lambda x: any(f.get("who") in ("grandpa", "grandpa_chair") for f in x.get("figures", []))
    if not any(g(x) for x in sc[1:3]): out.append("legend: Grandpa (grandpa_chair + child) opens the story in scene 2 or 3")
    if sc and not g(sc[-1]): out.append("legend: the last scene shows Grandpa with the lesson + slogan")
    if sc and not sc[-1].get("slogan"): out.append("legend: last scene needs the slogan")
    if not any(x.get("name") for x in sc): out.append('legend: one scene shows the person\'s "name" plate')
    if not any(f.get("who") == "hero" for x in sc for f in x.get("figures", [])): out.append('legend: the real person is drawn as {"who": "hero"} (faceless, never a likeness)')
    total = sum(float(x.get("duration", 3)) for x in sc)
    if not 30 <= total <= 60: out.append(f"legend: {total:.0f} s (want 30-60)")
    if len(v.get("sources", [])) < 2: out.append("legend: at least 2 reliable sources (URLs) in the item's \"sources\"")
    if not v.get("facts"): out.append('legend: list the checked facts the script uses in "facts"')
    if not v.get("person"): out.append('legend: "person": "Full Name (birth-death)"')
    if '"prefix": "$"' in json.dumps(sc[-1:] if sc else []) and not (sc and sc[-1].get("note")):
        out.append('legend: a money example needs a note like "EXAMPLE: 7% A YEAR. NOT PROMISED. NOT ADVICE."')
    if not 4 <= len(v.get("hashtags", [])) <= 6: out.append("hashtags: 4-6")
    if len(v.get("title", "")) > 60: out.append("title max 60 characters")
    return out


def house_problems(v):
    """HOUSE format (owner 2026-12-02, @moneyinmono study): one set, two cut-open houses, the years tick, the
    difference piles up in plain sight, the lead flips, Grandpa comments from his rocking chair.
    2026-12-09 (owner: "much more attention-grabbing: very SAD for time, very SPECTACULAR for money"): two short shapes
    on top of the classic one - HEAP (money: a `clock` runs DAY 1 -> YEAR 10 and the wasted thing piles up until it
    buries him, the other side's cash stacks up) and LOSS (time: a countdown of visits/Sundays left, the loved one
    (`elder`) fades out, the room goes grey). Both are 15-30 s, 4-9 scenes."""
    s = v.get("script", {}); sc = s.get("scenes", []); out = []
    side = lambda x: [x.get(k) or {} for k in ("left", "right")]
    heap = any("heap" in d for x in sc for d in side(x))
    loss = any(d.get("elder") is False for x in sc for d in side(x))
    short = heap or loss or any(x.get("clock") for x in sc)
    if any(x.get("type") != "house" for x in sc): out.append('house: every scene is {"type": "house"}')
    lo, hi = (4, 9) if short else (7, 14)
    if not lo <= len(sc) <= hi: out.append(f"house: {len(sc)} scenes (want {lo}-{hi})")
    total = sum(float(x.get("duration", 4)) for x in sc)
    tlo, thi = (15, 30) if short else (30, 60)
    if not tlo <= total <= thi: out.append(f"house: {total:.0f} s (want {tlo}-{thi})")
    if sc and not (sc[0].get("hook") and sc[0].get("title") and sc[0].get("labels")): out.append("house: scene 1 = hook with title + labels")
    if sc and not any((sc[0].get(k) or {}).get("num", {}).get("to") for k in ("left", "right")): out.append("house: the hook shows a number (num) on frame 0")
    years = [x["year"] for x in sc if x.get("year") is not None]
    clocks = [c for x in sc for c in (x.get("clock") or [])]
    if len(set(years)) < 4 and len(set(clocks)) < 6: out.append("house: the time must move (4+ different years, or 6+ clock steps)")
    leads = [x.get("lead", "") for x in sc]
    if not loss and not any(a and b and a != b for a, b in zip(leads, leads[1:])) and not ("" in leads[:3] and any(leads[3:])):
        out.append("house: the lead must change (or appear) halfway, it is a race not a reveal")
    if sum(1 for x in sc if x.get("say")) < len(sc) - 1: out.append("house: Grandpa says something in (almost) every scene")
    if sc and not (sc[-1].get("punch") and sc[-1].get("slogan")): out.append("house: last scene = punch (white line + *gold line*) + slogan")
    seen = {"jar", "pile", "tree", "debt", "boxes", "frames", "roof", "kid", "fx", "heap", "cash", "elder", "gray", "rain"}
    changes = sum(1 for x in sc[:-1] for d in side(x) if set(d) & seen) + 2
    if changes < len(sc): out.append("house: something must visibly change in the houses in nearly every scene")
    money = '"prefix": "$"' in __import__("json").dumps(s)
    if money and not any("NOT PROMISED" in str(x.get("note", "")).upper() for x in sc):
        out.append('house: a money example needs a note like "EXAMPLE: 7% A YEAR. NOT PROMISED. NOT ADVICE."')
    if money and short and not heap:
        out.append("house: a short money house needs the HEAP (owner 2026-12-09: money = very spectacular)")
    return out


def quad_problems(v):
    """QUAD format (owner 2026-12-09, from a 1.2M-view money race): four people, same pay, four jars in a 2x2 grid,
    a clock runs, events hit them (stamps), the early leader is NOT the winner, the camera zooms into the winner."""
    s = v.get("script", {}); sc = s.get("scenes", []); out = []
    if any(x.get("type") != "quad" for x in sc): out.append('quad: every scene is {"type": "quad"}')
    if not 5 <= len(sc) <= 9: out.append(f"quad: {len(sc)} scenes (want 5-9)")
    total = sum(float(x.get("duration", 3)) for x in sc)
    if not 18 <= total <= 30: out.append(f"quad: {total:.0f} s (want 18-30)")
    h = sc[0] if sc else {}
    if not (h.get("hook") and h.get("title") and len([p for p in h.get("panels", []) if p.get("label")]) == 4):
        out.append("quad: scene 1 = hook with a title (question) and 4 labelled panels")
    if sum(len(x.get("clock") or []) for x in sc) < 6: out.append("quad: the clock must move (6+ steps)")
    if sum(1 for x in sc for p in x.get("panels", []) if p.get("stamp")) < 2: out.append("quad: 2+ stamps (events that hit them)")
    lead = []
    for x in sc:
        nums = [p.get("num") for p in x.get("panels", [])]
        if len(nums) == 4 and all(n is not None for n in nums):
            lead.append(max(range(4), key=lambda i: nums[i]))
    if len(set(lead)) < 2: out.append("quad: the lead must change (the early leader loses)")
    if not any(x.get("zoom") and x.get("winner") is not None for x in sc): out.append("quad: one scene zooms into the winner (winner + zoom)")
    if sc and not (sc[-1].get("punch") and sc[-1].get("slogan")): out.append("quad: last scene = punch + slogan")
    if '"prefix": "$"' in __import__("json").dumps(s) and not any("NOT PROMISED" in str(x.get("note", "")).upper() for x in sc):
        out.append('quad: a money example needs a note like "EXAMPLE: 7% A YEAR. NOT PROMISED. NOT ADVICE."')
    return out


def escape_problems(v):
    """ESCAPE format (owner 2026-12-09 references: life conveyor belt, hamster wheels + stairs, minimal glowing UI
    essays): the wheel -> the people who say stay -> later/now -> the climb with failures -> the payoff."""
    s = v.get("script", {}); sc = s.get("scenes", []); out = []
    if any(x.get("type") != "escape" for x in sc): out.append('escape: every scene is {"type": "escape"}')
    if not 6 <= len(sc) <= 11: out.append(f"escape: {len(sc)} scenes (want 6-11)")
    total = sum(float(x.get("duration", 3)) for x in sc)
    if not 22 <= total <= 36: out.append(f"escape: {total:.0f} s (want 22-36)")
    shots = {x.get("shot", "wheel") for x in sc}
    if len(shots) < 4: out.append("escape: use 4+ different shots (wheel, crowd, choice, climb, calendar, chart, top)")
    if sc and not (sc[0].get("hook") and sc[0].get("title")): out.append("escape: scene 1 = hook with a title")
    if sum(1 for x in sc[1:] if x.get("line")) < len(sc) - 3: out.append("escape: (almost) every scene has a word-by-word `line` (the narration)")
    if sum(1 for x in sc if x.get("say")) < len(sc) - 1: out.append("escape: Grandpa says something in (almost) every scene")
    if sc and not (sc[-1].get("punch") and sc[-1].get("slogan")): out.append("escape: last scene = punch + slogan")
    if any(x.get("chart") for x in sc) and not any("NOT PROMISED" in str(x.get("note", "")).upper() for x in sc):
        out.append('escape: a money chart needs a note like "EXAMPLE: 8% A YEAR. NOT PROMISED. NOT ADVICE."')
    import re as _re
    for x in sc:
        for k in ("say", "line", "narration"):
            if _re.search(r"\b(shit|damn|fuck\w*|bitch|hell)\b", x.get(k, "") or "", _re.I):
                out.append(f"escape: swear words only masked (sh*t, d*mn, h*ll) and only in `say`, never voiced ({k})")
    if _re.search(r"[a-z]\*[a-z]", (v.get("title", "") + " " + v.get("caption", "")), _re.I):
        out.append("escape: no swearing in the title or caption (YouTube limits ads)")
    return out


def drama_problems(v):
    """DRAMA format (owner 2026-12-01, from a reference short): a silent mini-drama in speech bubbles that is
    Grandpa's own memory. Rocking chair opens and closes it; young Grandpa (flat cap) acts in the flashback; time chips
    jump; one turn, one sum, a two-line lesson (white + *gold*), happy ending."""
    s = v.get("script", v); sc = s.get("scenes", []); out = []
    whos = lambda x: [f.get("who") for f in x.get("figures", [])]
    if not 9 <= len(sc) <= 15: out.append(f"drama: {len(sc)} scenes (want 9-15)")
    if any(x.get("type") != "drama" for x in sc): out.append('drama: every scene is {"type": "drama"}')
    if sc and not (sc[0].get("hook") and sc[0].get("title")): out.append("drama: scene 1 is the hook: \"hook\": true + a short title line from frame 0")
    if sc and "grandpa_chair" not in whos(sc[0]) + (whos(sc[1]) if len(sc) > 1 else []): out.append("drama: Grandpa (grandpa_chair + child) opens the story in scene 1 or 2")
    if sc and "grandpa_chair" not in whos(sc[-1]): out.append("drama: the last scene is Grandpa + grandchild with the lesson")
    if not any("young" in whos(x) for x in sc): out.append('drama: the flashback shows young Grandpa {"who": "young"} (flat cap)')
    nb = sum(len(x.get("bubbles", [])) for x in sc)
    if nb < 6: out.append(f"drama: {nb} bubbles (want 6+: the dialogue tells the story)")
    if sum(1 for x in sc if x.get("time")) < 2: out.append("drama: at least 2 time chips (day/year + clock) so the time jumps are felt")
    if not any(x.get("warm") for x in sc): out.append("drama: one warm scene (\"warm\": true) = the happy turn")
    if sum(1 for x in sc if x.get("calc")) != 1: out.append("drama: exactly ONE calc (the one big felt sum) near the end")
    last = sc[-1] if sc else {}
    if len(last.get("title", [])) != 2 or "*" not in "".join(last.get("title", [])): out.append("drama: last scene title = 2-line lesson, second part in *gold*")
    if not last.get("slogan"): out.append("drama: last scene needs the slogan")
    for i, x in enumerate(sc):
        if x.get("narration"): out.append(f"drama: scene {i + 1} has narration (silent format: bubbles only)")
        if not 2.6 <= float(x.get("duration", 3)) <= 5.6: out.append(f"drama: scene {i + 1} duration 2.6-5.6 s")
        for b in x.get("bubbles", []):
            need = b.get("at", 0.3) + len(b.get("text", "")) / 26 + 1.2
            if need > float(x.get("duration", 3)) + 0.05: out.append(f"drama: scene {i + 1} bubble has no time to be read: {b.get('text')}")
    total = sum(float(x.get("duration", 3)) for x in sc)
    if not 30 <= total <= 55: out.append(f"drama: {total:.0f} s (want 30-55)")
    if not v.get("famous"): out.append('drama: "famous": the very well-known story or person it is built on (owner 2026-12-02)')
    if v.get("person") or any(f.get("who") == "hero" for x in sc for f in x.get("figures", [])):
        if len(v.get("sources", [])) < 2: out.append("drama: a real person needs at least 2 reliable sources (URLs) in \"sources\"")
        if not v.get("facts"): out.append('drama: a real person needs the checked facts in "facts"')
        if not v.get("person"): out.append('drama: "person": "Full Name" for a real person')
    if not 4 <= len(v.get("hashtags", [])) <= 6: out.append("hashtags: 4-6")
    return out


def pulse_problems(v):
    """PULSE format (owner 2026-12-02): no narrator, a beat-cut black & white montage on our own "vault" track."""
    s = v.get("script", {}); sc = s.get("scenes", []); out = []
    if any(x.get("type") != "pulse" for x in sc): out.append('pulse: every scene is {"type": "pulse"}')
    if not 11 <= len(sc) <= 18: out.append(f"pulse: {len(sc)} scenes (want 11-18 shots)")
    if s.get("music") != "vault": out.append('pulse: script "music": "vault" (the beat the cuts follow)')
    if not 100 <= float(s.get("bpm", 0) or 0) <= 116: out.append("pulse: bpm 100-116 (pick a new one per video)")
    if sc and not sc[0].get("hook"): out.append("pulse: scene 1 is the hook (the big surprising number first)")
    if sc and not sc[0].get("counter"): out.append("pulse: the hook shows a big number (counter)")
    if not any(x.get("shot") == "grandpa" for x in sc[1:3]): out.append("pulse: Grandpa (shot grandpa) in scene 2 or 3")
    if sc and not (sc[-1].get("shot") == "grandpa" and sc[-1].get("slogan")): out.append("pulse: the last scene is Grandpa + slogan")
    drops = [i for i, x in enumerate(sc) if x.get("drop")]
    if len(drops) != 1: out.append("pulse: exactly one drop scene")
    else:
        before = sum(float(x.get("beats", 2)) for x in sc[:drops[0]])
        if before not in (12, 16): out.append(f"pulse: {before:g} beats before the drop (want 12 or 16)")
    if len({x.get("shot") for x in sc}) < 6: out.append("pulse: at least 6 different shots (variety on every beat)")
    total = sum(float(x.get("beats", 2)) for x in sc) * 60 / float(s.get("bpm", 108) or 108)
    if not 15 <= total <= 32: out.append(f"pulse: {total:.0f} s (want 15-32)")
    money = '"prefix": "$"' in __import__("json").dumps(s)
    if money and not any("NOT PROMISED" in str(x.get("note", "")).upper() for x in sc):
        out.append('pulse: a money example needs a note like "EXAMPLE: 7% A YEAR. NOT PROMISED. NOT ADVICE."')
    if len(v.get("title", "")) > 60: out.append("title max 60 characters")
    return out


NEW_FORMATS = ("film", "rope")   # owner 2026-12-14 18:19: ONLY engine/anim (film + rope) from now on; 12-03 list retired


def whatif_problems(v):
    """WHAT IF (owner 2026-12-11, Ifverse study): title 'What If ...?' with a number or a clear picture,
    hook number on screen from frame 0, Grandpa in, a twist, a gold calculation near the end, the slogan last."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
    import whatif
    s = v.get("script", {})
    out = whatif.validate(s, [])
    sc = s.get("scenes", [])
    if not sc:
        return out
    first = sc[0]
    if not (first.get("big") or first.get("counter") or any(f.get("tag") for f in first.get("figures", []))):
        out.append("whatif: the first scene must show the premise number on frame 0 (tag, counter or big)")
    if not any(x.get("stamp") for x in sc):
        out.append("whatif: needs a twist scene (stamp, e.g. THE TWIST.)")
    short = [x for x in sc if x.get("short") is not False and x.get("only") != "long"]
    if len(short) < 6 or len(short) > 16:
        out.append(f"whatif: the Short has {len(short)} scenes (aim for 8-14, 45-60 s)")
    if not sc[-1].get("slogan"):
        out.append("whatif: the last scene must carry the slogan")
    return out


def film_problems(v):
    """FILM (owner 2026-12-14: animate properly, like the reference films): engine/anim validate + house rules"""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
    try:
        from anim import film
    except ImportError:                             # no cairo on this machine: the renderer will still check
        return []
    out = ["RENDERER REJECTS IT: " + e for e in film.validate(v.get("script", {}))]
    shots = v.get("script", {}).get("shots", [])
    if len(shots) > 1 and not v.get("script", {}).get("silent"):     # a silent film asks with its title + pictures
        q = " ".join(str(s.get("narration") or "") for s in shots[:2]).lower()
        if "?" not in q:
            out.append("film: shots 1-2 = punch line, then ONE curiosity question (0k: What if ... ?)")
    def _boss(s):
        return any(str(a.get("look", "")).startswith("grandpa") for a in s.get("actors", []))
    if shots and not any(_boss(s) for s in shots[:2]):
        out.append("film: open on boss Grandpa (look grandpa: shades, suit, cane, cigar) in shot 1 or 2 - the face of the channel")
    long_film = str(v.get("script", {}).get("aspect", "")) == "16:9"
    if not long_film:
        words = sum(len(str(s.get("narration") or "").split()) for s in shots)
        if words > 80:
            out.append("film: %d words = over ~32 s with the boss voice; keep it 50-75 words (data: videos under 30 s ~8x the views)" % words)
    return out


def engine_problems(v):
    """The same check napi.py runs before rendering (grandpa_engine.validate). Without it the writer saw
    "minőség hibás: 0" while the renderer moved the script to forgatokonyvek/hibas/ (nightly 2026-12-13:
    act "hug" / "sit_phone", score label over 16 chars)."""
    f = v.get("format") or v.get("script", {}).get("format") or "story"
    if f in ("whatif", "film", "rope"):
        return []                                   # whatif_problems / film_problems run their own validate
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
    try:
        import grandpa_engine as ge
    except ImportError:                             # no cairo on this machine: the renderer will still check
        return []
    try:
        ge.validate(v.get("script", {}))
    except Exception as e:
        return ["RENDERER REJECTS IT (would go to hibas/): " + str(e)[:400]]
    return []


def opener_problems(v):
    """owner 2026-12-11: bleeped swear opener (engine/nyito.py). Swearing only there, masked + bleeped; never in the
    title, caption or hashtags (YouTube: early/unbleeped profanity or profanity in title/thumbnail limits ads)."""
    import re as _re
    out = []
    op = v.get("script", {}).get("opener")
    try:
        import sys as _s, os as _o
        _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "..", "engine"))
        import nyito as _ny
        _on = _ny.ENABLED
    except ImportError:
        _on = False
    if isinstance(op, dict) and not _on:
        out.append('opener: owner 2026-12-23 "no swearing at the start" - leave "opener" out (no bleeped line any more)')
    elif isinstance(op, dict):
        if not op.get("word") or "*" not in op["word"]:
            out.append('opener: "word" must be the masked swear word (sh*t, f*ck, d*mn, h*ll)')
        if _re.search(r"\b(shit\w*|damn\w*|fuck\w*|bitch\w*|hell|crap|ass|piss\w*|bullshit)\b", op.get("pre", "") + " " + op.get("post", ""), _re.I):
            out.append("opener: pre/post are voiced - no swear word there, only in the bleeped `word`")
        if len((op.get("pre", "") + " " + op.get("post", "")).split()) > 13:
            out.append("opener: max 13 words besides the bleeped word (it must be over in about 3 s)")
    meta = " ".join([v.get("title", ""), v.get("caption", "")] + list(v.get("hashtags", [])))
    if _re.search(r"[a-z]\*[a-z]|\b(shit|damn|fuck\w*|bitch|crap|bullshit)\b", meta, _re.I):
        out.append("no swearing (masked or not) in the title, caption or hashtags: it only lives in the bleeped opener")
    return out


def problems(v):
    return opener_problems(v) + engine_problems(v) + format_problems(v)


def format_problems(v):
    out = []
    f = v.get("format") or v.get("script", {}).get("format") or "story"
    if f not in NEW_FORMATS and (v.get("engine") or v.get("script", {}).get("engine")) != "anim":
        return [f"OLD GRAPHICS ({f}): the owner wants only the engine/anim graphics now (2026-12-14: film + rope, boss "
                "Grandpa); rewrite it as a FILM or ROPE (CLAUDE_FELADAT 0l / 0m), napi.py will not render it"]
    s = v.get("script", {})
    sc = s.get("scenes", [])
    if s.get("format") == "ages" or v.get("format") == "ages":
        return ages_problems(v)
    if s.get("format") == "mono" or v.get("format") == "mono":
        return mono_problems(v)
    if s.get("format") == "legend" or v.get("format") == "legend":
        return legend_problems(v)
    if s.get("format") == "drama" or v.get("format") == "drama":
        return drama_problems(v)
    if s.get("format") == "house" or v.get("format") == "house":
        return house_problems(v)
    if s.get("format") == "quad" or v.get("format") == "quad":
        return quad_problems(v)
    if s.get("format") == "escape" or v.get("format") == "escape":
        return escape_problems(v)
    if s.get("format") == "pulse" or v.get("format") == "pulse":
        return pulse_problems(v)
    if f == "whatif":
        return whatif_problems(v)
    if f == "film":
        return film_problems(v)
    if f == "rope":                                  # ROPE = a film with the gold thread (owner 2026-12-14)
        out = film_problems(v)
        sh = v.get("script", {}).get("shots", [])
        if sum(1 for x in sh if x.get("threads")) < 3: out.append("rope: the gold thread (`threads`) in at least 3 shots")
        if not any(x.get("turn") for x in sh) and v.get("script", {}).get("turn") is None: out.append("rope: mark the turn (drop)")
        return out
    if s.get("format") == "allegory" or v.get("format") == "allegory":
        return allegory_problems(v)
    if s.get("format") == "metaphor" or v.get("format") == "metaphor":
        return metaphor_problems(v)
    if s.get("format") == "summary" or v.get("format") == "summary":
        return summary_problems(v)
    if v.get("format") == "compare" or any(x.get("type") == "split" for x in sc):
        return compare_problems(v)
    if not 12 <= len(sc) <= 16:
        out.append(f"{len(sc)} scenes (want 12-16: more happening, less talking)")
    nsets = len({x.get("set") for x in sc if x.get("type") == "cine"})
    if sc and nsets < 6:
        out.append(f"only {nsets} different sets (want 6+: many locations, owner 2026-11-29)")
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
    if len(sc) > 1 and (sc[1].get("type") != "tell" or sc[1].get("part", "open") != "open"):
        out.append("scene 2 must be the hilltop telling scene: {\"type\": \"tell\", \"duration\": 3.0, \"narration\": \"Grandpa ... told his grandson ...\"}")
    elif len(sc) > 1:
        nt = words(sc[1].get("narration"))
        n1 = (sc[1].get("narration") or "").lower()
        if not 6 <= nt <= 12 or "grandpa" not in n1:
            out.append(f"tell scene: narration 6-12 words about Grandpa telling his grandchild (now {nt})")
        if not re.search(BACK, n1):
            out.append("tell scene: say that Grandpa tells how it was BACK THEN (e.g. 'Leo scrolled. Grandpa told him how it was back then.')")
        if not sc[1].get("child_phone"):
            out.append("tell scene: the grandchild starts on his phone (\"child_phone\": true)")
    allnar = " ".join((x.get("narration") or "") for x in sc).lower()
    if not re.search(YOUTH, allnar):
        out.append("story: show Grandpa's youth ('When Grandpa was young, ...'): time with his mother, Grandma, family, friends")
    eras = [x.get("era") for x in sc if x.get("type") == "cine"]
    if eras.count("then") < 3 or eras.count("today") < 2:
        out.append("mark the cine scenes with \"era\": \"then\" (back then: happy, laughing, bright vivid day sets) or \"today\" (dark sets, phones, work); want >= 3 then (incl. turn + happy end) and >= 2 today")
    for x in sc:
        if x.get("era") == "then" and x.get("set") not in DAY | {"park_sunset", "beach_sunset", "kitchen_morning", "cinema_night"}:
            out.append(f"era then scene uses dark set {x.get('set')}: back then is bright and colourful")
        if x.get("era") == "today" and x.get("set") in SUNNY:
            out.append(f"era today scene uses bright set {x.get('set')}: today is darker")
    if not any(b.get("text") for x in sc if x.get("era") == "then" for b in x.get("bubbles", [])):
        out.append("back then they laugh: give a then-scene a bubble like \"HA HA!\"")
    if not re.search(r"\btoday\b", allnar):
        out.append("story: contrast it with TODAY ('Today, ...'): phones, work, time that isn't quality time")
    if len(sc) > 2 and not re.match(WHATIF, (sc[2].get("narration") or "").lower()):
        out.append("scene 3 should be the 'What if...' question")
    if sum(1 for x in sc if x.get("type") == "tell") != 2:
        out.append("exactly two tell scenes: scene 2 (part open) and the last scene (part end)")
    e = sc[-1]
    if e.get("type") != "tell" or e.get("part") != "end":
        out.append("last scene must be {\"type\": \"tell\", \"part\": \"end\"}: the grandchild understands the lesson")
    else:
        en = (e.get("narration") or "").lower()
        if not re.search(GOTIT, en):
            out.append("end scene: say that the grandchild understood the lesson (\"His grandson understood: ...\")")
        if not re.search(r"plan|calendar|schedul|block|time", en):
            out.append("end scene: the lesson must be about planning time for what matters")
    for i, x in enumerate(sc[1:], 2):
        nw = words(x.get("narration"))
        lim = 12 if x.get("type") == "tell" else 10
        if nw > lim:
            out.append(f"scene {i}: narration {nw} words (max {lim}: let the picture tell it)")
    story = [x for x in sc[3:] if x.get("type") == "cine"]
    moving = [x for x in story if any(a.get("action") in ACTIVE for a in x.get("actors", [])) or "toss" in x]
    if story and len(moving) < 0.7 * len(story):
        out.append(f"only {len(moving)}/{len(story)} story scenes have action: run, jump, dance, laugh, cheer, throw/catch + toss, walk_in/out")
    for x in story:
        if x.get("era") == "then" and x not in moving:
            out.append("every BACK THEN scene needs movement (run, jump, dance, laugh, throw/catch with toss...)")
            break
    total = sum(words(x.get("narration")) for x in sc)
    if not 60 <= total <= 130:
        out.append(f"{total} narration words in total (want 60-130, about 30-55 s)")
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
    c = sc[-1].get("calc") or {}
    if not (c.get("text") and len(c["text"]) == 2 and c.get("to") and "suffix" in c and c.get("note")):
        out.append("last scene: ONE big, easy calculation: \"calc\": {\"text\": [\"3 HOURS A DAY\", \"*ON THE PHONE*\"], \"to\": 45, \"suffix\": \" DAYS\", \"note\": \"EVERY SINGLE YEAR\"}")
    if "$" in str(c.get("prefix", "")):
        note = str(c.get("note", "")).upper()
        if not ("%" in note and "EXAMPLE" in note) and "SAVED" not in note:
            out.append("money calc: the note must say \"JUST SAVED\" (no growth) or give the example rate (\"AT 5% A YEAR, EXAMPLE\")")
    if re.search(r"guarantee", " ".join((x.get("narration") or "") for x in sc).lower()):
        out.append("never promise or guarantee returns")
    if any(a.get("glass_count") or a.get("count") for x in sc for a in x.get("actors", [])):
        out.append("only ONE calculation per video: the one in the last scene (no counters on the hourglasses)")
    if not 4 <= len(v.get("hashtags", [])) <= 6:
        out.append("hashtags: 4-6")
    if len(v.get("title", "")) > 60:
        out.append("title max 60 characters")
    return out


def place_spread_problems(path, v):
    """owner 2026-12-10 "not always the same place": scripts written from 2026-12-11 on (CLAUDE_FELADAT 0h)."""
    import os
    if os.path.basename(str(path))[:8] < "20261211":
        return []
    f = v.get("format") or v.get("script", {}).get("format")
    if f not in ("mono", "legend", "drama"):
        return []
    sc = [x for x in v.get("script", {}).get("scenes", [])
          if not any(g.get("who") == "grandpa_chair" for g in x.get("figures", []))]
    pl = [x.get("place") for x in sc if x.get("place")]
    out = []
    if len(set(pl)) < 3:
        out.append("variety (0h): at least 3 different places outside Grandpa's scenes (new: train, hospital, school, "
                   "lake, garden, garage, store, concert, car, airport)")
    for p_ in sorted(set(pl)):
        if pl.count(p_) > 2:
            out.append(f"variety (0h): place \"{p_}\" in {pl.count(p_)} scenes (max 2)")
    return out


if __name__ == "__main__":
    bad = 0
    tips = []
    allv = []
    # an empty folder leaves the shell glob unexpanded ("forgatokonyvek/*.json"): say so instead of a cryptic error
    paths = [p for p in sys.argv[1:] if os.path.exists(p)]
    for p in sys.argv[1:]:
        if p not in paths:
            print(f"{p}: nincs ilyen fájl (üres a mappa? nincs ellenőrizendő forgatókönyv)")
    sys.argv[1:] = paths
    for p in sys.argv[1:]:
        try:
            allv.append(json.load(open(p, encoding="utf-8")))
        except Exception:
            allv.append(None)
    extra = ismetles.stock_problems([(p, v) for p, v in zip(sys.argv[1:], allv) if v])
    for k, x in tortenetiro.stock_problems([(p, v) for p, v in zip(sys.argv[1:], allv) if v]).items():
        extra.setdefault(k, []).extend(x)          # owner 2026-12-21: engines / excuses / objects vary (0q)
    for k, x in kivancsisag.stock_problems([(p, v) for p, v in zip(sys.argv[1:], allv) if v]).items():
        extra.setdefault(k, []).extend(x)          # owner 2026-12-27: the same opening shape never twice in a row (0r)
    for p, v in zip(sys.argv[1:], allv):
        try:
            others = [o for o in allv if o and o is not v]
            pr = problems(v) + variety_problems(v, [o for o in allv if o]) + ismetles.problems(v, others, ordered=False) + extra.get(p, [])
            hard, advice = nezoi.data_problems(p, v)      # owner 2026-12-01: viewer data (elemzes/szabalyok.json)
            pr += hard
            hard2, advice2 = vegignezes.end_problems(p, v)  # owner 2026-12-03: watch to the end (10k views goal)
            pr += hard2; advice = list(advice) + advice2
            pr += fejlodes.script_problems(p, v)            # owner 2026-12-10: every video better than the last
            pr += place_spread_problems(p, v)               # owner 2026-12-10: every video other places
            pr += tortenetiro.problems(p, v)                # owner 2026-12-15: pro storyteller (sad time, spectacular money, punch)
            pr += helyszin.problems(p, v, others)           # owner 2026-12-15: story places always different (den = narration)
            pr += csapat.problems(p, v)                     # owner 2026-12-21: the crew - every department did its job
            pr += kivancsisag.problems(p, v)                # owner 2026-12-27: open questions, title (0r)
            pr += ytcsapat.problems(p, v)                   # owner 2026-12-27: the YouTube team (length by the measured voice)
            advice = list(advice) + tortenetiro.advice(p, v) + kivancsisag.advice(p, v) + ytcsapat.advice(p, v)
        except Exception as e:
            pr, advice = [f"unreadable: {e}"], []
        if advice:
            tips.append((p, advice))
        if pr:
            bad += 1
            print(p)
            for x in pr:
                print("   -", x)
    if tips:
        print("\nnézői tanácsok (régebbi forgatókönyvek: nem kötelező, de átíráskor alkalmazd):")
        for p, adv in tips:
            print(p)
            for x in adv:
                print("   ~", x)
    print("minőség hibás:", bad)
    sys.exit(1 if bad else 0)
