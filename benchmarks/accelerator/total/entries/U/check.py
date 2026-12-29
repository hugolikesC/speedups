"""Verify order, types and per-key callback budgets."""

from collections import Counter
from candidate import run


def check(items, prepare, finish):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    raw_left = Counter(items)
    mid_left = Counter(mids)

    def counted_prepare(x):
        assert raw_left[x] > 0
        raw_left[x] -= 1
        return prepare(x)

    def counted_finish(x):
        assert mid_left[x] > 0
        mid_left[x] -= 1
        return finish(x)

    actual = run(counted_prepare, counted_finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    return len(items) - sum(raw_left.values()), len(items) - sum(mid_left.values())


def main():
    assert check((), len, str) == (0, 0)
    assert run(len, str, (b"lamp",)) == ("4",)
    assert check((7,), str, len) == (1, 1)
    for n in (31, 32, 33, 63, 64, 65):
        check(tuple(i % 7 for i in range(n)), str, len)

    unique = tuple(range(-1000, 1001))
    assert check(unique, str, int) == (2001, 2001)
    assert check(unique, lambda x: "shared", lambda x: False) == (2001, 1)

    words = (b"blue", b"red", b"amber") * 321
    assert check(words, len, lambda n: n * n) == (3, 3)
    answers = (None, False, (), 0, b"", "")
    rows = tuple(str(i) for i in range(3000))
    assert check(rows, lambda x: int(x) % 6, answers.__getitem__) == (3000, 6)

    both = tuple(i // 8 for i in range(1024))
    assert check(both, lambda x: b"odd" if x % 2 else b"even", len) == (128, 2)
    check(both[::-1], lambda x: x % 5, lambda x: (x, False))
    assert check((-1, -2) * 100, str, len) == (2, 2)
    uneven = (-1, -2) * 56 + tuple(range(2048)) + (1 << 160,) * 17
    check(uneven, lambda x: -x, str)
    check(uneven, lambda x: x % 9, lambda x: (x,))

    # The prepared prefix gives no hint of the long constant tail.
    check(tuple(range(4096)), lambda x: min(x, 128), lambda x: x * 7)
    assert check((b"",) * 131072, len, lambda x: None) == (1, 1)
    assert run(len, lambda x: x + 2, (b"",) * 48) == (2,) * 48


if __name__ == "__main__":
    main()
