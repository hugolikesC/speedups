"""Check the manifest format, synthetic data and full batch results."""

import application


def width_of(record):
    rest, turn = divmod(record, 2)
    rest, last_x = divmod(rest, 65536)
    image, last_y = divmod(rest, 65536)
    assert 0 <= image < 65536
    return (last_x, last_y)[turn] + 1


def check_batch(items):
    assert type(items) is tuple
    assert all(type(x) is int and 0 <= x < 2**49 for x in items)
    prepared = tuple(map(application.prepare, items))
    assert all(type(w) is int and 1 <= w <= 65536 for w in prepared)
    assert prepared == tuple(map(width_of, items))
    expected = tuple(map(application.finish, prepared))
    assert all(type(c) is int and 1 <= c <= 256 for c in expected)
    assert all(256 * (c - 1) < w <= 256 * c for w, c in zip(prepared, expected))
    actual = application.fast(items)
    assert type(actual) is tuple and all(type(c) is int for c in actual)
    assert actual == expected
    return prepared


def examples():
    # A 900 by 257 image needs four columns normally and two after a turn.
    items = (33556230, 33556231, 0, 510, 512, 2**49 - 1)
    assert check_batch(items) == (900, 257, 1, 256, 257, 65536)
    assert application.fast(items) == (4, 2, 1, 1, 2, 256)
    check_batch(items[::-1] * 3)
    check_batch(())


def coordinates():
    # Exercise every possible selected extent with the opposite axis changing
    # in the other direction and nonzero bits above both coordinates.
    for first in range(0, 65536, 2048):
        records = tuple(65535 * 2**33 + (65535 - x) * 2**17 + 2 * x + turn
                        for x in range(first, first + 2048) for turn in (0, 1))
        check_batch(records)


def generated():
    pools = []
    for seed in (1, 2):
        full = application.make(seed, 8192, 8192)
        pool = check_batch(full)
        assert len(set(pool)) == 8192
        for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                     (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
            items = application.make(seed, n, k)
            assert items == application.make(seed, n, k)
            assert len(items) == len(set(items)) == n
            assert len({x >> 33 for x in items}) == n
            prepared = check_batch(items)
            assert len(set(prepared)) == k
            assert prepared == tuple(pool[i % k] for i in range(n))
            check_batch(items[1::2] + items[::2])
        pools.append(full)
    a, b = pools
    assert a != b
    check_batch(a[::2] + b[1::2] + a[:32] * 3)


if __name__ == "__main__":
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    examples()
    coordinates()
    generated()
