"""Differential tests with a per-key budget for each callback."""

from collections import Counter

from candidate import run


def compare(prepare, finish, items):
    expected = tuple(map(finish, map(prepare, items)))
    remaining = Counter(items)
    ready = Counter()

    def first(x):
        assert remaining[x] > 0
        remaining[x] -= 1
        y = prepare(x)
        ready[y] += 1
        return y

    def second(y):
        assert ready[y] > 0
        ready[y] -= 1
        return finish(y)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    return remaining, ready


def main():
    def section(label):
        return label.partition(b"/")[0].decode("ascii").upper()

    def signs(name):
        return {"LOFT": (), "PATIO": False, "STUDIO": None}[name]

    rows = (b"Loft/A", b"Patio/B", b"STUDIO/C", b"loft/D")
    assert run(section, signs, ()) == ()
    assert run(section, signs, rows[:1]) == ((),)
    assert run(section, signs, rows) == ((), False, None, ())
    raw, _ = compare(section, signs, rows * 1200)
    assert raw[rows[0]] > 0
    distinct = tuple(rows[i % 4] + str(i).encode("ascii") for i in range(6203))
    _, prepared = compare(section, signs, distinct)
    assert prepared["LOFT"] > 0

    false_values = (False, 0, (), None, b"", "")
    for n in (1, 31, 32, 33, 2047, 2048, 2049, 4097):
        values = tuple(range(-2, n - 2))
        compare(lambda x: x, lambda x: false_values[x % 6], values)
        compare(lambda x: x % 7, lambda x: x + 5, values)

    # A page whose direct results recur in a different order.
    page = tuple(range(2048))
    rotated = page[1:] + page[:1]
    compare(str, int, page + rotated + page)
    compare(lambda x: x % 2048, str, tuple(range(6144)))

    # Nearly constant pages hide an exceptional key near the end.
    spike = (0,) * 2037 + (1,) + (0,) * 10
    new_spike = (0,) * 2037 + (2,) + (0,) * 10
    compare(str, lambda s: s == "1", spike + new_spike + spike[::-1])
    compare(lambda i: spike[i % 2048], str, page)

    # Repeated values can hide between sampled positions.
    hidden = tuple(i if i < 8 or i >= 2040 or i % 32 == 8 else 0 for i in page)
    compare(lambda x: x, lambda x: (x, False), hidden)

    # Both directions of a late transition, at each stage.
    cool = tuple(str(i) for i in range(4901))
    busy = ("a", "b", "a", "c") * 835
    compare(str.upper, str.encode, cool + busy + cool[::-1])

    def group(x):
        return str(x % 3 if 3505 <= x < 7331 else x).encode("ascii")

    stream = tuple(range(10111))
    _, prepared = compare(group, int, stream)
    assert prepared[b"0"] > 0
    compare(group, lambda x: -int(x), stream[::-1])
    assert run(int, lambda x: None, ("7",) * 131072) == (None,) * 131072


if __name__ == "__main__":
    main()
