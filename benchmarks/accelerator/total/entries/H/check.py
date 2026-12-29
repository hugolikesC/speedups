"""Ordered results, exact types and callback budgets, including missed reuse."""

from collections import Counter
from sys import hash_info

from candidate import run


class Record(tuple):
    __slots__ = ()
    __hash__ = None


def exact(left, right):
    assert type(left) is type(right)
    if isinstance(right, tuple):
        assert len(left) == len(right)
        for a, b in zip(left, right):
            exact(a, b)
    else:
        assert left == right


def checked(items, prepare, finish):
    first, available, last = Counter(), Counter(), Counter()

    def observe_raw(key):
        first[key] += 1
        mid = prepare(key)
        available[mid] += 1
        return mid

    def observe_mid(mid):
        last[mid] += 1
        return finish(mid)

    expected = tuple(map(finish, map(prepare, items)))
    exact(run(observe_raw, observe_mid, items), expected)
    assert first <= Counter(items)
    assert last <= available
    return sum(first.values()), sum(last.values())


def report(i):
    return (None, False, 0, (), b"", "", Record((i, True)))[i % 7]


def main():
    assert checked((), int, report) == (0, 0)
    assert checked(("1",), int, report) == (1, 1)
    assert checked((b"4",) * 63, int, report) == (1, 1)
    assert checked((b"3", b"4", b"5") * 21, int, report) == (63, 63)
    assert checked((b"5",) * 64, int, report) == (1, 1)
    assert checked((b"a", b"bb") * 32, len, report) == (2, 2)
    assert checked((0,) * 131072, str, len) == (1, 1)
    assert checked(tuple(range(4096)), str, len) == (4096, 4096)

    # A period longer than the probe prefix, with a partial final copy.
    labels = tuple(str(i % 997) for i in range(4099))
    assert checked(labels, int, report) == (997, 997)
    rows = tuple(range(4099))
    assert checked(rows, lambda i: str(i % 997).encode(), int) == (4099, 997)

    # Two irregular many-to-one stages with eight intermediate keys.
    data = tuple(range(96)) * 5 + (42,) * 203
    assert checked(data, lambda i: i % 7 if i != 95 else 8, report) == (96, 8)
    assert checked(data, lambda i: b"2", int) == (96, 1)
    assert checked(data, lambda i: i % 7, report) == (96, 7)
    cycle = tuple(i % 97 for i in range(1027))
    assert checked(cycle, lambda i: i % 7, report) == (97, 7)
    assert checked(cycle, lambda i: i % 7 if i != 95 else 8, report) == (97, 8)

    # An interior mismatch invalidates a promising period. Integer keys collide.
    scale = hash_info.modulus
    data = tuple(scale * (31 if i == 313 else i % 31) for i in range(4096))
    assert checked(data, lambda i: i // scale, report) == (32, 32)

    # The sample triggers an index attempt on both sides of the retention cutoff.
    assert checked(tuple(range(64)) + (63,) * 32, str, int) == (64, 64)
    assert checked(tuple(range(65)) + (64,) * 31, str, int) == (96, 96)

    # One isolated repeat should not justify building a full index.
    data = tuple(i if i != 64 else 0 for i in range(4096))
    assert checked(data, str, int) == (4096, 4096)

    # The prefix and grid miss every duplicate in this deliberately bad case.
    data = tuple(i if i < 64 or i % 64 == 0 else -1 for i in range(4096))
    assert len(set(data)) == 128
    assert checked(data, str, int) == (4096, 4096)
    print("All checks passed")


if __name__ == "__main__":
    main()
