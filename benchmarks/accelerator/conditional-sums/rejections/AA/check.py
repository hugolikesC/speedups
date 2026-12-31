"""Check the fault locations as text and price both tariffs independently."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def main():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    assert bad == cases() and good == positive()
    labels = set()
    for examples, width in ((bad, 3), (good, 4)):
        for example in examples:
            assert type(example) is tuple and len(example) == width
            label, source, params = example[:3]
            assert type(label) is str and label.isascii() and label.isidentifier()
            assert label.islower() and label not in labels
            labels.add(label)
            assert type(source) is str and source.isascii() and len(source) < 1400
            assert source.isprintable() and source == source.strip()
            assert type(params) is dict and all(type(k) is str for k in params)
            assert all(type(v) is int for v in params.values())
            assert 0 <= params["n"] <= 100
            if width == 4:
                assert type(example[3]) is int and len(source) <= 1024

    # Each bad example changes just one designated fragment of a good one.
    changes = {
        "assignment": (0, " == ", " = "),
        "chained": (0, " == 0", " == 0 == 0"),
        "leftzero": (0, "a*x*x + b*x + c == 0", "0 == a*x*x + b*x + c"),
        "cutoff": (0, " == 0", " == 1"),
        "hexadecimal": (1, "15", "0xF"),
        "decimalpoint": (1, "15", "15.0"),
        "unaryplus": (1, "15", "+15"),
        "magnitude": (1, "-3", "-1000001"),
    }
    for label, source, params in bad:
        index, allowed, fault = changes[label]
        _, template, valid, _ = good[index]
        before, match, after = template.partition(allowed)
        assert match and allowed not in after
        assert source == before + fault + after and params == valid

    label, source, p, expected = good[0]
    assert label == "flat" and p == {"n": 8, "a": 1, "b": -6, "c": 5}
    assert source == "sum(24 if a*x*x + b*x + c == 0 else 9 for x in range(n))"
    bill = 0
    for x in range(p["n"]):
        score = (p["a"] * x + p["b"]) * x + p["c"]
        bill += 24 if score == 0 else 9
    # (x - 1)(x - 5) vanishes twice.
    assert bill == expected == 2 * 24 + 6 * 9

    label, source, p, expected = good[1]
    assert label == "rising" and p == {"n": 7, "u": 1, "v": -7, "w": 10}
    assert source == "sum(10 + 2*x + (15 if u*x*x + v*x + w < 0 else -3) for x in range(n))"
    bill = 0
    for x in range(p["n"]):
        score = (p["u"] * x + p["v"]) * x + p["w"]
        bill += 10 + 2 * x + (15 if score < 0 else -3)
    # (x - 2)(x - 5) is negative at positions three and four.
    assert bill == expected == 7 * 10 + 2 * 21 + 2 * 15 - 5 * 3
    print("Eight isolated violations and two corrected tariffs verified")


if __name__ == "__main__":
    main()
