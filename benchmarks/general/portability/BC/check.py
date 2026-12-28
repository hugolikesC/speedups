"""Run with python3 -B check.py. No optimizer is needed."""

from itertools import product

from workload import cases, compute, special


class Fields:
    """Expose only integer field reads for the single-record calculation."""

    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, row):
        self.data = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 7
        return self.data[i]

    def __iter__(self):
        raise AssertionError("Unexpected iteration")


def reference(row):
    station, minute, revision, tips, scale, gauge, manual = row
    bucket = tips * scale
    compare = -1
    if manual == -1 and bucket >= 0 and gauge >= 0:
        compare = 0 if bucket - scale <= gauge <= bucket + scale else 1
    for source, depth in ((3, manual), (1, bucket), (2, gauge)):
        if depth >= 0:
            units, remainder = divmod(depth, 100)
            return units + int(remainder >= 50), source, compare
    return -1, 0, -1


def same(got, want):
    assert type(got) is tuple and len(got) == 3
    assert all(type(v) is int for v in got)
    assert got == want, (got, want)


def verify(rows):
    replies = special(rows, ())
    assert type(replies) is tuple and len(replies) == len(rows)
    expected = tuple(map(reference, rows))
    for row, reply, want in zip(rows, replies, expected):
        same(compute(row), want)
        same(compute(Fields(row)), want)
        same(reply, want)
    return replies, expected


def generated(seed):
    samples = cases(seed)
    assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
    assert samples == cases(seed)
    saved = []
    for key, value in samples.items():
        assert type(value) is tuple and len(value) == 2
        rows, requests = value
        assert type(requests) is tuple and requests == ()
        assert type(rows) is tuple and 128 <= len(rows) <= 768
        assert len(rows) == 444
        seen = set()
        for row in rows:
            assert type(row) is tuple and len(row) == 7
            assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
            site, minute, revision, tips, scale, gauge, manual = row
            assert 1 <= site <= 6 and minute in range(0, 360, 5)
            assert revision in (0, 1) and scale > 0 and min(tips, gauge, manual) >= -1
            assert row[:3] not in seen
            if revision:
                assert (site, minute, 0) in seen
            seen.add(row[:3])
        assert sum(rev for site, minute, rev in seen) == 12
        if key == "ordinary":
            assert rows == tuple(sorted(rows))
        replies, expected = verify(rows)
        assert {source for depth, source, flag in replies} == {0, 1, 2, 3}
        assert {flag for depth, source, flag in replies} == {-1, 0, 1}
        saved.append((replies, expected))
    assert all(replies == expected for replies, expected in saved)
    return samples


def boundaries():
    rows = tuple((1, 0, 0, tips, scale, gauge, manual)
                 for tips, scale, gauge, manual in product(
                     (-1, 0, 1, 2), (195, 250, 300),
                     (-1, 0, 49, 50, 249, 250, 749, 750, 751),
                     (-1, 0, 149, 150)))
    verify(rows)
    example = (4, 55, 0, 2, 250, 750, -1)
    same(compute(example), (5, 1, 0))
    same(compute((4, 55, 0, 2, 250, 751, -1)), (5, 1, 1))
    same(compute((4, 55, 1, 2, 250, 751, 0)), (0, 3, -1))
    same(compute((4, 55, 0, -1, 250, 150, -1)), (2, 2, -1))
    same(compute((4, 55, 0, -1, 250, -1, -1)), (-1, 0, -1))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run these checks.")
    boundaries()
    first, second = generated(1), generated(2)
    assert all(first[k] != second[k] for k in first)
    print("Both seeds and boundary checks passed.")
