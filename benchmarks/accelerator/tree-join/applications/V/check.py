"""Validate the generator and count combinations without expanding the join."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_shape(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 2), (1, 3, 1), (1, 3, 2), (0, 1, 3))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    assert len(tables[2]) == n


def count_records(tables):
    batches, panels, shades, gloss, samples = tables
    batch_ids = {row[1] for row in batches}
    panel_ids = {row[3] for row in panels}
    assert len(batch_ids) == len(batches) and len(panel_ids) == len(panels)
    assert {row[2] for row in panels} == batch_ids

    views = Counter(row[1] for row in shades)
    spots = Counter(row[2] for row in gloss)
    wet = Counter(row[3] for row in samples)
    assert set(views) == set(spots) == panel_ids
    assert set(wet) == batch_ids
    assert all(1 <= x <= 3 for x in wet.values())

    pairs = Counter()
    for _, _, batch, panel in panels:
        assert 1 <= spots[panel] <= min(2, views[panel])
        assert 1 <= views[panel] <= 3
        pairs[batch] += views[panel] * spots[panel]
    by_booth = Counter()
    for _, batch, _, booth in batches:
        by_booth[booth] += pairs[batch] * wet[batch]
    return sum(by_booth.values())


def main():
    for n in (1, 2, 3, 25, 1024, 8192):
        for seed in (9, 172, 8143, 61081):
            result = generate(seed, n)
            check_shape(result, n)
            assert result == generate(seed, n)
            count = count_records(result[0])
            assert n <= count <= 6 * n < 4_000_000
            if n == 1024:
                assert 1_000 <= count <= 500_000
    for n in (0, 8193):
        try:
            generate(9, n)
        except ValueError:
            continue
        raise AssertionError("out-of-range size accepted")
    print("All 24 generator checks passed")


if __name__ == "__main__":
    main()
