"""Independent checks of packed result generation and standings order."""

import application


def reference(item):
    # Count game categories with base-four division.
    outcomes = [0, 0, 0, 0]
    for _ in range(18):
        item, result = divmod(item, 4)
        outcomes[result] += 1
    losses, overtime_losses, overtime_wins, regulation_wins = outcomes
    wins = 18 - losses - overtime_losses
    points = 3 * regulation_wins + 2 * overtime_wins + overtime_losses
    return int(f"{points}{regulation_wins:02d}{wins:02d}")


def check_batch(items, expected=None):
    direct = tuple(map(application.convert, items))
    if expected is None:
        expected = tuple(map(reference, items))
    result = application.fast(items)
    assert type(result) is tuple and result == direct == expected
    assert all(type(x) is int and abs(x) < 2**62 for x in direct)
    assert all(type(x) is int and abs(x) < 2**62 for x in result)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    check_batch((), ())
    # Three overtime losses, an overtime win and loss, or one regulation
    # win all earn three points. Both tie breakers matter.
    check_batch((0, 0b010101, 0b1001, 3, 0b00011011, 3 << 34),
                (0, 30000, 30001, 30101, 60102, 30101))
    check_batch((0x555555555, 0xAAAAAAAAA, 0xFFFFFFFFF),
                (180000, 360018, 541818))
    check_batch(tuple(outcome << (2 * game) for game in range(18) for outcome in range(4)))

    for size in (0, 1, 7, 31, 32, 127, 8192):
        left = application.unique(1, size)
        right = application.unique(2, size)
        for seed, items in ((1, left), (2, right)):
            assert type(items) is tuple and len(items) == len(set(items)) == size
            assert items == application.unique(seed, size)
            assert all(type(x) is int and 0 <= x < 2**36 and x <= 10**12 for x in items)
            check_batch(items)
        if size:
            assert left != right
    check_batch(left[1::2] + left[::2][::-1])
    check_batch(right[:10] * 9 + left[7:23] + right[:10])
    check_batch((left[4],) * 77)
    check_batch((right[1],) * 40 + (left[3],) + (right[1],) * 40)
    check_batch(left[:2] + right[3:7] + left[:2])


if __name__ == "__main__":
    main()
