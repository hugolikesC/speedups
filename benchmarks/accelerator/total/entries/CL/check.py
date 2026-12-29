"""Differential checks with a per-argument budget for each callback."""

from collections import Counter

from candidate import run


class Answer:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("answers need no comparison")

    def __bool__(self):
        raise AssertionError("answers need no truth test")


def check(prepare, finish, items):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    sources = Counter(items)
    projections = Counter(middle)

    def first(item):
        assert sources[item] > 0
        sources[item] -= 1
        return prepare(item)

    def second(key):
        assert projections[key] > 0
        projections[key] -= 1
        return finish(key)

    result = run(first, second, items)
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted
    return len(items) - sum(sources.values()), len(items) - sum(projections.values())


def examples():
    def width(code):
        return int(code.split(b"-")[1])

    def strips(mm):
        return (mm + 9) // 10

    rolls = (b"red-25", b"blue-25", b"white-7", b"red-25")
    assert run(width, strips, rolls) == (3, 3, 1, 3)
    assert check(width, strips, rolls) == (3, 2)
    assert check(width, strips, ()) == (0, 0)
    assert check(width, strips, rolls[:1]) == (1, 1)
    assert check(width, strips, (rolls[0],) * 1024) == (1, 1)
    assert run(width, lambda mm: mm * 2, rolls) == (50, 50, 14, 50)


def shapes():
    for n in (2, 3, 4, 15, 16, 17, 31, 32, 33, 127, 128, 129, 513):
        unique = tuple(range(n))
        assert check(str, int, unique) == (n, n)
        for p in (1, n // 2, n - 1):
            assert check(str, int, tuple(i % p for i in unique)) == (p, p)
            assert check(lambda x: x % p, str, unique) == (n, p)

    keys = tuple(range(4099))
    assert check(lambda x: str(x % 137), lambda s: s.encode() * 128, keys) == (4099, 137)
    assert check(lambda x: b"same", lambda s: (s,) * 64, keys) == (4099, 1)
    varied = tuple(map(str, keys[:700] + (17, 39, 17) * 350 + keys[700:]))
    check(lambda s: s.encode(), lambda b: (b, len(b)), varied)

    # The sparse sample may overlook a large class between its grid points.
    def hidden(i):
        return i if i < 16 or i >= 240 or i % 16 == 0 else -1

    check(hidden, str, tuple(range(256)))

    # Negative keys -1 and -2 can have the same hash. Preserve their positions.
    callback = lambda k: (None, False, (), 0, b"", "", 1, True)[k % 8]
    assert check(lambda x: x, callback, (-1, -2, 0, 1, 2, 3, 4, 5) * 16384) == (8, 8)
    wide = (1 << 219, 1, -(1 << 190), 3) * 40
    answers = run(lambda x: x % 3, lambda key: Answer(), wide)
    assert len(answers) == len(wide) and all(type(x) is Answer for x in answers)


if __name__ == "__main__":
    examples()
    shapes()
