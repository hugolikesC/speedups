"""Verify small seasons directly and find rate changes by bisection for large ones."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import ge, gt, lt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def test_at(node, day):
    _, op, a, b, c, _, _ = node
    return {"<": lt, ">": gt, ">=": ge}[op]((a * day + b) * day + c, 0)


def daily(node, day):
    if type(node) is int:
        return node
    if node[0] == "if":
        return daily(node[5] if test_at(node, day) else node[6], day)
    left = daily(node[1], day)
    right = daily(node[2], day)
    if node[0] == "+":
        return left + right
    assert node[0] == "*"
    return left * right


def by_bisection(n, expr):
    # Every guard is monotone on each half. Locate switches independently,
    # ignoring any nesting of the three demand thresholds.
    mid = n // 2
    cuts = {0, mid, n}
    _, timetable, (_, load, credit) = expr
    for rule in (timetable, timetable[6], load, credit):
        for first, end in ((0, mid), (mid, n)):
            if first == end:
                continue
            initial = test_at(rule, first)
            if initial == test_at(rule, end - 1):
                continue
            lo, hi = first, end - 1
            while hi - lo > 1:
                pivot = (lo + hi) // 2
                if test_at(rule, pivot) == initial:
                    lo = pivot
                else:
                    hi = pivot
            assert test_at(rule, hi - 1) != test_at(rule, hi)
            cuts.add(hi)
    edges = sorted(cuts)
    total = 0
    for left, right in zip(edges, edges[1:]):
        cost = daily(expr, left)
        assert cost == daily(expr, right - 1)
        total += (right - left) * cost
    return total


def exact_ties(k):
    # All three thresholds are met exactly on days k, 2*k and 3*k.
    # The opening credit covers the third tie but ends before peak pricing.
    n = 10 * k + 1
    lower = ("if", ">=", -4, 40*k, -36*k*k, 65, 40)
    cycles = ("if", ">", -4, 40*k, -84*k*k, 100, lower)
    unit = ("if", "<", 4, -40*k, 64*k*k, 17, 12)
    credit = ("if", "<", 0, 1, -(3*k + 1), -3, 0)
    expr = ("*", cycles, ("+", unit, credit))
    quiet = 2*k * 40 * 12
    regular = 2 * 65 * ((k + 1)*12 + k*17)
    peak = (4*k - 1) * 100 * 17
    discount = 3 * (k*40 + (2*k + 1)*65)
    return n, expr, quiet + regular + peak - discount


def main(path):
    spec = spec_from_file_location("workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    small = large = 0
    for seed in (-23, 0, 1, 2, 7, 33, 78, 93, 149, 500, 678, 10**28 + 9):
        for n in (*range(33), 49, 100, 101, 125, 200):
            args = workload.generate(seed, n)
            result = solve(*args)
            assert type(result) is int and result == workload.direct(*args), (seed, n)
            small += 1
        for n in (10**6, 10**9 + 1, 10**12, 2**49, 10**15 - 9, 10**15 - 1, 10**15):
            args = workload.generate(seed, n)
            result = solve(*args)
            assert type(result) is int and result == by_bisection(*args), (seed, n)
            large += 1
    for k in (1, 2, 99, 10**14 - 1):
        n, expr, expected = exact_ties(k)
        assert solve(n, expr) == by_bisection(n, expr) == expected, k
        if n < 1000:
            assert workload.direct(n, expr) == expected
    print(small, "direct cases,", large, "large cases and 4 exact tie cases passed")


if __name__ == "__main__":
    main(sys.argv[1])
