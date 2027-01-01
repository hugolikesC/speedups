"""Packets for checking exact earliest matches among repeated lengths."""


def cases():
    # All lengths end in 255. Only the two 511-byte lines are pending.
    short = tuple(b"s" * 254 + bytes([k]) for k in range(123))
    report = b"t" * 511
    unequal = (report,) + short + (b"u" * 767, short[0], report[:-1] + b"!", short[-1])

    # One actual long repeat behind other lengths in slot zero.
    binary = bytes(range(256))
    equal = (None, binary, binary * 2, b"", binary * 3, None,
             binary * 4, binary + binary, b"")

    # Ascending markers produce a deep path. The final fork at index 126
    # must distinguish 254 and 255, and the last line must find that leaf.
    prefix = b"Depot arrivals and loading lists ".ljust(256, b".")
    suffix = b" confirmed by dispatch".rjust(255, b".")
    markers = (*range(123), 254, 0, 254, 255, 255)
    middle = tuple(prefix + bytes([k]) + suffix for k in markers)

    # Three trees share a length slot with one-byte records. Vary the
    # location of the first mismatch on both sides of each midpoint.
    mixed = []
    for offset in (0, -1, 15, 16, 17, -2, 0, 16, -1, 1, 2):
        mixed.append(bytes([offset % 256]))
        for size in (257, 513, 769):
            at = size // 2 + offset
            mixed.append(b"p" * at + b"Q" + b"p" * (size - at - 1))
    mixed.extend((mixed[1], mixed[6], b"p" * 769))
    return (
        ("One unequal long pair behind short records", unequal),
        ("One matching pair alongside empty records", equal),
        ("Ordered middle markers and a distant repeat", middle),
        ("Interleaved size groups with different last matches", tuple(mixed)),
    )
