"""Hungarian channel: plate translation + Hungarian post time.  python3 tesztek/magyar_teszt.py"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(R, "engine", "film3d"), os.path.join(R, "pipeline")]
import hu, film3d

tr = hu.Tr({"plates": {"SAME PAY.": "UGYANANNYI PÉNZ."}, "patterns": [["^([\\d,]+) FRIDAYS$", "\\1 PÉNTEK"]],
            "lines": ["Egy szék üresen maradt."]})
assert tr("SAME PAY.") == "UGYANANNYI PÉNZ."
assert tr("1,560 FRIDAYS") == "1 560 PÉNTEK"
assert tr("GRANDPA KNOWS") == hu.CHANNEL
assert tr("Z") == "Z" and tr("szék") == "szék" and not tr.missing
tr("SOMETHING NEW"); assert tr.missing == {"SOMETHING NEW"}
_u = []                                                    # Hungarian prime time: 12:15 / 19:30 Budapest +-10 min, one film a slot
_a = film3d.hu_when(_u, "2026-12-28T08:00:00", "America/New_York", "k1")   # 14:00 Budapest -> 19:30 today
_b = film3d.hu_when(_u, "2026-12-28T08:00:00", "America/New_York", "k1")   # next: 12:15 tomorrow
assert _a[:13] in ("2026-12-28T13", "2026-12-28T12") and _b[:10] == "2026-12-29" and _b[11:13] in ("06",), (_a, _b)
print("magyar teszt OK")
