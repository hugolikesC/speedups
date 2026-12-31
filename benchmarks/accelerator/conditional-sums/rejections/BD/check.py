"""Check the records and compute both controls without running any source."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def check():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    seen = set()
    for records, width in ((bad, 3), (good, 4)):
        for record in records:
            assert type(record) is tuple and len(record) == width
            label, source, params = record[:3]
            assert type(label) is str and label.isascii() and label.isidentifier()
            assert label.islower() and label not in seen
            seen.add(label)
            assert type(source) is str and source.isascii() and len(source) <= 1024
            assert source.isprintable() and source.startswith("sum(") and source.endswith(")")
            assert type(params) is dict and 1 <= len(params) <= 64
            assert 0 <= params["n"] <= 100
            for key, value in params.items():
                assert type(key) is str and key.isascii() and key.isidentifier()
                if (label, key) == ("boolean", "rate"):
                    assert value is True
                else:
                    assert type(value) is int and abs(value) <= 1000000
            if width == 4:
                assert type(record[3]) is int

    (first, peak, a, total), (second, standby, b, charge) = good
    assert (first, second) == ("peak", "standby")
    assert peak == "sum((base + x if a*x*x + b*x + c <= 0 else base) for x in range(n))"
    assert standby == "sum((rate - x if p*x*x + q*x + r > 0 else reserve) for x in range(n))"
    assert a == dict(n=10, base=12, a=1, b=-9, c=14)
    assert b == dict(n=8, rate=20, reserve=9, p=-1, q=7, r=-10)

    # (x - 2)(x - 7) is nonpositive from 2 through 7, inclusive.
    subtotal = 0
    for hour in range(a["n"]):
        subtotal += a["base"]
        if 2 <= hour <= 7:
            subtotal += hour
    assert subtotal == total == 10 * 12 + 6 * (2 + 7) // 2

    # -(x - 2)(x - 5) is positive only at hours 3 and 4.
    subtotal = 0
    for hour in range(b["n"]):
        subtotal += b["rate"] - hour if 2 < hour < 5 else b["reserve"]
    assert subtotal == charge == 6 * 9 + 17 + 16

    # Compare literal differences only. The strings are never executed.
    assert bad == (
        ("renamed", peak.replace("x", "j"), a),
        ("slope", peak.replace("b*x", "b*base"), a),
        ("nested", peak[:-1] + " for j in range(n))", a),
        ("guard", peak[:-1] + " if x)", a),
        ("shifted", standby.replace("range(n)", "range(n + 1)"), b),
        ("missing", standby, {k: v for k, v in b.items() if k != "reserve"}),
        ("unused", standby, dict(b, shift=2)),
        ("boolean", standby, dict(b, rate=True)),
    )


if __name__ == "__main__":
    check()
