"""Verify allowance exhaustion, the price change and the one-off grant."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load(path):
    spec = spec_from_file_location("preview_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def schedule(expr):
    _, (_, paid, price), credit = expr
    daily, excess = paid[6][5:]
    return daily[1], daily[2][1], excess[2], price[5], price[6], credit[5]


def exhaustion(expr):
    first, step, remaining, *_ = schedule(expr)
    # Even the slowest forecast uses 34 * (12 + 33) = 1530 previews.
    for day in range(34):
        remaining -= first + step * day
        if remaining <= 0:
            return day, remaining == 0
    raise AssertionError("allowance still available")


def control(n, expr):
    # Spend the allowance literally during the short opening period.
    # Only the daily amount and the allowance leaf are read from paid.
    first, step, remaining, intro, regular, grant = schedule(expr)
    spent = grant if n > 1 else 0
    opening = min(34, n)
    for day in range(opening):
        amount = first + day * step
        free = min(remaining, amount)
        remaining -= free
        spent += (amount - free) * (intro if 2 * day < n else regular)
    if n == opening:
        return spent
    assert remaining == 0

    # Pair the first and last amounts in each remaining arithmetic series.
    change = (n + 1) // 2
    for start, stop, rate in ((opening, change, intro), (max(change, opening), n, regular)):
        if start < stop:
            pair = (first + start * step) + (first + (stop - 1) * step)
            spent += rate * ((stop - start) * pair // 2)
    return spent


def check(app):
    small = large = 0
    coverage = set()
    for seed in (*range(64), -31, 10**30 + 17):
        day, exact = exhaustion(app.generate(seed, 1)[1])
        coverage.add(exact)
        sizes = {0, 1, 2, 3, 7, 33, 34, 35, 67, 68, 69, 123}
        # Move the end of the term and the rate boundary across exhaustion.
        for center in (day, 2 * day):
            sizes.update(range(center - 1, center + 3))
        for n in sorted(sizes):
            count, expr = app.generate(seed, n)
            assert count == n
            actual = solve(n, expr)
            expected = app.direct(n, expr)
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)
            assert expected == control(n, expr), (seed, n)
            small += 1
        for n in (10**9 + 3, 10**12, 10**15 - 1, 10**15):
            _, expr = app.generate(seed, n)
            actual = solve(n, expr)
            expected = control(n, expr)
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)
            large += 1
    assert coverage == {True, False} and small >= 230
    print("Verified", small, "direct comparisons and", large, "large controls")


if __name__ == "__main__":
    check(load(sys.argv[1]))
