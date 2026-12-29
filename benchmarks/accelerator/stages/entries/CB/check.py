"""Check the atlas record format, tile grouping and quadrant paths."""

import application


def verify_batch(items, expected):
    labels = application.fast(items)
    assert type(labels) is tuple
    assert labels == expected
    assert all(type(label) is str for label in labels)


def hand_cases():
    examples = (
        ("00010002@057,091", b"00010002", "0000000000000012"),
        ("00010002@255,255", b"00010002", "0000000000000012"),
        ("00000000@000,000", b"00000000", "0000000000000000"),
        ("80000001@021,132", b"80000001", "2000000000000001"),
        ("AAAA5555@000,099", b"AAAA5555", "2121212121212121"),
        ("FFFFFFFF@255,255", b"FFFFFFFF", "3333333333333333"),
    )
    for item, key, label in examples:
        assert application.prepare(item) == key
        assert application.finish(key) == label
    verify_batch(tuple(e[0] for e in examples), tuple(e[2] for e in examples))
    verify_batch((), ())

    # Exercise each of the nonzero quadrants separately at every level.
    for pos in range(16):
        bit = 1 << (15 - pos)
        for digit, (row, col) in enumerate(((0, bit), (bit, 0), (bit, bit)), 1):
            item = f"{row:04X}{col:04X}@000,000"
            label = "0" * pos + str(digit) + "0" * (15 - pos)
            assert application.finish(application.prepare(item)) == label
            verify_batch((item,), (label,))


def decode(label):
    # Reconstruct the address by descending through the named quadrants.
    row = col = 0
    for digit in label:
        row = 2 * row + (digit in "23")
        col = 2 * col + (digit in "13")
    return f"{row:04X}{col:04X}".encode("ascii")


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    addresses = tuple(map(application.prepare, pool))
    sizes = ((0, 0), (1, 1), (32, 1), (129, 17), (153, 128),
             (8192, 1), (8192, 127), (8192, 8191), (8192, 8192))
    for n, k in sizes:
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        keys = tuple(map(application.prepare, items))
        assert len(set(keys)) == k
        expected = tuple(map(application.finish, keys))
        for i, (item, key, label) in enumerate(zip(items, keys, expected)):
            assert type(item) is str and len(item) == 16
            assert item.isascii() and item.isprintable()
            address, pixel = item.split("@")
            y, x = pixel.split(",")
            assert len(address) == 8 and all(c in "0123456789ABCDEF" for c in address)
            assert all(len(s) == 3 and s.isdigit() and int(s) <= 255 for s in (y, x))
            assert type(key) is bytes and key == address.encode("ascii")
            assert key == addresses[i % k]
            assert type(label) is str and len(label) == 16
            assert all(c in "0123" for c in label)
            assert decode(label) == key
        verify_batch(items, expected)
        verify_batch(items[1::2] + items[::2][::-1],
                     expected[1::2] + expected[::2][::-1])
    return pool


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand_cases()
    left, right = generated(1), generated(2)
    assert left != right and application.prepare(left[0]) != application.prepare(right[0])
    mixed = right[::-7] + left[::3] + left[:1] * 13 + right[::-7]
    verify_batch(mixed, tuple(map(application.finish, map(application.prepare, mixed))))


if __name__ == "__main__":
    main()
