"""One-call correctness checks, including the callback budget for each key."""

from collections import Counter

from candidate import run


def check(items, prepare, finish):
    expected = tuple(map(finish, map(prepare, items)))
    available = Counter(items)
    produced = Counter()

    def first(x):
        assert available[x] > 0
        available[x] -= 1
        y = prepare(x)
        produced[y] += 1
        return y

    def last(y):
        assert produced[y] > 0
        produced[y] -= 1
        return finish(y)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    prepared = len(items) - sum(available.values())
    return prepared, prepared - sum(produced.values())


def same(x):
    return x


def false_value(i):
    return (False, None, (), 0, b"", "")[i % 6]


def main():
    assert check((), same, same) == (0, 0)
    assert check((b"",), len, false_value) == (1, 1)
    assert run(lambda x: x // 2, str, (8, 2, 3, 8) * 20) == ("4", "1", "1", "4") * 20
    assert check(("lamp",) * 131072, str.upper, len) == (1, 1)
    assert check(tuple(range(4097)), str, str.upper) == (4097, 4097)
    assert check(tuple(range(1501)), lambda x: b"blue", len) == (1501, 1)

    # Runs at both ends, with transitions and one-position exceptions inside.
    for n in (7, 8, 9, 15, 16, 17, 31, 32, 33, 47, 48, 49, 513):
        rows = tuple(range(n))
        check(rows, lambda x: int(x == n // 2), false_value)
        check(rows, lambda x: str(x // 16), str.upper)
        check(rows, lambda x: x % 6, false_value)
        check(tuple(x % 6 for x in rows), same, false_value)

    rows = tuple(range(600))
    check(rows, lambda x: -1 if x < 16 or x >= 584 else x % 2, false_value)
    check(rows, lambda x: (x % 5).to_bytes(1, "big"), bytes.hex)
    check(tuple(i if i % 5 else -1 for i in rows), lambda i: str(i % 31), len)
    check((-1, -2) * 60, same, false_value)

    # A key absent from both edges and the midpoint must not redo the others.
    def rare(i):
        return 5 if i == 551 else i % 4

    assert check(rows, rare, false_value) == (600, 5)
    few = tuple(map(rare, rows))
    assert check(few, same, false_value) == (5, 5)
    centered = few[:300] + (6,) + few[:300]
    assert check(centered, same, false_value) == (5, 5)
    assert check(tuple(range(601)), centered.__getitem__, false_value) == (601, 5)
    check(tuple(str(i % 29) for i in range(900)), str.encode, bytes.upper)
    check(tuple(bytes((i % 11,)) for i in range(750)), bytes.hex, str.upper)
    assert run(same, str.lower, ("ABC", "XYZ") * 40) == ("abc", "xyz") * 40
    assert run(same, str.upper, ("ABC", "XYZ") * 40) == ("ABC", "XYZ") * 40


if __name__ == "__main__":
    main()
