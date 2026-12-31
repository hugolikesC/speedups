"""Compare literal trips and a separate search over the two tariff guards."""

import importlib.util
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("trips", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def guard(rule, x):
    _, op, a, b, c, _, _ = rule
    assert op == ">=" and a > 0 and b > 0
    return a * x * x + b * x + c


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        return point(node[5] if guard(node, x) >= 0 else node[6], x)
    op, left, right = node
    a = point(left, x)
    b = point(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def first_hit(rule, n):
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if guard(rule, mid) >= 0:
            hi = mid
        else:
            lo = mid + 1
    assert lo == 0 or guard(rule, lo - 1) < 0
    assert lo == n or guard(rule, lo) >= 0
    return lo


def control(n, expr):
    usage = expr[2]
    credit = usage[6][2]
    awarded = first_hit(credit, n)
    discounted = first_hit(usage, n)
    assert discounted == awarded + 1
    total = 0
    # Between successive guard changes the trip cost is affine.
    for start, end in ((0, awarded), (awarded, discounted), (discounted, n)):
        if start < end:
            pair = point(expr, start) + point(expr, end - 1)
            total += (end - start) * pair // 2
    return total, guard(usage, awarded), guard(credit, awarded)


def check(workload):
    small = large = 0
    edges = set()
    for seed in range(12):
        for size in range(49):
            n, expr = workload.generate(seed, size)
            result = solve(n, expr)
            assert type(result) is int and result == workload.direct(n, expr), (seed, n)
            if n:
                expected, before, after = control(n, expr)
                assert result == expected
                edges.update((before, after))
            else:
                assert result == 0
            small += 1
    # One kilometre short, exactly reached and exceeded by one kilometre.
    assert {-1, 0, 1} <= edges
    for seed in (-21, 0, 1, 19, 2**71 + 15):
        for size in (10**6 + 3, 10**12 + 1, 10**15 - 1, 10**15):
            n, expr = workload.generate(seed, size)
            expected, before, after = control(n, expr)
            assert before < 0 <= after
            result = solve(n, expr)
            assert type(result) is int and result == expected, (seed, n)
            large += 1
    print(f"Passed {small} literal checks and {large} large tariff controls")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the assigned workload.py path")
    check(load_workload(sys.argv[1]))
