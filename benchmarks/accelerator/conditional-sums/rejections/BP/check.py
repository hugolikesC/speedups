"""Verify the two fixed source forms and their single-field corruptions."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def check_discount(source, p, expected):
    assert source == "sum((promo + x if a*x*x + b*x + c <= 0 else regular) for x in range(n))"
    assert p == dict(n=8, promo=10, regular=25, a=1, b=-7, c=10)
    total = 0
    for x in range(p["n"]):
        discount = (p["a"] * x + p["b"]) * x + p["c"] <= 0
        total += p["promo"] + x if discount else p["regular"]
    # (x - 2)(x - 5) includes both endpoints of the discount window.
    assert total == expected == 4 * 25 + 12 + 13 + 14 + 15


def check_loading(source, p, expected):
    assert source == ("sum(fee + (rush if a*x*x + b*x + c < 0 else "
                      "(gate if d*x*x + e*x + f == 0 else 0)) for x in range(n))")
    assert p == dict(n=8, fee=5, rush=4, gate=2, a=1, b=-8, c=12, d=-1, e=7, f=0)
    total = 0
    for x in range(p["n"]):
        total += p["fee"]
        if (p["a"] * x + p["b"]) * x + p["c"] < 0:
            total += p["rush"]
        elif (p["d"] * x + p["e"]) * x + p["f"] == 0:
            total += p["gate"]
    # (x - 2)(x - 6) is negative at 3, 4 and 5. The gate polynomial
    # x(7 - x) vanishes at the first and last slots.
    assert total == expected == 8 * 5 + 3 * 4 + 2 * 2


def main():
    controls, invalid = positive(), cases()
    assert type(controls) is tuple and len(controls) == 2
    assert type(invalid) is tuple and len(invalid) == 8
    labels = set()
    for group, width in ((controls, 4), (invalid, 3)):
        for item in group:
            assert type(item) is tuple and len(item) == width
            label, source, params = item[:3]
            assert type(label) is str and re.fullmatch("[a-z]+", label)
            assert label not in labels
            labels.add(label)
            assert type(source) is str and source.isascii() and len(source) <= 1024
            assert type(params) is dict and all(type(k) is str for k in params)
            assert set(params) == set(re.findall("[a-z]+", source)) - {
                "sum", "if", "else", "for", "in", "range", "x"
            }

    checks = {"discount": check_discount, "loading": check_loading}
    originals = {}
    for label, source, params, expected in controls:
        assert type(expected) is int
        assert all(type(x) is int and abs(x) <= 1000000 for x in params.values())
        assert 0 <= params["n"] <= 100
        checks[label](source, params, expected)
        originals[label] = (source, params)

    changes = {
        "boollead": ("discount", "a", True),
        "floatlinear": ("discount", "b", -7.0),
        "digittext": ("discount", "c", "10"),
        "listconstant": ("discount", "c", [10]),
        "fractionlead": ("loading", "d", -1.5),
        "tuplelinear": ("loading", "e", (7,)),
        "nullconstant": ("loading", "f", None),
        "boolzero": ("loading", "f", False),
    }
    for label, source, params in invalid:
        parent, field, wrong = changes[label]
        valid_source, original = originals[parent]
        assert source == valid_source and params.keys() == original.keys()
        # False, True and integral floats can compare equal to an int.
        changed = [k for k, v in params.items() if type(v) is not int or v != original[k]]
        assert changed == [field] and type(params[field]) is not int
        assert type(params[field]) is type(wrong) and params[field] == wrong
        if isinstance(wrong, (tuple, list)):
            assert type(params[field][0]) is int
    print("Checked eight isolated type violations and both corrected totals")


if __name__ == "__main__":
    main()
