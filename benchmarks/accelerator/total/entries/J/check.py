"""Check exact values and charge calls against real argument occurrences."""

from collections import Counter
from candidate import run


def equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            equal(a, b)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw = Counter(items)
    mid = Counter(prepared)

    def first(x):
        assert type(x) is type(items[0]) and raw[x] > 0
        raw[x] -= 1
        return prepare(x)

    def second(y):
        assert type(y) is type(prepared[0]) and mid[y] > 0
        mid[y] -= 1
        return finish(y)

    equal(run(first, second, items), expected)
    return len(items) - sum(raw.values()), len(items) - sum(mid.values())


class Printer:
    def __getattribute__(self, name):
        raise AssertionError("callable inspected")

    def __call__(self, x):
        return (x, ())


def check():
    equal(run(lambda x: x // 6, lambda x: f"Set {x + 1}",
              (20, 0, 12, 18, 7, 6, 12, 13)),
          ("Set 4", "Set 1", "Set 3", "Set 4", "Set 2", "Set 2", "Set 3", "Set 3"))
    assert compare(abs, str, ()) == (0, 0)
    assert compare(str.encode, len, ("blue",)) == (1, 1)
    compare(lambda x: -x - 1, str, tuple(range(4096)))
    compare(lambda x: x, lambda y: y + 1, (-1, -2, 1 << 233, 0) * 80)
    compare(len, str, (b"red",) * 130 + tuple(str(i).encode() for i in range(359)))

    for n in (7, 8, 9, 255, 256, 257):
        compare(lambda x: x % 6, lambda v: (None, False, 0, (), "", b"")[v],
                tuple(range(n)))
    assert compare(abs, str, (-42,) * 1000) == (1, 1)
    assert compare(lambda x: b"cover", lambda v: None, tuple(range(512))) == (512, 1)

    jobs = tuple(str(x) for x in range(600) for _ in range(2))
    for _ in range(2):
        assert compare(lambda x: int(x) % 17, str, jobs) == (600, 17)
    ids = tuple(range(1024))
    assert compare(lambda x: str(x % 11).encode(), len, ids) == (1024, 11)
    compare(lambda x: -1 if x % 2 else -2, lambda x: False if x == -1 else 0, ids)
    compare(lambda x: 3 if x == 17 else 0, lambda x: x + 1, ids)
    equal(run(lambda x: x % 7, Printer(), ids), tuple((x % 7, ()) for x in ids))

    # Every sampled code is distinct, but most other records share one code.
    compare(lambda x: x if x < 32 or x >= 992 or x % 32 == 0 else -1, str, ids)
    assert run(abs, str, (-3,) * 131072) == ("3",) * 131072


if __name__ == "__main__":
    check()
