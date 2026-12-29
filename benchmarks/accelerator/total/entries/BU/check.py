"""Ordered outputs and per-key callback budgets on changing traffic."""

from collections import Counter

from candidate import run


def verify(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    raw_calls, final_calls = Counter(), Counter()

    def first(x):
        raw_calls[x] += 1
        return prepare(x)

    def last(x):
        final_calls[x] += 1
        return finish(x)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted
    assert not (raw_calls - Counter(items))
    assert not (final_calls - Counter(keys))
    return actual


def falsey(x):
    return (None, False, (), 0, "", b"", frozenset())[x % 7]


def main():
    assert verify((), int, str) == ()
    assert verify((42,), str, int) == (42,)
    # The index shows how many complete dozen-packs fit each order.
    orders = (37, 41, 12, 5, 37, 11, 24, 36)
    assert verify(orders, lambda x: x // 12, str) == ("3", "3", "1", "0", "3", "0", "2", "3")

    for size in (7, 8, 31, 32, 33, 64, 65, 2047, 2048, 2049, 4097):
        verify(tuple(range(size)), str, str.upper)
    verify((11,) * 131072, int, falsey)
    verify(tuple(range(5120)), lambda x: x // 10000, falsey)
    verify((-1, -2, 0, 1, 2, 3, 4) * 800, int, falsey)

    # A lookup can miss after it has already copied a long known prefix.
    hot = tuple(range(8)) * 256
    revised = hot[:913] + (99,) + hot[914:]
    verify(hot + revised + hot + (104,), int, falsey)
    cold = tuple(range(5000, 7048))
    verify(cold + hot + cold[::-1] + revised, lambda x: x * 2, falsey)

    # Unique raw items, then repeated, shifted and partially overlapping keys.
    sequence = tuple(range(4096)) + tuple(range(6143, 4095, -1))
    verify(sequence, lambda x: x % 2048, falsey)
    verify(sequence, lambda x: x % 13 if x != 3279 else 77, str)
    verify(tuple(range(2048)), lambda x: x if x < 32 or x % 32 == 0 else -1, falsey)
    verify(tuple(range(6144)), lambda x: x if x % 2048 < 32 or x % 32 == 0 else -1, str)

    names = tuple(f"line{i % 11}/{i}" for i in range(4193))
    verify(names, lambda s: s.split("/")[0].encode("ascii"), bytes.upper)
    verify(tuple(map(str.encode, names)), lambda b: b[:5].decode("ascii"), str.upper)
    print("Two-stage block checks passed")


if __name__ == "__main__":
    main()
