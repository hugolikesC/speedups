"""Check the two fixed forms and isolate each bad value without running source."""

from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def defects(params, coefficients):
    bad = set()
    for key, value in params.items():
        if type(value) is not int:
            bad.add(key)
        elif key == "n":
            if not 0 <= value <= 10**15:
                bad.add(key)
        elif abs(value) > (10**30 if key in coefficients else 10**6):
            bad.add(key)
    return bad


def main():
    valid, invalid = positive(), cases()
    assert type(valid) is tuple and len(valid) == 2
    assert type(invalid) is tuple and len(invalid) == 8
    labels = set()
    for group, size in ((valid, 4), (invalid, 3)):
        for record in group:
            assert type(record) is tuple and len(record) == size
            label, source, params = record[:3]
            assert type(label) is str and re.fullmatch("[a-z]+", label)
            assert label not in labels
            labels.add(label)
            assert type(source) is str and source.isascii() and len(source) <= 1024
            assert type(params) is dict and all(type(k) is str for k in params)

    # Match the complete grammar of these fixtures by exact text.
    controls = {}
    for label, source, p, expected in valid:
        assert type(expected) is int and type(p["n"]) is int and 0 <= p["n"] <= 100
        if label == "prices":
            assert source == ("sum((promo + x if curve*x*x + tilt*x + shift <= 0 "
                              "else regular) for x in range(n))")
            assert p == dict(n=8, curve=1, tilt=-6, shift=5, promo=20, regular=30)
            coefficients = {"curve", "tilt", "shift"}
            hand = 5 * 20 + 15 + 3 * 30
        else:
            assert label == "seats"
            assert source == ("sum(cap - (reserve if bend*x*x + drift*x + gap < 0 "
                              "else 2*x) for x in range(n))")
            assert p == dict(n=2, bend=-10**30, drift=0, gap=10**30, cap=10**6, reserve=1)
            coefficients = {"bend", "drift", "gap"}
            hand = 2 * 10**6 - 2
        assert not defects(p, coefficients)
        total = 0
        for x in range(p["n"]):
            if label == "prices":
                score = (p["curve"] * x + p["tilt"]) * x + p["shift"]
                assert score == (x - 1) * (x - 5)
                total += p["promo"] + x if score <= 0 else p["regular"]
            else:
                score = (p["bend"] * x + p["drift"]) * x + p["gap"]
                assert score == 10**30 * (1 - x * x) and score >= 0
                total += p["cap"] - (p["reserve"] if score < 0 else 2 * x)
        assert total == hand == expected
        controls[source] = p, coefficients

    substitutions = {
        "boolstop": ("n", False),
        "boolcurve": ("curve", True),
        "boolreserve": ("reserve", True),
        "floattilt": ("tilt", -6.0),
        "textpromo": ("promo", "20"),
        "nulldrift": ("drift", None),
        "underbend": ("bend", -10**30 - 1),
        "overcap": ("cap", 10**6 + 1),
    }
    for label, source, p in invalid:
        correct, coefficients = controls[source]
        field, value = substitutions[label]
        assert p.keys() == correct.keys()
        assert type(p[field]) is type(value) and p[field] == value
        assert defects(p, coefficients) == {field}
        assert {**p, field: correct[field]} == correct
    print("OK  8 isolated violations and 2 verified controls")


if __name__ == "__main__":
    main()
