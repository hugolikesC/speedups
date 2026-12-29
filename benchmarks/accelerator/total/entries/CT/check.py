"""Value checks and per-argument callback budgets for a single invocation."""

from collections import Counter

from candidate import run


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_left, mid_left = Counter(items), Counter(middle)

    def first(x):
        assert type(x) is type(items[0]) and raw_left[x] > 0
        raw_left[x] -= 1
        return prepare(x)

    def second(y):
        assert type(y) is type(middle[0]) and mid_left[y] > 0
        mid_left[y] -= 1
        return finish(y)

    actual = run(first, second, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    return len(items) - sum(raw_left.values()), len(items) - sum(mid_left.values())


def identity(value):
    return value


def answer(value):
    return (False, None, (), 0, b"", "", ("row", 3), slice(1, 2))[int(value) % 8]


def main():
    assert run(len, str, ("red", "blue", "red", "")) == ("3", "4", "3", "0")
    check((), abs, str)
    check((b"one",), len, answer)
    check((b"fixed",) * 4097, len, answer)
    check((b"02", b"07", b"01") * 5, bytes.decode, answer)
    check((1,) + tuple(range(1, 256)), str, answer)
    check(tuple(range(4096)), str, answer)
    check(tuple(str(i) for i in range(2500)), str.encode, answer)
    check((-1, -2, 1 << 260, -1, -2) * 77, identity, answer)

    # Test a range of periods, including gaps just off the sampling grid.
    for n in (16, 35, 64, 101, 1024):
        for gap in range(1, n - int(n ** 0.5) + 1, max(1, n // 21)):
            items = tuple(i % gap for i in range(n))
            assert check(items, str, answer) == (gap, gap)
            assert check(tuple(range(n)), lambda i: i % gap, answer) == (n, gap)
    far = tuple(i % 2039 for i in range(4096))
    assert check(far, lambda x: x % 17, answer) == (2039, 17)

    # One damaged cycle, a late change after a long constant run, and two
    # irregular stages with many repeated keys.
    check(far[:1107] + (9001,) + far[1108:], identity, answer)
    check(("0",) * 901 + ("1",) + ("0",) * 190, int, answer)
    uneven = (0,) * 101 + tuple(range(113)) + tuple(range(112, -1, -1)) + (7,) * 130
    check(uneven, lambda x: str(x // 43).encode(), answer)

    # Both samples can miss a common key that occurs only between probes.
    hidden = tuple(i if i < 32 or i >= 992 or i % 32 in (0, 31) else -1
                   for i in range(1024))
    assert check(hidden, identity, answer) == (len(hidden), len(hidden))
    check(tuple(range(1024)) * 128, lambda i: i % 7, answer)
    print("Passed values, order, types, callback budgets and boundary cases.")


if __name__ == "__main__":
    main()
