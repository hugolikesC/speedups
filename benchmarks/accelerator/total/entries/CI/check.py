"""Differential checks and per-key call budgets for both stages."""

from collections import Counter

from candidate import run


def check(items, project, format_value):
    original = tuple(x for x in items)
    values = tuple(map(project, items))
    expected = tuple(map(format_value, values))
    raw_left = Counter(items)
    value_left = Counter(values)

    def prepare(item):
        assert raw_left[item] > 0
        raw_left[item] -= 1
        return project(item)

    def finish(value):
        assert value_left[value] > 0
        value_left[value] -= 1
        return format_value(value)

    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert items == original
    for x, y in zip(actual, expected):
        assert type(x) is type(y) and x == y
    return len(items) - sum(raw_left.values()), len(items) - sum(value_left.values())


def empty_answers(value):
    return (None, False, (), 0, "", b"")[value % 6]


def main():
    def category(code):
        return code.partition(b"-")[0].decode("ascii")

    photos = (b"ink-101", b"paper-102", b"ink-103", b"ink-101")
    assert run(category, str.upper, photos) == ("INK", "PAPER", "INK", "INK")
    assert check((), str, len) == (0, 0)
    assert check((31,), str, len) == (1, 1)
    assert check((8,) * 4096, int, empty_answers) == (1, 1)
    for n in (2, 63, 64, 65, 2047, 2048, 2049, 8193):
        rows = tuple(range(-2, n - 2))
        assert check(rows, str, str.encode) == (n, n)
        check(rows, lambda x: x % 6, empty_answers)

    mixed = tuple(range(2048)) + (9999,) * 2048 + tuple(range(16)) * 128
    check(mixed + mixed[::-1] + (1,), lambda x: x // 3, empty_answers)
    large = (b"ink", b"paper", b"card", b"cloth") * 32768
    assert check(large, len, empty_answers) == (4, 3)
    check(("bin-1", "bin-2", "box-1") * 903, lambda x: x[-1].encode(), bytes.hex)
    check((-1, -2, 1 << 205, -(1 << 205)) * 1024, int, empty_answers)
    check(photos * 2048, category, str.upper)
    check(photos * 2048, category, str.lower)
    overlap = tuple(range(16)) * 128 + tuple(range(8, 24)) * 128
    assert check(overlap, lambda x: x % 4, empty_answers) == (24, 4)
    check((0,) * 32 + tuple(range(2016)), str, str.encode)

    # All inputs are new. Only the middle three blocks share five labels.
    def phase(x):
        return x if x < 4096 or x >= 10240 else -1 - x % 5

    assert check(tuple(range(12289)), phase, empty_answers) == (12289, 6150)
    assert check(tuple(range(8192)), lambda x: "same", len) == (8192, 1)

    # A misleading probe can hide nearly all reuse.
    def hidden(x):
        return x + 1 if x < 32 or x >= 2016 or x % 64 == 32 else 0

    assert check(tuple(range(2048)), hidden, empty_answers) == (2048, 2048)
    print("Block mapping checks passed")


if __name__ == "__main__":
    main()
