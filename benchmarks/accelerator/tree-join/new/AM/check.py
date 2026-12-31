"""Check the replay schema and complete path counts without expanding joins."""

from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 3
    assert case == generate(seed, n)
    tables, edges, group = case
    assert type(group) is int and group in (1, 2, 3)
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2

    assert edges == ((0, 1, 3), (1, 1, 2), (1, 1, 3), (3, 2, 1)) and group == 2
    frames, sightings, tags, bindings, passes = tables
    assert len(sightings) == n
    frame_ids = {row[1] for row in frames}
    assert len(frame_ids) == len(frames)
    assert frame_ids == {row[3] for row in sightings}
    assert len({(obj, frame) for _, obj, _, frame in sightings}) == n

    # Each observation has one frame. Count both of its branches by object.
    lifetime = Counter(row[1] for row in sightings)
    labels = Counter(row[2] for row in tags)
    stages = Counter(row[1] for row in passes)
    assert all(1 <= width <= 3 for width in stages.values())
    alternatives = Counter()
    slots = defaultdict(list)
    for sign, slot, material, obj in bindings:
        assert material in stages
        alternatives[obj] += stages[material]
        slots[obj, slot].append((sign, material))
    for rows in slots.values():
        assert 1 <= len(rows) <= 2
        if len(rows) == 2:
            assert {sign for sign, _ in rows} == {-1, 1}
            assert rows[0][1] != rows[1][1]
    assert labels.keys() == alternatives.keys() == lifetime.keys()
    assert all(1 <= labels[obj] <= 3 and 1 <= alternatives[obj] <= 18 for obj in lifetime)

    count = sum(lifetime[obj] * labels[obj] * alternatives[obj] for obj in lifetime)
    assert n <= count <= n * 54 < 4_000_000
    if n == 1:
        assert count == 1
    if n == 1024:
        assert 1_000 <= count <= 500_000
    return count


def check():
    for n in (1, 2, 5, 25, 1024, 8192):
        counts = tuple(validate(seed, n) for seed in (3, 29, 470))
        if n >= 25:
            assert len(set(counts)) > 1
    for invalid in (0, 8193):
        try:
            generate(3, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid budget accepted")
    print("Checks passed.")


if __name__ == "__main__":
    check()
