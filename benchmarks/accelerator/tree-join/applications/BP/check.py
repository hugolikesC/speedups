"""Validate the generated build catalog without enumerating its join."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check_shape(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 6
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(value) is int for value in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 3), (0, 2, 1), (0, 1, 2), (1, 1, 2), (2, 3, 3))
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2


def check_combinations(tables, n):
    jobs, compilers, modes, runners, sdks, tests = tables
    sdk_count = Counter(row[2] for row in sdks)
    test_count = Counter(row[3] for row in tests)
    runner_count = Counter(row[2] for row in runners)
    assert max(sdk_count.values()) <= 3
    assert max(test_count.values()) <= 4
    assert max(runner_count.values()) <= 4
    assert max(Counter(row[3] for row in compilers).values()) <= 3
    assert max(Counter(row[1] for row in modes).values()) <= 3

    tools = Counter()
    for _, abi, _, platform in compilers:
        assert abi in sdk_count
        tools[platform] += sdk_count[abi]
    plans = Counter()
    for _, target, _, suite in modes:
        assert suite in test_count
        plans[target] += test_count[suite]

    total = 0
    for _, platform, target, _ in jobs:
        choices = tools[platform] * runner_count[platform] * plans[target]
        assert 1 <= choices <= 432
        total += choices
    assert n <= total <= 432 * n < 4_000_000
    if n == 1024:
        assert 1_000 <= total <= 500_000


def check():
    seeds = (1, 2, 17, 83)
    for seed in seeds:
        for n in (1, 2, 3, 5, 11, 25, 1024, 8192):
            result = generate(seed, n)
            check_shape(result, n)
            assert result == generate(seed, n)
            check_combinations(result[0], n)
    assert len({generate(seed, 25) for seed in seeds}) == len(seeds)
    for n in (0, -1, 8193):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("Out-of-range size accepted")


if __name__ == "__main__":
    check()
    print("All shape, repetition and grouped count checks passed.")
