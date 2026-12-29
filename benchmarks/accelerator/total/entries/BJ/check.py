"""Check the two projections against direct evaluation and per-key budgets."""

from collections import Counter
from itertools import product
from sys import hash_info

from candidate import run


def verify(items, prepare, finish):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    first, second = Counter(), Counter()

    def left(key):
        first[key] += 1
        return prepare(key)

    def right(key):
        second[key] += 1
        return finish(key)

    actual = run(left, right, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    assert first.keys() == set(items) and second.keys() == set(mids)
    assert first <= Counter(items) and second <= Counter(mids)
    return first, second


def badge(code):
    return (None, False, (), 0, b"")[code % 5]


class Marker:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("an output was compared")


def check():
    assert run(len, str, ()) == ()
    assert run(len, str, ("tile",)) == ("4",)
    assert run(len, str, (b"", b"red", b"blue", b"red", b"")) == ("0", "3", "4", "3", "0")
    for small in product(range(3), repeat=5):
        verify(small, lambda i: i // 2, badge)
    for n in (0, 1, 2, 3, 4, 5, 15, 16, 17, 33, 63, 64, 65, 255, 256, 257, 1025):
        distinct = tuple(range(-n, 0))
        verify(distinct, str, str.encode)
        verify(tuple(str(i) for i in distinct), int, badge)
        verify(tuple(bytes((i % 7,)) for i in distinct), lambda x: x[0], badge)
        verify((b"uniform",) * n, bytes.upper, len)

    # A long interval separates successive instances of the same key.
    cycle = tuple(f"shelf-{i % 281}" for i in range(8192))
    left, _ = verify(cycle, str.encode, bytes.upper)
    assert len(left) == 281 and all(count == 1 for count in left.values())
    _, right = verify(tuple(range(4096)), lambda i: i % 5, badge)
    assert right == Counter(range(5))

    # A novel last key forces recovery, first on raw items and then on middles.
    late = (0, 1) * 4999 + (0, 2)
    left, _ = verify(late, abs, badge)
    assert left == Counter((0, 1, 2))
    _, right = verify(tuple(range(len(late))), late.__getitem__, badge)
    assert right == Counter((0, 1, 2))

    # Make sample positions distinct while all the other positions share a key.
    spaced = (0, 1, 2, 3, 4, 5, 6, 7, 8, 16, 24, 32, 39, 46, 53, 60)
    _, calls = verify(tuple(range(64)), lambda i: i if i in spaced else -1, badge)
    assert calls[-1] == 48
    mixed = tuple("stock" if i % 5 else str(i) for i in range(1201))
    verify(mixed, str.encode, len)
    verify(mixed[::-1], str.encode, len)
    verify(tuple(i * hash_info.modulus for i in range(-9, 10)) * 51, abs, badge)
    marker = Marker()
    out = run(lambda i: i % 2, lambda i: marker, late)
    assert len(out) == len(late) and all(type(x) is Marker for x in out)

    # The largest batch has unique inputs but only one prepared key.
    left, right = verify(tuple(range(131072)), lambda x: b"same", len)
    assert len(left) == 131072 and right == Counter([b"same"])
    print("Projection checks passed")


if __name__ == "__main__":
    check()
