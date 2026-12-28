"""Standalone tests for shelf allocation codes."""

from itertools import product

import application


def _reference(ticket):
    # Read decimal fields and count possible positions of each far edge.
    text = str(ticket).zfill(12)
    edges = [int(text[i:i + 3]) for i in (0, 3, 6)]
    count = int(text[9:])
    candidates = []
    for up in (2, 1, 0):
        left, right = [edge for i, edge in enumerate(edges) if i != up]
        for across, back in ((left, right), (right, left)):
            cols = len(range(across, 1201, across))
            rows = len(range(back, 601, back))
            layers = len(range(edges[up], 401, edges[up]))
            candidates.append(cols * rows * layers)
    capacity = max(candidates)
    if capacity == 0:
        return 0
    compartments = len(range(0, count, capacity))
    return compartments * 10 + candidates.index(capacity) + 1


def _compare(items, expected=None):
    simple = tuple(map(application.convert, items))
    bulk = application.fast(items)
    assert type(bulk) is tuple and len(bulk) == len(items)
    for answers in (simple, bulk):
        assert all(type(code) is int and 0 <= code < 2**62 for code in answers)
    assert simple == bulk
    if expected is not None:
        assert simple == expected


def _hand():
    # Eight cartons fit in either of the first two poses. The first wins.
    assert application.convert(600_300_200_017) == 31
    cases = (
        (600_300_200_008, 11), (600_300_200_009, 21), (600_300_200_017, 31),
        (500_400_300_009, 33), (400_400_400_003, 11), (401_401_401_003, 0),
        (800_500_200_003, 21), (500_800_200_003, 22), (800_200_500_003, 23),
        (500_200_800_003, 24), (200_800_500_003, 25), (200_500_800_003, 26),
        (799_499_199_003, 21), (801_501_201_003, 31), (999_600_400_999, 9991),
        (700_605_100_001, 0), (1_001_001_999, 11),
    )
    items, expected = zip(*cases)
    _compare(items, expected)
    _compare(items[::-1] + items, expected[::-1] + expected)
    _compare((items[0],) * 15, (11,) * 15)
    _compare((), ())


def _boundaries():
    edges = (1, 199, 200, 201, 299, 300, 301, 399, 400, 401, 599, 600, 601, 999)
    items = tuple(a * 10**9 + b * 10**6 + c * 1000 + 37
                  for a, b, c in product(edges, repeat=3))
    _compare(items, tuple(map(_reference, items)))


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    _hand()
    _boundaries()
    for n in (0, 1, 13, 256, 8192):
        first, second = (application.unique(seed, n) for seed in (1, 2))
        if n:
            assert first != second
        for seed, items in ((1, first), (2, second)):
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert all(all(1 <= (x // base) % 1000 <= 999
                           for base in (1, 1000, 10**6, 10**9)) for x in items)
            _compare(items)
            _compare(items[1::2] + items[::2])
        mixed = second[::-3] + first[::2] + second[:8] + first[:8]
        _compare(mixed)
        _compare(mixed[::-1])


if __name__ == "__main__":
    main()
