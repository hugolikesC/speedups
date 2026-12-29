"""Check the two rounding steps, the fused calculation and the synthetic pool."""

import application


def valid_int(value):
    return type(value) is int and 0 <= value <= 10**15


def check_batch(items):
    prepared = tuple(map(application.prepare, items))
    direct = tuple(map(application.finish, prepared))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == direct
    assert len(items) == len(prepared) == len(actual)
    for raw, cl, bands, result in zip(items, prepared, direct, actual):
        assert valid_int(raw) and valid_int(cl)
        assert valid_int(bands) and valid_int(result)
        # Each answer must fit, and the preceding capacity must be too small.
        assert (cl - 1) * 10_000 < raw <= cl * 10_000
        assert (bands - 1) * 50 < cl + 25 <= bands * 50
        assert (result - 1) * 500_000 < raw + 250_000 <= result * 500_000
    return prepared


def hand():
    cases = (
        (0, 0, 1),
        (1, 1, 1),
        (9_999, 1, 1),
        (10_000, 1, 1),
        (10_001, 2, 1),
        (250_000, 25, 1),
        (250_001, 26, 2),
        (750_000, 75, 2),
        (750_001, 76, 3),
        (1_250_000, 125, 3),
        (1_250_001, 126, 4),
        (10**15, 100_000_000_000, 2_000_000_001),
    )
    raw, cl, bands = zip(*cases)
    assert check_batch(raw) == cl
    assert application.fast(raw) == bands
    check_batch(raw[::-1] + raw + raw)
    check_batch(())
    check_batch((1_250_001,) * 128)
    # Both sides of every centilitre boundary through a complete band,
    # including the end of the allowed integer domain.
    for end in (500_000, 10**15):
        check_batch(tuple(end - step * 10_000 + offset
                          for step in range(1, 51) for offset in (-1, 0, 1)
                          if end - step * 10_000 + offset >= 0))


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand()
    sizes = ((0, 0), (1, 1), (32, 1), (129, 17), (130, 129),
             (8192, 1), (8192, 127), (8192, 8192))
    for seed in (1, 2):
        distinct = application.make(seed, 8192, 8192)
        reference = tuple(map(application.prepare, distinct))
        assert len(set(reference)) == 8192
        for n, k in sizes:
            items = application.make(seed, n, k)
            assert type(items) is tuple and len(items) == n
            assert items == application.make(seed, n, k)
            assert len(set(items)) == n
            values = check_batch(items)
            assert len(set(values)) == k
            assert values == tuple(reference[i % k] for i in range(n))
            check_batch(items[1::2] + items[::2])
    left = application.make(1, 129, 17)
    right = application.make(2, 129, 17)
    assert left != right
    check_batch(left[::-1] + right + left + right[::3])


if __name__ == "__main__":
    main()
