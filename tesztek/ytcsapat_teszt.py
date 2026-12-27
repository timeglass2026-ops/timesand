"""python3 tesztek/ytcsapat_teszt.py: the YouTube team's automatic roles (length, retention, chapters, one fix)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pipeline"))
import ytcsapat as Y


def film(key, words, dur, status="posted", **k):
    n = words // 5
    return dict(key=key, title=f"Two dads. One ball {key}", status=status, format="film", duration=dur, posted_at="2026-12-20T10:00", created=key,
                timeline=[dict(i=i, start=i * dur / n, end=(i + 1) * dur / n, set="den") for i in range(n)],
                script=dict(shots=[dict(narration=f"line {i} is said here") for i in range(n)]), **k)


# a curve that starts at 140% (replays) and loses a third between 5 and 7 s of a 30 s film
curve = [[t / 100, 1.4 if t * .3 <= 5 else .9 if t * .3 >= 7 else 1.4 - .25 * (t * .3 - 5), 0] for t in range(1, 101)]
it = film("a", 60, 30)
assert abs(Y.held(curve, 30, 8) - .9 / 1.4) < .01
k = Y.leak(it, curve)
assert k["at"] == 5.0 and abs(k["loss"] - .357) < .03 and k["line"] == "line 2 is said here", k
assert Y.leak(it, []) is None and Y.leak(film("s", 60, 5), curve) is None

items = [film(str(i), 60, 36) for i in range(6)] + [film("w", 60, 40, "approved"), film("silent", 0, 24)]
assert Y.pace(items) == .6 and Y.budget(.6) == 53 and Y.budget(.9) == 45 and Y.pace([]) is None and Y.budget(None) is None
stats = {str(i): dict(curve=curve, views=900, averageViewPercentage=45, averageViewDuration=17) for i in range(6)}
d = Y.build(items, stats)
assert len(d["videos"]) == 6 and d["too_long"][0]["key"] == "w" and d["fix"].startswith("Túl hosszúak"), d["fix"]
assert "line 2" in Y.report(d) or "line 1" in Y.report(d)
assert Y.build([], {})["fix"].startswith("Még kevés") and Y.report(Y.build([], {}))

Y._saved_budget = lambda: (53, .6)
assert Y.problems("20261228-0343-01-x.json", film("n", 60, 0)) and not Y.problems("20261228-0343-01-x.json", film("n", 50, 0))
assert not Y.problems("20261220-0343-01-x.json", film("n", 60, 0)) and Y.advice("20261220-0343-01-x.json", film("n", 60, 0))
long_ = film("l", 60, 120, long=True, fejezetek=[dict(shot=0, cim="Two boys"), dict(shot=4, cim="The bill"), dict(shot=9, cim="Who came")])
assert Y.chapters(long_) == "0:00 Two boys\n0:40 The bill\n1:30 Who came", Y.chapters(long_)
assert Y.chapters(dict(long_, fejezetek=long_["fejezetek"][:2])) == "" and Y.chapters(dict(long_, long=False)) == ""
assert Y.chapters(dict(long_, fejezetek=[dict(shot=0, cim="a"), dict(shot=11, cim="b"), dict(shot=10, cim="c")], duration=112)) == ""
assert not Y.problems("20261228-0343-01-x.json", long_)
print("OK")
