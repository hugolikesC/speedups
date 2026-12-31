"""Check the shape and cardinality of the menu workload without expanding joins."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def match_count(tables):
    menu, lines, offers, servings, slots = tables
    slots_by_vendor = Counter(row[2] for row in slots)
    choices_by_ingredient = Counter()
    for _, vendor, ingredient, _ in offers:
        choices_by_ingredient[ingredient] += slots_by_vendor[vendor]

    choices_by_recipe = Counter()
    for _, ingredient, _, recipe in lines:
        choices_by_recipe[recipe] += choices_by_ingredient[ingredient]
    sizes = Counter(row[1] for row in servings)
    orders = Counter(row[2] for row in menu)
    return sum(freq * sizes[dish] * choices_by_recipe[dish]
               for dish, freq in orders.items())


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    assert generate(seed, n) == result
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert len(tables[0]) == n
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
    assert edges == ((0, 2, 3), (1, 1, 2), (0, 2, 1), (2, 1, 2))
    assert type(group) is int and group == 3

    for table, column, cap in ((1, 3, 6), (2, 2, 4), (3, 1, 2), (4, 2, 3)):
        frequencies = Counter(row[column] for row in tables[table])
        assert max(frequencies.values()) <= cap
    count = match_count(tables)
    assert n <= count <= n * 6 * 4 * 2 * 3 < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000
    return count


def main():
    for n in (1, 25, 1024, 8192):
        counts = tuple(check(seed, n) for seed in (0, 75, -142, 807201))
        if n > 1:
            assert len(set(counts)) > 1
    for seed in range(120):
        check(seed, seed % 37 + 1)
    for invalid in (0, 8193):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Out-of-range menu size was accepted")
    print("Menu generator checks passed")


if __name__ == "__main__":
    main()
