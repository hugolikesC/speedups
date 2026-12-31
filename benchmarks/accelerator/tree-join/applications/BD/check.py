"""Validate the catalogue and count bundle choices without expanding them."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check_counts(tables, n):
    offers, shades, frames, tins, sleeves, trays = tables
    assert len(offers) == n
    assert sum(1 for row in offers if row[2] < 0) == n // 8
    for table, column, low, high in (
        (shades, 1, min(2, n), 4), (frames, 3, 1, 3),
        (tins, 2, 1, 3), (sleeves, 1, 1, 3), (trays, 3, 1, 3),
    ):
        sizes = Counter(row[column] for row in table)
        assert all(key >= 0 and low <= size <= high for key, size in sizes.items())

    # Stock choices count regardless of whether they earn any credit.
    tin_count = Counter(row[2] for row in tins)
    sleeve_count = Counter(row[1] for row in sleeves)
    tray_count = Counter(row[3] for row in trays)
    paint = Counter()
    tools = Counter()
    for _, card, _, base in shades:
        assert tin_count[base] > 0
        paint[card] += tin_count[base]
    for _, _, fit, family in frames:
        assert sleeve_count[fit] and tray_count[fit]
        tools[family] += sleeve_count[fit] * tray_count[fit]

    districts = Counter()
    for _, district, card, family in offers:
        choices = paint[card] * tools[family]
        if card < 0:
            assert choices == 0
        else:
            assert min(2, n) <= choices <= 324
            districts[district] += choices
    total = sum(districts.values())
    active = n - n // 8
    assert min(2, n) * active <= total <= 324 * active < 4_000_000
    if n == 1:
        assert total == 1
    if n == 1024:
        assert 1_000 <= total <= 500_000


def validate(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 3
    assert data == generate(seed, n)
    tables, edges, group = data
    assert type(tables) is tuple and len(tables) == 6
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < i and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 1), (0, 3, 3), (1, 3, 2), (2, 2, 1), (2, 2, 3))
    assert type(group) is int and group == 1
    check_counts(tables, n)


if __name__ == "__main__":
    for n in (1, 25, 1024, 8192):
        for seed in (0, 73, 1051, 9389):
            validate(seed, n)
    for seed in range(120):
        validate(seed, 1 + seed % 53)
    for n in (0, 8193, True):
        try:
            generate(0, n)
        except ValueError:
            continue
        raise AssertionError(n)
    print("Catalogue and grouped count checks passed")
