"""The crew (owner 2026-12-21: "build a whole agency that works on my videos ... lights, stories, ideas, sounds,
cuts ... everyone has a job, like a professional film crew"). The roles are in .claude/agents/*.md, the way they work
together is csapat/CSAPAT.md; this file keeps them honest.

    python3 pipeline/csapat.py osszerak film.json patches/*.json   # lay the department patches on the writer's film
    python3 pipeline/csapat.py ellenor forgatokonyvek/*.json       # the crew sheet of every new film (also in minoseg)
    python3 pipeline/csapat.py muszter video.mp4 [item.json]       # dailies: measure a finished video per department
    python3 pipeline/csapat.py javitando                           # studio films whose dailies need a department

OWNERSHIP: every key of the film spec belongs to ONE department (FILM_KEYS, SHOT_KEYS), so the departments can work at
the same time on the same film and never overwrite each other. A patch file:
    {"dept": "operator", "note": "what I decided and why, one Hungarian sentence", "shots_named": ["silence", "turn"],
     "film": {"palette": "cold"}, "shots": {"train": {"camera": {...}, "lux": {...}}}}
Shots are addressed by name (or index as a string). A value replaces the key; null removes it.

CREW SHEET: a film/rope script named 20261222-0200 or later carries "stab": {dept: {"note", "shots"}} for every
department in DEPTS (osszerak fills it from the patches).
"""
import glob
import json
import os
import re
import subprocess
import sys

FROM = "20261222-0200"
DEPTS = {
    "otletes": "Ötletfelelős",
    "iro": "Forgatókönyvíró",
    "latvany": "Látványtervező",
    "operator": "Operatőr és világosító",
    "animacio": "Animációs rendező",
    "hang": "Hangmérnök",
    "vago": "Vágó",
    "kritikus": "Nézői kritikus",
}
FILM_KEYS = {
    "iro": {"title", "notes", "seed", "opener", "turn", "aspect", "silent"},
    "operator": {"palette", "lux", "cine", "letterbox", "grade", "bloom", "grain", "vignette"},
    "animacio": {"auto_vfx"},
    "hang": {"voice", "cough", "turn_sfx"},
    "vago": {"tight", "captions", "subtitles", "sub_y", "smoke", "punch_in"},
}
SHOT_KEYS = {
    "iro": {"name", "narration", "turn"},
    "latvany": {"set"},
    "operator": {"camera", "move", "frame", "rack", "lux", "cine", "grade", "bloom", "vignette", "grain", "letterbox",
                 "flare", "rays", "focus", "dof", "exposure"},
    "animacio": {"actors", "vfx", "fx", "threads", "motes", "beats", "talks", "auto_vfx"},
    "hang": {"sfx", "beds", "mood", "cough", "cough_variant", "voice", "voiceover"},
    "vago": {"trans", "dur", "tail", "keep", "speed", "text", "sub_gold", "turn_at", "pause", "hold", "punch_in",
             "voice_at", "labels", "split", "sub_y", "subtitles", "mblur"},
}
# the director and the critic may ask for anything, but only through the department that owns the key


def _spec(v):
    return v.get("script") if isinstance(v.get("script"), dict) else v


def merge(v, patches):
    """lay the patches on film v (in place); returns the list of problems (a patch with a problem is not applied)"""
    spec, out = _spec(v), []
    shots = spec.get("shots") or []
    names = {str(s.get("name")): i for i, s in enumerate(shots) if s.get("name")}
    for p in patches:
        d = p.get("dept")
        if d not in DEPTS:
            out.append(f"unknown department {d!r}")
            continue
        bad = [f"film.{k}" for k in (p.get("film") or {}) if k not in FILM_KEYS.get(d, ())]
        where = {}
        for ref, ch in (p.get("shots") or {}).items():
            i = names.get(str(ref), int(ref) if str(ref).isdigit() else None)
            if i is None or i >= len(shots):
                bad.append(f"no shot {ref!r}")
                continue
            where[i] = ch
            bad += [f"{ref}.{k}" for k in ch if k not in SHOT_KEYS.get(d, ())]
        if bad:
            out.append(f"{d}: not this department's: " + ", ".join(bad))
            continue
        for tgt, ch in [(spec, p.get("film") or {})] + [(shots[i], c) for i, c in where.items()]:
            for k, val in ch.items():
                if val is None:
                    tgt.pop(k, None)
                else:
                    tgt[k] = val
        touched = p.get("shots_named") or [shots[i].get("name", str(i)) for i in sorted(where)]
        v.setdefault("stab", {})[d] = {"note": str(p.get("note") or "").strip(), "shots": touched}
    return out


# ---------------------------------------------------------------- the crew sheet
def _gated(path, v):
    f = v.get("format") or _spec(v).get("format")
    return f in ("film", "rope") and os.path.basename(str(path))[:13] >= FROM


def problems(path, v):
    """hard problems for minoseg: every department signed the film, with a real decision, and did its own job"""
    if not _gated(path, v):
        return []
    out, sheet = [], v.get("stab") or {}
    shots = _spec(v).get("shots") or []
    names = {str(s.get("name")) for s in shots} | {str(i) for i in range(len(shots))}
    seen = set()
    for d, hu in DEPTS.items():
        e = sheet.get(d)
        if not isinstance(e, dict) or len(str(e.get("note") or "").split()) < 6:
            out.append(f'crew: "stab.{d}" missing ({hu}): one sentence, what this department decided in THIS film')
            continue
        n = re.sub(r"\W+", " ", e["note"].lower()).strip()
        if n in seen:
            out.append(f'crew: "stab.{d}" repeats another department\'s note')
        seen.add(n)
        lost = [s for s in e.get("shots") or [] if str(s) not in names]
        if lost:
            out.append(f'crew: "stab.{d}" names shots that do not exist: {lost}')
    if _spec(v).get("aspect") == "16:9":
        return out
    parts = [s for sh in shots for s in [sh] + [h for h in sh.get("split") or [] if isinstance(h, dict)]]
    lit = [s for s in parts if any(s.get(k) is not None for k in ("lux", "grade", "bloom", "rack", "flare", "rays", "exposure"))]
    if len(lit) < 3:
        out.append(f"crew/operator: only {len(lit)} shots lit by hand (lux, grade, bloom, rack, flare, rays): 3+")
    moved = [s for s in parts if s.get("move")]
    if len(moved) < 2:
        out.append(f'crew/operator: {len(moved)} shots with a chosen "move": 2+ (the strongest moments)')
    heard = [s for s in shots if s.get("sfx") or s.get("beds")]
    if len(heard) < 3:
        out.append(f"crew/hang: only {len(heard)} shots with designed sound (sfx, beds): 3+")
    if len({json.dumps((s.get("trans") or {}).get("type", "cut") if isinstance(s.get("trans") or {}, dict) else s["trans"])
            for s in shots}) < 2:
        out.append("crew/vago: every cut is the same: 2+ kinds of transition, each with a reason")
    return out


# ---------------------------------------------------------------- dailies
def _frames(path, fps=6, w=90, h=160):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={w}:{h}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)


def _loud(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
                          "ebur128=peak=true,silencedetect=noise=-50dB:d=0.7", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    tail = err[err.rfind("Summary:"):]

    def num(rx, s=tail):
        m = re.search(rx, s)
        return float(m.group(1)) if m else None
    gaps = [(round(float(a), 1), round(float(b), 1)) for a, b in
            re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", err)]
    return {"lufs": num(r"I:\s+(-?[\d.]+) LUFS"), "lra": num(r"LRA:\s+(-?[\d.]+) LU"),
            "peak": num(r"Peak:\s+(-?[\d.]+) dBFS"), "silences": [[round(e - d, 1), d] for e, d in gaps]}


def muszter(mp4, timeline=None):
    """measure a finished video; returns {"ok", "jelentes": {dept: [problems]}, "meres": {...}}.
    timeline = napi's list of shots ({"start", "end", "name"}): light problems are named by shot."""
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
    from anim import qa
    fps = 6
    wide = bool(timeline and any(t.get("wide") for t in timeline))
    a = _frames(mp4, fps, *((160, 90) if wide else (90, 160)))
    rep = {"operator": [], "animacio": [], "vago": [], "hang": []}
    luma = a.reshape(len(a), -1)
    p5, p95 = np.percentile(luma, 5, axis=1), np.percentile(luma, 95, axis=1)
    shots = timeline or [{"name": "%d. mp" % i, "start": i, "end": i + 3} for i in range(0, len(a) // fps, 3)]
    light = []
    for i, s in enumerate(shots):
        f0, f1 = int(s["start"] * fps) + 1, max(int(s["start"] * fps) + 2, int(s["end"] * fps) - 1)
        seg = slice(min(f0, len(a) - 1), max(f1, min(f0, len(a) - 1) + 1))
        lo, hi, mean = float(np.median(p5[seg])), float(np.median(p95[seg])), float(luma[seg].mean())
        nm = s.get("name") or s.get("caption") or str(i + 1)
        light.append({"shot": nm, "atlag": round(mean, 1), "kontraszt": round(hi - lo, 1)})
        if hi < 70:
            rep["operator"].append(f"{nm}: too dark on a phone (brightest areas {hi:.0f}/255)")
        elif hi - lo < 55:
            rep["operator"].append(f"{nm}: flat light (contrast {hi - lo:.0f}, want 55+)")
        if float((luma[seg] > 250).mean()) > 0.12:
            rep["operator"].append(f"{nm}: burnt out ({(luma[seg] > 250).mean() * 100:.0f}% pure white)")
    if len(light) > 4 and float(np.std([x["atlag"] for x in light])) < 4:
        rep["operator"].append("every shot has the same brightness: no light arc from dark to warm")
    m = qa.motion(mp4)
    if m["moving_frames"] < qa.TARGET["moving_frames"]:
        rep["animacio"].append(f"only {m['moving_frames'] * 100:.0f}% of the frames move (want {qa.TARGET['moving_frames'] * 100:.0f}%)")
    if m["longest_still_s"] > qa.TARGET["longest_still_s"]:
        rep["animacio"].append(f"the picture stands still for {m['longest_still_s']} s")
    if m["dur"] < 90:
        if sum(m["per_second"][:2]) / 2 < 1.0:
            rep["vago"].append("weak first 2 seconds: almost nothing moves")
        for s in timeline or []:
            if s["end"] - s["start"] > 6.5:
                rep["vago"].append(f"{s.get('name', '?')}: {s['end'] - s['start']:.1f} s long, cut into it")
        if m["dur"] > 40:
            rep["vago"].append(f"{m['dur']:.0f} s long (target 25-35 s)")
    au = _loud(mp4)
    if au["lufs"] is None or au["lufs"] < -40:
        rep["hang"].append("no sound")
    else:
        if not -17 <= au["lufs"] <= -11.5:
            rep["hang"].append(f"loudness {au['lufs']} LUFS (want -17..-11.5)")
        if au["peak"] is not None and au["peak"] > 0.0:
            rep["hang"].append(f"clipping: true peak {au['peak']} dBTP")
        for t0, d in au["silences"]:
            if t0 + d < m["dur"] - 0.6:
                rep["hang"].append(f"dead air at {t0} s ({d} s): no room tone")
    rep = {k: x for k, x in rep.items() if x}
    return {"ok": not rep, "jelentes": rep,
            "meres": {"feny": light, "mozgas": {k: m[k] for k in ("mean_diff", "moving_frames", "longest_still_s", "hard_cuts")},
                      "hang": au, "hossz": m["dur"]}}


def to_fix(folder="varolista"):
    """studio films that are not approved or posted yet, whose dailies found something, never sent back before"""
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "20*.json"))):
        it = json.load(open(p, encoding="utf-8"))
        rep = it.get("muszter") or {}
        if it.get("status") in ("new", "pending") and rep.get("jelentes") and not it.get("stab_javitva"):
            out.append((p, it.get("title"), rep["jelentes"]))
    return out


def main(argv):
    if len(argv) < 1 or argv[0] not in ("osszerak", "ellenor", "muszter", "javitando"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "osszerak":
        v = json.load(open(rest[0], encoding="utf-8"))
        pr = merge(v, [json.load(open(p, encoding="utf-8")) for p in rest[1:]])
        json.dump(v, open(rest[0], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("\n".join("- " + x for x in pr) or "összerakva: " + ", ".join(v.get("stab", {})))
        return 1 if pr else 0
    if cmd == "ellenor":
        bad = 0
        for p in rest:
            pr = problems(p, json.load(open(p, encoding="utf-8")))
            bad += bool(pr)
            for x in pr:
                print(p, "-", x)
        print("stáblista hibás:", bad)
        return 1 if bad else 0
    if cmd == "muszter":
        tl = json.load(open(rest[1], encoding="utf-8")).get("timeline") if len(rest) > 1 else None
        r = muszter(rest[0], tl)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    rows = to_fix()
    for p, t, rep in rows:
        print(p, "|", t)
        for d, x in rep.items():
            print(f"   {DEPTS.get(d, d)} ({d}): " + "; ".join(x))
    print("javítandó:", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
