"""Compare short rows literally and long rows by discrete convex search."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def polynomial(test, x):
    return test[2] * x**2 + test[3] * x + test[4]


def hit(test, x):
    value = polynomial(test, x)
    if test[1] == "<":
        return value < 0
    assert test[1] == "<="
    return value <= 0


def window(test, n):
    """Find the true interval without extracting any centre or radius."""
    if not n:
        return 0, 0
    lo, hi = 0, n - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if polynomial(test, mid) <= polynomial(test, mid + 1):
            hi = mid
        else:
            lo = mid + 1
    minimum = lo
    if not hit(test, minimum):
        return 0, 0

    a, b = -1, minimum
    while b - a > 1:
        mid = (a + b) // 2
        if hit(test, mid):
            b = mid
        else:
            a = mid
    start = b
    a, b = minimum, n
    while b - a > 1:
        mid = (a + b) // 2
        if hit(test, mid):
            a = mid
        else:
            b = mid
    assert hit(test, start) and hit(test, b - 1)
    assert start == 0 or not hit(test, start - 1)
    assert b == n or not hit(test, b)
    return start, b


def price(e, x):
    if type(e) is int:
        return e
    if e[0] == "+":
        return price(e[1], x) + price(e[2], x)
    assert e[0] == "if"
    return price(e[5] if hit(e, x) else e[6], x)


def control(n, expr):
    _, colour, finish = expr
    cuts = {0, n}
    for test in (colour, colour[5], finish):
        cuts.update(window(test, n))
    edges = sorted(cuts)
    total = 0
    for start, end in zip(edges, edges[1:]):
        cost = price(expr, start)
        assert cost == price(expr, end - 1)
        total += (end - start) * cost
    return total


def representatives(generate):
    # At width 100 the outer constant distinguishes all 28 row heights.
    seeds = {}
    for seed in range(1024):
        _, expr = generate(seed, 100)
        seeds.setdefault(expr[1][4], seed)
        if len(seeds) == 28:
            break
    assert len(seeds) == 28
    return tuple(seeds.values())


def main():
    spec = importlib.util.spec_from_file_location("tile_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    short = (
        0, 1, 2, 3, 4, 5, 9, 10, 11, 19, 20, 21,
        24, 25, 49, 50, 51, 99, 100, 101, 137, 257,
    )
    long = (10**12 + 37, 10**15 - 23, 10**15 - 1, 10**15)
    seeds = representatives(workload.generate)
    foil_shapes = set()
    for seed in seeds:
        for n in short:
            args = workload.generate(seed, n)
            want = workload.direct(*args)
            actual = solve(*args)
            assert type(actual) is int and actual == want == control(*args), (seed, n)
        for n in long:
            args = workload.generate(seed, n)
            actual = solve(*args)
            assert type(actual) is int and actual == control(*args), (seed, n)
            start, end = window(args[1][2], n)
            foil_shapes.add(min(2, end - start))
    assert foil_shapes == {0, 1, 2}
    print("Passed", len(seeds) * len(short), "direct and", len(seeds) * len(long), "long cases.")


if __name__ == "__main__":
    main()
