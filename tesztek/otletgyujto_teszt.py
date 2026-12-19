"""Offline test of the idea collector (pipeline/otletgyujto.py) and the pro storyteller gate (pipeline/tortenetiro.py).
    python3 tesztek/otletgyujto_teszt.py"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import otletgyujto as og, tortenetiro as tw


class R:
    def __init__(self, code, js=None, text=""):
        self.status_code, self._js, self.text, self.content = code, js, text, text.encode()

    def json(self):
        return self._js


RSS = """<rss><channel>
<item><title>Janitor secretly left $8 million to library after 60 years of investing</title><link>https://n.example/1</link>
<description>He drove a used car and invested every month for decades.</description></item>
<item><title>City council meeting moved to Tuesday</title><link>https://n.example/2</link><description>x</description></item>
</channel></rss>"""


ATOM = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Saved $500 a month for 20 years, now worth $260,000</title>
<link href="https://www.reddit.com/r/Fire/x"/><content>I invested every month since 2006, compound interest did the rest.</content></entry></feed>"""


def fake_get(url, params=None, headers=None, timeout=30):
    if "commentThreads" in url:
        return R(200, {"items": [{"snippet": {"topLevelComment": {"snippet": {
            "textDisplay": "I always told my dad later, next week. The last time I saw him I was on my phone. Now his chair is empty.",
            "likeCount": 5400}}}}]})
    if "youtube/v3/search" in url:
        return R(200, {"items": [{"id": {"videoId": "abc"}, "snippet": {"title": "dad"}}]})
    if "reddit.com" in url:
        if "old.reddit" in url:
            return R(403)
        if url.endswith(".rss"):
            return R(200, text=ATOM) if "Fire" in url else R(403)
        return R(403) if "Fire" in url else R(200, {"data": {"children": [{"data": {
            "title": "What do you regret most?", "selftext": "Working overtime every Sunday instead of visiting my mother. Too late now.",
            "permalink": "/r/AskOldPeople/x", "score": 900, "num_comments": 300}}]}})
    if "news.google" in url:
        return R(200, text=RSS)
    return R(404)


conf = {"youtube_comment_queries": ["q"], "reddit": [{"sub": "AskOldPeople", "tema": "ido"}, {"sub": "Fire", "tema": "penz"}],
        "news_queries": [{"q": "janitor", "tema": "penz"}]}
ideas, errs, units = og.collect(conf, get=fake_get, tok="T", trends={"top": []})
assert any(x["source"] == "youtube-komment" and x["tema"] == "ido" and x["szomoru"] >= 8 for x in ideas), ideas
assert any(x["source"].startswith("reddit") and x["tema"] == "ido" for x in ideas)
jan = [x for x in ideas if "Janitor" in x["cim"]]
assert jan and jan[0]["tema"] == "penz" and jan[0]["latvanyos"] >= 6, jan
assert any(x["source"] == "reddit r/Fire" and x["tema"] == "penz" for x in ideas), ideas
bank = og.merge([], ideas, used={jan[0]["id"]})
assert [x for x in bank if x["id"] == jan[0]["id"]][0]["felhasznalva"]
md = og.report(bank, errs)
assert "IDŐ" in md and "PÉNZ" in md
print("ötletgyűjtő OK:", len(ideas), "mag,", len(errs), "hiba,", units, "kvóta")

# gate: old names untouched, new names need tema/otlet + the mood rules
v = {"format": "film", "script": {"format": "film", "palette": "amber", "shots": [
    {"narration": "My son asked me to play. I said later.", "set": {"name": "den"},
     "actors": [{"look": "grandpa"}, {"look": "kid", "face": [[0, "hopeful"], [1, "sad"]], "props": {"r": "ball"}}]},
    {"narration": "What if he stops asking?", "set": {"name": "den", "rain": 0.5}},
    {"narration": "Then one night, he didn't ask.", "set": {"name": "apartment"}},
    {"narration": "Say yes.", "set": {"name": "den"}, "text": [{"box": "SAY YES."}]}]}}
assert tw.problems("forgatokonyvek/20261214-2350-03-x.json", v) == []
v["tema"] = "ido"; v["otlet"] = "sajat"
pr = tw.problems("forgatokonyvek/20261216-0000-01-x.json", v)
assert any("running OUT" in p for p in pr), pr
v["script"]["shots"][-1].setdefault("text", []).append({"t": 0, "dur": 1, "counter": [52, 9], "suffix": " SUNDAYS LEFT"})
assert tw.problems("forgatokonyvek/20261216-0000-01-x.json", v) == [], tw.problems("forgatokonyvek/20261216-0000-01-x.json", v)
print("történetíró kapu OK")
