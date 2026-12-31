"""Check shape and count structural matches without expanding delivery routes."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(data, n):
    assert type(data) is tuple and len(data) == 3
    tables, edges, group = data
    assert type(tables) is tuple and len(tables) == 6
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(1 << 31) <= v < 1 << 31 for v in row)
            assert -2 <= row[0] <= 2
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 3, 2), (0, 2, 1), (2, 3, 3), (2, 3, 1), (1, 1, 3))


def count_routes(tables, n):
    tiles, orders, flights, levels, formats, mirrors = tables
    strip_of = {tile: strip for _, _, strip, tile in tiles}
    camera_of = {strip: camera for _, strip, _, camera in flights}
    assert len(tiles) == len(orders) == len(strip_of) == n
    assert len(camera_of) == len(flights)
    assert set(strip_of.values()) == set(camera_of)

    sizes = Counter(camera for _, _, _, camera in levels)
    codecs = Counter(camera for _, camera, _, _ in formats)
    replicas = Counter(target for _, _, _, target in mirrors)
    assert set(camera_of.values()) <= set(sizes) == set(codecs)
    assert all(cm == camera * 2 ** level for _, cm, level, camera in levels)
    assert all(min(n, 2) <= c <= 4 for c in sizes.values())
    assert all(1 <= c <= 3 for c in codecs.values())
    assert all(1 <= c <= 3 for c in replicas.values())

    # Each order line has one tile and one flight. Count provisioned choices
    # even for temporarily held flights or offline replicas.
    lines = Counter((camera_of[strip_of[tile]], target)
                    for _, target, tile, _ in orders)
    assert all(target in replicas for _, target in lines)
    return sum(amount * sizes[camera] * codecs[camera] * replicas[target]
               for (camera, target), amount in lines.items())


def main():
    for seed in (1, 2, 17):
        for n in (1, 2, 3, 25, 48, 97, 1024, 8192):
            sample = generate(seed, n)
            validate(sample, n)
            assert sample == generate(seed, n)
            count = count_routes(sample[0], n)
            assert n * min(n, 2) <= count <= n * 36
            assert count < 4_000_000
            if n == 1:
                assert count == 1
            if n == 1024:
                assert 1_000 <= count <= 500_000
    for invalid in (0, 8193, True, 1.5):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid size was accepted")
    print("Determinism, types, keys and grouped route counts passed")


if __name__ == "__main__":
    main()
