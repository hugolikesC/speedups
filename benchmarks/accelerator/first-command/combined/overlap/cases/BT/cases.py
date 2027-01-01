"""Packets for checking the first equal request in arrival order."""


def cases():
    # Only one row qualifies for the long path. The oldest label is
    # requested again before a fresh label takes one-based slot 128.
    labels = tuple(b"L" * 254 + bytes([i]) for i in range(122))
    short = (None, b"", b"L" * 256) + labels + (labels[0], None, b"L" * 254 + b"\xff")

    # Every new code lies just below the previous split. The common tail
    # forces the search for a difference into the middle of an odd length.
    text = b"packing ticket  " * 16
    reports = tuple(text + bytes([v]) + text for v in range(255, 128, -1))
    middle = reports + (reports[0],)

    # The first split uses offset 900. Some later requests end exactly
    # there, and some omit the whole field. Repeats leave gaps in node IDs.
    low = b"-" * 900 + b"\x00" + b"-" * 123
    high = b"-" * 900 + b"\x01" + b"-" * 123
    lengths = (high, low, high, high[:256], None, high[:257], high[:900],
               low[:901], high[:901], low[:1023], high[:1023], b"",
               low[:900], low[:256], low, high[:901], low[:901], high)

    # All 128 rows are distinct. Offsets 239 and 240 straddle the tail
    # test. Bytes 254 and 255 require a midpoint calculated above byte width.
    binary = tuple(
        bytes([i >> 6]) + b"F" * 238 + bytes([(i >> 4) & 3, 248 + ((i >> 1) & 7)])
        + b"." * 14 + bytes([254 + (i & 1)])
        for i in range(128)
    )
    return (
        ("One long order among short labels", short),
        ("Descending codes inside matching reports", middle),
        ("Truncated orders with missing fields", lengths),
        ("Binary fields around the final sixteen bytes", binary),
    )
