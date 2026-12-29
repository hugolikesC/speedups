"""Value, order and per-argument bounds for the two reductions."""

from collections import Counter
from sys import hash_info

from candidate import run


def verify(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    first, second = Counter(), Counter()

    def record_first(key):
        first[key] += 1
        return prepare(key)

    def record_second(key):
        second[key] += 1
        return finish(key)

    result = run(record_first, record_second, items)
    assert type(result) is tuple and len(result) == len(items)
    for got, want in zip(result, expected):
        assert type(got) is type(want) and got == want
    assert first <= Counter(items)
    assert second <= Counter(middle)
    return sum(first.values()), sum(second.values())


def sizes():
    for n in (0, 1, 2, 11, 12, 13, 63, 64, 65, 511, 1025):
        verify(tuple(range(n)), str, len)
        verify(tuple(i % 7 for i in range(n)), lambda i: bytes([i]), bytes.hex)
    assert run(abs, str, (-103,)) == ("103",)
    assert run(abs, str, ()) == ()
    assert run(abs, str, (-8,) * 131072) == ("8",) * 131072


def repeated():
    # A partial five-key pattern within a partial 67-key pattern.
    base = tuple(range(67))
    counts = verify(base * 4 + base[:23], lambda i: i % 5,
                    lambda i: (None, False, (), 0, b"")[i])
    assert counts == (67, 5)

    # Distinct names, shared intermediate and a large immutable answer.
    rows = tuple(b"%04d;poster" % i for i in range(257))
    assert verify(rows, lambda row: row.partition(b";")[2],
                  lambda name: name * 128) == (257, 1)

    # Uneven frequencies and two levels of dictionary reconstruction.
    raw = tuple(range(37)) + (13,) * 101 + tuple(range(36, -1, -1))
    counts = verify(raw, lambda i: i * i % 13,
                    lambda i: (None, False, (), i, i * 2)[i % 5])
    assert counts == (37, 7)
    verify(raw[::-1], str, lambda s: (s, s.upper() * 64))
    verify(tuple(str(i) for i in raw), int, lambda i: i % 2 == 0)

    # Distinct colliding integers still need distinct answers.
    m = hash_info.modulus
    keys = (-1, -2, 0, m, -m, 2 * m, 1 << 600)
    verify(keys * 6 + keys[::-1], lambda i: -i, str)
    verify(tuple(range(96)), lambda i: keys[i % len(keys)], abs)


def changes():
    # A repeated region after a distinct prefix and the reverse.
    pairs = tuple(range(64)) + tuple(64 + i // 2 for i in range(960))
    for order in (pairs, pairs[::-1], pairs[::2] + pairs[1::2]):
        verify(order, str, lambda s: s * 12)
    # Both endpoints can be unique while every inner key appears twice.
    interior = pairs[:-64] + tuple(range(960, 1024))
    verify(interior, str, lambda s: s * 12)
    verify(tuple(range(1024)), interior.__getitem__, lambda x: (str(x) * 512,))
    # Endpoint and prefix checks alone cannot certify a period.
    grid = tuple(range(17)) * 19
    broken = grid[:150] + (999,) + grid[151:]
    verify(broken, lambda x: x + 10, str)
    verify(tuple(range(len(broken))), broken.__getitem__, str)


if __name__ == "__main__":
    sizes()
    repeated()
    changes()
