"""Verify minute boundaries, service-day ordering and batch equivalence."""

import application


def minute(seconds):
    hours, within_hour = divmod(seconds, 3600)
    minutes, _ = divmod(within_hour, 60)
    return hours * 60 + minutes


def check_batch(items):
    expected = tuple(map(minute, items))
    singles = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple
    assert all(type(x) is int and abs(x) < 2**62 for x in batch)
    assert all(type(x) is int for x in singles)
    assert batch == singles == expected


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title

    examples = (0, 59, 60, 61, 3599, 3600, 86_399, 86_400, 90_005, 107_999)
    expected = (0, 0, 1, 1, 59, 60, 1439, 1440, 1500, 1799)
    assert application.convert(86_400) == 1440
    assert tuple(map(application.convert, examples)) == expected
    assert application.fast(examples) == expected
    check_batch(())
    check_batch(examples + (10**12, 0, 10**12))

    pools = []
    for seed in (1, 2):
        for n in (0, 1, 9, 127, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            assert all(type(x) is int and 0 <= x < 108_000 for x in items)
            check_batch(items)
            check_batch(items[::-1])
            check_batch(items[1::2] + items[::2])
            check_batch(items[:7] * 11)
        pools.append(items)

    first, second = pools
    assert first != second
    mixed = first[::2] + second[1::2]
    check_batch(mixed)
    check_batch((first[17], second[42], first[17], 60, 59) * 257)
    check_batch(mixed[::-1])
    print("PASS minute boundaries, both seeds through 8192 items, permutations and mixed repeats")


if __name__ == "__main__":
    main()
