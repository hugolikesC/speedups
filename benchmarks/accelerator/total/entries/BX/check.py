"""Check ordered results and callback budgets against direct evaluation."""

from collections import Counter

from candidate import run


class Label(tuple):
    """A deeply immutable result with no hash."""
    __hash__ = None


def check(prepare, finish, items):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw = Counter(items)
    mid = Counter(prepared)

    def first(x):
        assert type(x) is type(items[0]) and raw[x] > 0
        raw[x] -= 1
        return prepare(x)

    def last(y):
        assert type(y) is type(prepared[0]) and mid[y] > 0
        mid[y] -= 1
        return finish(y)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    return len(items) - sum(raw.values()), len(items) - sum(mid.values())


def phases(x):
    block, i = divmod(x, 1024)
    if block in (2, 3):
        return i % 7
    if block == 4:
        return (i + 2) % 7
    if block == 7:
        return 42
    if block == 8:
        return 10000 + i if i < 1010 else 80000 + i
    return 10000 + x


def main():
    assert check(str, len, ()) == (0, 0)
    assert check(str, len, (111,)) == (1, 1)
    assert run(lambda x: x // 10, lambda v: f"Band {v}",
               (13, 19, 1, 29, 13)) == ("Band 1", "Band 1", "Band 0", "Band 2", "Band 1")

    for n in (2, 15, 16, 17, 31, 32, 63, 64, 65, 1023, 1024, 1025, 2049):
        keys = tuple(range(n))
        assert check(str, lambda s: s.encode(), keys) == (n, n)
        check(lambda x: x % 3, lambda k: (None, False, ())[k], keys)
        check(lambda x: x * 2, lambda y: Label((y,)), keys[::-1])

    unique = tuple(range(9 * 1024 + 17))
    check(phases, lambda x: (None, False, (), 0, b"", "")[x % 6], unique)
    assert check(lambda x: b"fixed", lambda x: None, unique) == (len(unique), 1)
    assert check(lambda x: x % 7, lambda x: x * x, unique) == (len(unique), 7)
    check(lambda x: str(x) if x % 1024 else "shared", len, unique)
    check(lambda x: x // 13, lambda x: ("different", x), unique)

    # A late miss after 1023 hits must not cause any new work on earlier keys.
    assert check(lambda x: 99 if x == 2047 else x % 4, str,
                 unique[:2048]) == (2048, 5)
    # Three matching prepared keys can trigger a mostly unnecessary index.
    assert check(lambda x: max(x - 2, 0), str, unique[:1024]) == (1024, 1022)
    almost_constant = (5,) * 575 + (7,) + (5,) * 448
    check(str, lambda s: False if s == "5" else 0, almost_constant)

    repeated = tuple(str(i % 11) for i in range(3000))
    assert check(lambda s: int(s) % 3, lambda i: (None, False, 0)[i],
                 repeated) == (11, 3)
    mixed = unique[:1500] + (8, 20, 21) * 1300 + unique[1001:3001]
    check(lambda x: x % 113, lambda y: Label((y, y + 1)), mixed)
    check(lambda x: x[-1], str, tuple(i.to_bytes(2, "big") for i in mixed))
    check(lambda x: str(-x), len, (-1, -2, 0, 1 << 120) * 499)
    assert run(bytes.upper, lambda x: False, (b"a",) * 131072) == (False,) * 131072


if __name__ == "__main__":
    main()
