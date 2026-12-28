"""Check order ingestion with exact rational lengths and an independent oracle."""

from fractions import Fraction
from math import ceil

from workload import cases, compute, special


def reference(row):
    _, _, count, packs, size, roll, lanes, down, waste, pitch, mils, leader = row
    ordered = count * (size if packs else 1)
    per_unit = lanes * (1 if roll else down)
    units = ceil(Fraction(ordered, per_unit))
    extra = (-ordered) % per_unit
    if roll:
        pitch_mm = Fraction(pitch, 1000) * Fraction(254, 10) if mils else Fraction(pitch, 10)
        return ordered, 0, ceil(leader + units * pitch_mm), extra
    return ordered, units + waste, 0, extra


def compare(rows, requests):
    assert type(rows) is tuple and type(requests) is tuple and not requests
    for row in rows:
        assert type(row) is tuple and len(row) == 12
        assert all(type(field) is int and -(2**30) <= field < 2**30 for field in row)
    expected = tuple(reference(row) for row in rows)
    for batch in (tuple(compute(row) for row in rows), special(rows, requests)):
        assert type(batch) is tuple and batch == expected
        for answer in batch:
            assert type(answer) is tuple and len(answer) == 4
            assert all(type(n) is int for n in answer)
    return expected


def edges():
    examples = (
        ((0, 1, 19, 0, 0, 0, 3, 3, 2, 0, 0, 0), (19, 5, 0, 8)),
        ((1, 1, 2, 1, 12, 0, 3, 4, 0, 0, 1, 0), (24, 2, 0, 0)),
        ((0, 2, 5, 0, 0, 1, 2, 0, 0, 125, 0, 100), (5, 0, 138, 1)),
        ((2, 1, 7, 0, 0, 1, 2, 0, 0, 1000, 1, 25), (7, 0, 127, 1)),
        ((0, 3, 7, 0, 0, 1, 2, 0, 0, 254, 0, 25), (7, 0, 127, 1)),
        ((1, 2, 2, 1, 10, 1, 2, 0, 0, 500, 1, 0), (20, 0, 127, 0)),
        ((3, 1, 1, 1, 1, 0, 1, 1, 3, 0, 0, 0), (1, 4, 0, 0)),
    )
    rows, expected = zip(*examples)
    assert compare(rows, ()) == expected
    # Test lengths on both sides of an exact millimetre and a full last row.
    boundary = tuple((2, i, count, 0, 0, 1, lanes, 0, 0, pitch, 1, 0)
                     for i, (count, lanes, pitch) in enumerate(
                         ((n, k, p) for k in (1, 2, 5, 9) for n in range(1, 30)
                          for p in (499, 500, 501)), 1))
    assert compare(boundary[::-1], ()) == compare(boundary, ())[::-1]


def main():
    edges()
    previous = {}
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == cases(seed)
        for title, payload in samples.items():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert 128 <= len(rows) <= 768 and payload != previous.get(title)
            assert len({(r[0], r[1]) for r in rows}) == len(rows)
            assert len({(r[3], r[5], r[10]) for r in rows}) == 8
            compare(rows, requests)
            print(seed, title, len(rows), "orders,", sum(r[5] for r in rows), "roll orders")
        previous = samples
    print("All checks passed.")


if __name__ == "__main__":
    main()
