"""Check exact answers and count calls separately for each argument."""

from collections import Counter

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for value, reference in zip(actual, expected):
            same(value, reference)
    else:
        assert actual == expected


def check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    starts, outputs, ends = Counter(), Counter(), Counter()

    def first(key):
        starts[key] += 1
        value = prepare(key)
        outputs[value] += 1
        return value

    def second(value):
        ends[value] += 1
        return finish(value)

    same(run(first, second, items), expected)
    assert set(starts) == set(items) and starts <= Counter(items)
    assert set(ends) == set(prepared) and ends <= outputs <= Counter(prepared)
    return starts, ends


def flags(value):
    return (None, False, 0, (), b"", "", (False, 1))[int(value) % 7]


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("final results must not be compared")

    def __bool__(self):
        raise AssertionError("final results must not be truth-tested")


def main():
    check((), str, flags)
    check((42,), str, flags)
    words = ("arc", "star", "orb", "arc", "sun", "sun", "star", "arc", "orb")
    same(run(len, lambda n: n * 2, words), (6, 8, 6, 6, 6, 6, 8, 6, 6))
    raw, final = check(words, len, flags)
    assert sum(raw.values()) == 4 and sum(final.values()) == 2

    check(tuple(range(4096)), str, lambda x: (x, None))
    raw, final = check(tuple(range(4096)), lambda i: i % 7, flags)
    assert len(raw) == 4096 and sum(final.values()) == 7
    check((-2, -1, 0, -1, 1 << 143) * 50, int, str)
    check(tuple(range(513)), lambda _: b"1", flags)

    def ascii_digits(i):
        return str(i).encode("ascii")

    for source in (int, str, ascii_digits):
        for target in (int, str, ascii_digits):
            items = tuple(source((i * 13) % 47) for i in range(601))
            check(items, lambda x: target(int(x) % 9), flags)

    for size in (7, 8, 9, 31, 32, 33, 257):
        check(tuple(i if i % 5 else 0 for i in range(size)), lambda x: x // 3, flags)

    # Rare unsampled keys trigger recovery at either stage.
    rare = tuple(i if i in (9, 79, 91) else 0 for i in range(100))
    starts, ends = check(rare, int, flags)
    assert max(starts.values()) == max(ends.values()) == 1
    _, ends = check(rare, lambda i: i % 3, flags)
    assert ends == {0: 1, 1: 1}
    _, ends = check(tuple(range(100)), rare.__getitem__, flags)
    assert max(ends.values()) == 1
    check(tuple(range(100)), lambda i: int(i == 91), flags)

    # Both projections need recovery. Two rare inputs share the same result.
    nested = tuple(300 if i == 9 else i % 40 for i in range(8192))
    _, ends = check(nested, lambda x: int(x in (34, 300)), flags)
    assert ends == {0: 1, 1: 1}
    marker = Opaque()
    output = run(int, lambda _: marker, rare)
    assert type(output) is tuple and len(output) == len(rare)
    assert all(x is marker for x in output)

    # Adverse layout. All sampled positions look distinct despite a common key.
    def hidden(i):
        return i + 1 if i < 8 or i >= 92 or (i - 8) % 5 == 0 else 0

    _, ends = check(tuple(range(100)), hidden, flags)
    assert ends[0] == 67

    same(run(len, flags, (b"pool",) * 131072), (b"",) * 131072)
    print("Exact results, call bounds, rare keys, adverse layout and maximum length passed")


if __name__ == "__main__":
    main()
