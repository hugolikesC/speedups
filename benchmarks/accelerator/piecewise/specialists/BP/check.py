"""Test direct dispatch and independently sum exact quadratic pieces."""

import importlib.util
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def condition(rule, x):
    return rule[2]*x*x + rule[3]*x + rule[4]


def value(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        z = condition(expr, x)
        assert expr[1] in (">", ">=")
        active = z > 0 if expr[1] == ">" else z >= 0
        return value(expr[5] if active else expr[6], x)
    op, left, right = expr
    a, b = value(left, x), value(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def first_inactive(rule, n):
    # Each backlog decreases strictly, before or after service.
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if condition(rule, mid) > 0:
            lo = mid + 1
        else:
            hi = mid
    assert lo == n or condition(rule, lo) <= 0
    assert lo == 0 or condition(rule, lo - 1) > 0
    return lo


def control(n, expr):
    _, booking, (_, queue, rate) = expr
    stop = first_inactive(booking, n)
    last_wait = first_inactive(queue, n)
    cuts = sorted({0, n, stop, last_wait, -rate[4]})
    total = 0
    for lo, hi in zip(cuts, cuts[1:]):
        # With fixed branch choices every daily amount is at most quadratic.
        length = hi - lo
        initial = value(expr, lo)
        total += length * initial
        if length >= 2:
            second = value(expr, lo + 1)
            total += comb(length, 2) * (second - initial)
        if length >= 3:
            curvature = value(expr, lo + 2) - 2*second + initial
            total += comb(length, 3) * curvature
            assert value(expr, hi-1) == (initial + (length-1) * (second-initial)
                                         + comb(length-1, 2) * curvature)
    return total, cuts, stop


def main(workload):
    short = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 15, 23, 42, 65, 103, 145)
    long = (10**12 + 9, 10**15 - 1, 10**15)
    seeds = (*range(40), -111, 10**26 + 5)
    filled = set()
    for seed in seeds:
        for n in short + long:
            size, expr = workload.generate(seed, n)
            assert size == n
            actual = solve(n, expr)
            expected, cuts, stop = control(n, expr)
            assert type(actual) is int and actual == expected, (seed, n)
            if n in short:
                assert actual == workload.direct(n, expr), (seed, n)
            else:
                filled.add(condition(expr[1], stop) == 0)
                # Adjacent prefix differences isolate the exact cost at each side.
                for cut in cuts:
                    for x in (cut - 1, cut):
                        if 0 <= x < n:
                            assert solve(x+1, expr) - solve(x, expr) == value(expr, x)
    assert filled == {False, True}
    print(f"Passed {len(seeds)*len(short)} short and {len(seeds)*len(long)} long cases.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    spec = importlib.util.spec_from_file_location("dispatch", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    main(workload)
