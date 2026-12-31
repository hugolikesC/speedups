"""Compare small runs literally and bisect changes in large runs."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def by_sections(p):
    """Split each quadratic at its minimum before comparing endpoints."""
    n = p["n"]

    def flags(x):
        return (
            p["fragile_a"]*x*x + p["fragile_b"]*x + p["fragile_c"] <= 0,
            p["tier_a"]*x*x + p["tier_b"]*x + p["tier_c"] >= 0,
            p["gift_a"]*x*x + p["gift_b"]*x + p["gift_c"] < 0,
        )

    def subtotal(left, stop):
        if left == stop:
            return 0
        start = flags(left)
        if start == flags(stop - 1):
            fragile, discounted, gift = start
            sheets = p["reinforced"] if fragile else p["standard"]
            rate = p["bulk_rate"] if discounted else p["first_rate"]
            cents = p["carton"] + sheets*rate + (p["sleeve"] if gift else 0)
            return cents*(stop - left)
        mid = (left + stop) // 2
        return subtotal(left, mid) + subtotal(mid, stop)

    # All three conditions are monotone on each of these pieces.
    a, b = sorted((-p["fragile_b"] // 2, -p["gift_b"] // 2))
    assert 0 <= a <= b <= n
    return subtotal(0, a) + subtotal(a, b) + subtotal(b, n)


def verify(p, expected=None):
    original = p.copy()
    result = solve(p)
    assert type(result) is int
    if expected is not None:
        assert result == expected
    assert p == original
    assert result == by_sections(p)


def fixed_agreement(k):
    left, right = 20*k, 65*k
    lower, upper = 40*k - 1, 89*k + 1
    return dict(n=100*k, carton=40, standard=1, reinforced=3,
                first_rate=8, bulk_rate=6, sleeve=20,
                fragile_a=1, fragile_b=-(left + right), fragile_c=left*right,
                tier_a=0, tier_b=1, tier_c=-50*k,
                gift_a=1, gift_b=-(lower + upper), gift_c=lower*upper)


def run(path):
    spec = importlib.util.spec_from_file_location("packing", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for trial in range(340):
        n = (11*trial + 7) % 17
        p = workload.generate(7919*(trial - 172), n)
        verify(p, workload.direct(p))
        if n == 0:
            assert solve(p) == 0
        elif n == 1:
            assert solve(p) == p["carton"] + p["reinforced"]*p["first_rate"] + p["sleeve"]

    # A two-parcel fragile block with a gift only at the last position.
    # The discount starts either at the final endpoint or beyond the run.
    pair = fixed_agreement(1)
    pair.update(n=2, fragile_b=-1, fragile_c=0, gift_b=-2, gift_c=0, tier_c=-1)
    verify(pair, 142)
    verify(dict(pair, tier_c=-2), 148)

    # Each extra hundred parcels adds 4000 carton cents, 980 sleeve
    # cents and 1360 padding cents. Inclusive endpoints add 20 and 12.
    for k in (1, 2, 101, 10**13 - 1, 10**13):
        verify(fixed_agreement(k), 6340*k + 32)

    for n in (99, 101, 10**9 + 3, 10**15 - 1, 10**15):
        for seed in (-991, -1, 0, 27, 911, 10**22 + 15):
            p = workload.generate(seed, n)
            verify(p)
    print("Small literal sums, fixed agreements and large boundary checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass one workload.py path")
    run(sys.argv[1])
