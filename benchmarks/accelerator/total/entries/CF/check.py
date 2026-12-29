"""Compare values and bound calls separately for every real argument."""

from collections import Counter
from candidate import run


def checked(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_budget, mid_budget = Counter(items), Counter(middle)

    def first(x):
        assert raw_budget[x] > 0
        raw_budget[x] -= 1
        return prepare(x)

    def second(y):
        assert mid_budget[y] > 0
        mid_budget[y] -= 1
        return finish(y)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for value, want in zip(actual, expected):
        assert type(value) is type(want) and value == want
    return len(items) - sum(raw_budget.values()), len(items) - sum(mid_budget.values())


def identity(x):
    return x


def flags(x):
    return (None, False, (), 0, b"", "", (None, False))[x % 7]


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __getattribute__(self, name):
        raise AssertionError("inspected callable")

    def __call__(self, x):
        return x % 5

    def __bool__(self):
        raise AssertionError("tested an output for truth")


def check():
    assert run(identity, flags, ()) == ()
    assert run(int, flags, ("2",)) == ((),)
    assert run(int, lambda x: x * 2, (b"3", b"6", b"3")) == (6, 12, 6)
    for n in (0, 1, 2, 31, 32, 33, 127, 1024, 4097):
        unique = tuple(range(n))
        checked(unique, str, str.upper)
        checked(unique, lambda x: x % 7, flags)
        checked(unique, lambda x: bytes([x % 3]), bytes.hex)
        checked(tuple(str(i % 4) for i in unique), int, flags)

    # Compression before preparation, after it, or at both places.
    assert checked((b"4", b"5") * 1024, int, flags) == (2, 2)
    assert checked(tuple(range(2048)), lambda x: x % 4, flags) == (2048, 4)
    assert checked(tuple(i % 72 for i in range(4096)), lambda x: x % 3, flags) == (72, 3)

    # Negative integers can share a hash while naming different answers.
    checked((-1, -2, 0, 1 << 130) * 100, identity, flags)
    checked(tuple(range(512)), lambda x: -1 - x % 2, str)
    checked(tuple(range(130)) + (0,) * 600 + tuple(range(70)), identity, flags)
    checked(tuple(i - (i % 20 == 1) for i in range(200)), str, len)
    checked(tuple(range(2048)), lambda i: 0 if i < 64 else i, flags)
    checked(tuple(range(2048)), lambda i: i % 100, flags)

    # Local caches cannot inspect the supplied callables or outlive the call.
    data = tuple(range(500))
    opaque = Opaque()
    saved = run(opaque, opaque, data)
    assert run(opaque, lambda x: -x, data) == tuple(-(x % 5) for x in data)
    assert saved == tuple(i % 5 for i in data)
    objects = run(opaque, lambda x: opaque, tuple(range(64)) * 32)
    assert len(objects) == 2048 and all(type(v) is Opaque for v in objects)
    boundary = run(identity, flags, (1,) * 131072)
    assert type(boundary) is tuple and len(boundary) == 131072
    assert all(v is False for v in boundary)


if __name__ == "__main__":
    check()
