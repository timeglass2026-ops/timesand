"""anim.lang: the same film in another language (owner 2026-12-21: a Hungarian channel next to the English ones,
"ott is ugyan ezeknek kellene mennie" = the same videos there too).

A film spec keeps its English text and carries the translation as an overlay, so the pictures, the acting and the
timing stay ONE script:

    "i18n": {"hu": {
        "title": "...",                                   # optional, the film's own title card
        "opener": {"pre": "Á,", "word": "a fr*ncba,", "post": "..."},    # the bleeped opener line (pre-masked)
        "shots": [                                        # by index, same order as "shots"; {} or null = keep
            {"narration": "...", "sub_gold": ["..."], "text": [{"box": "...", "gold": ["..."]}],
             "set": {"card": ["FENNTARTVA", "APA"]}},     # dicts merge key by key, lists of dicts item by item
            ...]}}

localize(spec, "hu") gives back a plain film spec in that language (voice preset "nagyapa_hu" unless the overlay
names another), and complain() lists what is missing so a half-translated film is never rendered.
"""
import copy

VOICES = {"hu": "nagyapa_hu"}
_TEXT_KEYS = ("box", "big", "sub", "suffix", "prefix", "label", "lines", "word", "title")


def _merge(base, over):
    if over is None:
        return base
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = _merge(base.get(k), v) if k in base else copy.deepcopy(v)
        return out
    if isinstance(base, list) and isinstance(over, list) and base and all(isinstance(x, dict) for x in base):
        return [(_merge(b, over[i]) if i < len(over) else b) for i, b in enumerate(base)]
    return copy.deepcopy(over)


def has(spec, lang):
    return bool(((spec or {}).get("i18n") or {}).get(lang))


def localize(spec, lang):
    """the film spec in `lang` (English = unchanged)"""
    if not lang or lang == "en":
        return spec
    ov = ((spec or {}).get("i18n") or {}).get(lang)
    if not ov:
        raise ValueError("nincs %s fordítás ebben a filmben" % lang)
    out = copy.deepcopy({k: v for k, v in spec.items() if k != "i18n"})
    for k, v in ov.items():
        if k == "shots":
            continue
        out[k] = _merge(out.get(k), v) if isinstance(out.get(k), dict) else copy.deepcopy(v)
    for i, so in enumerate(ov.get("shots") or []):
        if i < len(out.get("shots", [])) and so:
            out["shots"][i] = _merge(out["shots"][i], so)
    out.setdefault("voice", VOICES.get(lang))
    if lang in VOICES and spec.get("voice") in (None, "nagyapa"):
        out["voice"] = ov.get("voice", VOICES[lang])
    out["lang"] = lang
    return out


def complain(spec, lang):
    """what is not translated yet (empty list = ready)"""
    ov = ((spec or {}).get("i18n") or {}).get(lang)
    if not ov:
        return ["nincs '%s' fordítás" % lang]
    bad = []
    shots = spec.get("shots", [])
    tr = ov.get("shots") or []
    if len(tr) != len(shots):
        bad.append("%d snitt van, a fordításban %d" % (len(shots), len(tr)))
    for i, sh in enumerate(shots):
        so = tr[i] if i < len(tr) and tr[i] else {}
        if (sh.get("narration") or "").strip() and not (so.get("narration") or "").strip():
            bad.append("%d. snitt: nincs lefordított narráció" % (i + 1))
        for j, t in enumerate(sh.get("text") or []):
            if any(isinstance(t.get(k), str) and any(ch.isalpha() for ch in t[k]) for k in _TEXT_KEYS):
                tj = (so.get("text") or [])
                if j >= len(tj) or not any(k in (tj[j] or {}) for k in _TEXT_KEYS):
                    bad.append("%d. snitt %d. felirata nincs lefordítva" % (i + 1, j + 1))
    op = spec.get("opener")
    if isinstance(op, dict) and op.get("word") and not ov.get("opener"):
        bad.append("a nyitó (kisípolt) mondat nincs lefordítva")
    return bad
