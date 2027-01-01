"""Byte-exact packet examples for short lists and adaptive splits."""


def cases():
    # All 127 distinct tags occupy the middle byte of a 513-byte line.
    # The first tag reappears after every intervening split.
    note = (b"Dispatch board | arrivals per shift | " * 8)[:256]
    reports = tuple(note + bytes([tag]) + note for tag in range(127))
    middle = reports + (note + bytes(1) + note,)

    # Byte 384 separates two 512-byte rows. The next row ends just before
    # it. Five distinct lengths all share the same low seven length bits.
    base = bytes(512)
    marked = base[:384] + b"\xff" + base[385:]
    wider = marked + bytes(128)
    lengths = (
        base, marked, base[:384], base[:128], wider, base[:256],
        b"\x01" + base[1:384], marked, wider, base[:128], base[:384], base,
    )

    # Force a long short-row list and interleave its boundary with long rows.
    labels = tuple(b"P" * 63 + bytes([k]) + b"Q" * 63 for k in range(96))
    edge = labels[0] + b"!"
    short = (None, b"", labels[0], edge) + labels[1:] + (
        b"", b"\x00", labels[37], edge, labels[0], None, labels[-1],
    )

    # A late duplicate takes a hit. The last distinct line matches the tail
    # of the first, forcing a split on byte zero at the largest possible index.
    tags = tuple(b"R" * 127 + bytes([tag]) for tag in range(130, 256))
    last = tags + (tags[61], b"S" + tags[0][1:])

    return (
        ("Distant middle tag", middle),
        ("Shorter than the split position", lengths),
        ("Empty requests and crowded labels", short),
        ("Final split after tail matches", last),
    )
