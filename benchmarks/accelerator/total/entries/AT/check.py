"""Check complete values, ordering, types and per-key callback budgets."""

from collections import Counter

from candidate import run


class Token:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("inspected a final result")


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            same(x, y)
    else:
        assert actual == expected


def check(items, prepare, finish):
    direct_keys = tuple(map(prepare, items))
    expected = tuple(map(finish, direct_keys))
    raw_budget = Counter(items)
    mid_budget = Counter(direct_keys)

    def first(x):
        assert type(x) is type(items[0])
        raw_budget[x] -= 1
        assert raw_budget[x] >= 0
        return prepare(x)

    def last(y):
        assert type(y) is type(direct_keys[0])
        mid_budget[y] -= 1
        assert mid_budget[y] >= 0
        return finish(y)

    same(run(first, last, items), expected)
    return len(items) - sum(raw_budget.values()), len(items) - sum(mid_budget.values())


def main():
    blank = (None, False, (), 0, "", b"")
    assert check((), str, len) == (0, 0)
    assert check((12,), str, len) == (1, 1)
    assert check(("ink",) * 50, str.encode, len) == (1, 1)
    assert check(tuple(range(128)), lambda x: x // 128, lambda _: ()) == (128, 1)

    # Four adjacent shelf locations share a printed aisle label.
    slots = (0, 1, 5, 1, 8, 5, 0, 9, 4)
    same(run(lambda x: x // 4, lambda x: f"A{x + 1}", slots),
         ("A1", "A1", "A2", "A1", "A3", "A2", "A1", "A3", "A2"))
    assert check(slots, lambda x: x // 4, blank.__getitem__) == (6, 3)
    token = Token()
    tokens = run(lambda x: x // 4, lambda _: token, slots)
    assert len(tokens) == len(slots) and all(type(x) is Token for x in tokens)
    assert check((b"blue", b"green", b"blue") * 151, bytes.upper, len) == (2, 2)
    check((-1, -2, 1 << 300, -2, -(1 << 170)) * 31, abs, hex)

    for size in (2, 7, 8, 15, 63, 64, 65, 255, 256, 257, 4097):
        unique = tuple(range(size))
        assert check(unique, str, str.encode) == (size, size)
    numbers = tuple(range(509))
    strings = tuple(map(str, numbers))
    for raw in (numbers, strings, tuple(map(str.encode, strings))):
        for items in (raw, raw[1::2] + raw[::2], raw[::-1] + raw[:300] + raw[20:45] * 8):
            check(items, lambda x: int(x) % 19, lambda k: blank[k % 6])
            check(items, lambda x: str(int(x) % 19), lambda k: (int(k), False))
            check(items, lambda x: str(int(x) % 19).encode(), bytes.decode)

    # Every strict period, including an incomplete second cycle.
    values = tuple(range(137))
    for period in range(1, len(values)):
        assert check(values, lambda x: x % period, str) == (len(values), period)

    # Unique outer rows and first column obscure a repetitive interior.
    def grid(x):
        return x if x < 16 or x >= 240 or x % 16 == 0 else -1

    assert check(tuple(range(256)), grid, str) == (256, 47)

    # Two equal endpoints are the only repetition in the entire batch.
    assert check(tuple(range(4096)), lambda x: x % 4095, abs) == (4096, 4095)

    # Maximum length with two distinct keys and non-numeric final results.
    large = run(str, lambda s: None if s == "1" else (), (1, 2) * 65536)
    assert type(large) is tuple and large == (None, ()) * 65536


if __name__ == "__main__":
    main()
