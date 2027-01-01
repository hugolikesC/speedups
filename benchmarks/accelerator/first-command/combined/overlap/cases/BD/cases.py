"""Packets for checking the first occurrence of repeated planning records."""


def cases():
    # Visit the oldest, an interior and the newest representative of the
    # length-255 chain. The final new record gets one-based position 128.
    receipt = b"Storage aisle and shelf assignment ".ljust(253, b".")
    short = tuple(receipt + bytes([i]) + b"!" for i in range(124))
    short += (short[0], short[61], short[-1], receipt + b"\xff!")

    # All the splits here use the same byte, including a distant return
    # to the first record down the branch for unequal values.
    front = b"Shift plan for the afternoon parcel dispatch ".ljust(256)
    back = b" carts reserved for the final collection".ljust(256)
    middle = tuple(front + bytes([2*i]) + back for i in range(127))
    middle += (middle[0],)

    # One root bucket receives decreasing lengths. A shorter record can
    # reach a fork whose distinguishing byte lies beyond its own end.
    originals = []
    mixed = []
    for size in range(1920, 255, -128):
        row = b"Loading bay manifest ".ljust(size, b"-")
        changed = row[:-2] + b"B-"
        originals.extend((row, changed))
        mixed.extend((row, changed, row[:-1] + b"C"))
    mixed.extend(reversed(originals))

    # Exercise nil and empty, the branch cutoff and both ends of a line.
    base = b"Gate report ".ljust(257, b".")
    edges = (None, b"", base[:255], base[:256], b"\x00", base, b"\xff")
    edges += tuple(base[:i] + b"\x00" + base[i+1:]
                   for i in (0, 1, 15, 16, 127, 128, 129, 254, 255, 256))
    edges += edges[::-1]
    return (
        ("Short receipts with matching prefixes", short),
        ("Shift plans with one changing byte", middle),
        ("Manifest lengths spaced 128 bytes apart", tuple(mixed)),
        ("Empty reports and boundary edits", edges),
    )
