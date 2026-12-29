"""Differential checks with a separate per-argument budget for each stage."""

from collections import Counter
from itertools import product

from candidate import run


def same(x):
    return x


def check(prepare, finish, items):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    before, after = Counter(items), Counter(prepared)
    calls = [0, 0]

    def first(x):
        assert before[x] > 0 and type(x) is type(items[0])
        before[x] -= 1
        calls[0] += 1
        return prepare(x)

    def second(x):
        assert after[x] > 0 and type(x) is type(prepared[0])
        after[x] -= 1
        calls[1] += 1
        return finish(x)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    return tuple(calls)


def zone(code):
    return code // 10


def label(number):
    return f"Bay {number}"


def examples():
    cards = (120, 121, 300, 301) * 2 + (120,)
    expected = ("Bay 12", "Bay 12", "Bay 30", "Bay 30") * 2 + ("Bay 12",)
    assert run(zone, label, cards) == expected
    assert check(zone, label, cards) == (4, 2)
    assert check(same, same, ()) == (0, 0)
    assert check(bytes.upper, len, (b"east",)) == (1, 1)
    assert check(str, str.upper, tuple(range(1531))) == (1531, 1531)
    assert check(len, label, (b"line",) * 101) == (1, 1)
    assert check(lambda x: x // 100, lambda x: None, tuple(range(100))) == (100, 1)
    assert check(lambda x: x // 100, lambda x: False, cards[:2] * 13) == (2, 1)
    assert check(lambda x: x % 29, label, tuple(range(1031))) == (1031, 29)
    # The last position of each cycle is special. The remaining positions
    # share a single key, even within the first period.
    assert check(lambda x: (x % 512) // 511, label, tuple(range(2048))) == (2048, 2)


def as_bytes(number):
    return b"%d" % number


class Answer(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("the mapper inspected an answer")


def mixed_frequencies():
    false_values = (None, False, 0, (), "", b"")
    numbers = (5, 0, 4, 1, 4, 2, 3, -1, 6, 12, 7, 1, 0, 5, 8, 18, 0)
    for raw in (int, str, as_bytes):
        for mid in (int, str, as_bytes):
            check(lambda x: mid(int(x) % 6), lambda y: false_values[int(y)],
                  tuple(map(raw, numbers)))
    for keys in product((0, 1, 2), repeat=6):
        check(same, same, keys)
        check(lambda i: keys[i], same, tuple(range(6)))
        check(lambda x: x % 2, lambda x: false_values[x], keys)
    # Two irregular groupings, with unhashable result values.
    tags = ("10", "11", "12", "13", "14", "15", "11", "10", "11", "14", "10", "13", "15")
    assert check(lambda x: int(x) // 2, lambda y: Answer((None, (y, False))), tags) == (6, 3)

    # The only repeated value occupies both probes and the first position.
    sparse = tuple(0 if i in (32, 63) else i for i in range(64))
    assert check(same, same, sparse) == (64, 64)


def boundaries():
    # A single changed interior value must invalidate an apparent cycle.
    for size in (256, 257):
        broken = tuple(900 if i == 91 else i % 16 for i in range(size))
        check(same, label, broken)
        check(lambda i: broken[i], label, tuple(range(size)))
    # Nonperiodic permutations of the same keys.
    keys = tuple(range(257))
    check(str, str.encode, keys + keys[::-1] + keys[1::2] + keys[::2])
    # A distant second copy that ends partway through its first cycle.
    assert check(lambda i: i % 193, label, tuple(range(256))) == (256, 193)
    cycle = tuple(range(19))
    largest = (cycle * (131072 // 19 + 1))[:131072]
    assert check(same, label, largest) == (19, 19)
    irregular = largest[:107] + (91,) + largest[108:]
    assert check(same, same, irregular) == (20, 20)
    huge = 1 << 257
    check(same, same, (huge, -huge, -1, -2, huge, -2, huge, -1, -1))


if __name__ == "__main__":
    examples()
    mixed_frequencies()
    boundaries()
