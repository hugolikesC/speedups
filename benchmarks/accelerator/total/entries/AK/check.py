"""Functional and call-budget checks independent of the sampling rule."""

from collections import Counter
from sys import hash_info

from candidate import run


class Label(tuple):
    __slots__ = ()
    __hash__ = None


def verify(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_left = Counter(items)
    mid_left = Counter(middle)

    def first(x):
        assert raw_left[x] > 0
        raw_left[x] -= 1
        return prepare(x)

    def second(x):
        assert mid_left[x] > 0
        mid_left[x] -= 1
        return finish(x)

    got = run(first, second, items)
    assert type(got) is tuple and len(got) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, expected))
    return len(items) - sum(raw_left.values()), len(items) - sum(mid_left.values())


def main():
    assert run(int, abs, ()) == ()
    assert run(int, abs, (b"-6",)) == (6,)
    assert run(int, lambda x: x // 10, ("43", "88", "43")) == (4, 8, 4)
    for size in (0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 255, 256, 257):
        verify(tuple(range(size)), str, len)
        verify((b"45",) * size, int, lambda x: None)

    unique = tuple(range(4096))
    assert verify(unique, str, len) == (4096, 4096)
    assert verify(unique, lambda x: x // 128, str) == (4096, 32)
    repeated = (b"34", b"13", b"13", b"26") * 2048
    assert verify(repeated, lambda x: int(x) % 2, bool) == (3, 2)
    assert verify(unique, lambda x: 3, lambda x: ()) == (4096, 1)
    assert verify((3,) * 2000, str, lambda x: False) == (1, 1)

    markers = (None, False, 0, (), "", b"", Label((3, "box")))
    forms = (int, str, lambda i: str(i).encode("ascii"))
    traffic = tuple(range(-128, 128)) + (45, 11, 9) * 500 + tuple(range(300, 1600))
    for raw_type in forms:
        rows = tuple(map(raw_type, traffic))
        for mid_type in forms:
            verify(rows, lambda x: mid_type(int(x) % 41),
                   lambda x: markers[int(x) % len(markers)])
    m = hash_info.modulus
    collisions = (0, m, -m, 2 * m, -1, -2, 1 << 200)
    verify(collisions * 65, int, str)
    verify(unique, lambda i: collisions[i % 7], str)

    # Adjacent repetitions can be confined to the middle of a batch.
    def bands(i):
        return i if i < 64 or i >= 4032 else i - i % 64

    assert verify(unique, bands, abs) == (4096, 190)
    # A single repeated endpoint stays on the unindexed path.
    verify(unique + (0,), int, abs)
    # A full intermediate index can save just two calls.
    assert verify(tuple(range(4098)), lambda x: x % 4096, abs) == (4098, 4096)
    large = (3, 5, 3, 6) * 32768
    assert run(lambda x: x % 3, str, large) == ("0", "2", "0", "0") * 32768


if __name__ == "__main__":
    main()
