"""Check ordered answers and per-argument callback budgets."""

from collections import Counter

from candidate import run


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    first, second = Counter(), Counter()

    def before(x):
        first[x] += 1
        return prepare(x)

    def after(x):
        second[x] += 1
        return finish(x)

    actual = run(before, after, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    assert first <= Counter(items) and second <= Counter(middle)
    return sum(first.values()), sum(second.values())


def main():
    def pack(row):
        return (int(row) + 9) // 10

    def price(cartons):
        return 3 * cartons + 2

    assert run(pack, price, (b"19", b"7", b"20", b"7")) == (8, 5, 8, 5)
    assert check((), pack, price) == (0, 0)
    assert check((b"3",), pack, price) == (1, 1)
    outputs = (None, False, (), 0, (b"rack", (3, 4)))
    for n in (2, 31, 32, 33, 1023, 1024, 1025):
        check(tuple(i % 5 for i in range(n)), int, outputs.__getitem__)
        check(tuple(range(n)), lambda x: x % 5, outputs.__getitem__)
    assert check((b"7",) * 500, pack, lambda x: None) == (1, 1)
    assert check(tuple(range(500)), lambda x: "same", lambda x: ()) == (500, 1)
    assert check(tuple(range(12)) * 50, lambda x: x % 3, outputs.__getitem__) == (12, 3)

    unique = tuple(range(8192))
    assert check(unique, str, int) == (len(unique), len(unique))
    p, q = check(unique, lambda x: x % 13, str)
    assert p == len(unique) and q == 13
    check(unique[::-1], lambda x: x % 13, lambda x: -x)

    encodings = (int, str, lambda x: str(x).encode("ascii"))
    for raw in encodings:
        rows = tuple(raw(67 * i % 128) for i in range(4096))
        for key in encodings:
            p, q = check(rows, lambda x: key(int(x) % 5), lambda y: outputs[int(y)])
            assert (p, q) == (128, 5)

    check((-1, -2, 1 << 350, -(1 << 350)) * 250, str, int)
    check(unique[:3000] + (7, 9, 11) * 500 + unique[3000:], pack, price)
    check((0,) * 4 + tuple(range(1, 4093)), int, int)
    check(unique, lambda x: 5 if 1100 <= x < 6200 else x, price)
    # Exercise maximum-size reconstruction with heterogeneous falsey results.
    assert check((0, 1, 2, 3) * 32768, int, outputs.__getitem__) == (4, 4)
    print("Bulk mapping checks passed")


if __name__ == "__main__":
    main()
