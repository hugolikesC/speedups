"""Small packets for exact grouping of dispatch and stock reports."""


def _replace(row, at, value):
    return row[:at] + bytes((value,)) + row[at + 1:]


def cases():
    # Successive changes leave the original report at the deep end of
    # the tree. Revisit it, then create the last possible fork and leaf.
    sheet = b"Loading bay checks by rack position".ljust(512, b".")
    ordered = [sheet]
    ordered.extend(_replace(sheet, i, 88) for i in range(192, 317))
    ordered.extend((bytes(bytearray(sheet)), _replace(sheet, 317, 88)))

    # All these lengths have low byte zero. An initial byte split at
    # offset 511 must also route empty and truncated reports safely.
    raw = bytes(range(256)) * 2
    low = _replace(raw, 511, 0)
    padded = (
        raw, low, None, b"", raw[:256], raw * 2, low + raw[:256],
        _replace(raw, 511, 128), _replace(raw, 511, 127), raw[:256],
        low + raw, b"", raw * 2, None, low, raw,
    )

    # Counting backwards leaves a 17-byte leading fragment.
    report = b"Dispatch manifest".ljust(4113, b" ")
    changes = (0, 8, 16, 17, 18, 1040, 1041, 1042, 2064, 2065, 2066, 3089, 4111, 4112)
    blocks = [report]
    blocks.extend(_replace(report, i, 255) for i in changes)
    blocks.extend((report, bytes(bytearray(report)), blocks[6]))

    # A difference between 254 and 255 forces the highest possible cut.
    edges = []
    for size in (24, 25, 2048, 2049):
        row = bytes((254,)) * size
        mid = size // 2
        edges.append(row)
        edges.extend(_replace(row, i, 255) for i in (mid-1, mid, mid+1, size-2))
        edges.extend((row, bytes(bytearray(row)), _replace(row, mid, 255)))

    return (
        ("Distant repeat after ordered rack changes", tuple(ordered)),
        ("Empty and padded reports in one length bucket", padded),
        ("Changes around backward block boundaries", tuple(blocks)),
        ("High byte values near search cutoffs", tuple(edges)),
    )
