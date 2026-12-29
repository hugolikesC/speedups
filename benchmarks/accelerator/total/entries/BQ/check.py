"""Check exact replies and per-argument call bounds."""

from collections import Counter

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def marker(key):
    return (None, False, (), 0, b"", "", (0, False))[int(key) % 7]


def check(items, prepare, finish=marker):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_calls, finish_calls = Counter(), Counter()

    def first(x):
        raw_calls[x] += 1
        return prepare(x)

    def second(x):
        finish_calls[x] += 1
        return finish(x)

    same(run(first, second, items), expected)
    assert raw_calls <= Counter(items)
    assert finish_calls <= Counter(middle)
    return sum(raw_calls.values()), sum(finish_calls.values())


def main():
    assert check((), str) == (0, 0)
    assert check((b"8",), int) == (1, 1)
    same(run(int, marker, ("0", "1", "2", "3")), (None, False, (), 0))
    assert check(tuple(range(4001)), str) == (4001, 4001)
    assert check((b"4",) * 1025, int) == (1, 1)

    # The second half is a distant copy, with another cycle after preparation.
    far = tuple(range(1103)) * 2
    assert check(far, lambda x: str(x % 7)) == (1103, 7)
    assert check(tuple(range(10003)), lambda x: x % 37) == (10003, 37)

    # A late change, a partial final cycle and a false period with a hidden edit.
    prefix = tuple(range(1401))
    block = tuple(range(2000, 2037))
    late = prefix + block * 17 + block[:3]
    assert check(late, str)[0] <= len(prefix) + 2 * len(block)
    broken = block * 19 + (7000,) + block[1:] + block * 13
    check(broken, lambda x: str(x).encode("ascii"))
    check(tuple(range(len(broken))), broken.__getitem__, lambda x: x)

    irregular = tuple(-1 - (i * i // 17) % 5 for i in range(399))
    for rows in (prefix + irregular, irregular + prefix, late[::-1]):
        for encode in (int, str, lambda x: str(x).encode("ascii")):
            check(tuple(map(encode, rows)), int, lambda x: (x, False))
    check((-1, -2, 10**100, -10**100, -1, 7) * 53, str)
    check(("05", "5", "3", "05") * 40, int)

    # Compare complete values for uneven cycles around the dispatch boundaries.
    for n in (15, 16, 17, 31, 32, 33, 255, 256, 257):
        for width in (1, 3, 8, 13, n // 2):
            rows = tuple(range(5)) + tuple(10 + i % width for i in range(n - 5))
            check(rows, str, lambda x: (x, False))

    # Every sampled key differs, concealing a common key between sample points.
    hidden = tuple(i if i < 32 or i >= 992 or i % 32 == 0 else -1 for i in range(1024))
    assert check(hidden, int) == (1024, 1024)

    # Uneven frequencies and repeated anchors exercise lookup at maximum length.
    group = (b"1", b"1", b"2", b"3", b"2", b"4", b"5", b"1")
    assert check(group * 16384, int) == (5, 5)
    print("All mapping checks passed.")


if __name__ == "__main__":
    main()
