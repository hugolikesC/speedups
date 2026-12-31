"""Compare the quote totals with literal small jobs and boundary searches."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def by_search(p):
    """Locate both changes of each condition without extracting roots."""
    n = p["n"]
    if not n:
        return 0

    def polynomial(name, x):
        return (p[name + "_a"] * x + p[name + "_b"]) * x + p[name + "_c"]

    cuts = {0, n}
    for name, threshold in (("set", -1), ("quiet", 0), ("sun", 0)):
        assert p[name + "_a"] == 1
        center = min(n - 1, max(0, -p[name + "_b"] // 2))
        if polynomial(name, center) > threshold:
            continue

        # On the left the polynomial decreases and on the right it rises.
        lo, hi = -1, center
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if polynomial(name, mid) <= threshold:
                hi = mid
            else:
                lo = mid
        cuts.add(hi)

        lo, hi = center, n
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if polynomial(name, mid) <= threshold:
                lo = mid
            else:
                hi = mid
        cuts.add(hi)

    boundaries = sorted(cuts)
    total = 0
    for x, stop in zip(boundaries, boundaries[1:]):
        cents = p["session"]
        if polynomial("set", x) < 0:
            cents -= p["set_credit"]
        elif polynomial("quiet", x) <= 0:
            cents -= p["quiet_credit"]
        if polynomial("sun", x) > 0:
            cents += p["lamp_fee"]
        total += (stop - x) * cents
    return total


def compare(workload, params):
    before = params.copy()
    expected = by_search(params)
    if params["n"] <= 100:
        assert workload.direct(params) == expected
    result = solve(params)
    assert type(result) is int and result == expected
    assert params == before
    return result


def check(workload):
    for seed in range(288):
        p = workload.generate(seed, seed % 96)
        result = compare(workload, p)
        if p["n"] <= 2:
            # Empty set interval, quiet and daylight cover every start.
            assert result == p["n"] * (p["session"] - p["quiet_credit"])

    # Opening at 23, removal at 42, quiet from 37 through 63, and
    # daylight from 20 through 80. The 5 overlapping starts get one credit.
    p = workload.generate(3, 100)
    p.update(set_b=-64, set_c=22*42, quiet_b=-100, quiet_c=37*63, sun_b=-100, sun_c=20*80)
    assert compare(workload, p) == (
        100*p["session"] - 19*p["set_credit"] - 22*p["quiet_credit"] + 39*p["lamp_fee"]
    )

    for seed in range(16):
        small = compare(workload, workload.generate(seed, 100))
        large = workload.generate(seed, 10**15)
        scale = 10**13
        # Scaling a percentage-exact grid leaves one inclusive quiet
        # endpoint and one inclusive daylight endpoint to account for.
        correction = (scale - 1) * (large["quiet_credit"] + large["lamp_fee"])
        assert compare(workload, large) == scale * small + correction
        for n in (10**15 - 1, 2**49 + 1, 10**12 + 7):
            compare(workload, workload.generate(seed, n))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the workload file as the only argument.")
    spec = importlib.util.spec_from_file_location("studio_application", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
    print("Checks passed.")
