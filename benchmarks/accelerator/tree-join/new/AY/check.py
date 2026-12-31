"""Validate shape and use grouped counts without constructing joined rows."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def combinations(tables):
    modules, files, bindings, suites, profiles, shards = tables
    by_module = {module: package for _, module, package, _ in modules}
    assert len(by_module) == len(modules)

    files_per_module = Counter(row[2] for row in files)
    profiles_per_target = Counter(row[2] for row in profiles)
    shards_per_suite = Counter(row[3] for row in shards)
    assert max(profiles_per_target.values()) <= 3
    assert max(shards_per_suite.values()) <= 4
    assert max(Counter(row[3] for row in bindings).values()) <= 4
    assert max(Counter(row[1] for row in suites).values()) <= 3

    builds = Counter()
    packages = {}
    for _, target, _, module in bindings:
        assert target in profiles_per_target
        assert packages.setdefault(target, by_module[module]) == by_module[module]
        builds[module] += profiles_per_target[target]

    runs = Counter()
    for _, module, suite, _ in suites:
        assert suite in shards_per_suite
        runs[module] += shards_per_suite[suite]
    assert by_module.keys() == files_per_module.keys() == builds.keys() == runs.keys()
    assert packages.keys() == profiles_per_target.keys()
    assert {row[2] for row in suites} == shards_per_suite.keys()
    return sum(files_per_module[m] * builds[m] * runs[m] for m in by_module)


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert result == generate(seed, n)
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 2
    assert edges == ((0, 1, 2), (0, 1, 3), (0, 1, 1), (2, 1, 2), (3, 2, 3))
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < 1 << 31 for x in row)
            assert -2 <= row[0] <= 2
    assert len(tables[1]) == n
    count = combinations(tables)
    assert n <= count <= 144 * n < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000


if __name__ == "__main__":
    for seed in (0, 1, 2, 31):
        for n in (1, 2, 3, 8, 25, 67, 1024, 8192):
            check(seed, n)
    assert generate(1, 67) != generate(2, 67)
