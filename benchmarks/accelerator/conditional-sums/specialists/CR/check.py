"""Check literal short calendars and locate long-run changes by bisection."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def first_true(lo, hi, predicate):
    while lo < hi:
        mid = (lo + hi) // 2
        if predicate(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def by_blocks(p):
    n = p["n"]
    if not n:
        return 0

    def value(name, x):
        return (p[name + "_a"] * x + p[name + "_b"]) * x + p[name + "_c"]

    # Search each side of the concave offer separately. The maximum
    # qualifies even if the two endpoint dates coincide.
    peak = p["offer_b"] // 2
    assert 0 <= peak < n and value("offer", peak) >= 0
    cuts = sorted({
        0, 1, n - 1, n,
        first_true(0, n, lambda x: value("early", x) >= 0),
        first_true(0, n, lambda x: value("rush", x) <= 0),
        first_true(0, peak, lambda x: value("offer", x) >= 0),
        first_true(peak, n, lambda x: value("offer", x) < 0),
    })

    def order(x):
        if value("early", x) < 0:
            half = p["early_half"]
        elif value("rush", x) <= 0:
            half = p["rush_half"]
        else:
            half = p["regular_half"]
        units = 3 if value("offer", x) >= 0 else 4
        charge = p["order_fee"] if value("waiver", x) else 0
        return units * half + charge

    total = 0
    for start, stop in zip(cuts, cuts[1:]):
        cents = order(start)
        assert cents == order(stop - 1)
        total += cents * (stop - start)
    return total


def verify(p, expected=None):
    original = p.copy()
    result = solve(p)
    assert type(result) is int and result == by_blocks(p)
    if expected is not None:
        assert result == expected
    assert p == original


def calendar(k, first, last):
    # Exactly 100k + 1 sessions. The two percentages become integer dates.
    return dict(n=100 * k + 1, early_half=1800, regular_half=2000,
                rush_half=1500, order_fee=150,
                early_a=0, early_b=1, early_c=-25 * k,
                rush_a=0, rush_b=-1, rush_c=83 * k + 1,
                offer_a=-1, offer_b=(first + last) * k, offer_c=-first * last * k * k,
                waiver_a=1, waiver_b=-100 * k, waiver_c=0)


def run(path):
    spec = importlib.util.spec_from_file_location("ticket_window", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)

    for i in range(345):
        n = (7 * i) % 23
        p = workload.generate((i - 170) * 8191, n)
        verify(p, workload.direct(p))
        if n == 0:
            assert solve(p) == 0
        if n == 1:
            assert solve(p) == 3 * p["rush_half"]
        if n == 2:
            assert solve(p) == 3 * p["regular_half"] + 4 * p["rush_half"]

    # Before promotion, 25k early, 58k + 1 ordinary and 17k rush orders
    # cost 761000k + 7850 cents including the fees. Subtract one half
    # fare per promoted order, counting both ends.
    for k in (1, 8, 10**8 + 1, 10**13 - 1):
        verify(calendar(k, 20, 27), 748000 * k + 5850)
        verify(calendar(k, 70, 89), 726000 * k + 5850)
        verify(calendar(k, 25, 32), 747000 * k + 5850)
    verify(calendar(1, 70, 84), 739350)

    for n in (99, 100, 101, 10**9 + 7, 10**15 - 1, 10**15):
        for seed in (0, 1, -173, 47, 802, 3919, 10**30 + 3):
            p = workload.generate(seed, n)
            verify(p)
            # Raising the fee leaves all ticket prices unchanged.
            low = solve(dict(p, order_fee=100))
            high = solve(dict(p, order_fee=300))
            assert high - low == 200 * (n - 2)
    print("Short literal calendars, exact price changes and large receipts passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass one workload.py path")
    run(sys.argv[1])
