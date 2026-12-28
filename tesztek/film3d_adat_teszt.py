"""3D films from data: every film file is sound, the timeline fits the lines, the list of the kit is fresh. python3 tesztek/film3d_adat_teszt.py"""
import copy, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; E = ROOT / "engine" / "film3d"
sys.path.insert(0, str(E))
import adat, gyart, vazlat

films = adat.names(); assert films, "no films"
for n in films:
    f = adat.read(n); bad, _ = adat.check(f); assert not bad, (n, bad)
    shots, starts = adat.cut_of(f); T = sum(d for _, _, d, _ in shots)
    assert T <= 24.02 and starts == sorted(starts) and starts[-1] < T, (n, T, starts)
    assert all(adat.heard(f, s) is not None for _, s, _ in adat.expand(f))
assert len({adat.read(n)["no"] for n in films}) == len(films)

# a fault in the data is found before anything is drawn
f = adat.read(films[0])
def broken(change):
    g = copy.deepcopy(f); change(g); return adat.check(g)[0]
assert broken(lambda g: g["shots"][0].update(place="holdbazis"))
assert broken(lambda g: g["lines"][0].update(say="one two three four five six seven eight nine ten eleven"))
assert broken(lambda g: g["shots"][0]["cast"][0]["do"].append([0, "fly"]))
assert broken(lambda g: g.update(caption="A true story."))

# the queue item holds every line: the story engine finds the story of a film by them
gyart.sha = lambda p: "0" * 64
i = gyart.item(f, "a" * 40, "kesz/x.mp4", "k-1")
assert [l["say"] for l in i["script"]["lines"]] == [l["say"] for l in f["lines"]] and i["status"] == "erkezik" and i["tema3d"] == f["theme"]

# the list for the story writers is what the kit can do now
assert json.loads((E / "keszlet.json").read_text(encoding="utf8")) == json.loads(json.dumps(adat.kit_list())), "python3 engine/film3d/adat.py keszlet"

# a story becomes a first draft with all its lines
p = sorted((ROOT / "forgatokonyvek" / "3d").glob("2*.json"))[-1]; s = json.loads(p.read_text(encoding="utf8"))
d = vazlat.make("proba", str(p)); assert [l["say"] for l in d["lines"]] == [l["say"] for l in s["lines"]] and len(d["shots"]) >= 6
(E / "films" / "proba.json").unlink(missing_ok=True)
print("OK", len(films), "films")
