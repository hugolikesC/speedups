"""Compare direct counts and independently located constant intervals."""

import importlib.util
import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


REL = {"<=": operator.le, "<": operator.lt, "==": operator.eq}
OPS = {"-": operator.sub, "*": operator.mul}


def load(path):
    spec = importlib.util.spec_from_file_location("packing_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def holds(node, x):
    _, relation, a, b, c, _, _ = node
    return REL[relation](a * x**2 + b * x + c, 0)


def literal(node, x):
    if type(node) is int:
        return node
    if node[0] == "if":
        return literal(node[5] if holds(node, x) else node[6], x)
    return OPS[node[0]](literal(node[1], x), literal(node[2], x))


def transition(test, left, right, target):
    # Search a monotone side of a predicate. Either sentinel can be outside
    # the shipment. Only interior indices are inspected.
    while left + 1 < right:
        mid = (left + right) // 2
        if holds(test, mid) == target:
            right = mid
        else:
            left = mid
    return right


def interval_total(n, tree):
    if not n:
        return 0
    trays, correction = tree[1][1:]
    withdrawal = tree[2]
    middle = (n - 1) // 2
    assert holds(trays, middle)
    first = transition(trays, -1, middle, True)
    end = transition(trays, middle, n, False)
    change = transition(correction, -1, n, False)
    assert 0 <= first <= change <= end <= n
    assert holds(withdrawal, first) and holds(withdrawal, end - 1)
    assert first == 0 or not holds(trays, first - 1)
    assert end == n or not holds(trays, end)
    assert change == 0 or holds(correction, change - 1)
    assert change == n or not holds(correction, change)

    # Isolate each withdrawal by splitting before and after its index.
    cuts = sorted({0, n, first, first + 1, end - 1, end, change})
    total = 0
    for start, stop in zip(cuts, cuts[1:]):
        pieces = literal(tree, start)
        assert pieces == literal(tree, stop - 1) == literal(tree, (start + stop) // 2)
        total += pieces * (stop - start)
    return total


def check(work):
    count = 0
    single = set()
    signs = set()
    for seed in range(-16, 16):
        for size in (*range(13), 19, 24, 49, 50, 51, 99, 100, 101, 201):
            n, tree = work.generate(seed, size)
            actual = solve(n, tree)
            assert type(actual) is int
            assert actual == work.direct(n, tree) == interval_total(n, tree), (seed, n)
            if n == 1:
                single.add(holds(tree[1][2], 0))
            if n > 1:
                signs.add((actual > 0) - (actual < 0))
            count += 1
    assert single == {False, True} and {-1, 1} <= signs

    large = 0
    for n in (10**6 + 1, 10**9 + 7, 2**49 - 1, 10**15 - 2, 10**15 - 1, 10**15):
        for seed in (-201, -1, 0, 1, 2, 59, 730, 10**20):
            _, tree = work.generate(seed, n)
            actual = solve(n, tree)
            assert type(actual) is int and actual == interval_total(n, tree), (seed, n)
            large += 1
    print(f"Verified {count} direct totals and {large} large interval controls.")


if __name__ == "__main__":
    check(load(sys.argv[1]))
