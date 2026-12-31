"""Check direct scans and independently locate changes by integer bisection."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load(path):
    spec = importlib.util.spec_from_file_location("assigned_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


def polynomial(test, x):
    return (test[2] * x + test[3]) * x + test[4]


def matches(test, x):
    value = polynomial(test, x)
    assert test[1] in ("<", "<=")
    return value < 0 or (value == 0 and test[1] == "<=")


def value_at(node, x):
    if type(node) is int:
        return node
    if node[0] == "if":
        return value_at(node[5] if matches(node, x) else node[6], x)
    a, b = value_at(node[1], x), value_at(node[2], x)
    assert node[0] in ("+", "*")
    return a + b if node[0] == "+" else a * b


def transitions(test, n):
    # Locate the discrete minimum from the slope, without extracting roots.
    assert test[2] > 0
    lo, hi = 0, n - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if polynomial(test, mid) <= polynomial(test, mid + 1):
            hi = mid
        else:
            lo = mid + 1
    pivot = lo
    if not matches(test, pivot):
        return ()

    outside, first = -1, pivot
    while first - outside > 1:
        mid = (outside + first) // 2
        if matches(test, mid):
            first = mid
        else:
            outside = mid
    last, stop = pivot, n
    while stop - last > 1:
        mid = (last + stop) // 2
        if matches(test, mid):
            last = mid
        else:
            stop = mid
    assert first == 0 or not matches(test, first - 1)
    assert stop == n or not matches(test, stop)
    assert matches(test, first) and matches(test, stop - 1)
    return first, stop


def reference(n, expr):
    if n == 0:
        return 0
    cuts = {0, n}
    pending = [expr]
    while pending:
        node = pending.pop()
        if type(node) is tuple:
            if node[0] == "if":
                cuts.update(transitions(node, n))
            pending.extend(node[-2:])
    points = sorted(cuts)
    total = 0
    for start, end in zip(points, points[1:]):
        cost = value_at(expr, start)
        assert cost == value_at(expr, end - 1) == value_at(expr, (start + end) // 2)
        total += (end - start) * cost
    return total


def check(workload):
    small = large = 0
    widths = (*range(30), 39, 40, 41, 61, 90, 127, 256, 503)
    for seed in range(-5, 5):
        for width in widths:
            n, expr = workload.generate(seed, width)
            actual = solve(n, expr)
            assert type(actual) is int
            assert actual == workload.direct(n, expr) == reference(n, expr), (seed, n)
            small += 1

    # On a two-pixel row the light reaches the second pixel exactly at
    # the excluded rim. Both pixels sit in the inclusive inner circle.
    n, expr = workload.generate(17, 2)
    _, inner, (_, maps, light) = expr
    assert polynomial(inner, 1) == polynomial(light, 1) == 0
    assert solve(n, expr) == inner[5] * (2 * maps + light[5])

    for seed in (-123, 0, 18, 407, 2222, 10**20 + 9):
        for width in (10**9 + 1, 2**48 + 35, 10**15 - 1, 10**15):
            n, expr = workload.generate(seed, width)
            actual = solve(n, expr)
            assert type(actual) is int and actual == reference(n, expr), (seed, n)
            large += 1
    print(f"{small} direct comparisons, an exact rim check and {large} large controls")


if __name__ == "__main__":
    check(load(sys.argv[1]))
