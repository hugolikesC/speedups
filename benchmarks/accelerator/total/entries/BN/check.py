"""Small deterministic checks of both reduction and expansion stages."""

from collections import Counter

from candidate import run


def identity(x):
    return x


def verify(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    left = Counter(items)
    right = Counter(middle)

    def first(item):
        left[item] -= 1
        assert left[item] >= 0
        return prepare(item)

    def second(value):
        right[value] -= 1
        assert right[value] >= 0
        return finish(value)

    actual = run(first, second, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    return len(items) - sum(left.values()), len(items) - sum(right.values())


def edges():
    assert verify((), identity, identity) == (0, 0)
    assert run(int, str, (b"007",)) == ("7",)
    tags = (b"shelf1:3", b"shelf9:2", b"shelf1:3", b"shelf8:3")
    assert run(lambda s: int(s[-1:]), lambda n: n * 4, tags) == (12, 8, 12, 12)
    verify((-1, -2, 0, -2, 1 << 160, -1) * 55, str, str.encode)

    # The projection does not divide the raw period. Both have partial tails.
    items = tuple(i % 73 for i in range(2280))
    assert verify(items, lambda x: x % 9, str) == (73, 9)
    distinct = tuple(b"label-%d" % i for i in range(509))
    assert verify(distinct, lambda x: int(x[6:]) % 23, str) == (509, 23)
    # Matching endpoints do not prove that a period is intact.
    verify(items[:82] + (999,) + items[83:], identity, str)


def distant():
    base = tuple(range(480))
    head_copy = base[:400] + base[:80] + base[400:]
    tail_copy = base + base[320:400]
    for data in (head_copy, tail_copy):
        assert verify(data, identity, str) == (480, 480)
        positions = tuple(range(len(data)))
        assert verify(positions, data.__getitem__, str) == (560, 480)
        for i in (16, 360, 460, 541):
            verify(data[:i] + (-1,) + data[i + 1:], identity, str)

    hidden = tuple(i if i < 32 or i >= 992 or i % 32 == 0 else -1
                   for i in range(1024))
    assert verify(hidden, identity, str) == (1024, 1024)
    verify((8,) * 37 + (4,) + (8,) * 986, identity, str)

    # Copies starting just inside or outside a sample window can be missed,
    # but must never cause an incorrect expansion.
    original = tuple(range(169))
    for gap in (12, 13, 17, 41, 84, 85, 107, 156):
        for span in (12, 13, 14, 25, 42):
            if span <= min(gap, 169 - gap):
                data = original[:gap] + original[:span] + original[gap + span:]
                verify(data, str, str.encode)
                verify(original, data[::-1].__getitem__, str)


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("answers should never be compared")


def scattered():
    keys = tuple(str((i * i + i // 7) % 181) for i in range(2500))
    verify(keys, lambda text: bytes([int(text) % 9]), lambda b: (b, None))
    answers = run(int, lambda n: (n, Opaque()), keys)
    assert tuple(x for x, _ in answers) == tuple(map(int, keys))
    assert all(type(token) is Opaque for _, token in answers)
    uneven = tuple(i if i % 5 == 0 else i % 11 for i in range(1031))
    verify(uneven, lambda i: str(i % 8), lambda x: (False, x))

    for n in (15, 16, 17, 24, 25, 26, 63, 64, 65, 120, 121, 122, 513):
        width = int(n ** 0.5)
        for period in (1, 2, width - 1, width, width + 1, n // 2, n - width, n - 1, n):
            items = tuple(i % period for i in range(n))
            verify(items, str, str.encode)

    # The maximum batch mixes false-valued answers with different types.
    large = (0, 1, 0, 2, 0, 1, 0, 3) * 16384
    values = (None, False, 0, ())
    assert verify(large, identity, values.__getitem__) == (4, 4)


if __name__ == "__main__":
    edges()
    distant()
    scattered()
