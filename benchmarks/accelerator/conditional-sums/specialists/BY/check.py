"""Compare short walls directly and large walls by discrete bisection."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def first(lo, hi, predicate):
    while lo < hi:
        x = (lo + hi) // 2
        if predicate(x):
            hi = x
        else:
            lo = x + 1
    return lo


def extent(p, zone, inside):
    n = p["n"]
    a, b, c = (p[zone + suffix] for suffix in ("_a", "_b", "_c"))

    def value(x):
        return (a * x + b) * x + c

    # Locate the first nondecreasing step, then search each monotone segment.
    pivot = first(0, n, lambda x: value(x + 1) >= value(x))
    start = first(0, pivot, lambda x: inside(value(x)))
    stop = first(pivot, n, lambda x: not inside(value(x)))
    return stop - start


def taper(p):
    # The generated door and radius never exceed five metres each.
    total = 0
    for x in range(11):
        if x >= p["n"]:
            continue
        if p["entry_a"] * x * x + p["entry_b"] * x + p["entry_c"] > 0:
            total += p["peak_mm"] - p["fall_mm"] * (x - p["door"])**2
    return total


def check_one(app, p, counts=None):
    before = p.copy()
    got = solve(p)
    assert type(got) is int and p == before
    if p["n"] <= 128:
        assert got == app.direct(p), p
    core = extent(p, "core", lambda v: v <= 0)
    ring = extent(p, "ring", lambda v: v < 0)
    assert 0 <= core <= ring <= p["n"]
    if counts is not None:
        assert (core, ring) == counts
    expected = (p["n"] * p["standard_mm"]
                + ring * (p["middle_mm"] - p["standard_mm"])
                + core * (p["feature_mm"] - p["middle_mm"]) + taper(p))
    assert got == expected, (p, got, expected)
    assert solve(p) == got and p == before


def check(path):
    spec = importlib.util.spec_from_file_location("gallery_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)

    tiny = 0
    for seed in range(-9, 11):
        for n in range(65):
            check_one(app, app.generate(seed, n))
            tiny += 1
    assert tiny >= 180

    # A 3-4-5 triangle includes both points at distance four.
    # A 7-24-25 triangle excludes both points at distance twenty-four.
    for n, depth, near, far, counts in ((35, 3, 5, 10, (9, 19)),
                                        (101, 7, 10, 25, (15, 47))):
        p = app.generate(93, n)
        centre = n // 2
        p.update(core_b=-2 * centre, ring_b=-2 * centre,
                 core_c=centre**2 + depth**2 - near**2,
                 ring_c=centre**2 + depth**2 - far**2)
        check_one(app, p, counts)

    # Force truncation on either side of the door and vary every taper radius.
    for n in (1, 2, 4, 6, 10, 11):
        for door in range(6):
            if door >= n:
                continue
            for radius in (2, 3, 4, 5):
                p = app.generate(101, n)
                p.update(door=door, entry_b=2 * door, entry_c=radius**2 - door**2,
                         peak_mm=p["fall_mm"] * radius**2)
                check_one(app, p)

    large = 0
    for n in (10**8 - 1, 10**8, 2**49 - 1, 2**49, 2**49 + 1,
              10**15 - 2, 10**15 - 1, 10**15):
        for seed in (-10**50, -11, 0, 16, 97, 2**100 + 1):
            p = app.generate(seed, n)
            check_one(app, p)
            a = dict(p, standard_mm=35, middle_mm=55, feature_mm=90)
            b = dict(p, standard_mm=40, middle_mm=60, feature_mm=95)
            assert solve(b) - solve(a) == 5 * n
            large += 1
    print("Verified", tiny, "tiny generated walls,", large, "large walls and boundary cases")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the application workload.py path")
    check(sys.argv[1])
