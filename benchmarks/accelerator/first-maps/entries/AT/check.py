"""Check the batch conversion against explicit preview construction by size."""

import application


def count_levels(edge):
    count = 0
    while edge:
        count += 1
        edge //= 2
    return count


def check_batch(items):
    expected = tuple(map(count_levels, items))
    single = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple
    assert all(type(x) is int for x in single)
    assert all(type(x) is int for x in result)
    assert result == single == expected


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title

    # A 13-pixel edge gives levels of 13, 6, 3 and 1 pixels.
    hand = (0, 1, 2, 3, 4, 7, 8, 13, 1920, 65535, 65536, 10**12)
    expected = (0, 1, 2, 2, 3, 3, 4, 4, 11, 16, 17, 40)
    assert tuple(map(application.convert, hand)) == expected
    assert application.fast(hand) == expected
    check_batch(hand)
    check_batch(())
    check_batch((13,) * 73)

    full = []
    for seed in (1, 2):
        for n in (0, 1, 2, 17, 257, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert len(set(items)) == n
            assert items == application.unique(seed, n)
            check_batch(items)
        full.append(items)

    a, b = full
    assert a != b
    check_batch(a[::-1])
    check_batch(b[1::2] + b[::2])
    mixed = a[:41] + b[60:10:-1] + a[:41] + hand
    check_batch(mixed)
    check_batch(mixed[::-1] + mixed)


if __name__ == "__main__":
    main()
