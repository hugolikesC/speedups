"""Verify the sensor workload and bound complete bundles by grouped counts."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(job, n):
    assert type(job) is tuple and len(job) == 3
    tables, edges, group = job
    assert type(group) is int and group == 2
    assert type(tables) is tuple and len(tables) == 6
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert edges == ((0, 1, 2), (0, 2, 1), (2, 3, 2), (0, 3, 1), (4, 2, 1))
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
        counts = Counter(row[b] for row in tables[child])
        assert counts.keys() == {row[a] for row in tables[parent]}
        assert max(counts.values()) <= (24, 2, 4, 4, 3)[child - 1]

    batches, readings, profiles, references, rules, outputs = tables
    assert len(readings) == n
    assert tuple(row[1] for row in batches) == tuple(range(len(batches)))
    assert len({row[2] for row in rules}) == len(rules)
    samples = Counter()
    for level, tick, batch, deviation in readings:
        assert tick == samples[batch]
        samples[batch] += 1
        magnitude = 0 if abs(deviation) < 4 else 1 if abs(deviation) < 15 else 2
        assert level == (-magnitude if deviation < 0 else magnitude)

    # Count calibration and routing choices separately, once per key.
    points = Counter(row[2] for row in references)
    calibrations = Counter()
    for _, stream, _, profile in profiles:
        calibrations[stream] += points[profile]
    destinations = Counter(row[1] for row in outputs)
    reporting = Counter()
    for _, plan, rule, _ in rules:
        reporting[plan] += destinations[rule]
    count = sum(samples[b] * calibrations[s] * reporting[p] for _, b, s, p in batches)
    assert n <= count <= 96 * n < 4_000_000
    return count


def main():
    for seed in (5, 16, 37, 92):
        for n in (1, 2, 3, 7, 25, 1024, 8192):
            job = generate(seed, n)
            assert job == generate(seed, n)
            count = validate(job, n)
            if n == 1:
                assert count == 1
            if n == 1024:
                assert 1000 <= count <= 500_000
    for invalid in (0, 8193, True):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError("Accepted an invalid reading count")
    print("All shape, repeatability and count checks passed.")


if __name__ == "__main__":
    main()
