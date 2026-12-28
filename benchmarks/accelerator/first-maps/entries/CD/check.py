"""Check language counts against independent inspection of each slot."""

import application


def check(items):
    expected = tuple(sum((mask >> slot) & 1 for slot in range(32)) for mask in items)
    scalar = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple
    assert all(type(value) is int and 0 <= value <= 32 for value in scalar + batch)
    assert batch == scalar == expected


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    # Slots 0, 2 and 31 give three languages even with a large numeric mask.
    masks = (0, 1, 5, 1 << 31, 0x80000005, 0xFFFFFFFF, 5)
    counts = (0, 1, 2, 1, 3, 32, 2)
    assert tuple(map(application.convert, masks)) == counts
    assert application.fast(masks) == counts
    check(masks)
    check(())

    for n in (0, 1, 9, 127, 8192):
        left, right = (application.unique(seed, n) for seed in (1, 2))
        if n:
            assert left != right
        for seed, items in ((1, left), (2, right)):
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(item) is int and 0 <= item < 2**32 for item in items)
            assert items == application.unique(seed, n)
            check(items)
            check(items[1::2] + items[::2])
        check(right[::-1] + left[:8] + right[:8] + left[:8])
    check((0x80000005,) * 8192)


if __name__ == "__main__":
    main()
