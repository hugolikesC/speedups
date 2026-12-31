"""Verify the examples as text and count the corrected plans by hand."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def schema(examples, count, width, labels):
    assert type(examples) is tuple and len(examples) == count
    for case in examples:
        assert type(case) is tuple and len(case) == width
        label, source, params = case[:3]
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and label not in labels
        labels.add(label)
        assert type(source) is str and source.isascii() and source.isprintable()
        assert source.startswith("sum(") and source.endswith(" for x in range(n))")
        assert len(source) <= 1024
        assert type(params) is dict and len(params) <= 64
        for name, value in params.items():
            assert type(name) is str and name.isascii() and name.isidentifier()
            assert type(value) is int and abs(value) <= 1_000_000
        assert 0 < params["n"] <= 100
        if width == 4:
            assert type(case[3]) is int


def check_thresholds(bad, good):
    changes = {
        "strict": (0, "<", "1", {}),
        "negative": (0, "==", "-9", {}),
        "maximum": (0, ">", "1000000", {}),
        "named": (0, "<", "cutoff", {"cutoff": 6}),
        "inclusive": (1, ">=", "4", {}),
        "doubled": (1, "!=", "unit + unit", {"unit": 4}),
        "minusone": (1, "<=", "-1", {}),
        "moving": (1, ">=", "x*x + minimum", {"minimum": 1}),
    }
    for label, source, values in bad:
        group, op, right, extra = changes[label]
        _, corrected, params, _ = good[group]
        left, marker, tail = source.partition(" " + op + " " + right + " else ")
        assert marker and left + " " + op + " 0 else " + tail == corrected
        assert extra.keys().isdisjoint(params) and values == params | extra


def check_totals(good):
    (_, staff, p, first), (_, seats, q, second) = good
    assert set(p) == set(q) == set("abcdefghi") | {"n"}
    assert p["n"] == 10 and q["n"] == 7
    assert staff == ("sum(7 if a*x*x + b*x + c < 0 else (4 if d*x*x + e*x + f == 0 "
                     "else (2 if g*x*x + h*x + i > 0 else 1)) for x in range(n))")
    assert seats == ("sum((3 + x if a*x*x + b*x + c >= 0 else 1) * "
                     "(2 if d*x*x + e*x + f != 0 else 1) + "
                     "(3 if g*x*x + h*x + i <= 0 else 0) for x in range(n))")

    staff_total = 0
    for x in range(10):
        if (p["a"] * x + p["b"]) * x + p["c"] < 0:
            staff_total += 7
        elif (p["d"] * x + p["e"]) * x + p["f"] == 0:
            staff_total += 4
        elif (p["g"] * x + p["h"]) * x + p["i"] > 0:
            staff_total += 2
        else:
            staff_total += 1
    # Seven staff at slots 3 through 5, four at 1 and 7, two at 2 and 6.
    assert first == staff_total == 3 * 7 + 2 * 4 + 2 * 2 + 3

    seat_total = 0
    for x in range(7):
        row = 1
        if (q["a"] * x + q["b"]) * x + q["c"] >= 0:
            row = 3 + x
        if (q["d"] * x + q["e"]) * x + q["f"] != 0:
            row *= 2
        if (q["g"] * x + q["h"]) * x + q["i"] <= 0:
            row += 3
        seat_total += row
    # Double all 32 base seats except rows 2 and 4. Add three at 2 and 3.
    assert second == seat_total == 2 * 32 - 5 - 7 + 2 * 3


if __name__ == "__main__":
    bad, good = cases(), positive()
    labels = set()
    schema(bad, 8, 3, labels)
    schema(good, 2, 4, labels)
    check_thresholds(bad, good)
    check_totals(good)
    assert bad == cases() and good == positive()
    print("Eight threshold changes and two corrected totals verified")
