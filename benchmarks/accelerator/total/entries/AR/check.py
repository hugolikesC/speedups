"""Check exact answers and callback budgets against a direct two-stage map."""

from collections import Counter

from candidate import run


class Answer(tuple):
    __slots__ = ()
    __hash__ = None


def same(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert a == b


def check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    left, right = Counter(), Counter()

    def first(x):
        left[x] += 1
        return prepare(x)

    def last(x):
        right[x] += 1
        return finish(x)

    same(run(first, last, items), expected)
    assert left <= Counter(items)
    assert right <= Counter(prepared)
    return sum(left.values()), sum(right.values())


def cycle_boundaries():
    # A repeated prefix of at least one stride must be visible at either
    # stage when all keys in the first period differ.
    for n in (16, 17, 24, 63, 64, 65, 151):
        unique = tuple(range(n))
        for period in range(1, n - int(n ** 0.5) + 1):
            repeated = tuple(i % period for i in unique)
            assert check(repeated, str, len) == (period, period)
            assert check(unique, lambda i: i % period, str) == (n, period)


def main():
    assert check((), len, str) == (0, 0)
    assert check(("one",), str.upper, len) == (1, 1)
    assert run(len, str, (b"aa", b"", b"z", b"aa")) == ("2", "0", "1", "2")

    for n in (2, 15, 16, 17, 63, 64, 65, 4097):
        assert check(tuple(range(n)), str, len) == (n, n)
    cycle_boundaries()

    # Both kinds of widely spaced reuse, including a partial final cycle.
    cycle = tuple(range(1009))
    periodic = cycle * 3 + cycle[:101]
    assert check(periodic, str, len) == (1009, 1009)
    assert check(tuple(range(len(periodic))), lambda i: i % 1009, str) == (len(periodic), 1009)
    check(periodic[:-1] + (-9,), abs, str)
    check(cycle + (0,), str, str.encode)
    # Both levels have a partial last cycle. Final values cannot be dictionary keys.
    edits = (tuple(range(34)) * 3)[:-2]
    assert check(edits, lambda i: i % 11, lambda x: Answer((x,))) == (34, 11)

    # Irregular multiplicities and two levels of overlapping groups.
    rows = tuple(str(i) for i in range(16) for _ in range(2 + i % 3))
    answers = (None, False, 0, (), "", b"", (False,), (0,))
    assert check(rows, lambda x: int(x) // 2, answers.__getitem__) == (16, 8)
    assert check(rows, lambda x: int(x) % 8, answers.__getitem__) == (16, 8)
    assert check(tuple(range(16)) * 3, lambda x: x // 2, answers.__getitem__) == (16, 8)
    check(rows[::-1], str.encode, bytes.upper)
    check((-1, -2, -2, -1, 0) * 27, int, str)
    check((10**60, -1, -2) * 91, lambda x: x % 7, lambda x: (x, None))

    # Every sampled key is unique, but most positions contain the same key.
    hidden = tuple(i if i < 20 or i % 20 == 0 or i == 399 else -1 for i in range(400))
    check(hidden, str, str.encode)
    assert check((b"red",) * 131072, bytes.upper, lambda _: False) == (1, 1)
    print("All mapping checks passed")


if __name__ == "__main__":
    main()
