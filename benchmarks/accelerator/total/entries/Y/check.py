"""Check exact outputs and bound each callback by its real occurrences."""

from collections import Counter

from candidate import run


def same(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for left, right in zip(got, want):
            same(left, right)
    else:
        assert got == want


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_calls, final_calls = Counter(), Counter()

    def first(item):
        raw_calls[item] += 1
        return prepare(item)

    def second(value):
        final_calls[value] += 1
        return finish(value)

    same(run(first, second, items), expected)
    assert raw_calls.keys() == set(items) and raw_calls <= Counter(items)
    assert final_calls.keys() == set(middle) and final_calls <= Counter(middle)
    return sum(raw_calls.values()), sum(final_calls.values())


def main():
    labels = (None, False, (), 0, "", b"")
    items = (10, 11, 10, 0, 51, 21, 30, 42)
    same(run(lambda x: x // 10, labels.__getitem__, items),
         (False, False, False, None, b"", (), 0, ""))
    assert check((), str, len) == (0, 0)
    assert check((b"A",), bytes.decode, str.lower) == (1, 1)
    assert check(("code",) * 1024, str.encode, bytes.upper) == (1, 1)
    distinct = tuple(range(4096))
    assert check(distinct, str, str.encode) == (4096, 4096)
    assert check(distinct, lambda x: b"same", len) == (4096, 1)

    # One rare key outside the repeated windows, at either stage.
    rare = (1, 2) * 2047 + (1, 3)
    assert check(rare, str, str.encode) == (3, 3)
    assert check(distinct, rare.__getitem__, labels.__getitem__) == (4096, 3)
    check(rare, lambda x: x % 2, lambda y: (None, slice(0, y), False))
    check((0, 0) + tuple(range(1, 255)), str, str.upper)
    groups = tuple(x // 4 for x in distinct)
    check(groups, lambda x: x // 8, lambda y: (y, False))
    check(distinct + groups, lambda x: str(x % 23), str.encode)
    check(groups + distinct, lambda x: bytes((x % 71,)), bytes.hex)
    check((b"", b"A", b"bb", b"ccc") * 130, len, labels.__getitem__)
    check(("East", "West", "East", "S") * 137, str.lower, str.upper)

    for n in (7, 8, 9, 31, 32, 33, 64, 65, 257):
        keys = (-1, -2, 2**140, -3, -(2**140))
        check(tuple(keys[i % 5] for i in range(n)), lambda i: i % 6, labels.__getitem__)
    blocks = tuple(4 * i + j for i in range(256) for _ in range(2) for j in range(4))
    check(blocks, str, len)
    assert run(len, bool, (b"",) * 131072) == (False,) * 131072


if __name__ == "__main__":
    main()
