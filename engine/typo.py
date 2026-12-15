"""TimeGlass type themes (owner 2026-11-29 21:56: a different typeface in every video, not Inter).
All fonts are free (OFL / Apache) and bundled in engine/fonts. A script may pick one with "font": "<theme>";
otherwise the theme comes from the title, so every video gets its own look.
  display = big hook lines, numbers, titles    caption = the kinetic narration captions
  label   = pills, tags, small print           serif   = dictionary/definition scenes"""
import zlib

THEMES = {
    "poster":  dict(display="Anton", caption="Anton", label="Bebas Neue", serif="DM Serif Display"),
    "bold":    dict(display="Archivo Black", caption="Archivo Black", label="Space Mono", serif="Abril Fatface"),
    "warm":    dict(display="Lilita One", caption="Lilita One", label="Patua One", serif="DM Serif Display"),
    "elegant": dict(display="Abril Fatface", caption="Poppins Black", label="Poppins", serif="DM Serif Display"),
    "retro":   dict(display="Righteous", caption="Righteous", label="IBM Plex Mono", serif="Abril Fatface"),
    "comic":   dict(display="Luckiest Guy", caption="Luckiest Guy", label="Staatliches", serif="DM Serif Display"),
    "street":  dict(display="Bungee", caption="Archivo Black", label="Staatliches", serif="Alfa Slab One"),
    "marker":  dict(display="Permanent Marker", caption="Permanent Marker", label="Space Mono", serif="DM Serif Display"),
    "slab":    dict(display="Alfa Slab One", caption="Alfa Slab One", label="Bebas Neue", serif="Playfair Display SC"),
    "friendly": dict(display="Titan One", caption="Titan One", label="Poppins", serif="DM Serif Display"),
    "tall":    dict(display="Bebas Neue", caption="Anton", label="Staatliches", serif="Abril Fatface"),
    "brush":   dict(display="Caveat Brush", caption="Poppins Black", label="Poppins", serif="DM Serif Display"),
}
NAMES = sorted(THEMES)
# owner 2026-11-30 20:13: comparison-type videos ALWAYS use the same type and colour (the MONO look): Poppins, white + gold
# owner 2026-12-14: ... now in the Studio's look: Inter (SF-like) + the Studio orange (mono.py)
THEMES["mono"] = dict(display="Inter Display Black", caption="Inter Display Black", label="Inter", serif="DM Serif Display")
FIXED = ("compare", "summary", "metaphor", "allegory", "mono", "legend", "drama", "house", "pulse")


def pick(script):
    name = script.get("font")
    if name in THEMES: return name
    if script.get("format") in FIXED or any(x.get("type") in ("split", "result", "mono", "legend", "drama", "house", "pulse") for x in script.get("scenes", [])):
        return "mono"
    key = (script.get("title") or "") + "|" + str(len(script.get("scenes", [])))
    return NAMES[zlib.crc32(key.encode()) % len(NAMES)]


def apply(name, ge, alleg, meta):
    t = THEMES[name]
    ge.MONO = t["display"]; ge.SANS = t["label"]; ge.CAPTION = t["caption"]
    alleg.MONOF = t["label"]; alleg.SERIF = t["serif"]; alleg.DISPLAY = t["display"]
    meta.F.update(display=t["display"], label=t["label"], serif=t["serif"], body=t["caption"])
    return t
