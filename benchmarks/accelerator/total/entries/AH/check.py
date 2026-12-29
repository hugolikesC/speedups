"""Ordered value, exact type and per-argument call checks."""

from collections import Counter
from sys import hash_info

from candidate import run


class _Slip(tuple):
    __slots__ = ()
    __hash__ = None


def _check(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    raw = Counter(items)
    stages = Counter(keys)
    prepared = Counter()
    finished = Counter()

    def first(x):
        assert type(x) is type(items[0])
        prepared[x] += 1
        assert prepared[x] <= raw[x]
        return prepare(x)

    def second(x):
        assert type(x) is type(keys[0])
        finished[x] += 1
        assert finished[x] <= stages[x]
        return finish(x)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert prepared.keys() == raw.keys() and finished.keys() == stages.keys()
    return sum(prepared.values()), sum(finished.values())


def _bytes(number):
    return str(number).encode("ascii")


def _flag(key):
    return (None, False, 0, (), b"", "")[int(key) % 6]


def main():
    # Each request names a print job and its page count. Four pages per sheet.
    tickets = (b"A/8", b"B/8", b"C/13", b"A/8")
    assert run(lambda x: int(x[2:]), lambda pages: (pages + 3) // 4, tickets) == (2, 2, 4, 2)
    assert _check((), int, _flag) == (0, 0)
    assert _check(("3",), int, _flag) == (1, 1)
    assert _check((b"1",) * 300, int, _flag) == (1, 1)

    for n in (2, 31, 32, 33, 63, 64, 65, 127, 4097):
        assert _check(tuple(range(n)), _bytes, _flag) == (n, n)
    clustered = tuple(i // 8 for i in range(1024))
    assert _check(clustered, lambda x: x // 2, _flag) == (128, 64)
    assert _check(tuple(range(1024)), lambda x: x // 16, _flag) == (1024, 64)
    scattered = tuple(i % 89 for i in range(1300))
    assert _check(scattered, lambda x: x % 9, _flag) == (89, 9)
    _check(scattered, lambda x: x % 9, lambda k: _Slip((k, k + 1)))
    _check(clustered, lambda x: _bytes(x // 2), lambda k: _Slip((k,)))

    for raw_type in (int, str, _bytes):
        for mid_type in (int, str, _bytes):
            def band(item):
                return mid_type(int(item) % 11)

            for source in (clustered, scattered, tuple(range(-150, 150))):
                _check(tuple(map(raw_type, source)), band, _flag)

    # Unrepresentative edges, an isolated duplicate and colliding integer hashes.
    _check((0,) * 40 + tuple(range(700)) + (2,) * 32, _bytes, _flag)
    _check(tuple(range(75)) + (999,) * 500 + tuple(range(75, 125)), str, _flag)
    _check(tuple(range(1000)) + (0,), int, _flag)
    _check((0, -1, -2, hash_info.modulus, 2 * hash_info.modulus, 2**180) * 60,
           int, _flag)

    maximum = (b"1", b"3", b"0", b"2") * 32768
    assert _check(maximum, int, _flag) == (4, 4)


if __name__ == "__main__":
    main()
