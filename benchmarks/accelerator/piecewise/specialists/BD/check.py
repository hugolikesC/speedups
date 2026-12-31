"""Compare with the literal ledger and a separate event-based control."""

import importlib.util
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("dispatch_workload", path)
    assert spec is not None and spec.loader is not None
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


def decision(node, day):
    _, relation, a, b, c, _, _ = node
    value = (a * day + b) * day + c
    if relation == "<":
        return value < 0
    assert relation == ">="
    return value >= 0


def charge(node, day):
    if type(node) is int:
        return node
    if node == "x":
        return day
    if node[0] == "if":
        return charge(node[5] if decision(node, day) else node[6], day)
    op, left, right = node
    a, b = charge(left, day), charge(right, day)
    if op == "+":
        return a + b
    assert op == "*"
    return a * b


def boundaries(node, n, cuts):
    if type(node) is not tuple:
        return
    if node[0] == "if":
        # Each generator guard changes truth at most once. Locate all
        # changes separately, even guards hidden by an outer branch.
        assert node[2] > 0 and node[3] > 0
        initial = decision(node, 0)
        start, stop = 0, n
        while start < stop:
            mid = (start + stop) // 2
            if decision(node, mid) == initial:
                start = mid + 1
            else:
                stop = mid
        assert start == 0 or decision(node, start - 1) == initial
        assert start == n or decision(node, start) != initial
        cuts.add(start)
    boundaries(node[-2], n, cuts)
    boundaries(node[-1], n, cuts)


def by_intervals(n, expr):
    cuts = {0, n}
    boundaries(expr, n, cuts)
    positions = sorted(cuts)
    total = 0
    for start, stop in zip(positions, positions[1:]):
        # Every branch is now fixed. Day charges form an arithmetic progression.
        twice = (stop - start) * (charge(expr, start) + charge(expr, stop - 1))
        assert twice % 2 == 0
        total += twice // 2
    return total, positions


def main(path):
    workload = load_workload(path)
    small = large = 0
    equalities = set()
    for seed in range(24):
        for length in (*range(13), 17, 21, 35, 43, 64, 89, 112):
            n, expr = workload.generate(seed, length)
            actual = solve(n, expr)
            assert n == length and type(actual) is int
            expected = workload.direct(n, expr)
            other, positions = by_intervals(n, expr)
            assert actual == expected == other, (seed, n, actual, expected, other)
            for tier, node in enumerate((expr[6], expr)):
                for x in positions:
                    if x < n and (node[2] * x + node[3]) * x + node[4] == 0:
                        equalities.add(tier)
            small += 1
    assert equalities == {0, 1}

    for seed in (-319, 0, 1, 7, 29, 2**65 + 5):
        for length in (10**9 + 3, 10**15 - 1, 10**15):
            n, expr = workload.generate(seed, length)
            control, positions = by_intervals(n, expr)
            answer = solve(n, expr)
            assert type(answer) is int and answer == control, (seed, length)
            # Keep this campaign's original thresholds while testing prefixes.
            for cut in positions:
                for day in (cut - 1, cut, cut + 1):
                    if 0 <= day < n:
                        assert solve(day + 1, expr) - solve(day, expr) == charge(expr, day)
            large += 1
    print(small, "literal cases, both exact threshold equalities and", large,
          "large interval controls passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the assigned workload.py path")
    main(sys.argv[1])
