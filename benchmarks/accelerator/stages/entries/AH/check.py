"""Independent checks of scale rows, shipping bands and ordered replies."""

from itertools import permutations, product

import application


def _reference(item):
    digits = str(item).zfill(15)
    sides = sorted(int(digits[i:i + 2]) for i in (0, 2, 4))
    small, middle, length = sides
    grams = int(digits[6:11])
    assert small > 0 and grams > 0
    if length <= 70 and length + 2 * (small + middle) <= 210:
        volume = small * middle * length
        for band in range(1, 31):
            if grams <= band * 500 and volume <= band * 2500:
                return f"BOX-{band:02d}".encode("ascii")
    return b"MANUAL"


def _printable(value):
    return type(value) is bytes and 1 <= len(value) <= 120 and all(
        32 <= char <= 126 for char in value
    )


def _check(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(_printable(x) for x in direct)
    assert all(_printable(x) for x in actual)
    assert actual == direct
    if expected is not None:
        assert actual == expected


def _examples():
    assert application.prepare(302015012500042) == b"30201501250"
    assert application.finish(b"30201501250") == b"BOX-04"
    examples = (
        (b"05100300500", b"BOX-01"), (b"05100300501", b"BOX-02"),
        (b"25101000250", b"BOX-01"), (b"41610100250", b"BOX-02"),
        (b"70050500100", b"BOX-01"), (b"71050500100", b"MANUAL"),
        (b"70502000100", b"BOX-28"), (b"69512000100", b"MANUAL"),
        (b"60502500100", b"BOX-30"), (b"70383000100", b"MANUAL"),
        (b"20202015000", b"BOX-30"), (b"20202015001", b"MANUAL"),
    )
    items = tuple(int(row) * 10000 + i for i, (row, _) in enumerate(examples))
    assert tuple(map(application.prepare, items)) == tuple(row for row, _ in examples)
    _check(items, tuple(code for _, code in examples))
    _check((items[0],) * 7, (b"BOX-01",) * 7)
    _check((), ())


def _boundaries():
    tickets = []
    for band in range(1, 31):
        for delta in (-1, 0, 1):
            tickets.append(10_10_10 * 10**9 + (500 * band + delta) * 10000 + 5)
    for lengths in ((60, 50, 25), (70, 50, 20), (41, 61, 1)):
        for a, b, c in permutations(lengths):
            tickets.append(int(f"{a:02d}{b:02d}{c:02d}000010000"))
    for a, b, c in product((1, 9, 20, 35, 50, 69, 70, 71, 99), repeat=3):
        tickets.append(int(f"{a:02d}{b:02d}{c:02d}001009999"))
    items = tuple(tickets)
    _check(items, tuple(map(_reference, items)))


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    _examples()
    _boundaries()

    pools = []
    previous = {}
    for seed in (1, 2):
        pool = application.make(seed, 8192, 8192)
        pools.append(pool)
        canonical = tuple(map(application.prepare, pool))
        expected = tuple(map(_reference, pool))
        for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (501, 500),
                     (8192, 127), (8192, 8192)):
            items = application.make(seed, n, k)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
            assert len({x % 10000 for x in items}) == n
            assert items == application.make(seed, n, k)
            rows = tuple(map(application.prepare, items))
            assert len(set(rows)) == k
            for i, (item, row) in enumerate(zip(items, rows)):
                assert _printable(row)
                assert row == canonical[i % k] == str(item).zfill(15)[:11].encode("ascii")
            if n and (n, k) in previous:
                assert items != previous[n, k]
            previous[n, k] = items
            _check(items, tuple(expected[i % k] for i in range(n)))
            _check(items[1::2] + items[::2])

    mixed = pools[0][::3] + pools[1][::-2] + pools[0][:93] * 2
    _check(mixed)
    _check(mixed[::-1])
    _check((302015012500042, 302015012509999, 302015012500042), (b"BOX-04",) * 3)


if __name__ == "__main__":
    main()
