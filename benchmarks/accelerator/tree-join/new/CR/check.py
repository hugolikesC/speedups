"""Validate the synthetic registers and count work using room subtotals."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is tuple and len(data) == 3
    tables, edges, group = data
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    assert edges == ((0, 1, 3), (0, 1, 2), (1, 1, 2), (2, 3, 1), (4, 2, 3))

    galleries, changes, displays, rounds, catalogue, checks = tables
    rooms = {row[1] for row in galleries}
    assert len(rooms) == len(galleries)
    materials = {row[1]: row[2] for row in catalogue}
    assert len(materials) == len(catalogue) == n
    assert len({row[3] for row in displays}) == len(displays) == n - n // 8
    assert len({(row[3], row[2]) for row in changes}) == len(changes)
    assert max(Counter(row[3] for row in changes).values()) <= 12
    assert max(Counter((row[2], row[1]) for row in displays).values()) <= 4

    # Each revision contributes one choice per scheduled round, including
    # pending changes. Each displayed accession contributes its checklist.
    per_template = Counter(row[2] for row in rounds)
    per_material = Counter(row[3] for row in checks)
    visits = Counter()
    for _, template, _, room in changes:
        assert 1 <= per_template[template] <= 3
        visits[room] += per_template[template]
    tasks = Counter()
    for _, _, room, accession in displays:
        length = per_material[materials[accession]]
        assert 1 <= length <= 4
        tasks[room] += length
    assert set(visits) == set(tasks) == rooms

    # The two independent choices meet at the gallery.
    count = sum(visits[room] * tasks[room] for room in rooms)
    assert min(n, 3) * len(displays) <= count <= 144 * len(displays)
    assert 1 <= count < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000


def check():
    for seed in (0, 17, 509, 9109):
        for n in (1, 2, 3, 4, 18, 25, 36, 37, 48, 1024, 8192):
            validate(seed, n)
    for n in (0, 8193):
        try:
            generate(0, n)
        except ValueError:
            continue
        raise AssertionError("invalid catalogue size accepted")


if __name__ == "__main__":
    check()
