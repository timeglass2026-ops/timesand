"""Daily English script writing with the Claude API.

Writes N new "Grandpa Says" stories in the grandpa_engine scene format
(engine/SCRIPT_FORMAT.md). Each script is checked with grandpa_engine.validate();
a script that fails is sent back to Claude once with the error list.
"""
import json, os, pathlib
import anthropic
import grandpa_engine as ge

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
ENGINE = pathlib.Path(ge.__file__).resolve().parent

SYSTEM = """You write short vertical videos about time and family.
Style: always follow the sections of engine/SCRIPT_FORMAT.md headed "STANDARD CONCEPT" and "CURRENT DEFAULT"
(the producer's latest choice; it changes from time to time), plus every format rule it relies on. Use its example
file and the newest files in forgatokonyvek/ as models. At the time of writing that means: a third-person narrator,
fast pace, 8-11 cine scenes with 5-14 words of narration each and duration 2.5, 30-45 s, a "What if..." hook in
big top lines, few or no numbers (show time with the hourglass glass instead), the young protagonist is dad
and his old self is grandpa ("Today, X is old."), and top-level "slogan": ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"].
Light follows emotion: happy moments (together, playing, showing up) in the bright day sets (park_day, beach_day, garden_day, living_day); sad, phone and work beats in the dark/dusk sets.
Themes: work and phone vs. family, regrets and what he does NOT regret, how a little planning gives back time.
Warm, simple so everyone understands, never preachy, never selling.

Use ONLY the sets, people, actions, props and limits listed below.

""" + (ENGINE / "SCRIPT_FORMAT.md").read_text(encoding="utf-8")


def _str(): return {"type": "string"}
def _num(): return {"type": "number"}


def script_schema() -> dict:
    actor = {"type": "object", "additionalProperties": False, "required": ["who", "action"], "properties": {
        "who": {"type": "string", "enum": sorted(ge.WHO)},
        "action": {"type": "string", "enum": sorted(a for a in ge.ACTIONS if a != "narrate")},
        "x": _num(), "dir": {"type": "integer", "enum": [1, -1]},
        "from": _num(), "to": _num(), "walk_time": _num(), "at": _num(),
        "hold": {"type": "string", "enum": ["ball"]},
        "tag": _str(), "count": {"type": "array", "items": _num()}, "tag_suffix": _str(),
        "glass_count": {"type": "array", "items": _num()}, "glass_suffix": _str(), "glass_note": _str(),
        "tag_color": {"type": "string", "enum": ["gold", "red", "green"]},
    }}
    bubble = {"type": "object", "additionalProperties": False, "required": ["actor", "text", "at"], "properties": {
        "actor": {"type": "integer"}, "text": _str(), "at": _num(), "until": _num()}}
    line = {"type": "object", "additionalProperties": False, "required": ["text", "at"], "properties": {
        "text": _str(), "at": _num(), "size": _num()}}
    scene = {"type": "object", "additionalProperties": False, "required": ["type"], "properties": {
        "type": {"type": "string", "enum": ["cine", "room", "text", "tell"]},
        "set": {"type": "string", "enum": list(ge.CINE.SETS)},
        "cam": {"type": "string", "enum": ["auto", "still", "zoom_in", "zoom_out", "pan_left", "pan_right"]},
        "duration": _num(), "label": _str(), "sublabel": _str(), "narration": _str(),
        "props": {"type": "array", "items": {"type": "string", "enum": sorted(ge.PROPS)}},
        "ball_x": _num(), "chair_x": _num(), "lamp_x": _num(),
        "actors": {"type": "array", "items": actor},
        "bubbles": {"type": "array", "items": bubble},
        "lines": {"type": "array", "items": line},
        "lines_y": _num(), "cta": _str(),
        "mood": {"type": "string", "enum": sorted(ge.FG.MOODS)},
        "part": {"type": "string", "enum": ["open", "end"]}, "hook": {"type": "boolean"}, "turn": {"type": "boolean"},
    }}
    return {"type": "object", "additionalProperties": False, "required": ["title", "slogan", "scenes"],
            "properties": {"title": _str(), "slogan": {"type": "array", "items": _str()}, "end_card": {"type": "boolean"},
                           "scenes": {"type": "array", "items": scene}}}


def _videos_schema() -> dict:
    video = {"type": "object", "additionalProperties": False, "required": ["title", "caption", "hashtags", "script"],
             "properties": {
                 "title": {"type": "string", "description": "Short title, max 60 chars"},
                 "caption": {"type": "string", "description": "Post text, 1-2 warm sentences, no hashtags"},
                 "hashtags": {"type": "array", "items": {"type": "string"}, "description": "4-6 hashtags without #"},
                 "script": script_schema()}}
    return {"type": "object", "additionalProperties": False, "required": ["videos"],
            "properties": {"videos": {"type": "array", "items": video}}}


def _ask(prompt: str) -> list[dict]:
    client = anthropic.Anthropic()
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=64000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        thinking={"type": "adaptive"},
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": _videos_schema()}},
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        raise RuntimeError("Claude declined to write the scripts")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError("Script output was cut off")
    return json.loads("".join(b.text for b in msg.content if b.type == "text"))["videos"]


def _errors(v: dict):
    v["script"].pop("narrator", None)  # current look: silent cinematic captions, no narrator
    try:
        ge.validate(v["script"]); return None
    except ValueError as e:
        return str(e)


def write_stories(n: int, previous_titles: list[str]) -> list[dict]:
    examples = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ENGINE / "examples").glob("*.json"))]
    examples = [e for e in examples if any(sc.get("type") == "cine" for sc in e.get("scenes", []))] or examples
    prompt = (f"Write exactly {n} new videos.\n\nPrevious titles (do not repeat these ideas):\n"
              + "\n".join(f"- {t}" for t in previous_titles[-300:])
              + "\n\nExample script (match the format and feel, not the content):\n"
              + json.dumps(examples, ensure_ascii=False))
    videos = _ask(prompt)[:n]
    good = []
    for v in videos:
        err = _errors(v)
        if err:
            print("javítás kell:", v.get("title"), "->", err)
            fixed = _ask("This video script breaks the renderer's rules. Return the same story as exactly 1 video, "
                         f"fixed.\nErrors: {err}\n\nScript:\n" + json.dumps(v, ensure_ascii=False))[:1]
            if fixed and not _errors(fixed[0]):
                v = fixed[0]
            else:
                print("kihagyva, nem sikerült javítani:", v.get("title")); continue
        good.append(v)
    if not good:
        raise RuntimeError("No valid script today")
    return good


def revise_story(video: dict, feedback: str) -> dict:
    """Rewrite one video following the user's change request (sent from the dashboard, may be Hungarian)."""
    prompt = ("The producer watched this video and asks for a change. Apply the request faithfully, keep "
              "everything else that already works, and return exactly 1 video (script language stays English; "
              "the request may be written in Hungarian).\n\nChange request:\n" + feedback +
              "\n\nCurrent video:\n" + json.dumps(video, ensure_ascii=False))
    for attempt in range(2):
        out = _ask(prompt)[:1]
        if out:
            err = _errors(out[0])
            if not err:
                return out[0]
            prompt += f"\n\nYour previous answer broke the renderer's rules: {err}. Fix that too."
    raise RuntimeError("Could not produce a valid revised script")
