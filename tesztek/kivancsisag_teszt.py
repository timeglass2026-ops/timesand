"""python3 tesztek/kivancsisag_teszt.py: the curiosity checks (open questions, first line, title, silences)"""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pipeline"))
import kivancsisag as K

LINES = ["One seat stayed empty. It was mine.", "Want to know what I was doing instead?", "Nineteen eighty-one. Her first school play.",
         "I was closing a deal. Twenty minutes, I said.", "She looked at that seat the whole play.", "I drove like a madman. Too late.",
         "The lights were already off.", "She's fifty-two now. She still remembers that seat.", "The deal? I forgot it. Be in the seat."]
GOOD = {"format": "film", "title": "Why was one seat empty at her school play?", "horog": "ures_hely", "script": {"shots": [{"narration": x} for x in LINES]},
        "hurkok": [{"nyit": 0, "kerdes": "Did she ever forgive him?", "zar": 7}, {"nyit": 0, "kerdes": "Why wasn't he there?", "zar": 3},
                   {"nyit": 3, "kerdes": "Will he make it in time?", "zar": 6}, {"nyit": 6, "kerdes": "Was the deal worth it?", "zar": 8}]}
P = "2026-12-28-1.json"


def bad(change, word):
    v = copy.deepcopy(GOOD)
    change(v)
    got = K.problems(P, v)
    assert any(word in x for x in got), (word, got)


assert K.problems(P, GOOD) == [], K.problems(P, GOOD)
assert K.problems("2026-12-20-1.json", {"format": "film"}) == []                       # older stock is left alone
bad(lambda v: v.pop("hurkok"), "hurkok")
bad(lambda v: v["hurkok"].__setitem__(0, {"nyit": 0, "kerdes": "Did she forgive him?", "zar": 4}), "big question")
bad(lambda v: v.update(hurkok=v["hurkok"][:1]), "no new question")
bad(lambda v: v["hurkok"].__setitem__(1, {"nyit": 5, "kerdes": "Why wasn't he there?", "zar": 3}), "nyit < zar")
slow = copy.deepcopy(GOOD)
slow["script"]["shots"][0]["narration"] = "Today let me tell you an important story about responsibility"
assert K.problems(P, slow) == [] and any(x.startswith("hook:") for x in K.advice(P, slow))      # a tip, never a refusal
bad(lambda v: v.update(title="The amazing lesson"), "vague")
bad(lambda v: v.update(title="One seat stayed empty and it was mine"), "same as the first line")
bad(lambda v: v.update(title="x" * 70), "phone")
bad(lambda v: v.pop("horog"), "horog")
low = {k: K.hookscore(e.split(": ", 1)[1]) for k, e in K.HOROG.items()}
assert len(low) == 21 and all(s >= 7 for s, _ in low.values()), {k: x for k, x in low.items() if x[0] < 7}
assert K.stock_problems([(P, GOOD), ("2026-12-28-2.json", GOOD)])
assert K.dead_air([("a", 0, 1), ("b", 3, 4)], 4.5) == [(1, 3)]
print("OK")
