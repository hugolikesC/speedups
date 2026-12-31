"""Check small bills literally and long ones by bisecting the dates."""

import importlib.util
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def quadratic(node, x):
    return node[2] * x * x + node[3] * x + node[4]


def window(node, n):
    # Find the first and last nonpositive days without extracting roots.
    middle = -node[3] // (2 * node[2])
    assert 0 <= middle < n and quadratic(node, middle) <= 0
    outside, inside = -1, middle
    while inside - outside > 1:
        x = (outside + inside) // 2
        if quadratic(node, x) <= 0:
            inside = x
        else:
            outside = x
    first = inside
    inside, outside = middle, n
    while outside - inside > 1:
        x = (inside + outside) // 2
        if quadratic(node, x) > 0:
            outside = x
        else:
            inside = x
    assert quadratic(node, first) == quadratic(node, inside) == 0
    assert quadratic(node, first - 1) > 0 and quadratic(node, outside) > 0
    return first, outside


def price(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        value = quadratic(node, x)
        match = {"<": value < 0, ">": value > 0, "<=": value <= 0}[node[1]]
        return price(node[5] if match else node[6], x)
    left, right = price(node[1], x), price(node[2], x)
    if node[0] == "*":
        return left * right
    assert node[0] == "+"
    return left + right


def by_endpoints(n, expr):
    if not n:
        return 0
    active = expr[1][2]
    hours, rate = expr[2][1:]
    dates = sorted({0, n, min(n, -active[4]), *window(hours, n), *window(rate, n)})
    total = 0
    for begin, end in zip(dates, dates[1:]):
        # Both rates stay fixed and the number of active banks is affine.
        pair = price(expr, begin) + price(expr, end - 1)
        total += (end - begin) * pair // 2
    return total


def main(path):
    spec = importlib.util.spec_from_file_location("workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    ramp_offsets = set()
    for seed in range(16):
        for n in range(57):
            args = workload.generate(seed, n)
            actual = solve(*args)
            assert type(actual) is int
            assert actual == workload.direct(*args) == by_endpoints(*args), (seed, n)
            if n:
                expr = args[1]
                first, _ = window(expr[2][1], n)
                ramp_offsets.add(first + expr[1][2][4])
    assert {-1, 0, 1} <= ramp_offsets
    for seed in (-71, 0, 13, 212, 918, 10**30 + 7):
        for n in (10**12 + 65, 2**49 + 1, 10**15 - 7, 10**15 - 1, 10**15):
            args = workload.generate(seed, n)
            actual = solve(*args)
            assert type(actual) is int and actual == by_endpoints(*args), (seed, n)


if __name__ == "__main__":
    main(sys.argv[1])
