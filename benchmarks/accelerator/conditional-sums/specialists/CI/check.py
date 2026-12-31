"""Check exact areas by locating sign changes independently of roots."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def by_segments(p):
    n = p["n"]
    points = {0, n}
    curves = []
    for name in ("aisle", "well", "beam"):
        a, b, c = (p[name + suffix] for suffix in ("_a", "_b", "_c"))
        curves.append((a, b, c))
        # On either side of the vertex, orient the values to increase
        # and search separately for nonnegative and positive values.
        split = min(n, max(0, (-b) // (2 * a) + 1))
        points.add(split)
        for left, right, sign in ((0, split, -a), (split, n, a)):
            for threshold in (0, 1):
                lo, hi = left, right
                while lo < hi:
                    x = (lo + hi) // 2
                    if sign * ((a * x + b) * x + c) >= threshold:
                        hi = x
                    else:
                        lo = x + 1
                points.add(lo)

    bounds = sorted(points)
    area = 0
    for start, stop in zip(bounds, bounds[1:]):
        aisle, well, beam = ((a * start + b) * start + c for a, b, c in curves)
        if aisle == 0:
            continue
        width = p["lanes"] * p["freight_dm"]
        if well < 0:
            width -= p["freight_dm"]
        if beam >= 0:
            width += 2 * p["car_dm"]
        area += width * 10 * (stop - start)
    return area


def verify(p):
    before = p.copy()
    area = solve(p)
    assert type(area) is int and area == by_segments(p)
    assert before == p and area >= 0 and area % 10 == 0
    delta = 1 if p["lanes"] < 5 else -1
    changed = {**p, "lanes": p["lanes"] + delta}
    assert solve(changed) - area == delta * 10 * max(0, p["n"] - 2) * p["freight_dm"]
    return area


def check(app):
    for seed in range(288):
        p = app.generate(seed, seed % 36)
        assert verify(p) == app.direct(p)
    for seed in (1, -52, 92, 213, 10101, 10**25 + 91):
        for n in (99, 100, 101, 1000003, 2**49, 10**15 - 1, 10**15):
            verify(app.generate(seed, n))

    # The entire inclusive beam interval is 2 through 8. The aisles
    # remove precisely those endpoints. Only strips 4 and 5 lose freight.
    p = {"n": 11, "lanes": 3, "freight_dm": 32, "car_dm": 24,
         "aisle_a": 1, "aisle_b": -10, "aisle_c": 16,
         "well_a": 1, "well_b": -9, "well_c": 18,
         "beam_a": -1, "beam_b": 10, "beam_c": -16}
    assert verify(p) == 10400
    # Shift the aisles to 1 and 7, leaving both boundary ties painted.
    assert verify({**p, "aisle_b": -8, "aisle_c": 7}) == 10880
    # Both well lips coincide with the aft aisle at strip one.
    assert verify({**p, "n": 3, "aisle_b": -1, "aisle_c": 0,
                   "well_b": -2, "well_c": 1, "beam_b": 2, "beam_c": -1}) == 960
    print("Checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    spec = importlib.util.spec_from_file_location("deck_workload", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
