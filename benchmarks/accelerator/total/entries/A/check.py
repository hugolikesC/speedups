"""Deterministic equivalence checks with per-key call budgets."""

from collections import Counter
from sys import hash_info

from candidate import run


def check_batch(items, prepare, finish):
    expected = tuple(map(finish, map(prepare, items)))
    available = Counter(items)
    prepared = Counter()
    finished = Counter()

    def first(x):
        assert available[x] > 0
        available[x] -= 1
        value = prepare(x)
        prepared[value] += 1
        return value

    def second(value):
        assert finished[value] < prepared[value]
        finished[value] += 1
        return finish(value)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    return sum(prepared.values()), sum(finished.values())


def check():
    assert run(int, str, ("009", "41", "09")) == ("9", "41", "9")
    assert check_batch((), str, len) == (0, 0)
    assert check_batch((b"ABC",), bytes.lower, bytes.hex) == (1, 1)
    for n in (2, 31, 32, 33, 63, 64, 65, 255, 256, 257, 4097):
        assert check_batch(tuple(range(n)), str, str.encode) == (n, n)

    answers = (None, False, 0, (), b"", "")
    assert check_batch(tuple(range(2048)), lambda x: x % 6,
                       answers.__getitem__) == (2048, 6)
    assert check_batch((b"cat", b"sun", b"light") * 101,
                       len, answers.__getitem__) == (3, 2)
    assert check_batch((b"box",) * 131072, len, lambda x: None) == (1, 1)
    words = ("box", "rack") * 300 + tuple(map(str, range(113))) + ("tag",) * 17
    check_batch(words[::-1], len, answers.__getitem__)
    m = hash_info.modulus
    check_batch((-1, -2, 0, m, 2 * m) * 67, lambda x: x, str)

    # Every possible period in this batch has a sampled matching pair.
    for period in range(1, 97):
        items = tuple(i % period for i in range(97))
        first, _ = check_batch(items, lambda x: x % 7, str)
        assert first == period

    # A rare key outside the dense sample must be filled exactly once.
    rare = (1,) * 509 + (2,) + (1,) * 514
    assert check_batch(rare, str, str.encode) == (2, 2)
    assert check_batch(tuple(range(1024)), rare.__getitem__, str) == (1024, 2)

    # Negative control. Every sampled position is unique, all others agree.
    def hidden(i):
        return i + 1 if i < 64 or i % 64 == 63 else 0

    positions = tuple(range(4096))
    assert len(set(map(hidden, positions))) == 128
    assert check_batch(positions, hidden, str) == (4096, 4096)
    print("All grouping checks passed")


if __name__ == "__main__":
    check()
