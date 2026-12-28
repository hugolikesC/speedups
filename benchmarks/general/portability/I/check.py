"""Verify rental quotes from independent piece-by-piece allocations."""
from itertools import product

from workload import cases, compute, special


class Indexed:
    """Expose only the permitted integer-index reads to the single-row rule."""

    def __init__(self, row):
        self.values = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 12
        return self.values[i]

    def forbidden(self, *args):
        raise AssertionError("unexpected row operation")

    __len__ = __iter__ = __eq__ = __ne__ = __hash__ = __bool__ = forbidden


def reference(row):
    # Assemble complete kits using a sequence of individual source tags.
    _, _, size, wanted, shelf, held, limit, wash, release, van, arrival, partial = row
    pieces = ["s"] * (shelf - held)
    if release <= limit:
        pieces.extend(["w"] * wash)
    if arrival <= limit:
        pieces.extend(["v"] * van)
    usable = min(wanted, len(pieces) // size)
    if not partial and usable != wanted:
        usable = 0
    picked = pieces[:usable * size]
    return usable, wanted - usable, picked.count("s"), picked.count("w"), picked.count("v")


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == 5
    assert all(type(x) is int for x in actual)
    assert actual == expected


def verify(rows):
    answers = special(rows, ())
    assert type(answers) is tuple and len(answers) == len(rows)
    expected = []
    for row, answer in zip(rows, answers):
        ref = reference(row)
        exact(compute(row), ref)
        exact(compute(Indexed(row)), ref)
        exact(answer, ref)
        expected.append(ref)
    return answers, tuple(expected)


def generated():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        if previous is not None:
            assert all(jobs[key] != previous[key] for key in jobs)
        previous = jobs
        for name, payload in jobs.items():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert type(requests) is tuple and requests == ()
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            for row in rows:
                assert type(row) is tuple and len(row) == 12
                assert all(type(x) is int and 0 <= x < (1 << 30) for x in row)
                assert row[2] > 0 and row[3] > 0 and row[4] >= row[5]
                assert row[11] in (0, 1)
            replies, expected = verify(rows)
            saved.append((replies, expected))
            assert special(rows[::-1], ()) == expected[::-1]
            assert {r[0] for r in rows} == set(range(1, 33))
            assert any(x[1] == 0 for x in expected)
            assert any(x[0] == 0 for x in expected)
            assert any(x[0] and x[1] for x in expected)
            print(seed, name, len(rows), "quotes verified")
        normal, rush = jobs["ordinary"][0], jobs["adverse"][0]
        assert len(normal) == len(rush)
        for a, b in zip(normal, rush):
            assert a[:3] == b[:3] and a[4:6] == b[4:6] and a[7:] == b[7:]
            assert b[3] > a[3] and b[6] < a[6]
    return saved


def boundaries():
    rows = []
    tested = 0
    for size, qty, free, cleaned, shipped, release, arrival, partial in product(
        range(1, 5), range(1, 5), range(5), range(4), range(4), (9, 10, 11), (9, 10, 11), (0, 1)
    ):
        rows.append((7, 103, size, qty, free + 2, 2, 10, cleaned, release, shipped, arrival, partial))
        if len(rows) == 512:
            verify(tuple(rows))
            tested += len(rows)
            rows.clear()
    if rows:
        verify(tuple(rows))
        tested += len(rows)

    # Check large intermediate products without expanding individual pieces.
    m = (1 << 30) - 1
    big = (7, 105, m, m, m, 0, m, m, m, m, m, 1)
    expected = (3, m - 3, m, m, m)
    exact(compute(Indexed(big)), expected)
    exact(special((big,), ())[0], expected)

    page = (7, 103, 4, 3, 7, 2, 45, 2, 45, 3, 30, 1)
    replies, _ = verify((page, page[:-1] + (0,), page))
    assert replies == ((2, 1, 5, 2, 1), (0, 3, 0, 0, 0), (2, 1, 5, 2, 1))
    return tested


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for verification.")
    retained = generated()
    print(boundaries(), "small supply and deadline combinations verified")
    assert all(saved == expected for saved, expected in retained)
    print("earlier replies preserved")
