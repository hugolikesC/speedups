"""Exact output order and per-value call budgets for each stage."""

from collections import Counter

from candidate import run


def check(prepare, finish, items):
    codes = tuple(map(prepare, items))
    expected = tuple(map(finish, codes))
    left, right = Counter(items), Counter(codes)

    def first(x):
        assert left[x] > 0
        left[x] -= 1
        return prepare(x)

    def second(x):
        assert right[x] > 0
        right[x] -= 1
        return finish(x)

    result = run(first, second, items)
    assert type(result) is tuple and len(result) == len(items)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted
    return len(items) - sum(left.values()), len(items) - sum(right.values())


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared final values")

    def __bool__(self):
        raise AssertionError("tested final truth")


def main():
    widths = (1, 12, 13, 36, 12)
    bins = lambda x: (x + 11) // 12
    caption = lambda x: f"{x * 12} px"
    assert run(bins, caption, widths) == ("12 px", "12 px", "24 px", "36 px", "12 px")
    assert check(bins, caption, ()) == (0, 0)
    assert check(bins, caption, (1,)) == (1, 1)
    assert check(bins, caption, (1, 1)) == (1, 1)
    assert check(bins, caption, (1, 2)) == (2, 1)
    assert check(bins, caption, (1, 2, 3)) == (3, 1)
    check(bins, caption, (12, 13))
    assert check(len, caption, ("plain",) * 131072) == (1, 1)

    falsey = (None, False, 0, (), b"", "")
    lookup = lambda x: falsey[x % len(falsey)]
    for n in (*range(40), 63, 64, 65, 127, 128, 129, 513, 4097):
        check(lambda x: x % 6, lookup, tuple(range(n)))
        check(len, lookup, tuple(b"x" * (i % 7) for i in range(n)))
    check(lambda x: x, lookup, (-1, -2, 1 << 280, 7, -1, 0) * 200)
    check(str, len, tuple(range(8192)))
    assert check(str, len, tuple(range(128)) * 16) == (128, 128)
    assert check(lambda x: x % 4, lookup, tuple(range(128)) * 16) == (128, 4)
    assert check(lambda x: 0, lookup, tuple(range(8)) * 16) == (8, 1)
    assert run(len, caption, (b"x", b"yz") * 65536) == ("12 px", "24 px") * 65536
    distinct = tuple(f"row{i:04d}" for i in range(4096))
    assert check(lambda x: x[-1:].encode(), len, distinct) == (4096, 10)
    check(lambda x: x, lookup, (0,) * 15 + tuple(range(997)) + (-1,) * 60)
    check(lambda x: x, lookup, tuple(range(1000)) + (1, 2, 3) * 250)

    # A repeated middle is visible, but both sample slices can be distinct.
    assert check(lambda x: min(x, 255), lookup, tuple(range(4096))) == (4096, 256)
    assert check(lambda x: x % 365, lookup, tuple(range(4096))) == (4096, 4096)
    items = tuple(range(64)) * 128
    answers = run(lambda x: x % 5, lambda x: Opaque(), items)
    assert len(answers) == len(items) and all(type(x) is Opaque for x in answers)
    assert run(lambda x: x % 5, lambda x: x + 1, items) == tuple(x % 5 + 1 for x in items)


if __name__ == "__main__":
    main()
