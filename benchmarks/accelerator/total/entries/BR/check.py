"""Value, type and per-argument call bounds for both folds."""

from collections import Counter
from itertools import product
from sys import hash_info

from candidate import run


def identity(x):
    return x


def verify(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    first, second, supplied = Counter(), Counter(), Counter()

    def stage_one(x):
        first[x] += 1
        value = prepare(x)
        supplied[value] += 1
        return value

    def stage_two(value):
        second[value] += 1
        return finish(value)

    actual = run(stage_one, stage_two, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    assert first <= Counter(items)
    assert second <= supplied <= Counter(prepared)
    return sum(first.values()), sum(second.values())


class Opaque:
    __slots__ = ()

    def fail(self, *args):
        raise AssertionError("inspected a final value")

    __bool__ = __eq__ = __hash__ = __iter__ = fail


def main():
    assert run(identity, identity, ()) == ()
    assert run(str, str.encode, (42,)) == (b"42",)
    labels = (None, False, (), 0)
    verify((0, 1, 2, 3) * 31, identity, labels.__getitem__)
    assert run(lambda x: x // 100, str, (203, 101, 203, 307) * 7) == (
        "2", "1", "2", "3") * 7

    for n in (0, 1, 2, 15, 16, 17, 63, 64, 65, 8209):
        verify(tuple(range(n)), str, str.encode)
        verify((b"tag",) * n, bytes.upper, lambda x: None)
    for pattern in product((0, 1, 2), repeat=4):
        verify(pattern * 7 + pattern[:3], lambda x: x % 2, labels.__getitem__)
    # Check each feasible period at and above a quarter of saved work.
    for n in range(16, 67):
        for period in range(1, 3 * n // 4 + 1):
            stream = tuple(i % period for i in range(n))
            assert verify(stream, str, identity) == (period, period)

    cycle = tuple(range(113))
    periodic = cycle * 67 + cycle[:73]
    assert verify(periodic, lambda x: x % 7, str) == (113, 7)
    assert verify(cycle + cycle[:65], identity, str) == (113, 113)
    broken = periodic[:-5] + (-1,) + periodic[-4:]
    verify(broken, identity, str)
    assert verify(tuple(range(9000)), lambda x: str(x % 37), str.encode) == (9000, 37)

    cluster = ("lime",) * 17 + ("red",) * 31 + ("tan",) * 4
    verify(cluster * 20 + cluster[:23], str.encode, bytes.upper)
    varied = tuple(bytes([i % 21]) for i in range(100) for _ in range(i % 11 + 1))
    verify(varied + (b"last",), lambda x: x[0] % 4, labels.__getitem__)
    collisions = tuple((i * i % 17) * hash_info.modulus for i in range(201))
    verify(collisions + (1,), identity, lambda x: (x, None))
    boxed = run(lambda x: x % 3, lambda x: Opaque(), broken)
    assert len(boxed) == len(broken) and all(type(x) is Opaque for x in boxed)

    # A single repeated anchor can trigger work without reducing calls.
    nearly_unique = tuple(range(768)) + (0,) + tuple(range(769, 1024))
    assert verify(nearly_unique, identity, identity) == (1024, 1024)
    # Aligned distinct headers hide repeated bodies from a fixed column.
    rows = tuple(i if i < 32 or i % 32 < 2 or i >= 1022 else -1
                 for i in range(1024))
    assert verify(rows, identity, identity) == (97, 97)
    # Distinct values along the diagonal can defeat the extra probes, too.
    hidden = tuple(i if i % 33 == 0 else x for i, x in enumerate(rows))
    assert hidden.count(-1) == 899
    assert verify(hidden, identity, identity) == (1024, 1024)

    # The maximum input also exercises a large ordered dictionary gather.
    boundary = tuple(i // 16 for i in range(131072))
    assert verify(boundary, lambda x: x % 9, str) == (8192, 9)
    print("Verified both stages, call bounds and maximum batch.")


if __name__ == "__main__":
    main()
