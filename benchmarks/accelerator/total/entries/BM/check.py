"""Exact results and per-key call budgets for the cycle mapper."""

from collections import Counter
from itertools import product

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def limited(function, remaining):
    def call(x):
        assert remaining[x] > 0
        remaining[x] -= 1
        return function(x)
    return call


def verify(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw = Counter(items)
    mid = Counter(middle)
    actual = run(limited(prepare, raw), limited(finish, mid), items)
    same(actual, expected)
    return len(items) - sum(raw.values()), len(items) - sum(mid.values())


def badge(i):
    return (None, False, 0, (), "", b"", (0, False))[i % 7]


def main():
    same(run(len, badge, ("aa", "", "x", "aa", "xyz")), (0, None, False, 0, ()))
    assert verify((), len, badge) == (0, 0)
    assert verify((b"",), len, badge) == (1, 1)
    assert verify(("a", "a"), len, badge) == (1, 1)
    assert verify(("a", "b"), len, badge) == (2, 1)
    assert verify(("a", "bb"), len, badge) == (2, 2)
    assert verify((17,) * 65, str, len) == (1, 1)

    distinct = tuple(range(1021))
    assert verify(distinct, str, str.encode) == (1021, 1021)
    assert verify(distinct, lambda x: x % 71, badge) == (1021, 71)
    assert verify(distinct, lambda x: b"x", len) == (1021, 1)

    mixed = tuple(range(9)) + (5, 0, 7, 6, 5, 5, 1, 0, 4, 2)
    groups = (0, 0, 1, 2, 2, 2, 0, 1, 2)
    assert verify(mixed, groups.__getitem__, badge) == (9, 3)
    verify(mixed, lambda x: x % 3, badge)
    verify(mixed[::-1], str, str.upper)
    assert verify((0,) + (3,) * 300 + (1,), int, badge) == (3, 3)
    assert verify((8,) + (0, 1, 2) * 70 + (9,), int, badge) == (5, 5)
    verify((0, 0) + tuple(range(1, 1024)), int, badge)
    verify(tuple(range(80)) + (0, 80), lambda x: x * x, badge)
    verify((-1, -2, -1, 1 << 500, -2, -(1 << 500), -2, 0), int, badge)

    # Preserve the leading key count and last value but break one interior copy.
    pattern = (0, 1, 2, 3) * 257
    broken = pattern[:514] + (7,) + pattern[515:]
    assert verify(broken, int, badge) == (5, 5)
    assert verify(tuple(range(len(broken))), broken.__getitem__, badge) == (len(broken), 5)

    for n in range(7):
        for items in product((0, 1, 2), repeat=n):
            verify(items, lambda x: x // 2, badge)

    # The leading key occurs twice per cycle, and the last copy is partial.
    cycle = (b"aa", b"b", b"aa", b"", b"cc", b"dddd", b"eeeee")
    full, tail = divmod(131072, len(cycle))
    assert verify(cycle * full + cycle[:tail], len, badge) == (7, 5)


if __name__ == "__main__":
    main()
