"""Check freight input structure and cardinality without expanding the join."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate_types(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(field) is int for field in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(field) is int and -(2**31) <= field < 2**31 for field in row)
            assert -2 <= row[0] <= 2
    assert edges == ((0, 1, 2), (0, 3, 2), (1, 3, 1), (2, 1, 3), (2, 3, 2))
    assert group == 2


def count_options(tables, n):
    manifests, warehouses, packages, desks, statuses, checks = tables
    assert len(statuses) == n
    pools = {row[2]: row[3] for row in warehouses}
    origins = {row[3]: row[1] for row in manifests}
    assert len(pools) == len(warehouses) and len(origins) == len(manifests)
    assert len({row[1] for row in packages}) == len(packages)
    assert all(origin in pools for origin in origins.values())
    desk_count = Counter(row[1] for row in desks)
    check_count = Counter(row[2] for row in checks)
    assert set(pools.values()) == set(desk_count)
    assert all(1 <= size <= 6 for size in desk_count.values())
    assert all(1 <= size <= 5 for size in check_count.values())

    # Each status has one path back to its warehouse. Keep retries separate.
    by_package = Counter(row[3] for row in statuses)
    by_pool_class = Counter()
    for _, number, manifest, kind in packages:
        pool = pools[origins[manifest]]
        assert kind in check_count
        by_pool_class[pool, kind] += by_package[number]
    assert sum(by_pool_class.values()) == n
    return sum(
        records * desk_count[pool] * check_count[kind]
        for (pool, kind), records in by_pool_class.items()
    )


def main():
    for seed in (0, 1, 37, 149):
        for n in (1, 2, 5, 25, 127, 1024, 8192):
            result = generate(seed, n)
            validate_types(result, n)
            assert result == generate(seed, n)
            count = count_options(result[0], n)
            assert n <= count <= 30 * n
            if n == 1:
                assert count == 1
            if n == 1024:
                assert 1000 <= count <= 500000
                statuses = result[0][4]
                assert {row[0] for row in statuses} == {-1, 0, 1}
                assert len(set(statuses)) < len(statuses)
            assert count < 4000000
    assert generate(1, 25) != generate(37, 25)
    for invalid in (0, -1, 8193, True, 25.0):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Expected rejection of invalid size")
    print("OK")


if __name__ == "__main__":
    main()
