"""Check the specialist against the warehouse loop and a monotone sum."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("warehouse", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def value(expr, x):
    """Evaluate one day from the expression without using threshold formulas."""
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        test = a * x * x + b * x + c
        assert op in ("<", ">")
        take = test < 0 if op == "<" else test > 0
        return value(yes if take else no, x)
    op, left, right = expr
    a, b = value(left, x), value(right, x)
    assert op in ("+", "*")
    return a + b if op == "+" else a * b


def monotone_total(n, expr):
    # Daily pay never decreases. Equal endpoints certify a constant interval.
    def subtotal(lo, hi, left, right):
        if left == right:
            return left * (hi - lo)
        assert hi - lo >= 2 and left < right
        mid = (lo + hi) // 2
        return (subtotal(lo, mid, left, value(expr, mid - 1))
                + subtotal(mid, hi, value(expr, mid), right))

    if not n:
        return 0
    return subtotal(0, n, value(expr, 0), value(expr, n - 1))


def record_boundaries(expr, n, seen):
    if not n:
        return
    pallets, unit = expr[5][2][1:]
    forecast, limit = pallets[5:]
    change = -unit[2][4]
    today = value(forecast, n - 1)
    if today == 0:
        seen.add("exact zero")
    if today == limit:
        seen.add("exact cap")
    if change:
        before = value(forecast, change - 1)
        after = value(forecast, change)
        if before <= 0 < after:
            seen.add("rate at opening")
        if before < limit <= after:
            seen.add("rate at cap")
        if before <= 0 and after >= limit:
            seen.add("jump to cap")
        if 0 < before < after < limit:
            seen.add("rate inside rise")


def main(workload):
    seen = set()
    small = wide = 0
    seeds = (*range(32), -113, 2**135 + 29)
    for seed in seeds:
        for size in (*range(35), 53, 101):
            n, expr = workload.generate(seed, size)
            actual = solve(n, expr)
            expected = workload.direct(n, expr)
            assert n == size and type(actual) is int
            assert actual == expected == sum(value(expr, day) for day in range(n)), (
                seed, n, actual, expected)
            record_boundaries(expr, n, seen)
            small += 1

    required = {"exact zero", "exact cap", "rate at opening", "rate at cap",
                "jump to cap", "rate inside rise"}
    assert required <= seen, required - seen

    for seed in seeds[:32:4] + seeds[-2:]:
        for size in (10**6 + 7, 10**12 - 3, 10**15 - 1, 10**15):
            n, expr = workload.generate(seed, size)
            actual = solve(n, expr)
            expected = monotone_total(n, expr)
            assert n == size and type(actual) is int
            assert actual == expected, (seed, n, actual, expected)
            wide += 1
    print(small, "direct and literal checks,", wide, "large monotonicity checks passed")


if __name__ == "__main__":
    main(load_workload(sys.argv[1]))
