"""Compare literal credits and locate each boundary by integer bisection."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def first_true(low, stop, test):
    while low < stop:
        mid = (low + stop) // 2
        if test(mid):
            stop = mid
        else:
            low = mid + 1
    return low


def endpoints(params, prefix):
    a, b, c = (params[prefix + part] for part in ("_a", "_b", "_c"))

    def value(x):
        return (a * x + b) * x + c

    center = -b // (2 * a)
    left = first_true(0, center + 1, lambda x: value(x) <= 0)
    right = first_true(center, params["n"], lambda x: value(x) > 0) - 1
    assert 0 <= left <= center <= right < params["n"]
    assert value(left) == value(right) == 0
    assert value(left - 1) > 0 and value(right + 1) > 0
    return left, right


def independent(params):
    n = params["n"]
    if n == 0:
        return 0
    left, right = endpoints(params, "lot")
    inspections = set(endpoints(params, "test"))
    waived = sum(left <= x <= right for x in inspections)
    panels = (right + 1 - left - waived) * params["doors"]

    def quantity(x):
        return (params["qty_a"] * x + params["qty_b"]) * x + params["qty_c"]

    start = first_true(0, n, lambda x: quantity(x) >= 0)
    credited = 0
    if start < n:
        first_payment = start + 1 if quantity(start) == 0 else 1
        credited = first_payment + n - start - 1
    hardware = credited * params["doors"] * params["hinges"]
    return panels * params["panel_cents"] + hardware * params["hinge_cents"]


def check(workload):
    coverage = set()
    for seed in range(-3, 21):
        for n in (0, 1, 2, 3, 4, 5, 7, 10, 11, 12, 13, 14, 17, 24, 37, 65, 98):
            params = workload.generate(seed, n)
            saved = params.copy()
            actual = solve(params)
            assert params == saved and type(actual) is int
            assert actual == workload.direct(params) == independent(params)
            if n:
                lo, hi = endpoints(params, "lot")
                early, late = endpoints(params, "test")
                coverage.add(("span", min(hi - lo, 2)))
                coverage.add(("edge", early == lo or late == hi))
                delta = n - 1 + params["qty_c"]
                coverage.add(("minimum", (delta > 0) - (delta < 0)))
            if n <= 3:
                assert actual == 0
    assert {("span", x) for x in (0, 1, 2)} <= coverage
    assert {("edge", False), ("edge", True)} <= coverage
    assert {("minimum", x) for x in (-1, 0, 1)} <= coverage

    for n in (2**49 + 1, 10**15 - 1, 10**15):
        for seed in range(32):
            params = workload.generate(seed, n)
            actual = solve(params)
            assert type(actual) is int and actual == independent(params)
            assert actual > 2**53 and actual % params["doors"] == 0


if __name__ == "__main__":
    filename, = sys.argv[1:]
    spec = importlib.util.spec_from_file_location("workload", filename)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
