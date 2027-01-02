"""Az újragyártás nem tarthat fel közzétételt: esedékes időpont előtt megáll, és a legkorábban kikerülő videóval kezd.
Futtatás: python3 tesztek/ujragyartas_teszt.py"""
import datetime as dt, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pipeline"))
import napi

NOW = dt.datetime(2026, 12, 24, 12, 0)
FMT = "%Y-%m-%dT%H:%M:%S"
at = lambda m: (NOW + dt.timedelta(minutes=m)).strftime(FMT)


def run(whens, film_min=20):
    """whens: a jóváhagyott videók időpontja percben -> a legyártott kulcsok sorrendje"""
    clock = {"m": 0}
    vids = [{"key": f"a{i}", "status": "approved", "when": at(m)} for i, m in enumerate(whens)]
    vids += [{"key": k, "status": "rerender", "version": 1, "title": k, **({"keep_slot": {"status": "approved", "when": at(s)}} if s else {})}
             for k, s in (("r1", 4000), ("r2", 3000), ("r3", None))]
    made = []
    def make(v, name):
        clock["m"] += film_min; made.append(v["key"]); return "x.mp4"
    def offer(v, mp4): v["status"] = "pending"
    def save(v): vids[[i["key"] for i in vids].index(v["key"])] = v
    napi.items, napi.save_item, napi.make_video, napi.offer = (lambda: list(vids)), save, make, offer
    napi.write_status = napi.notify = napi.add_history = lambda *a: None
    napi.latest_item = lambda k: None
    napi.now = lambda: NOW + dt.timedelta(minutes=clock["m"])
    napi.time = type("T", (), {"time": staticmethod(lambda: clock["m"] * 60)})
    napi.modosit()
    kept = {v["key"]: v.get("when") for v in vids if v["key"].startswith("r") and v["status"] == "approved"}
    assert all(kept[k] == at(s) for k, s in (("r1", 4000), ("r2", 3000)) if k in kept), kept
    return made


assert run([]) == ["r3", "r2", "r1"]            # a tulaj kérése elöl, utána a legkorábbi időpont
assert run([600]) == ["r3", "r2", "r1"]         # távoli időpont nem zavar
assert run([40]) == ["r3"]                      # 40 perc múlva közzététel: egy film még belefér
assert run([10]) == []                          # mindjárt közzététel: a következő futás gyárt
assert run([-5]) == []                          # a telepítés közben lett esedékes
assert run([-300]) == ["r3", "r2", "r1"]        # egy hibára futott, régi közzététel nem állítja le a gyártást
print("ujragyartas_teszt: OK")
