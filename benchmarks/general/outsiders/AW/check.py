"""Run python3 -B check.py PATH_TO_TRIAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, permutations
import sys

from workloads import _grid, cases, label, special


def exhaustive(a, b):
    # The open time of an order is the distance between its two pull positions.
    n = len(a)
    best = None
    for left in combinations(range(2 * n), n):
        right = [i for i in range(2 * n) if i not in left]
        x, y = dict(zip(a, left)), dict(zip(b, right))
        value = 2 * n + 1 + sum(abs(x[j] - y[j]) for j in a)
        if best is None or value < best:
            best = value
    return best


def compare(target, payload, expected=None):
    answers = []
    for method in (target.direct, target.strong, target.optimized, special):
        actual = method(payload)
        assert type(actual) is tuple
        for row in actual:
            assert type(row) is tuple and all(type(i) is int for i in row)
        if expected is None:
            expected = actual
        assert actual == expected, (method.__name__, payload, actual, expected)
        answers.append(actual)
    return answers, expected


def edges(target):
    grids, costs = [], []
    for n in range(5):
        a = tuple(range(n))
        for b in permutations(a):
            grid = _grid(a, b)
            for i, row in enumerate(grid):
                for j, value in enumerate(row):
                    assert value == 1 + len(set(a[:i]) ^ set(b[:j]))
            grids.append(grid)
            costs.append(exhaustive(a, b))
    # A later loose quota can need earlier entries beyond a previously returned prefix.
    asks = ((25, 1), (24, 40), (15, 0), (15, 1), (25, 1), (-1, 10))
    asks += tuple((c, 100) for c in range(27))
    rows = tuple(grids)
    for requests in (asks, asks[::-1], (), ((1, 0),)):
        want = tuple(tuple(i for i, cost in enumerate(costs) if cost <= cap)[:k]
                     for cap, k in requests)
        compare(target, ("roads", rows, requests), want)
    compare(target, ("roads", (), asks), ((),) * len(asks))

    # Swapping groups can force an extra overlap between otherwise ordered cartons.
    crossed = _grid((0, 1, 2, 3), (2, 3, 0, 1))
    compare(target, ("roads", (crossed, crossed), ((22, 1), (23, 2), (23, 1))),
            ((), (0, 1), (0,)))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2 and labels[0] != labels[1]
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    previous = {}
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and job != previous.get(name)
            kind, grids, requests = job
            assert kind == "roads" and type(grids) is type(requests) is tuple
            assert all(type(q) is tuple and len(q) == 2 and
                       all(type(v) is int for v in q) and q[1] >= 0 for q in requests)
            for grid in grids:
                assert type(grid) is tuple and grid and grid[0][0] == grid[-1][-1] == 1
                assert all(type(r) is tuple and len(r) == len(grid) and
                           all(type(x) is int and x > 0 for x in r) for r in grid)
            answers, expected = compare(target, job)
            assert max(len(repr(job)), len(repr(expected))) < 1 << 20
            saved.append((answers, tuple(tuple(v for v in ids) for ids in expected)))
            compare(target, (kind, grids, requests[::-1]), expected[::-1])
            print(seed, name, len(grids), "batches", len(requests), "requests",
                  sum(len(grid)**2 for grid in grids), "cells")
        previous = jobs
    edges(target)
    assert all(answer == expected for group, expected in saved for answer in group)
    print("Passed full comparisons and exhaustive interleavings through four orders")


if __name__ == "__main__":
    main(sys.argv[1])
