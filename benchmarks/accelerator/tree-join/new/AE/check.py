"""Verify the concert workload by counting offers per calendar window."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_shape(batch, n):
    assert type(batch) is tuple and len(batch) == 3
    tables, edges, group = batch
    assert type(group) is int and group == 3
    assert type(edges) is tuple and edges == (
        (0, 2, 1), (1, 3, 2), (1, 2, 3), (2, 2, 1), (2, 3, 2))
    for edge in edges:
        assert type(edge) is tuple and all(type(x) is int for x in edge)
    assert type(tables) is tuple and len(tables) == 6
    assert len(tables[0]) == n
    for rows in tables:
        assert type(rows) is tuple and 1 <= len(rows) <= n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < 1 << 31 for x in row)
            assert -2 <= row[0] <= 2


def count_choices(tables):
    inquiries, openings, halls, crews, layouts, packages = tables
    venues = {hall: (capacity, rig) for _, capacity, hall, rig in halls}
    assert len(venues) == len(halls)
    assert all(hall // 5 == rig // 3 for hall, (_, rig) in venues.items())

    seating = Counter(hall for _, hall, _, _ in layouts)
    sound = Counter(rig for _, _, rig, _ in packages)
    assert set(seating) == set(venues) and max(seating.values()) <= 4
    assert set(sound) == {rig for _, rig in venues.values()} and max(sound.values()) <= 5
    assert all(0 < seats <= venues[hall][0] for _, hall, _, seats in layouts)

    blocks = {block: hall for _, _, block, hall in openings}
    assert len(blocks) == len(openings)
    assert max(Counter(window for _, window, _, _ in openings).values()) <= 4
    assert len({(block, team) for _, team, _, block in crews}) == len(crews)
    assert all(team // 8 == city == blocks[block] // 5 for _, team, city, block in crews)
    staffed = Counter(block for _, _, _, block in crews)
    assert max(staffed.values()) <= 3

    choices = Counter()
    locations = {}
    for _, window, block, hall in openings:
        assert locations.setdefault(window, hall // 5) == hall // 5
        rig = venues[hall][1]
        choices[window] += staffed[block] * seating[hall] * sound[rig]
    assert all(1 <= value <= 240 for value in choices.values())
    assert all(promoter // 20 == locations[window] for _, _, window, promoter in inquiries)
    demand = Counter(window for _, _, window, _ in inquiries)
    return sum(freq * choices[window] for window, freq in demand.items())


def check(seed, n):
    batch = generate(seed, n)
    check_shape(batch, n)
    assert batch == generate(seed, n)
    count = count_choices(batch[0])
    assert n <= count <= n * 240 < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000


if __name__ == "__main__":
    for seed in (0, 1, 43, 503):
        for n in (1, 25, 1024, 8192):
            check(seed, n)
    for n in (*range(2, 25), 143, 144, 145, 287, 288, 289):
        check(-13, n)
    for n in (0, 8193, -1, True, 2.5):
        try:
            generate(0, n)
        except ValueError:
            continue
        raise AssertionError(n)
