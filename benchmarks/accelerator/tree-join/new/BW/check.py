"""Check the class schedule structure and count review options by menu."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(result, n):
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, left, right = edge
        assert 0 <= parent < child and 1 <= left <= 3 and 1 <= right <= 3
    assert edges == ((0, 2, 3), (1, 1, 2), (1, 2, 3))
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2


def check_count(tables, n):
    classes, steps, lots, utensils = tables
    assert len(classes) == n
    assert all(teams in (1, 2) and 0 <= day < 7 and number == i
               for i, (teams, day, _, number) in enumerate(classes))
    assert all(score in (-1, 0, 1) for score, *_ in lots)
    assert all(status in (0, 1) for status, *_ in utensils)
    assert len({(r[1], r[2]) for r in lots}) == len(lots)
    assert len({(r[1], r[3]) for r in utensils}) == len(utensils)

    sessions = Counter(r[2] for r in classes)
    menu_sizes = Counter(r[3] for r in steps)
    lot_sizes = Counter(r[2] for r in lots)
    tool_sizes = Counter(r[3] for r in utensils)
    assert sessions.keys() <= menu_sizes.keys()
    assert lot_sizes.keys() == {r[1] for r in steps}
    assert tool_sizes.keys() == {r[2] for r in steps}
    assert max(menu_sizes.values()) <= 8
    assert max(lot_sizes.values()) <= 4
    assert max(tool_sizes.values()) <= 8

    per_menu = Counter()
    for portions, ingredient, tool, menu in steps:
        assert portions in (1, 2)
        per_menu[menu] += lot_sizes[ingredient] * tool_sizes[tool]
    count = sum(freq * per_menu[menu] for menu, freq in sessions.items())
    assert n <= count <= 8 * 4 * 8 * n < 4000000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1000 <= count <= 500000


def main():
    for seed in (0, 5, 29, 133):
        for n in (1, 2, 3, 8, 25, 51, 1024, 8192):
            result = generate(seed, n)
            validate(result, n)
            assert result == generate(seed, n)
            check_count(result[0], n)
    assert generate(5, 25) != generate(29, 25)
    for invalid in (-1, 0, 8193, True, 1.5):
        try:
            generate(2, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("OK")


if __name__ == "__main__":
    main()
