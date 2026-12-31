"""Verify short sums literally and long runs by monotone searches."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def first_true(lo, hi, test):
    while lo < hi:
        middle = (lo + hi) // 2
        if test(middle):
            hi = middle
        else:
            lo = middle + 1
    return lo


def boundary_oracle(p):
    n = p["n"]

    def transition(gap):
        return first_true(0, n, lambda x: (p["curve"] * x + p["slope"]) * x + gap <= 0)

    def vent(x):
        return (p["arch"] * x + p["span"]) * x + p["vent_gap"]

    gentle_end = transition(p["wet_gap"])
    main_end = transition(p["dry_gap"])
    middle = n // 2
    opening = first_true(0, middle, lambda x: vent(x) >= 0)
    closing = first_true(middle, n, lambda x: vent(x) < 0)
    return (n * (p["controller"] + p["idle"])
            + gentle_end * (p["gentle"] - p["main_fan"])
            + main_end * (p["main_fan"] - p["idle"])
            + (closing - opening) * p["exhaust"])


def verify(p):
    before = p.copy()
    result = solve(p)
    assert type(result) is int and result == boundary_oracle(p)
    assert p == before
    return result


def check(app):
    # Only these bounded tiny cases invoke the literal workload.
    for seed in range(256):
        p = app.generate(seed, seed % 32)
        assert verify(p) == app.direct(p)

    for seed in (0, 7, -31, 12000, 10**35 + 17):
        for n in (99, 100, 101, 1000003, (1 << 49) + 1, 10**15 - 1, 10**15):
            verify(app.generate(seed, n))

    # Wet and dry equalities at 2k and 7k change mode immediately.
    # Exhaust includes both endpoints 2k and 8k, even at full scale.
    for k in (1, 2, 13, 10**14):
        n = 10 * k
        p = {"n": n, "controller": 10, "gentle": 20, "main_fan": 50,
             "idle": 5, "exhaust": 100, "curve": 1, "slope": -2 * n,
             "wet_gap": 36 * k * k, "dry_gap": 91 * k * k, "arch": -1,
             "span": n, "vent_gap": -16 * k * k}
        total = verify(p)
        assert total == 1005 * k + 100
        for field, minutes in (("controller", n), ("gentle", 2 * k),
                               ("main_fan", 5 * k), ("idle", 3 * k),
                               ("exhaust", 6 * k + 1)):
            assert verify({**p, field: p[field] + 1}) - total == minutes
    print("Checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    spec = importlib.util.spec_from_file_location("cabinet_workload", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
