"""Independent invoice checks for small and very long consists."""

import importlib.util
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def segmented(params):
    # Recover the actual roots independently of the adjacency shortcut.
    # Cuts on both sides of each root preserve endpoint ties.
    n = params["n"]
    cuts = {0, n}
    for kind in ("end", "meal"):
        a, b, c = (params[kind + suffix] for suffix in ("_a", "_b", "_c"))
        disc = b * b - 4 * a * c
        gap = isqrt(disc)
        assert gap * gap == disc
        for numerator in (-b - gap, -b + gap):
            root, remainder = divmod(numerator, 2 * a)
            assert not remainder
            if 0 <= root < n:
                cuts.update((root, root + 1))
    assert params["wait_a"] == 0 and params["wait_b"] == 1
    cuts.add(min(n, 1 - params["wait_c"]))

    def price(x):
        def polynomial(kind):
            return ((params[kind + "_a"] * x + params[kind + "_b"]) * x
                    + params[kind + "_c"])

        cents = params["wash"]
        if polynomial("end") == 0:
            cents += params["cab_fee"]
        elif polynomial("meal") <= 0:
            cents += params["cafe_fee"]
        if polynomial("wait") > 0:
            cents += params["hold_rate"] * params["minutes"] * (x + params["wait_c"])
        return cents

    # Each span has fixed branches and an affine invoice per car.
    ordered = sorted(cuts)
    total = 0
    for lo, hi in zip(ordered, ordered[1:]):
        twice = (hi - lo) * (price(lo) + price(hi - 1))
        assert twice % 2 == 0
        total += twice // 2
    return total


def verify(p):
    original = p.copy()
    got = solve(p)
    assert p == original
    assert type(got) is int and got == segmented(p)
    return got


def check(workload):
    patterns = set()
    for seed in range(-12, 12):
        for n in range(17):
            p = workload.generate(seed, n)
            got = verify(p)
            assert got == workload.direct(p), (seed, n)
            if n >= 3:
                patterns.add((p["wait_c"], p["meal_b"] ** 2 - 4 * p["meal_c"]))
    assert patterns == {(w, d) for w in (-4, -3, -2, -1) for d in (0, 1)}

    # Five washes cost 12000 cents and two cabs cost 1100. Positions
    # three and four add one and two billable cycles at 24 cents each.
    sample = workload.generate(11, 5)
    sample.update(wash=2400, cab_fee=550, cafe_fee=1600, hold_rate=4,
                  minutes=6, wait_c=-2, meal_b=-5, meal_c=6)
    assert workload.direct(sample) == verify(sample) == 16372
    single = dict(sample, meal_b=-4, meal_c=4)
    assert workload.direct(single) == verify(single) == 14772

    for n in (10**9 + 1, 10**15 - 2, 10**15 - 1, 10**15):
        for seed in (-81, -9, 0, 4, 91, 302):
            p = workload.generate(seed, n)
            got = verify(p)
            # One extra free cycle removes a charge from each car
            # previously subject to any waiting charge.
            delta = -1 if p["wait_c"] > -4 else 1
            shifted = dict(p, wait_c=p["wait_c"] + delta)
            affected = n + min(p["wait_c"], shifted["wait_c"])
            difference = delta * affected * p["hold_rate"] * p["minutes"]
            assert verify(shifted) - got == difference


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the assigned workload.py")
    spec = importlib.util.spec_from_file_location("application", sys.argv[1])
    application = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(application)
    check(application)
    print("OK")
