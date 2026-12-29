"""Check ordered results and argument-by-argument callback budgets."""

from collections import Counter
from sys import hash_info

from candidate import run


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def verify(items, prepare, finish):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    reads, writes = Counter(), Counter()

    def first(x):
        reads[x] += 1
        return prepare(x)

    def second(x):
        writes[x] += 1
        return finish(x)

    exact(run(first, second, items), expected)
    assert reads <= Counter(items) and writes <= Counter(mids)
    assert set(reads) == set(items) and set(writes) == set(mids)
    return reads, writes


def label(n):
    return (None, False, (), 0, "", b"", (False, 0))[n % 7]


def main():
    # Divide an order into packs of five. Both spellings of seven need two.
    exact(run(int, lambda n: (n + 4) // 5, ("07", "7", "1", "00")), (2, 2, 1, 0))
    for data in ((), ("0",), ("2", "2"), ("1", "01"), ("1", "0")):
        verify(data, int, label)
    for n in (3, 15, 63, 64, 65, 127, 128, 129, 1025):
        values = tuple(range(n))
        verify(values, str, lambda s: (s, len(s)))
        verify(values, lambda i: i % 3, label)
        verify(tuple(str(i % 4) for i in values), int, label)

    values = tuple(range(4096))
    reads, writes = verify(values, lambda i: bytes((i % 5,)), lambda b: label(b[0]))
    assert len(reads) == len(values) and sum(writes.values()) == 5
    verify(values, lambda i: str(i % 41), lambda s: slice(0, int(s)))
    scans = tuple(bytes((i % 97,)) for i in values)
    reads, writes = verify(scans, lambda b: b[0] % 7, label)
    assert sum(reads.values()) == 97 and sum(writes.values()) == 7

    # One new key near the end forces recovery after a long successful prefix.
    rare = (0, 1, 2) * 400 + (3, 4, 3)
    reads, writes = verify(rare, lambda i: i % 3, label)
    assert sum(reads.values()) == 5 and sum(writes.values()) == 3
    _, writes = verify(tuple(range(len(rare))), rare.__getitem__, label)
    assert sum(writes.values()) == 5
    verify(("88",) + ("3", "03") * 500, int, label)
    verify(tuple(range(512)), lambda i: -99, label)
    colliding = tuple(i * hash_info.modulus for i in range(-6, 7)) + (-1, -2)
    verify(colliding * 20, lambda i: -i, label)
    reads, writes = verify((b"bin",) * 131072, len, lambda n: ())
    assert sum(reads.values()) == sum(writes.values()) == 1
    exact(run(str, len, (2, 2, 22)), (1, 1, 2))
    print("All mapping checks passed")


if __name__ == "__main__":
    main()
