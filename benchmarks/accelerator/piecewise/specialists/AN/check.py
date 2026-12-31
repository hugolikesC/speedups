"""Cross-check cue totals by direct evaluation and piecewise differences."""

import importlib.util
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load(path):
    spec = importlib.util.spec_from_file_location("backdrop", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        test = a * x * x + b * x + c
        assert op in ("<=", ">")
        take = test <= 0 if op == "<=" else test > 0
        return value(yes if take else no, x)
    op, left, right = node
    a, b = value(left, x), value(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def switch(n, gate):
    # Both loads change at most once. Find the first different value.
    first = value(gate, 0)
    lo, hi = 1, n
    while lo < hi:
        mid = (lo + hi) // 2
        if value(gate, mid) == first:
            lo = mid + 1
        else:
            hi = mid
    return lo


def independent(n, expr):
    if n == 0:
        return 0
    cuts = sorted({0, n, switch(n, expr[1][2]), switch(n, expr[2])})
    result = 0
    for start, stop in zip(cuts, cuts[1:]):
        count = stop - start
        if count <= 2:
            result += sum(value(expr, x) for x in range(start, stop))
            continue
        a, b, c = (value(expr, start + i) for i in range(3))
        step, second = b - a, c - 2 * b + a
        last = a + (count - 1) * step + comb(count - 1, 2) * second
        assert last == value(expr, stop - 1)
        result += count * a + comb(count, 2) * step + comb(count, 3) * second
    return result


def equality_case(extra):
    # The recurrence preserves u*u - 2*v*v = -1 and keeps both values odd.
    # Scaling gives an initial rectangle twice the area of the smaller one.
    u, v = 1, 1
    while extra * (3 * u + 4 * v - 1) // 2 < 10**15:
        u, v = 3 * u + 4 * v, 2 * u + 3 * v
    n = extra * (u - 1) // 2
    rows = extra * (v - 1) // 2
    assert n * (n + extra) == 2 * rows * (rows + extra)
    return n, n - rows


def main(workload):
    small = large = 0
    seeds = (*range(18), -157, 2**160 + 53)
    for seed in seeds:
        for size in (*range(32), 65, 104):
            n, expr = workload.generate(seed, size)
            got = solve(n, expr)
            expected = workload.direct(n, expr)
            assert n == size and type(got) is int
            assert got == expected == sum(value(expr, x) for x in range(n)), (
                seed, n, got, expected)
            assert independent(n, expr) == expected, (seed, n)
            small += 1

    for seed in seeds[::3] + seeds[-1:]:
        _, sample = workload.generate(seed, 1)
        extra = sample[1][1][2][2]
        equal_size, cue = equality_case(extra)
        for size in (10**6 - 1, 10**6, 10**6 + 1, 10**12, 10**12 + 10**6 + 1,
                     equal_size - 1, equal_size, equal_size + 1, 10**15 - 1, 10**15):
            n, expr = workload.generate(seed, size)
            if size == equal_size:
                drive = expr[2]
                assert cue * cue + drive[3] * cue + drive[4] == 0
                assert value(drive, cue - 1) == drive[5]
                assert value(drive, cue) == drive[6]
            got = solve(n, expr)
            expected = independent(n, expr)
            assert n == size and type(got) is int
            assert got == expected, (seed, n, got, expected)
            large += 1
    print(small, "direct and literal checks,", large, "large checks passed")


if __name__ == "__main__":
    main(load(sys.argv[1]))
