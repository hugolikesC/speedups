"""Check results and callback multiplicities against an ordinary map."""

from collections import Counter
from itertools import product

from candidate import run


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    raw = Counter()
    mid = Counter()
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))

    def first(x):
        assert items and type(x) is type(items[0])
        raw[x] += 1
        return prepare(x)

    def second(x):
        assert prepared and type(x) is type(prepared[0])
        mid[x] += 1
        return finish(x)

    exact(run(first, second, items), expected)
    assert raw <= Counter(items) and mid <= Counter(prepared)
    assert set(raw) == set(items) and set(mid) == set(prepared)
    return sum(raw.values()), sum(mid.values())


def main():
    def units(ticket):
        return int(ticket.split()[-1])

    def cartons(value):
        return (value + 9) // 10

    pair = ("red 23", "blue 23")
    exact(run(units, cartons, pair), (3, 3))
    assert compare(units, cartons, ()) == (0, 0)
    assert compare(units, cartons, pair[:1]) == (1, 1)
    assert compare(units, cartons, pair) == (2, 1)
    assert compare(units, cartons, pair[:1] * 2) == (1, 1)
    assert compare(units, cartons, pair * 3 + pair[:1]) == (2, 1)
    assert compare(units, cartons, pair * 17 + pair[:1]) == (2, 1)

    answers = (None, False, (), 0, "", b"", (None, False))
    for size in range(7):
        for batch in product(range(3), repeat=size):
            compare(lambda x: x % 2, answers.__getitem__, batch)
    for n in (7, 8, 9, 10, 16, 63, 64, 65, 4097):
        compare(str, len, tuple(range(n)))
        compare(lambda x: str(x % 7).encode("ascii"), int, tuple(range(n)))
    assert compare(lambda x: x % 7, answers.__getitem__, tuple(range(200))) == (200, 7)

    # The endpoints suggest a period but a middle entry breaks it.
    base = (b"1", b"2", b"3", b"4") * 40
    broken = base[:63] + (b"2",) + base[64:]
    assert compare(int, answers.__getitem__, broken) == (4, 4)
    hollow = (b"0",) * 10 + (b"1",) * 80 + (b"0",) * 10
    assert compare(int, lambda n: slice(0, n), hollow) == (2, 2)
    compare(abs, str, (-1, -2, 1, 2, -1, 10 ** 30) * 11)

    cycles = tuple(range(12)) * 40 + (0, 1)
    assert compare(lambda x: x % 3, answers.__getitem__, cycles) == (12, 3)

    # Both stages require an irregular expansion in reverse order of planning.
    order = (0, 1, 2, 3, 4, 5, 7, 6, 8, 9, 10, 11, 1, 2, 3, 2)
    assert compare(lambda x: x % 3, answers.__getitem__, order * 16) == (12, 3)

    # Distinct ends conceal the repeated center.
    hidden = tuple(range(16)) + (99,) * 224 + tuple(range(16, 32))
    assert compare(abs, str, hidden) == (256, 256)
    exact(run(int, cartons, (b"82",) * 131072), (9,) * 131072)
    print("PASS values, types, tiny batches, periodic and irregular repeats, call bounds")


if __name__ == "__main__":
    main()
