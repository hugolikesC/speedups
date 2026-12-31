"""Check the booking quote against literal slots and independent sign searches."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_application(path):
    spec = spec_from_file_location("venue_quote", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def polynomial(p, tag, x):
    return (p[tag + "a"] * x + p[tag + "b"]) * x + p[tag + "c"]


def charge(p, x):
    count = p["courts"]
    if polynomial(p, "h", x) <= 0:
        count += p["extra"]
    price = p["peak"] if polynomial(p, "p", x) >= 0 else p["base"]
    discount = p["step"] * x if polynomial(p, "d", x) < 0 else p["ceiling"]
    cents = count * (price - discount)
    if polynomial(p, "s", x) > 0:
        cents += p["attendant"]
    if polynomial(p, "k", x) == 0:
        cents += p["key_fee"]
    return cents


def by_sign(p):
    n = p["n"]
    if not n:
        return 0
    cuts = {0, n}
    for tag in "hpdsk":
        a, b = p[tag + "a"], p[tag + "b"]
        # Here every vertex is integral or half-integral. From its floor
        # to the right, and on its left, the sampled values are monotone.
        vertex = min(n - 1, max(0, -b // (2 * a))) if a else 0
        for begin, end in ((0, vertex + 1), (vertex, n)):
            increasing = polynomial(p, tag, begin) <= polynomial(p, tag, end - 1)
            sign = 1 if increasing else -1
            # Find the first nonnegative and first positive value of the
            # increasing sequence. This isolates equality at either end.
            for target in (0, 1):
                lo, hi = begin, end
                while lo < hi:
                    mid = (lo + hi) // 2
                    if sign * polynomial(p, tag, mid) < target:
                        lo = mid + 1
                    else:
                        hi = mid
                cuts.add(lo)

    # The actual per-slot charge is affine between these changes.
    points = sorted(cuts)
    total = 0
    for start, stop in zip(points, points[1:]):
        twice = (stop - start) * (charge(p, start) + charge(p, stop - 1))
        assert twice % 2 == 0
        total += twice // 2
    return total


def verify(p):
    before = p.copy()
    value = solve(p)
    assert p == before and type(value) is int
    assert value == by_sign(p)
    # A key charge affects zero, one or two distinct slots.
    delta = 50 if p["key_fee"] < 1250 else -50
    revised = dict(p, key_fee=p["key_fee"] + delta)
    assert solve(revised) - value == min(p["n"], 2) * delta
    return value


def main(path):
    app = load_application(path)
    count = 0
    tie = False
    for seed in (None, *range(-12, 13)):
        for n in (0, 1, 2, 3, 4, 6, 9, 13, 17, 24, 29, 32):
            p = app.generate(seed, n)
            value = verify(p)
            assert value == app.direct(p)
            if n == 0:
                assert value == 0
            if n == 1:
                assert value == (p["courts"] + p["extra"]) * p["peak"] + p["key_fee"]
            if p["ceiling"] % p["step"] == 0 and p["ceiling"] // p["step"] < n:
                tie = True
            count += 1
    assert tie

    # Larger bookings use only the independent logarithmic search.
    for seed in (-937, 0, 29, 170, 10**21 + 63):
        for n in (45, 89, 193, 271, 2**40 + 1, 10**15 - 1, 10**15):
            verify(app.generate(seed, n))
    print("Passed", count, "literal checks and 35 extended sign-search checks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("provide the workload as the only argument")
    main(sys.argv[1])
