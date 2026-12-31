"""Check bakery inputs and count allocation paths without expanding a join."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def validate(payload, n):
    assert type(payload) is tuple and len(payload) == 3
    tables, edges, group = payload
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3

    assert edges == ((0, 3, 3), (0, 1, 2), (2, 1, 1), (3, 3, 2), (4, 1, 2))
    assert group == 2 and len(tables[0]) == n
    for i, table in enumerate(tables):
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(2**31) <= v < 2**31 for v in row)
            assert -2 <= row[0] <= 2
            if i:
                assert row[0] > 0

    for i, (runs, recipe, line, tray) in enumerate(tables[0]):
        if runs < 0:
            assert i and tables[0][i - 1] == (-runs, recipe, line, tray)
    return tables


def count_paths(tables):
    batches, trays, recipes, blends, allocations, lots = tables
    by_capacity = Counter(row[3] for row in trays)
    by_lot = Counter(row[2] for row in lots)
    assert max(by_capacity.values()) == max(by_lot.values()) == 1
    assert all(capacity == 12 * scale for scale, _, _, capacity in trays)
    assert by_lot == Counter(row[1] for row in allocations)
    assert len({(row[1], row[3]) for row in blends}) == len(blends)
    assert len({(row[2], row[1]) for row in recipes}) == len(recipes)

    # An allocation contributes once per lot record, regardless of packet mass.
    by_kit = Counter()
    for _, lot, kit, _ in allocations:
        assert lot in by_lot
        by_kit[kit] += by_lot[lot]
    assert max(by_kit.values()) <= 3

    by_blend = Counter()
    for _, blend, _, kit in blends:
        assert kit in by_kit
        by_blend[blend] += by_kit[kit]
    assert max(Counter(row[1] for row in blends).values()) <= 5

    by_recipe = Counter()
    for _, blend, recipe, _ in recipes:
        assert blend in by_blend
        by_recipe[recipe] += by_blend[blend]
    assert max(Counter(row[2] for row in recipes).values()) <= 6

    by_line = Counter()
    for _, recipe, line, capacity in batches:
        paths = by_recipe[recipe] * by_capacity[capacity]
        assert 1 <= paths <= 90
        by_line[line] += paths
    return sum(by_line.values())


def check():
    observed_runs = set()
    for n in (1, 2, 5, 6, 24, 25, 26, 1024, 8192):
        previous = None
        for seed in (0, 1, 17, 914):
            payload = generate(seed, n)
            tables = validate(payload, n)
            observed_runs.update(row[0] for row in tables[0])
            assert payload == generate(seed, n)
            assert payload != previous
            previous = payload
            count = count_paths(tables)
            assert n <= count <= 90 * n < 4_000_000
            if n == 1024:
                assert 1000 <= count <= 500_000
    assert observed_runs == {-2, -1, 0, 1, 2}
    for n in (0, 8193):
        try:
            generate(0, n)
        except ValueError:
            continue
        raise AssertionError(n)


if __name__ == "__main__":
    check()
    print("All bakery generator checks passed")
