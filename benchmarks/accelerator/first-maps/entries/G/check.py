"""Independent slot enumeration and first-call equivalence checks."""

from application import convert, fast, label, unique


def enumerate_starts(item):
    hours = format(item, "036b")[::-1]
    return sum(
        hours[start:start + 3] == "111"
        for opening in range(0, 36, 6)
        for start in range(opening, opening + 4)
    )


def check_batch(items, independent=False):
    expected = tuple(map(convert, items))
    assert all(type(x) is int and 0 <= x <= 24 for x in expected)
    if independent:
        assert expected == tuple(map(enumerate_starts, items))
    result = fast(items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(type(x) is int for x in result)
    assert result == expected
    return result


def main():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    check_batch(())

    examples = (
        (0, 0),
        (0b101101, 0),
        (0b111, 1),
        (0b1111, 2),
        (0b111111, 4),
        (0b111 << 4, 0),  # Two hours today, one tomorrow
        (0b111 << 5, 0),  # One hour today, two tomorrow
        (0b111111 << 3, 2),
        (0b111 << 33, 1),
        ((7 << 6) | (15 << 18) | (63 << 24), 7),
        ((1 << 36) - 1, 24),
    )
    for item, expected in examples:
        assert convert(item) == expected
        assert check_batch((item,), independent=True) == (expected,)
    check_batch(tuple(item for item, _ in examples), independent=True)

    # Every pair of adjacent day schedules, at every internal boundary.
    for shift in range(0, 30, 6):
        check_batch(tuple(x << shift for x in range(4096)), independent=True)

    pools = []
    for seed in (1, 2):
        for n in (0, 1, 2, 7, 15, 16, 17, 31, 128, 513, 8192):
            items = unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x < 2**36 <= 10**12 for x in items)
            assert unique(seed, n) == items
            check_batch(items, independent=True)
        pools.append(items)

    a, b = pools
    assert a != b and a[0] != b[0]
    saved = check_batch(a[::-1])
    check_batch(a[1::2] + a[::2])
    mixed = tuple(v for pair in zip(a[:4096], b[:4096]) for v in pair)
    check_batch(mixed)
    check_batch((a[0],) + mixed[1:-1] + (a[0],))
    check_batch(tuple(int(str(a[0])) for _ in range(8192)))
    check_batch((a[0], b[0]) * 4096)
    check_batch(mixed[:53] * 127 + mixed[53:84])
    for n in (15, 16, 17, 18, 63):
        for distinct in range(1, n + 1):
            check_batch(tuple(mixed[i % distinct] for i in range(n)))
    assert saved == tuple(map(convert, reversed(a)))
    check_batch(())
    print("Passed hand examples, day boundaries, generation and batch equivalence.")


if __name__ == "__main__":
    main()
