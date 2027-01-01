"""Report packets exercising length groups and splits on unequal bytes."""


def cases():
    tiny = (None, b"\x00", b"")

    # After a long ascending run on the low side, 254 splits the original
    # 255 leaf. The final request must take that new high branch back to zero.
    header = b"Branch order summary, quantities in units. ".ljust(256, b".")
    trailer = b" Monthly total, pending adjustments.".ljust(256, b".")
    codes = (255, *range(125), 254, 255)
    reports = tuple(header + bytes([code]) + trailer for code in codes)

    # Thirty lengths start at slot 127. Linear probing wraps to zero,
    # then 98 other distinct lengths fill all remaining slots.
    lengths = tuple(b"A" * (127 + 128*i) for i in range(30))
    lengths += tuple(b"B" * i for i in range(98))

    # Differences at the endpoints and on either side of an odd midpoint.
    edges = [b"", None, b"\x00", b"\xff", None]
    for width in (16, 17, 33, 65):
        base = b"\x80" * width
        edits = tuple(base[:i] + bytes([v]) + base[i+1:]
                      for i, v in ((0, 0), (width-1, 255),
                                   (width//2, 127), (width//2-1, 129)))
        edges.extend((base, *edits, edits[2], base, edits[0]))
    edges.extend((b"", b"\x01"))  # Last line is new in an existing group.

    return (
        ("Three reports with two empty entries", tiny),
        ("Late split and distant repeat", reports),
        ("Full table of distinct lengths", lengths),
        ("Endpoint and midpoint changes", tuple(edges)),
    )
