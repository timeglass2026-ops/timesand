"""Story engine: orders from numbers, attention/depth/kit/money checks. python3 tesztek/iromotor_teszt.py"""
import copy, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import iromotor as M

# numbers in sentences
assert M.numbers("312,000 and two hundred and sixty thousand. Forty years, 5 thousand, nine kids") == [312000, 260000, 40, 5000, 9]
# money: 100 a month at 7% a year; paying ten years early beats paying thirty years late
early, late = dict(havi=100, befizet_ev=10), dict(havi=100, kesobb=10)
assert M.value(dict(kezdo=1000), 1, .07) == (1000, 1070)
assert M.value(early, 40, .07) == (12000, 130209) and M.value(late, 40, .07) == (36000, 116945)
assert M.value(dict(havi=100, elkolti=True), 10, .07) == (12000, 0)

# the first weeks' guessed 48 h numbers are not believed
assert M.reach(dict(views=1300, v48=93, estimate=True, age_h=675)) == 1300
assert M.reach(dict(views=60, v48=800, estimate=True, age_h=20)) is None and M.reach(dict(views=900, v48=850, age_h=90)) == 850

# orders: the theme that works gets more, every 4th is an investment film, nothing repeats next to itself
old = [dict(key=f"o{i}", title="o", format="film", topic="kids" if i % 2 else "partner", v48=2000 if i % 2 else 200, views=1, avg_pct=50, age_h=100, seconds=30) for i in range(20)]
trends = dict(top=[dict(title="He looked up from his phone #shorts", views_per_day=10 ** 6, views=5, url="u")])
d = M.build(old, [], [], trends, {}, [])
t = {x["tema"]: x["index"] for x in d["temak"]}
assert t["gyerek"] > 1.2 > .9 > t["hazassag"] and d["irj"] == M.STOCK
o = [x["tema"] for x in d["rendelesek"]]
assert "gyerek" in o[:2] and "hazassag" not in o[:3] and 1 <= o.count("befektetes") <= 2
assert all((a["tema"], a["motor"]) != (b["tema"], b["motor"]) and a["motor"] != b["motor"] for a, b in zip(d["rendelesek"], d["rendelesek"][1:]))
assert d["motivumok"]["felnez"]["peldak"][0]["cim"] == "He looked up from his phone"
# real 3D results outweigh the old look
new = [dict(key=f"n{i}", title="n", format="film3d", v48=3000, views=1, avg_pct=80, age_h=60, seconds=24) for i in range(6)]
d2 = M.build(old + new, [dict(key=f"n{i}", format="film3d", tema3d="hazassag", nyitas="titok") for i in range(6)], [], trends, {}, [])
assert max(d2["temak"], key=lambda x: x["index"])["tema"] == "hazassag" and d2["mert_3d"] == 6 and "3D: 6" in M.report(d2)
assert M.report(M.build([], [], [], {}, {}, []))                      # no data at all: still orders
# a filmed story does not wait any more
st = M.stories(); film = dict(key="k", format="film3d", script=dict(lines=st[-1][1]["lines"]))
assert len(M.split(st, [film])[0]) == len(st) - 1

# checks: every stored story passes, and each fault is found
good = {n: v for n, v in st if n not in M.LEGACY}
v0 = json.loads((M.STORIES / "20270105-grandson-shoes.json").read_text()) if (M.STORIES / "20270105-grandson-shoes.json").exists() else next(iter(good.values()))
assert good and all(M.problems(n, v) == [] for n, v in good.items())
def bad(word, change, v=v0):
    w = copy.deepcopy(v); change(w)
    assert any(word in x for x in M.problems("x.json", w)), (word, M.problems("x.json", w))
bad("line 2 asks", lambda v: v["lines"][1].update(say="Want to know why he can't?"))
bad("length", lambda v: [x.update(say="one two three four five six seven eight nine ten") for x in v["lines"]])
bad("esemeny", lambda v: v["lines"][1].pop("esemeny"))
bad("same question", lambda v: v["lines"][2].update(opens=v["lines"][0]["opens"]))
bad("sees it coming", lambda v: v["tippek"].__setitem__(0, v["csavar"]))
bad("cliche", lambda v: v.update(mag="Life is short so please cherish every moment with your family today"))
bad("change the feeling", lambda v: v["lines"][-2].update(erzelem=v["lines"][-3]["erzelem"]))
bad("does not exist", lambda v: v["lines"][0].update(hely="hold"))
bad("different places", lambda v: [x.update(hely="konyha", ido="night") for x in v["lines"]])
bad("motivum", lambda v: v.pop("motivum"))
m0 = next(v for v in good.values() if v.get("novekedes"))
bad("not ours", lambda v: M.sides(v["novekedes"])[0]["pontok"][-1].__setitem__(2, 999999), m0)
bad("do not contain", lambda v: v["lines"][3].update(say="It became nine hundred thousand dollars."), m0)
bad("0.08", lambda v: v["novekedes"].update(hozam=.12), m0)
bad("SAME growing", lambda v: [x.update(hely="konyha", ido="night") for x in v["lines"]], m0)
bad("not advice", lambda v: v.update(description="An invented story."), m0)
b = M.stock_problems([("a.json", v0), ("b.json", dict(v0))])
assert any("object" in x for x in b["b.json"]) and any("same turn" in x for x in b["b.json"])
print("OK")
