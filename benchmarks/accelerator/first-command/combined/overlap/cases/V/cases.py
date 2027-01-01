"""Exact repeat checks for length buckets and byte decisions."""


def cases():
    # All these lengths share slot zero. Each long length needs its own tree.
    lengths = (384, 128, 512, 256, 640)
    plain = tuple(b"A" * n for n in lengths)
    revised = tuple(b"B" + row[1:] for row in reversed(plain))
    mixed = (None,) + plain + (b"",) + revised + plain[::-1] + revised + (None,)

    # Every new code splits the same leaf at byte 128. The final lookup
    # has to follow 126 unequal edges all the way back to the first row.
    header = b"Dispatch plan |".ljust(128, b" ")
    trailer = b"| Loading bay".ljust(128, b" ")
    codes = tuple(header + bytes([(137 * i) % 256]) + trailer for i in range(127))
    deep = codes + (codes[0],)

    # Follow the equal child instead. Each change retains every previous
    # edit and introduces a difference on a boundary of an odd-sized split.
    page = bytearray(b"x" * 1025)
    versions = [bytes(page)]
    for pos in (1024, 0, 512, 511, 513, 768, 767, 256, 255, 16, 15, 1, 1008, 1023):
        page[pos] = 0
        versions.append(bytes(page))
    edits = tuple(versions + versions[::-1])

    # Exactly 256 bytes stays on the short path. Revisit the oldest last.
    rows = tuple(bytes(range(255)) + bytes([i]) for i in range(64))
    return (
        ("Empty reports and colliding lengths", mixed),
        ("A late return to the first dispatch code", deep),
        ("Page revisions replayed in reverse", edits),
        ("Short binary records at the cutoff", rows + rows[::-1]),
    )
