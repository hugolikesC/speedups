"""Check the generator and count references using grouped multiplicities."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_shape(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and len(tables) == 4
    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 3), (1, 1, 2), (2, 1, 3))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    assert len(tables[2]) == n


def count_references(tables):
    swatches, styles, coverage, tiles = tables
    assert all(row[0] == 1 for table in tables[:-1] for row in table)
    tile_ids = {t[3] for t in tiles}
    assert len(tiles) == len(tile_ids) == len({t[1:3] for t in tiles})
    assert tile_ids == {c[1] for c in coverage}
    assert len(coverage) == len({c[1:3] for c in coverage})
    assert {t[0] for t in tiles} <= {-1, 0, 1}
    # Each complete scan line gains and loses the same number of tiles.
    # A partial last line can leave at most one pan width unmatched.
    assert abs(sum(t[0] for t in tiles)) <= 3
    if len(tiles) >= 19:
        assert {t[0] for t in tiles} == {-1, 0, 1}

    section = {layer: key for _, layer, _, key in styles}
    assert len(section) == len(styles)
    assert set(section) == {c[2] for c in coverage}
    assert len(swatches) == len({s[3] for s in swatches})
    assert {s[1:3] for s in swatches} == {
        (section[layer], symbol) for _, _, layer, symbol in coverage
    }
    per_section = Counter(section[c[2]] for c in coverage)
    symbols = Counter(s[1] for s in swatches)
    assert all(1 <= k <= 4 for k in symbols.values())
    return sum(rows * symbols[key] for key, rows in per_section.items())


def main():
    for n in (1, 2, 25, 1024, 8192):
        for seed in (7, 381, 6103, 51306):
            result = generate(seed, n)
            check_shape(result, n)
            assert result == generate(seed, n)
            count = count_references(result[0])
            assert n <= count <= 4 * n < 4_000_000
            if n == 1024:
                assert 1_000 <= count <= 500_000
    for n in (0, 8193):
        try:
            generate(7, n)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    print("All generator checks passed")


if __name__ == "__main__":
    main()
