"""Validate directory inputs and bound cardinality using grouped counts."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert result == generate(seed, n)
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 3), (0, 2, 1), (2, 2, 3), (3, 1, 2))
    assert type(group) is int and group == 1

    heads, facilities, departures, visits, markers = tables
    assert len(visits) == n
    district = {row[2]: row[1] for row in heads}
    assert len(district) == len(heads)
    services = Counter(row[3] for row in facilities)
    assert services.keys() == district.keys()
    assert all(1 <= count <= 5 for count in services.values())
    assert all(row[0] in (-1, 0, 1) for row in facilities)

    marker_ids = {row[2] for row in markers}
    assert len(marker_ids) == len(markers)
    assert marker_ids == {row[1] for row in visits}
    stops = Counter()
    first, last = {}, {}
    for _, marker, order, trail in visits:
        assert order == stops[trail]
        first.setdefault(trail, marker)
        last[trail] = marker
        stops[trail] += 1

    directions = Counter()
    combinations = 0
    for _, head, trail, direction in departures:
        assert direction in (-1, 1)
        assert head == (first[trail] if direction == 1 else last[trail])
        assert district[head] == district[first[trail]]
        directions[trail, direction] += 1
        combinations += services[head] * stops[trail]
    assert all(directions[trail, 1] == 1 and directions[trail, -1] <= 1 for trail in stops)
    assert n <= combinations <= 10 * n < 4_000_000
    if n == 1:
        assert combinations == 1
    if n == 1024:
        assert 1_000 <= combinations <= 500_000
    return combinations


def main():
    for n in (1, 25, 1024, 8192):
        counts = tuple(check(seed, n) for seed in (0, 13, 728, -1901))
        if n >= 25:
            assert len(set(counts)) > 1
    for n in range(1, 121):
        check(121 - n, n)
    for invalid in (0, 8193):
        try:
            generate(2, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid input length was accepted")
    print("All checks passed")


if __name__ == "__main__":
    main()
