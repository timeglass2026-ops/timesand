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
assert film3d.hu_when("2026-12-28T12:41:00", "America/New_York") == "2026-12-28T12:41:00"     # 18:41 Budapest
assert film3d.hu_when("2026-12-28T19:30:00", "America/New_York") == "2026-12-29T06:30:00"     # 01:30 -> 12:30 Budapest
print("magyar teszt OK")
