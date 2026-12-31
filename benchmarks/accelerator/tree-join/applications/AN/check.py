"""Check exact input types, key coverage and audit sizes without expanding joins."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(case, n):
    assert type(case) is tuple and len(case) == 3
    tables, edges, group = case
    assert type(tables) is tuple and len(tables) == 5
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and group == 1
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2

    assert edges == ((0, 2, 2), (0, 3, 3), (2, 1, 2), (1, 1, 1))
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
        source = Counter(row[a] for row in tables[parent])
        matches = Counter(row[b] for row in tables[child])
        cap = (3, 3, 3, 2)[child - 1]
        assert source.keys() == matches.keys()
        assert all(1 <= num <= min(cap, source[key]) for key, num in matches.items())


def audit_size(tables):
    readings, references, profiles, bench, certificates = tables
    tests_per_lot = Counter(row[2] for row in bench)
    gains_per_meter = Counter(row[1] for row in certificates)

    choices_per_probe = Counter()
    for _, lot, _, probe in profiles:
        choices_per_probe[probe] += tests_per_lot[lot]
    choices_per_trial = Counter()
    for _, meter, trial, _ in references:
        choices_per_trial[trial] += gains_per_meter[meter]

    total = 0
    for _, _, trial, probe in readings:
        choices = choices_per_probe[probe] * choices_per_trial[trial]
        assert 1 <= choices <= 54
        total += choices
    return total


def main():
    for n in (1, 25, 1024, 8192):
        for seed in (0, 1, 19, 287):
            case = generate(seed, n)
            validate(case, n)
            assert case == generate(seed, n)
            total = audit_size(case[0])
            assert n <= total <= 54 * n < 4_000_000
            if n == 1024:
                assert 1_000 <= total <= 500_000

    for invalid in (0, -1, 8193, True, 1.5):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    print("All 16 generator cases and size checks passed")


if __name__ == "__main__":
    main()
