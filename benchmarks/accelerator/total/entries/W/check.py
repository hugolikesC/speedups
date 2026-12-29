"""Check exact answers and the budget for each argument of each stage."""

from collections import Counter

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            same(got, want)
    else:
        assert actual == expected


def exercise(prepare, finish, items):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    first = Counter(items)
    second = Counter(middle)

    def checked_prepare(key):
        assert first[key] > 0
        first[key] -= 1
        return prepare(key)

    def checked_finish(key):
        assert second[key] > 0
        second[key] -= 1
        return finish(key)

    same(run(checked_prepare, checked_finish, items), expected)
    return sum(first.values()), sum(second.values())


def identity(x):
    return x


def main():
    same(run(abs, str, ()), ())
    same(run(abs, str, (-7,)), ("7",))
    colors = ("red/1", "red/2", "blue/1", "red/1") * 3
    same(run(lambda s: s.partition("/")[0], str.upper, colors),
         ("RED", "RED", "BLUE", "RED") * 3)

    answers = (None, False, 0, "", (), b"", (False, None))
    keys = tuple(range(4096))
    exercise(str, lambda s: (s, len(s)), keys)
    left, right = exercise(lambda x: x % 7, answers.__getitem__, keys)
    assert left == 0 and right > 0
    left, right = exercise(identity, answers.__getitem__, tuple(range(7)) * 500)
    assert left > 0 and right > 0

    for n in (1, 2, 7, 8, 24, 25, 127, 129, 1025):
        exercise(str, len, (0,) * n)
        exercise(lambda x: x % 3, str, tuple(range(n)))
        exercise(abs, lambda value: (value, False), tuple(i - n // 2 for i in range(n)))

    # Late unsampled exceptions to an otherwise tiny vocabulary.
    rare = (0, 1, 2, 3) * 256
    rare = rare[:-9] + (999,) + rare[-8:]
    for data in (rare, rare[::-1], (0,) * 1001 + (55,) + (0,) * 22):
        exercise(lambda x: x % 5, str, data)
        exercise(data.__getitem__, str, tuple(range(len(data))))
    exercise(identity, str, (2,) * 8 + tuple(range(4000)))
    exercise(str, len, tuple(range(73)) * 40 + tuple(range(600, 1100)))
    exercise(identity, lambda x: (x, -x), (-1, -2, 1 << 240, -(1 << 240)) * 300)
    exercise(bytes.upper, bytes.lower, (b"ab", b"AB", b"", b"\xff") * 400)
    exercise(lambda x: x.encode(), len, ("", "t", "\u03a0", "two") * 500)

    formats = (int, str, lambda x: str(x).encode("ascii"))
    for source in formats:
        data = tuple(map(source, range(57))) * 19
        for target in formats:
            exercise(lambda x: target(int(x) % 4), lambda y: (y, False, ()), data)

    # Include the largest legal gather with empty and false result values.
    many = (b"x", b"") * 65536
    result = run(len, (False, ()).__getitem__, many)
    assert type(result) is tuple and result == ((), False) * 65536
    assert result[1] is False and type(result[0]) is tuple


if __name__ == "__main__":
    main()
