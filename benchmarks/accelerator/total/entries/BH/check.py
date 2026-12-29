"""Deterministic checks of both output order and per-argument call bounds."""

from collections import Counter
from sys import hash_info

from candidate import run


def same(x):
    return x


class Marker:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("a final value was tested for truth")


def verify(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    first = Counter()
    second = Counter()

    def left(x):
        first[x] += 1
        return prepare(x)

    def right(y):
        second[y] += 1
        return finish(y)

    actual = run(left, right, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for value, want in zip(actual, expected):
        assert type(value) is type(want) and value == want
    assert first <= Counter(items)
    assert second <= Counter(prepared)
    assert first.keys() == set(items)
    assert second.keys() == set(prepared)
    return first, second


def basic():
    assert run(same, same, ()) == ()
    assert run(int, lambda x: x * x, (b"7",)) == (49,)
    assert run(int, lambda x: (x + 9) // 10, ("3", "0", "11", "3")) == (1, 0, 2, 1)
    for n in (0, 1, 2, 15, 16, 17, 31, 32, 63, 64, 95, 96, 97, 1023, 1024, 1025, 1026):
        verify(tuple(range(n)), str, int)
        verify((b"desk",) * n, bytes.upper, len)
        verify(tuple(i % 3 for i in range(n)), same, lambda x: (None, False, ())[x])


def types():
    def binary(i):
        return str(i).encode("ascii")

    forms = (int, str, binary)
    results = (None, False, 0, (), 0.0, b"", "", Marker())
    for raw in forms:
        for middle in forms:
            items = tuple(raw(i % 43) for i in range(2081))
            verify(items, lambda x: middle(int(x) % 8), lambda y: results[int(y)])

    p = hash_info.modulus
    keys = (0, -1, -2, p, 2 * p, -p, 1 << 5000, -(1 << 5000))
    verify(keys * 260, same, lambda x: x + 1)


def changes():
    cold = tuple(range(2048))
    hot = tuple(4000 + i % 5 for i in range(3072))
    for items in (cold + hot, hot + cold, cold + hot + cold, cold[:713] + hot + cold):
        first, _ = verify(items, str, str.upper)
        assert all(first[x] == 1 for x in set(hot))

    def group(i):
        return str(i) if i < 2048 or i >= 5120 else str(-1 - i % 5)

    first, second = verify(tuple(range(7168)), group, str.encode)
    assert all(count == 1 for count in first.values())
    assert all(second[str(-i)] == 1 for i in range(1, 6))

    # A miss at the final position cannot replay either calculation.
    warm = (b"a", b"b") * 512
    changed = warm[:-1] + (b"c",)
    first, _ = verify(warm + changed + warm + changed, bytes.upper, len)
    assert first == {b"a": 1, b"b": 1, b"c": 1}
    raw = tuple(range(3072))
    _, second = verify(raw, lambda i: 3 if i == 2047 else i % 2, str)
    assert second == {0: 1, 1: 1, 3: 1}

    # Repetition hidden outside both samples is legal and may go unnoticed.
    blind = tuple(i + 1 if i % 32 < 4 else 0 for i in range(1024))
    verify(blind, same, lambda i: i + 1)
    decoy = tuple(0 if i % 32 < 2 else i for i in range(1024))
    verify(decoy, str, int)


def maximum():
    items = (b"red", b"blue", b"red", b"gold") * 32768
    values = {b"RED": False, b"BLUE": None, b"GOLD": ()}
    answer = run(bytes.upper, values.__getitem__, items)
    assert type(answer) is tuple and answer == (False, None, False, ()) * 32768
    assert type(answer[0]) is bool
    assert run(bytes.upper, len, items) == (3, 4, 3, 4) * 32768
    assert answer[:4] == (False, None, False, ())


def consecutive_blocks():
    # Distinct within each block, repeated only across blocks.
    deck = tuple(range(1024))
    prefix = tuple(range(-1024, 0))
    first, _ = verify(prefix + deck * 3, same, str)
    assert all(first[i] == 1 for i in deck)
    first, second = verify(tuple(range(4096)), lambda i: i % 1024, str)
    assert len(first) == 4096 and all(second[i] == 1 for i in deck)
    verify(deck * 2 + deck[:-1] + (-1,), same, str)

    # The prepared sequence may represent just the new raw keys.
    left = tuple(range(16)) * 64
    right = tuple(range(16, 32)) * 64
    _, second = verify(left + right, lambda i: i % 16, str)
    assert all(second[i] == 1 for i in range(16))
    verify(left + right[::-1], lambda i: i % 16, str)


if __name__ == "__main__":
    basic()
    types()
    changes()
    consecutive_blocks()
    maximum()
    print("All mapping checks passed.")
