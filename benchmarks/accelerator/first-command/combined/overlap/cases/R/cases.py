"""Exact repeat cases for packets of read-only planning records."""


def cases():
    # A rising middle byte sends each new record down the high branches.
    # Repeat two earlier values, then create a split at the final index.
    order = (*range(125), 124, 0, 255)
    aisle = b"north aisle 001 " * 8
    rising = tuple(aisle + bytes([v]) + aisle for v in order)

    # Two full blocks and three bytes. Include the final-byte shortcut,
    # changes beside each block boundary and an independently copied repeat.
    base = (b"stock row east, " * 513)[:8195]
    blocks = [base]
    for pos, value in ((4095, 0), (4096, 255), (8191, 0), (8192, 255),
                       (8193, 0), (8194, 255)):
        blocks.append(base[:pos] + bytes([value]) + base[pos + 1:])
    blocks.extend((bytes(bytearray(base)), bytes(bytearray(blocks[4]))))

    # Each length has low byte zero. Check both representations of empty
    # alongside the last short length and two independent long trees.
    band = bytes(range(256))
    back = band[::-1]
    shared = (
        None, band, band * 2, band * 3, b"", back, back * 2, back * 3,
        band + back, back + band * 2, None, band * 3, back * 2, b"",
        band, band * 2, back + band * 2, back, band + back, back * 3,
    )

    # The oldest short representative is at the end of the bucket chain.
    short = tuple(b"s" * 254 + bytes([v, 0]) for v in range(127))
    return (
        ("Ascending tags on 257 byte records", rising),
        ("Changes around block boundaries", tuple(blocks)),
        ("Empty and nonempty records in one bucket", shared),
        ("Oldest repeat at the short record limit", short + (short[0],)),
    )
