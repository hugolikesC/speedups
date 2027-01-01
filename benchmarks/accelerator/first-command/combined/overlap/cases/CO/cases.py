def cases():
    # Adjacent descending tail bytes split off one old leaf at a time.
    # Revisit the first value, split at index 126, then revisit the deep leaf.
    codes = (*range(255, 130, -1), 255, 130, 131)
    tail = tuple(b"Storage list with final aisle code " + bytes([c]) for c in codes)

    # Keep both cheap probes equal. The differing positions straddle the
    # midpoint of an odd-length record and the nearby bisection boundaries.
    base = (b"inventory row 0000 " * 60)[:1025]
    variants = []
    for offset in range(1, 34):
        for pos in (512 - offset, 512 + offset):
            variants.append(base[:pos] + b"~" + base[pos+1:])
    middle = (base, *variants, variants[0], base)

    # All lengths share bucket zero. Each positive length has two contents.
    block = bytes(range(256)) * 8
    rows = tuple(block[:128*k] for k in range(1, 17))
    altered = tuple(row[:-1] + b"!" for row in rows)
    lengths = (None, *rows, *altered[::-1], b"", *rows[::-1], *altered, None)

    # Split at the centre on either side of the scalar scan threshold.
    # Values lie just below, at and above the first pivot of 128.
    sizes = (31, 32, 33, 63, 64, 65, 66, 129)
    values = (0, 255, 127, 128, 129, 254, 1, 2, 3, 128, 0, 255, 127, 63, 64, 65)
    pivots = tuple(
        b"-" * (n // 2) + bytes([v]) + b"-" * ((n - 1) // 2)
        for v in values for n in sizes
    )
    return (
        ("Descending aisle codes", tail),
        ("Edits near the middle", middle),
        ("Colliding lengths and empty rows", lengths),
        ("Values around each midpoint", pivots),
    )
