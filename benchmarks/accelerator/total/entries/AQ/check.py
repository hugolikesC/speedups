"""Check ordered answers, exact result types and callback budgets."""

from collections import Counter

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def check(prepare, finish, items):
    raw = Counter()
    produced = Counter()
    finished = Counter()

    def first(x):
        raw[x] += 1
        value = prepare(x)
        produced[value] += 1
        return value

    def last(x):
        finished[x] += 1
        return finish(x)

    expected = tuple(map(finish, map(prepare, items)))
    same(run(first, last, items), expected)
    assert raw <= Counter(items) and raw.keys() == set(items)
    assert finished <= produced and finished.keys() == produced.keys()
    return sum(raw.values()), sum(finished.values())


def main():
    def label(x):
        return (None, False, (), 0, ("bin", x))[x % 5]

    same(run(abs, label, ()), ())
    same(run(abs, label, (-1,)), (False,))
    row = (0, -1, 2, 3, -4, 0)
    same(run(abs, label, row), (None, False, (), 0, ("bin", 4), None))
    check(abs, label, row * 300)

    # Both sides of the direct and sampled paths, odd splits and squares.
    for n in (1, 15, 16, 17, 63, 64, 65, 80, 81, 82, 255, 256, 257, 8191):
        items = tuple(i + 10**25 for i in range(n))
        assert check(str, str.encode, items) == (n, n)
        check(lambda i: i % 7, label, items)

    # Unique source keys with repeated and then clustered prepared keys.
    values = tuple(range(4096))
    assert check(lambda i: i % 8, label, values) == (4096, 8)
    assert check(lambda i: i // 256, label, values) == (4096, 16)
    # Adjacent runs at both stages. Each group of 16 raw labels has one prefix.
    labels = tuple(f"{i // 16}-{i}" for i in range(64) for _ in range(128))
    assert check(lambda s: s.partition("-")[0].encode(), int, labels) == (64, 4)

    mixed = tuple(range(501)) + (18, 3, 50, 18, 77) * 600 + tuple(range(500, 1200))
    check(bytes.lower, len, tuple(str(v).encode() for v in mixed))
    check(str.upper, str.lower, tuple(str(v) for v in mixed[::-1]))
    check(abs, label, (-1, -2, 0, 10**30) * 500)
    assert check(lambda _: b"x", lambda _: (), (b"same",) * 131072) == (1, 1)

    # The raw and prepared types vary independently between jobs.
    encoders = (int, str, lambda x: str(x).encode("ascii"))
    for pack in encoders:
        items = tuple(pack(i % 37) for i in range(513))
        for encode in encoders:
            check(lambda x: encode(int(x) % 3), lambda y: label(int(y)), items)

    # Both windows are uniform even though almost every other value is unique.
    headers = tuple(-1 if i % 2048 < 64 else i for i in values)
    check(abs, label, headers)
    check(lambda i: headers[i], label, values)
    print("PASS")


if __name__ == "__main__":
    main()
