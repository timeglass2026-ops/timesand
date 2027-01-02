"""Viewer-data rules for scripts (owner 2026-12-01: "tailor everything to our viewers, find where a better scene is needed").

pipeline/elemzo.py measures where people leave (elemzes/szabalyok.json); this file turns that into checks on a script.
Scripts written from RULES_FROM on must pass them (minoseg.py fails them); older scripts only get the advice printed,
so the whole stock is not thrown away on thin data. Every rule says which numbers it comes from.

    from nezoi import data_problems
    hard, advice = data_problems(path, script_json)
"""
import json, os, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULES_FROM = "20261202"          # file names start with YYYYMMDD: from this day on the rules are hard


def load_rules():
    try:
        return json.loads((ROOT / "elemzes" / "szabalyok.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def kind_of(v):
    s = v.get("script", v)
    f = v.get("format") or s.get("format") or ""
    if f == "ages": return "ages"
    if f == "legend": return "legend"
    if f == "drama": return "drama"
    if f == "summary": return "short"
    if f in ("compare", "allegory", "metaphor", "mono", "house", "quad") or any(x.get("type") == "split" for x in s.get("scenes", [])):
        return "compare"
    return "long"


def is_money(v):
    t = json.dumps(v).lower()
    return v.get("topic") == "money" or '"prefix": "$"' in t or "investing" in " ".join(v.get("hashtags", [])).lower()


def data_problems(path, v, rules=None):
    rl = rules if rules is not None else load_rules()
    s = v.get("script", v)
    sc = s.get("scenes", [])
    k = kind_of(v)
    if (v.get("format") or s.get("format")) == "whatif":     # 2026-12-11: own format, the Short is checked in vegignezes
        k = "whatif"
        import vegignezes
        sc = vegignezes.short_view(sc)
    out = []
    total = sum(float(x.get("duration", 2.5)) for x in sc)
    mx = (rl.get("max_seconds") or {}).get(k)
    if (v.get("format") or s.get("format")) in ("mono", "house", "quad"):
        # owner 2026-12-03: HOUSE (30-36 s) and MONO races (25-30 s) are approved and our 25 s race is the winner;
        # the old 21 s cap came from the 3-scene split comparisons. Their caps live in vegignezes.MAX_S.
        mx = None
    if mx and total > mx * 1.1:
        out.append(f"viewers: {k} videos are watched for about {round(mx / 1.25)} s by the people who start them -> keep it under {mx} s (now {total:.0f} s)")
    if k == "long":
        # data 2026-12-01 'She shouted': the people who started watching left at the first dark TODAY scene (24-28 s)
        run = best = 0; tsum = 0.0
        for x in sc:
            if x.get("type") == "cine" and x.get("era") == "today":
                run += 1; tsum += float(x.get("duration", 2.5)); best = max(best, run)
            else:
                run = 0
        if best > 2 or tsum > 5.5:
            out.append(f"viewers: the dark TODAY part is where people leave (data 12-01): max 2 today scenes in a row and max 5 s in total (now {best} in a row, {tsum:.1f} s); go to the turning point faster")
        h = sc[0] if sc else {}
        if h and h.get("type") != "escape" and not any(a.get("action") not in (None, "stand", "sit") for a in h.get("actors", [])):
            out.append("viewers: hook must show a PERSON doing something (child waiting, dad on the phone): our best hook (56% stayed) did")
    if k == "compare":
        reveal = [i for i, x in enumerate(sc) if x.get("counters") or x.get("chart") or x.get("grid") or x.get("type") == "result"]
        if reveal and total:
            start = sum(float(x.get("duration", 2.5)) for x in sc[:reveal[0]])
            if start / total > 0.35:
                out.append(f"viewers: the first big number comes at {start:.0f} s ({round(100 * start / total)}%): people leave at 6-7 s on average (data 12-01) -> show a number by 4 s")
        h = sc[0] if sc else {}
        title = " ".join(h.get("title") or [l.get("text", "") for l in h.get("lines", [])])
        if h and not re.search(r"\d", title):
            out.append("viewers: compare hook needs a number on frame 0 ('Same 2 hours' kept 45%, it had 7PM-8PM)")
        # data 2026-12-03: '10 minutes at bedtime. Who wins?' (two labelled dads + question) kept 54%, 953 views in 13 h;
        # 'He said next weekend.' (statement, one dad, a story told in the black look) kept 25% on YouTube and lost
        # most TikTok viewers at 0:01 -> the hook is a contest: a question or two named sides on frame 0
        labs = [f for f in h.get("figures", []) if f.get("label")]
        if h and v.get("format") != "house" and "?" not in title and len(labs) < 2:   # house = two houses already
            out.append("viewers: compare hook must be a contest: a question ('WHO WINS?') or two labelled sides (DAD A / DAD B) on frame 0 ('Who wins?' kept 54%, a plain statement kept 25%, data 12-03)")
    if is_money(v):
        out.append("viewers: money videos keep fewer viewers on YouTube (32% stayed, one got 1 view; time videos 45-56%): max 1 in 6, open on the family/time cost, not on dollars")
    money = [x for x in out if x.startswith("viewers: money")]     # advice for the mix (napi.py), never a rewrite
    rest = [x for x in out if x not in money]
    name = os.path.basename(str(path))
    if re.match(r"\d{8}", name) and name[:8] >= RULES_FROM:
        return rest, money
    return [], rest + money
