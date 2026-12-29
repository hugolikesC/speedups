"""Compare full results and callback multiplicities with direct evaluation."""

from collections import Counter
from sys import hash_info

from candidate import run


def verify(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw_calls = Counter()
    value_calls = Counter()

    def first(x):
        raw_calls[x] += 1
        return prepare(x)

    def second(x):
        value_calls[x] += 1
        return finish(x)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    assert raw_calls <= Counter(items) and value_calls <= Counter(prepared)
    return raw_calls, value_calls


def main():
    def identity(x):
        return x

    answers = (False, 0, (), None, b"", "", slice(1, 8, 2))
    emit = lambda x: answers[x % len(answers)]
    verify((), identity, emit)
    verify((b"7",), int, emit)
    assert run(int, abs, ("-5", "2", "0")) == (5, 2, 0)

    for n in (2, 15, 31, 32, 33, 127, 256, 4095):
        verify(tuple(range(n)), str, str.upper)
        verify((b"row",) * n, len, emit)
        verify(tuple(i % 9 for i in range(n)), lambda x: x % 3, emit)

    block = tuple(range(257))
    first, second = verify(block * 16, identity, emit)
    assert first.total() == second.total() == len(block)
    first, second = verify(tuple(range(4112)), lambda x: x % 257, emit)
    assert first.total() == 4112 and second.total() == 257

    # Both stages can fold halves and also need a dictionary expansion.
    tile = tuple(range(20)) + (0, 1, 2, 3) * 17
    first, second = verify(tile * 4, lambda x: (x % 10) % 3, emit)
    assert first.total() == 20 and second.total() == 3

    # Equal endpoints cannot establish equality of the two halves.
    altered = block[:100] + (9999,) + block[101:]
    verify(block + altered, lambda x: x * 3, emit)
    mixed = tuple(str(i if i % 5 == 0 else i % 7) for i in range(1003))
    verify(mixed, lambda x: int(x) % 3, emit)
    verify(tuple(range(511)), lambda x: bytes((x % 2,)), bytes.hex)
    p = hash_info.modulus
    verify((0, p, -p, p * 2, -1, -2) * 127 + (1,), identity, emit)

    # The spaced pairs can all be distinct while a frequent key goes unseen.
    first, second = verify(tuple(range(4096)), lambda i: i if i % 65 < 2 else -1, emit)
    assert first.total() == 4096 and second[-1] == 3969

    # Exercise the full-width gather without building a large test counter.
    large = tuple(range(131072))
    expected = tuple(i % 257 for i in large)
    actual = run(lambda i: i % 257, identity, large)
    assert type(actual) is tuple and actual == expected
    assert all(type(x) is int for x in actual)
    print("Two-stage projection checks passed")


if __name__ == "__main__":
    main()
