"""Check values, types, routing boundaries and per-argument call limits."""

from collections import Counter
from sys import hash_info

from candidate import run


class Token:
    __slots__ = ()
    __hash__ = None


RESULTS = (None, False, 0, (), b"", (False, 3), Token())


def label(x):
    return RESULTS[int(x) % len(RESULTS)]


def verify(items, prepare, finish=label):
    original = tuple(x for x in items)
    middles = tuple(map(prepare, items))
    expected = tuple(map(finish, middles))
    reads, renders = [], []

    def p(x):
        reads.append(x)
        return prepare(x)

    def f(x):
        renders.append(x)
        return finish(x)

    actual = run(p, f, items)
    assert type(actual) is tuple and actual == expected and items == original
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    assert Counter(reads) <= Counter(items)
    assert Counter(renders) <= Counter(middles)
    return len(reads), len(renders)


def as_bytes(i):
    return str(i).encode("ascii")


def check():
    assert verify((), int) == (0, 0)
    assert verify((b"1",), int) == (1, 1)
    assert verify(("3", "3"), int) == (1, 1)
    assert verify(("01", "1"), int) == (2, 1)
    assert verify(("1", "2"), int) == (2, 2)
    assert verify((b"0",) * 925, int) == (1, 1)

    for n in (3, 9, 15, 16, 17, 511, 512, 513, 8191, 8192, 8193):
        rows = tuple(range(n))
        assert verify(rows, str) == (n, n)
        verify(rows, lambda i: i % 7)
        verify(tuple(i % 7 for i in rows), as_bytes)
    assert verify(tuple(range(1024)), lambda i: b"0") == (1024, 1)
    assert verify(tuple(range(8192)), lambda i: i % 7) == (8192, 7)
    names = ("ß", "SS", "É", "é") * 2048
    assert verify(names, str.casefold, str.encode) == (4, 2)

    mixed = (0, 1, 0, 2, 3, 1, 0, 4) * 101
    for raw in (int, str, as_bytes):
        rows = tuple(map(raw, mixed))
        for mid in (int, str, as_bytes):
            assert verify(rows, lambda x: mid(int(x) % 3)) == (5, 3)

    # A lazy stream over a dictionary whose existing values get filled in.
    paired = tuple(i // 2 for i in range(2048))
    assert verify(paired, str) == (1024, 1024)
    colliders = tuple(i * hash_info.modulus for i in range(-4, 5))
    assert verify(colliders * 64, int) == (9, 9)

    # Repeats start too late for either prefix. A misleading prefix also
    # loses when its full table would save only two transformations.
    late = tuple(range(256)) * 4
    assert verify(late, int, int) == (1024, 1024)
    sparse = (0, 0, 0) + tuple(range(1, 1024))
    assert verify(sparse, int) == (1026, 1026)

    block = tuple(range(8))
    large = run(str, label, block * 16384)
    assert type(large) is tuple and large == tuple(map(label, block)) * 16384


if __name__ == "__main__":
    check()
    print("OK")
