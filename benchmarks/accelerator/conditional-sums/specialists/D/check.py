"""Check small panels directly and locate large cutoffs by bisection."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def reference(p):
    n = p["n"]
    if n == 0:
        return 0

    def value(row, x):
        return (p[row + "_a"] * x + p[row + "_b"]) * x + p[row + "_c"]

    def count(row):
        # Positive entries form a prefix on the left and a suffix on the right.
        lo, hi = 0, (n + 1) // 2
        while lo < hi:
            x = (lo + hi) // 2
            if value(row, x) > 0:
                lo = x + 1
            else:
                hi = x
        left = lo
        lo, hi = (n + 1) // 2, n
        while lo < hi:
            x = (lo + hi) // 2
            if value(row, x) <= 0:
                lo = x + 1
            else:
                hi = x
        return left + n - lo

    ends = sum(value("end", x) == 0 for x in {0, n - 1})
    return perimeter(p, count("mid"), count("side"), ends)


def perimeter(p, squares, pairs, ends):
    return (squares * 4 * p["square"]
            + pairs * 4 * (p["slot_w"] + p["slot_h"])
            + ends * 2 * (p["fix_w"] + p["fix_h"]))


def check_one(app, p, hand=None):
    before = p.copy()
    answer = solve(p)
    assert type(answer) is int and p == before
    assert answer == reference(p), (p, answer)
    if p["n"] <= 64:
        assert answer == app.direct(p), (p, answer)
    if hand is not None:
        assert answer == perimeter(p, *hand)
    assert solve(p) == answer and p == before


def check(path):
    spec = importlib.util.spec_from_file_location("panel_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)

    tiny = 0
    for seed in range(-8, 9):
        for width in range(65):
            check_one(app, app.generate(seed, width))
            tiny += 1
    assert tiny >= 180

    # A single header slot survives when the two ends coincide.
    for n, counts in enumerate(((0, 0, 0), (0, 0, 1), (0, 2, 2),
                                (2, 2, 2), (2, 4, 2))):
        check_one(app, app.generate(27, n), counts)

    # A radius of five and offset of four leave a horizontal extent of three.
    # Odd displacements include both boundaries. Even ones miss both.
    for n, counts in ((14, (8, 10, 2)), (15, (10, 12, 2))):
        p = app.generate(71, n)
        p["mid_c"] = (n - 1)**2 - 25
        p["side_c"] = p["mid_c"] + 16
        check_one(app, p, counts)

    large = 0
    for n in (10**8 - 1, 10**8, 2**49 - 1, 2**49, 2**49 + 1,
              10**15 - 2, 10**15 - 1, 10**15):
        for seed in (-2**101, -1, 0, 19, 244, 10**48 + 23):
            p = app.generate(seed, n)
            check_one(app, p)
            # Complementary pairs have a combined width plus height of 37.
            other = dict(p, slot_w=28 - p["slot_w"], slot_h=9 - p["slot_h"])
            check_one(app, other)
            narrower = dict(p, slot_w=13, slot_h=5)
            wider = dict(p, slot_w=14, slot_h=5)
            assert solve(p) + solve(other) == solve(narrower) + solve(wider)
            assert solve(narrower) == solve(dict(p, slot_w=14, slot_h=4))
            large += 1
    print("Passed", tiny, "direct cases, seven hand checks and", large, "large panels")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the application workload.py path")
    check(sys.argv[1])
