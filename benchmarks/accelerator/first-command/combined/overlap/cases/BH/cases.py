"""Arrival patterns for exact reuse within a planning packet."""


def cases():
    # Successive differences of one make an unbalanced tree. The oldest
    # line returns after 124 others. The final insertion uses fork 255.
    left = b"weekly workshop production plan | " * 7
    right = b" | unconfirmed material delivery" * 7
    reports = [left + bytes([v]) + right for v in range(128, 253)]
    reports.extend((reports[0], reports[64], left + b"\xff" + right))

    # All lengths land in slot zero. Return to both ends of its chain.
    chain = [None] + [b"P" * (128 * k) for k in range(1, 31)]
    chain.extend((b"", chain[30], chain[1], b"Q" + chain[1][1:], None,
                  chain[15], chain[1], b""))

    # Exercise the midpoint itself, its successor and reversed ordering.
    # The last request travels through a fork created at position 126.
    ends = [bytes([v]) for v in (255, 0, 127, 128, 254, 1, 0, 255)]
    for v in range(196, 137, -1):
        ends.extend((bytes([v, 255]), bytes([255, v])))
    ends.extend((b"\x00\xff", b"\x00\xff"))

    # The first two interior spans have lengths 12 and 13. Change a
    # single byte on each side of the split and just inside the ends.
    spans = []
    for size in (14, 15, 26, 27, 51, 52, 257, 513):
        base = b"m" * size
        spans.append(base)
        for at in (1, size // 2 - 1, size // 2, size - 2):
            spans.append(base[:at] + b"n" + base[at + 1:])
        spans.extend((base, spans[-2], spans[-1]))

    return (
        ("Ordered changes inside long reports", tuple(reports)),
        ("Many lengths in one slot", tuple(chain)),
        ("Adjacent endpoint thresholds", tuple(ends)),
        ("Interior search boundaries", tuple(spans)),
    )
