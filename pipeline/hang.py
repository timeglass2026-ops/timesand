"""Grandpa voice, one file per scene so scene length follows the voice.
ElevenLabs when ELEVENLABS_API_KEY is set, otherwise the free offline Grandpa voice (grandpa_voice.grandpa2: Kokoro blend VOICE_NAME, blunt + moody, owner 2026-12-11)."""
import os, requests

API = os.environ.get("EL_BASE","https://api.elevenlabs.io") + "/v1/text-to-speech/{voice}"


def speak(text: str, out_mp3: str) -> str:
    voice = os.environ["ELEVENLABS_VOICE_ID"]
    r = requests.post(
        API.format(voice=voice),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "accept": "audio/mpeg"},
        json={
            "text": text,
            "model_id": os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2"),
            # slower, steadier delivery for an old storyteller
            "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.35, "speed": 0.9},
        },
        params={"output_format": "mp3_44100_128"},
        timeout=120,
    )
    if r.status_code != 200:
        raise RuntimeError(f"ElevenLabs error {r.status_code}: {r.text[:300]}")
    with open(out_mp3, "wb") as f:
        f.write(r.content)
    return out_mp3


def speak_scenes(narrations: list[str], folder: str, key: str, moods: list | None = None) -> list[str | None]:
    """moods[i] = the scene's "mood" (hot/gruff/neutral/wry/tender/sad) or None = guessed from the words (owner 2026-12-11:
    blunt and raw, soft when it matters, moods swing like a real grandpa's)."""
    eleven = bool(os.environ.get("ELEVENLABS_API_KEY"))
    if not eleven:
        import grandpa_voice
        _pick_voice(grandpa_voice)
    out = []
    if not eleven:
        moods = grandpa_voice.auto_moods([(t or "").strip() for t in narrations], moods)
    for i, t in enumerate(narrations):
        t = (t or "").strip()
        if not t:
            out.append(None); continue
        base = os.path.join(folder, f"{key}-s{i:02d}")
        if eleven:
            out.append(speak(t, base + ".mp3"))
        else:
            m = moods[i] if moods and i < len(moods) else None
            grandpa_voice.grandpa2(t, base + ".wav", seed=i, mood=m)
            out.append(base + ".wav")
    return out


def speak_opener(op: dict, folder: str, key: str):
    """The bleeped opener line (engine/nyito.py). The swear word is never synthesised: pre + BEEP + post.
    Returns (wav, beep_start_s, beep_len_s) for grandpa_engine.render(opener_audio=...), or None (silent opener)."""
    if not op:
        return None
    try:
        import grandpa_voice
        _pick_voice(grandpa_voice)
        n = len(op.get("word", "").replace("*", "x").strip(".,!?'"))
        return grandpa_voice.grandpa_bleeped(op.get("pre", ""), op.get("post", ""), os.path.join(folder, f"{key}-nyito.wav"),
                                             mood=op.get("mood", "hot"), beep=0.32 + 0.03 * min(n, 8))
    except Exception as e:          # no Kokoro here: the engine plays the bleep from the effects track instead
        print("nyitó hang kihagyva:", e)
        return None


def _pick_voice(gv):
    """config.json "grandpa_voice" = one of grandpa_voice.VOICES (owner's pick from the 2026-12-11 samples)."""
    import json
    try:
        name = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json"))).get("grandpa_voice")
    except Exception:
        name = None
    if name in gv.VOICES:
        gv.VOICE_NAME = name
