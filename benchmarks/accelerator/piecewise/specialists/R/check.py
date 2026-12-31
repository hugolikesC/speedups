"""Compare with the supplied loop and an independent bisection control."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load(path):
    spec = importlib.util.spec_from_file_location("print_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def polynomial(guard, x):
    return guard[2] * x * x + guard[3] * x + guard[4]


def boundary(guard, n):
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if polynomial(guard, mid) < 0:
            lo = mid + 1
        else:
            hi = mid
    assert polynomial(guard, lo) >= 0
    assert lo == 0 or polynomial(guard, lo - 1) < 0
    return lo


def point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        v = polynomial(tree, x)
        test = {"<": v < 0, ">=": v >= 0, "==": v == 0}[tree[1]]
        return point(tree[5] if test else tree[6], x)
    a = point(tree[1], x)
    b = point(tree[2], x)
    if tree[0] == "+":
        return a + b
    assert tree[0] == "*"
    return a * b


def control(n, expr, hits):
    if n == 0:
        return 0
    first = expr[1][2]
    second = first[6]
    start = boundary(first, n)
    end = boundary(second, n)
    assert 0 <= start <= end <= n
    if start == end:
        hits.add("coincident")
    if start < n and polynomial(first, start) == 0:
        hits.add("warranty")
    if end < n and polynomial(second, end) == 0:
        hits.add("heavy")

    # Isolate the invoice day, then add the endpoint averages of each run.
    assert polynomial(expr[2], n - 1) == 0
    cuts = sorted({0, start, end, n - 1, n})
    total = 0
    for lo, hi in zip(cuts, cuts[1:]):
        endpoints = point(expr, lo) + point(expr, hi - 1)
        subtotal, remainder = divmod((hi - lo) * endpoints, 2)
        assert not remainder
        total += subtotal
    return total


def check(module):
    hits = set()
    seeds = (-11, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 10**24)
    for seed in seeds:
        for n in range(33):
            size, expr = module.generate(seed, n)
            assert size == n
            got = solve(n, expr)
            assert type(got) is int
            assert got == module.direct(n, expr) == control(n, expr, hits), (seed, n)
    assert hits == {"coincident", "warranty", "heavy"}, hits
    for seed in seeds:
        for n in (10**6 + 7, 2**48, 10**15 - 1, 10**15):
            size, expr = module.generate(seed, n)
            assert size == n
            got = solve(n, expr)
            assert type(got) is int and got == control(n, expr, hits), (seed, n)


if __name__ == "__main__":
    check(load(sys.argv[1]))
