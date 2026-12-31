"""Cross-check direct totals and reconstruct large sums by finite differences."""

from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from operator import add, eq, ge, gt, mul
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


PREDICATES = {">=": ge, ">": gt, "==": eq}
OPERATIONS = {"+": add, "*": mul}


def applies(rule, x):
    _, op, a, b, c, _, _ = rule
    return PREDICATES[op]((a*x + b)*x + c, 0)


def value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        return value(node[5] if applies(node, x) else node[6], x)
    op, left, right = node
    return OPERATIONS[op](value(left, x), value(right, x))


def first_change(rule, n):
    # All three predicates change at most once on nonnegative indices.
    initial = applies(rule, 0)
    left, right = 0, n
    while left < right:
        mid = (left + right) // 2
        if applies(rule, mid) == initial:
            left = mid + 1
        else:
            right = mid
    if left:
        assert applies(rule, left - 1) == initial
    if left < n:
        assert applies(rule, left) != initial
    return left


def control(n, expr):
    _, printing, fixed = expr
    cuts = {0, n}
    for rule in (printing[2], fixed[1], fixed[2]):
        cuts.add(first_change(rule, n))

    # On a fixed-price interval the entire expression is quadratic.
    # Sum its Newton expansion from at most three actual point values.
    cuts = sorted(cuts)
    total = 0
    for start, stop in zip(cuts, cuts[1:]):
        length = stop - start
        samples = [value(expr, x) for x in range(start, min(start+3, stop))]
        for order in range(1, len(samples) + 1):
            total += comb(length, order) * samples[0]
            samples = [b-a for a, b in zip(samples, samples[1:])]
    return total


def main(path):
    spec = spec_from_file_location("assigned_workload", path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)

    hit_limit = False
    for seed in range(32):
        for n in (0, 1, 2, 3, 4, 6, 9, 12, 17, 21, 37, 101):
            count, expr = source.generate(seed, n)
            assert count == n
            actual = solve(n, expr)
            expected = source.direct(n, expr)
            assert type(actual) is int and actual == expected, (seed, n)
            assert control(n, expr) == expected, (seed, n)
            rule = expr[2][1]
            if n == 37:
                transition = first_change(rule, n)
                x = transition - 1
                if 0 <= x < n-1 and (rule[2]*x + rule[3])*x + rule[4] == 0:
                    hit_limit = True
                    for size in (x, x+1, x+2):
                        job = source.generate(seed, size)
                        assert solve(*job) == source.direct(*job), (seed, size)
    assert hit_limit

    for seed in (-347, 0, 1, 6, 8, 42, 57, 10**24):
        for n in (10**6 + 3, 2**49 - 1, 10**15 - 1, 10**15):
            count, expr = source.generate(seed, n)
            actual = solve(count, expr)
            assert type(actual) is int and actual == control(n, expr), (seed, n)


if __name__ == "__main__":
    main(sys.argv[1])
