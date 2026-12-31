"""Validate the assembly schema and count alternatives without forming joins."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def count_choices(tables):
    tickets, housings, motors, coatings, gaskets, leads = tables
    paint = Counter(row[1] for row in coatings)
    seals = Counter(row[1] for row in gaskets)
    cords = Counter(row[1] for row in leads)
    for stock in (paint, seals, cords):
        assert max(stock.values()) <= 3
    assert -1 not in paint
    assert sum(row[3] == -1 for row in tickets) <= len(tickets) // 4
    housings_per_model = Counter(row[1] for row in housings)
    motors_per_model = Counter(row[2] for row in motors)
    assert min(housings_per_model.values()) >= min(2, len(tickets))
    assert max(housings_per_model.values()) <= 3
    assert max(motors_per_model.values()) <= 3

    left, right = Counter(), Counter()
    for _, model, rim, _ in housings:
        assert seals[rim] > 0
        left[model] += seals[rim]
    for _, _, model, plug in motors:
        assert cords[plug] > 0
        right[model] += cords[plug]
    assert max(left.values()) <= 9 and max(right.values()) <= 9

    by_line = Counter()
    for _, line, model, finish in tickets:
        assert 1 <= line <= 16
        assert left[model] and right[model]
        assert finish == -1 or paint[finish] > 0
        by_line[line] += left[model] * right[model] * paint[finish]
    return sum(by_line.values())


def validate(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 3
    assert job == generate(seed, n)
    tables, edges, group = job
    assert type(tables) is tuple and len(tables) == 6 and len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 2, 1), (0, 2, 2), (0, 3, 1), (1, 2, 1), (2, 3, 1))
    count = count_choices(tables)
    assert n <= count <= 3**5 * n < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000
    if n >= 1024:
        assert any(row[3] == -1 for row in tables[0])
        assert any(row[0] < 0 for row in tables[0])
        assert any(row[0] == 0 for row in tables[1])


if __name__ == '__main__':
    for seed in (1, 2, 31):
        for size in (1, 2, 3, 4, 5, 25, 1024, 8192):
            validate(seed, size)
    assert generate(1, 25) != generate(2, 25)
    print('Assembly table and grouped count checks passed.')
