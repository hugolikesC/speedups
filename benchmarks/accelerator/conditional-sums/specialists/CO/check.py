"""Check weekly rent by literal comparison and integer boundary searches."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("aisle_layout", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_search(p):
    n = p["n"]
    if n == 0:
        return 0

    def test(name, x):
        return (p[name + "_a"] * x + p[name + "_b"]) * x + p[name + "_c"]

    # Locate the minimum via first differences, without a root formula.
    left, right = 0, n - 1
    while left < right:
        mid = (left + right) // 2
        if test("view", mid) > test("view", mid + 1):
            left = mid + 1
        else:
            right = mid
    centre = left
    assert test("view", centre) <= 0

    left, right = 0, centre
    while left < right:
        mid = (left + right) // 2
        if test("view", mid) <= 0:
            right = mid
        else:
            left = mid + 1
    start = left
    left, right = centre, n
    while left < right:
        mid = (left + right) // 2
        if test("view", mid) > 0:
            right = mid
        else:
            left = mid + 1

    cuts = {0, n, start, left}
    for name in ("gate", "tier"):
        left, right = 0, n
        while left < right:
            mid = (left + right) // 2
            if test(name, mid) < 0:
                left = mid + 1
            else:
                right = mid
        cuts.add(left)
        if left < n:
            cuts.add(left + 1)
    points = sorted(cuts)
    total = 0
    for a, b in zip(points, points[1:]):
        if test("gate", a) != 0:
            rows = p["low_rows"] if test("tier", a) < 0 else p["tall_rows"]
            tariff = p["premium"] if test("view", a) <= 0 else p["regular"]
            total += (b - a) * p["bay_cm"] * rows * tariff
    return total


def check(p, expected):
    before = p.copy()
    result = solve(p)
    assert p == before
    assert type(result) is int and result == expected, (p, result, expected)
    assert result % p["bay_cm"] == 0
    bays = p["n"] - int(-p["gate_c"] < p["n"])
    assert bays * p["low_rows"] * p["regular"] <= result // p["bay_cm"]
    assert result // p["bay_cm"] <= bays * p["tall_rows"] * p["premium"]


def main(path):
    app = load_application(path)
    for seed in (-117, -31, -1, 0, 2, 3, 7, 11, 23, 30, 41, 2869):
        for n in range(32):
            p = app.generate(seed, n)
            literal = app.direct(p)
            assert by_search(p) == literal
            check(p, literal)

    # A 5-12-13 triangle includes both boundary centres, 21 and 45.
    # The taller shelves begin at 34 and the gate removes regular bay 52.
    p = app.generate(7, 80)
    check(p, 100 * (3 * (21*4 + 13*9) + 5 * (12*9 + 33*4)))
    check(app.generate(0, 4), 3240)
    tie = app.generate(30, 100)
    assert tie["gate_c"] == tie["tier_c"]
    check(tie, by_search(tie))

    for n in (2**40 + 1, 10**15 - 1, 10**15):
        for seed in (-10**18, -91, 0, 7, 23, 30, 42, 88, 10**18):
            p = app.generate(seed, n)
            check(p, by_search(p))
    print("All literal, boundary and large integer comparisons passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass workload.py as the only argument.")
    main(sys.argv[1])
