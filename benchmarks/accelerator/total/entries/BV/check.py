"""Check the answer and account for each callback by argument value."""

from collections import Counter
from candidate import run


def same(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for left, right in zip(got, expected):
            same(left, right)
    else:
        assert got == expected


def check(items, prepare, finish):
    raw = Counter(items)
    prepared = Counter()
    counts = [0, 0]

    def first(x):
        assert raw[x] > 0
        raw[x] -= 1
        counts[0] += 1
        key = prepare(x)
        prepared[key] += 1
        return key

    def second(key):
        assert prepared[key] > 0
        prepared[key] -= 1
        counts[1] += 1
        return finish(key)

    expected = tuple(finish(prepare(x)) for x in items)
    same(run(first, second, items), expected)
    return tuple(counts)


def identity(x):
    return x


def flag(x):
    return (None, False, (), 0, b"", "", ("tag", False, 0))[x % 7]


class Token:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("result treated as a flag")


def main():
    assert check((), identity, identity) == (0, 0)
    same(run(len, str, (b"paint",)), ("5",))
    same(run(len, flag, ("ink", "oils", "a", "", "cc")), (0, b"", False, None, ()))
    assert check((b"paint",) * 131072, len, flag) == (1, 1)
    assert check(tuple(i % 72 for i in range(96)), identity, flag) == (72, 72)
    assert check(tuple(i % 73 for i in range(96)), identity, flag) == (96, 96)

    for size in (2, 15, 16, 17, 127, 128, 129, 2047, 2048, 2049, 4097):
        values = tuple(range(size))
        assert check(values, str, str.upper) == (size, size)
        check(tuple(i % 5 for i in values), str, lambda key: flag(int(key)))
        check(values, lambda i: i % 7, flag)

    # Dense raw repeats, a reordered block, an exact replay and a new key.
    block = tuple(i % 23 for i in range(2048))
    rotated = block[173:] + block[:173]
    mixed = block + rotated + rotated + (23,) * 51 + (3,) * 98
    assert check(mixed, lambda i: i % 7, flag) == (24, 7)
    assert check(mixed, lambda i: i % 7, flag) == (24, 7)

    unique = tuple(f"swatch-{i}" for i in range(9401))
    assert check(unique, lambda x: b"shared", len) == (len(unique), 1)
    check(unique, lambda x: x[-1].encode("ascii"), bytes.upper)
    encoded = tuple(bytes((i % 17,)) for i in range(4099))
    assert check(encoded, lambda x: x[0] % 7, flag) == (17, 7)
    token = Token()
    check(encoded, lambda x: x[0] % 7, lambda key: token)
    check((-1, -2, 0, 1, 2**130) * 999, identity, flag)

    # A repeated interior can be visible at the second half's boundary.
    def hidden(i):
        return i if i < 32 or i >= 2016 else -1

    ticks = tuple(range(2048))
    assert check(ticks, hidden, flag) == (2048, 65)
    assert check(ticks, lambda i: i % 64, flag) == (2048, 64)
    # With 96 quarter-hour slots, both samples miss the repetition.
    assert check(ticks, lambda i: i % 96, flag) == (2048, 2048)
    check(tuple(range(2048)) + block + tuple(range(2048, 5111)), identity, flag)
    print("Passed position, type, block boundary and per-key call checks")


if __name__ == "__main__":
    main()
