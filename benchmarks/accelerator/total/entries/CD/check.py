"""Differential and per-argument checks for the ordered two-stage map."""

from collections import Counter

from candidate import run


class Token:
    __slots__ = ()
    __hash__ = None


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    starts = Counter()
    ends = Counter()

    def first(x):
        starts[x] += 1
        return prepare(x)

    def second(x):
        ends[x] += 1
        return finish(x)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    assert starts <= Counter(items)
    assert ends <= Counter(middle)
    return sum(starts.values()), sum(ends.values())


def identity(x):
    return x


def group_number(x):
    return x // 10


def caption(n):
    return f"Group {n}"


def main():
    assert check((), identity, identity) == (0, 0)
    assert check((73,), group_number, caption) == (1, 1)
    assert run(group_number, caption, (21, 18, 29, 24)) == (
        "Group 2", "Group 1", "Group 2", "Group 2")

    for n in (7, 8, 9, 63, 64, 65, 127, 256, 4096):
        unique = tuple(range(n))
        assert check(unique, str, str.encode) == (n, n)
        check(unique, group_number, caption)
        check(unique[::-1] + (0,), abs, str)
    assert check((0, 1, 2, 3) * 32768, lambda x: x % 2, bool) == (4, 2)

    # Distinct source records can still share a final value construction.
    falsey = (False, None, (), 0, "", b"", frozenset())
    unique = tuple(range(1024))
    assert check(unique, lambda x: bytes([x % 7]), lambda b: falsey[b[0]]) == (1024, 7)
    for value in falsey:
        assert check(unique, lambda x: "same", lambda k: value) == (1024, 1)
        assert check((b"same",) * 99, bytes.hex, lambda k: value) == (1, 1)

    raw = tuple(str((i * 23) % 32) for i in range(2048))
    assert check(raw, int, str) == (32, 32)
    assert check(raw, lambda s: int(s) % 7, falsey.__getitem__) == (32, 7)
    tokens = (Token(), Token())
    assert check(raw, lambda s: int(s) % 2, tokens.__getitem__) == (32, 2)
    check((b"east", b"west", b"north") * 101, len, caption)
    check((-1, -2, 0, 2**61 - 1, -1, -2) * 50, identity, str)
    skew = tuple(range(101)) + (17, 71) * 333 + tuple(range(201, 333))
    check(skew, group_number, caption)
    check(skew[::-1], str, len)

    # Every sampled position looks new. The other positions all share zero.
    def hidden(x):
        return x + 1 if x < 64 or x >= 4032 or x % 64 == 0 else 0

    assert check(tuple(range(4096)), hidden, caption) == (4096, 4096)


if __name__ == "__main__":
    main()
