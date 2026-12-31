"""Check the schema and count evidence bundles without expanding the join."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(job, n):
    assert type(job) is tuple and len(job) == 3
    tables, edges, group = job
    assert type(tables) is tuple and len(tables) == 6
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 1
    assert edges == ((0, 2, 1), (1, 2, 1), (2, 3, 2), (0, 3, 2), (0, 1, 3))
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < c and 1 <= a <= 3 and 1 <= b <= 3
        keys = {row[a] for row in tables[parent]}
        counts = Counter(row[b] for row in tables[c])
        assert counts.keys() == keys
        assert max(counts.values()) <= (2, 4, 3, 3, 4)[c - 1]

    parcels, tests, stops, sensors, scans, audits = tables
    # Each tote belongs to one run, each run to one shift and one belt.
    assert len({(p[3], p[2]) for p in parcels}) == len({p[3] for p in parcels})
    assert len({(p[2], p[1]) for p in parcels}) == len({p[2] for p in parcels})
    assert len({(t[1], t[2]) for t in tests}) == len({t[1] for t in tests})

    channels = Counter(s[2] for s in sensors)
    per_belt = Counter()
    for _, belt, _, station in stops:
        per_belt[belt] += channels[station]
    per_run = Counter()
    for _, run, belt, _ in tests:
        per_run[run] += per_belt[belt]
    per_tote = Counter(scan[2] for scan in scans)
    per_shift = Counter(audit[3] for audit in audits)
    total = sum(
        per_run[run] * per_tote[tote] * per_shift[shift]
        for _, shift, run, tote in parcels
    )
    assert n <= total <= 288 * n < 4_000_000
    return total


def main():
    for seed in (3, 29, 74, 271):
        for n in (1, 2, 3, 4, 25, 1024, 8192):
            job = generate(seed, n)
            assert job == generate(seed, n)
            count = validate(job, n)
            if n == 1024:
                assert 1000 <= count <= 500_000
    for n in (0, 8193, True):
        try:
            generate(0, n)
        except ValueError:
            continue
        raise AssertionError("Accepted an invalid parcel count")
    print("All schema, repeatability and grouped count checks passed.")


if __name__ == "__main__":
    main()
