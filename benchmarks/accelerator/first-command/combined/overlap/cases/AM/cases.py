"""Packets that distinguish repeated records from similar records."""


def cases():
    # Every new value disagrees at the same position, even far down the tree.
    prefix = b"Station availability ".ljust(256, b".")
    suffix = b" afternoon".rjust(256, b".")
    long = tuple(prefix + bytes([(197*i + 255) % 256]) + suffix for i in range(126))
    chain = long + (long[-1], long[0])

    # Split first at the middle byte, then at opposite ends on the two sides.
    def panel(a, b, c):
        return bytes([a]) + b"R"*127 + bytes([b]) + b"S"*127 + bytes([c])

    panels = tuple(panel(*values) for values in (
        (0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1),
        (0, 1, 1), (1, 0, 0), (1, 1, 1), (1, 2, 1), (2, 2, 2),
    ))
    branches = panels + panels[1::2] + panels[::-1]

    # Each bucket contains several distinct lengths, including both sides
    # of the 256-byte threshold. Some records differ only in the final byte.
    lengths = (0, 256, 1, 257, 512, 255, 511, 513, 768, 767, 769)
    original = tuple(b"A"*n for n in lengths)
    edited = tuple(row[:-1] + b"B" for row in original if row)
    collision = (None,) + original + edited + original[::-1] + (b"", None) + edited

    # All short lines collide. Revisit the oldest lines and finish on a new one.
    short = tuple(b"Route choices ".ljust(254, b".") + bytes([i]) for i in range(113))
    crowded = short[:-1] + short[:15] + (short[-1],)
    return (
        ("Repeated split at the middle byte", chain),
        ("First and last byte splits on separate branches", branches),
        ("Interleaved length groups with nil and empty records", collision),
        ("Crowded short records with an unseen last entry", crowded),
    )
