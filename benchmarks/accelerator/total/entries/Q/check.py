"""Differential results and per-argument call limits without timing."""

from collections import Counter

from candidate import run


def verify(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    first, last = Counter(), Counter()

    def counted(callback, calls):
        def record(key):
            calls[key] += 1
            return callback(key)
        return record

    actual = run(counted(prepare, first), counted(finish, last), items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert first <= Counter(items) and last <= Counter(keys)
    return sum(first.values()), sum(last.values())


def answer(key):
    return (None, False, 0, (), "", b"", (True, int(key)))[int(key) % 7]


def distant(i):
    return i - 701 if 701 <= i < 765 else i


class Opaque:
    def __getattribute__(self, name):
        raise AssertionError(name)

    def __call__(self, key):
        return bool(key)


def check():
    for n in (0, 1, 2, 31, 32, 33, 63, 64, 65, 255, 256, 257):
        unique = tuple(range(n))
        assert verify(unique, str, answer) == (n, n)
        verify(tuple(str(i % 7 - 2) for i in unique), int, answer)
    assert verify((b"abc",) * 257, len, answer) == (1, 1)

    # Cover all stage type pairs, including collisions between -1 and -2.
    formats = (int, str, lambda x: str(x).encode())
    for raw in formats:
        data = tuple(raw((i * i + i) % 113 - 9) for i in range(193))
        for encode in formats:
            verify(data, lambda x: encode(int(x) % 7 - 3), answer)

    # A misaligned copy of the prefix occurs after hundreds of distinct keys.
    rows = tuple(range(1024))
    assert verify(rows, lambda i: str(distant(i)).encode(), answer) == (1024, 960)
    repeated = tuple(str(distant(i)).encode() for i in rows)
    assert verify(repeated, int, answer) == (960, 960)
    assert verify(repeated, lambda b: str(int(b) % 11), answer) == (960, 11)

    # The last key still agrees with a false period after a single interior edit.
    span = tuple(range(257))
    assert verify(span, lambda i: i % 13, answer) == (257, 13)
    assert verify(span, lambda i: 99 if i == 217 else i % 13, answer) == (257, 14)
    verify((-1, -2, -2, -1, -2) * 27 + (3,), int, answer)

    # False positive and false negative for the sample, both exact.
    def sparse(i):
        return max(0, i - 2)

    assert verify(rows, sparse, bool) == (1024, 1022)
    assert run(sparse, Opaque(), rows) == tuple(map(bool, map(sparse, rows)))
    assert verify(rows, lambda i: i if i < 64 or i % 32 == 0 else -1,
                  answer) == (1024, 1024)

    cycle = tuple(range(89))
    maximum = (cycle * (131072 // 89 + 1))[:131072]
    assert verify(maximum, str, answer) == (89, 89)


if __name__ == "__main__":
    check()
    print("All checks passed.")
