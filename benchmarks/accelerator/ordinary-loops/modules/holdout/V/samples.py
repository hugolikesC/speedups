"""Choose the requested version of a repeated name by its definition line.
A similar name, a quoted example and a local helper can intervene.
"""


def cases():
    tiles = (
        b"def total(n):\n"
        b"    s = 0\n"
        b"    for width in range(n):\n"
        b"        s += width * width\n"
        b"    return s\n"
        b"area = total\n"
        b"\n"
        b"def total(n):\n"
        b"    s = 0\n"
        b"    for width in range(n):\n"
        b"        s += 4 * width\n"
        b"    return s"
    )
    early = (
        b"# Fees per shipment\n"
        b"def fee(n):\n"
        b"    return 3 * n\n"
        b"flat_fee = fee\n"
    )
    archive = early + b"# Archived entry from the previous price sheet.\n" * 108
    rates = archive + (
        b"def fee(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += 2 + i // 4\n"
        b"    return s\n"
        b"volume_fee = fee\n"
        b"def fee_credit(n):\n"
        b"    return n // 5\n"
        b"def fee(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += 8 if i < 4 else 6\n"
        b"    return s\n"
    )
    middle = archive.count(b"\n") + 1

    notes = (
        b"def points(n):\n"
        b"    s = 0\n"
        b"    for turn in range(n):\n"
        b"        s += turn + 1\n"
        b"    return s\n"
        b"practice = points\n"
        b'example = """An earlier scoring rule\n'
        b"def points(n):\n"
        b"    return n * 10\n"
        b'"""\n'
    )
    history = notes + b"# End of a previous round of the tournament.\n" * 100
    scores = history + (
        b"def points(n):\n"
        b"    s = 5\n"
        b"    for turn in range(n):\n"
        b"        s += 2 * turn + 1\n"
        b"    return s\n"
        b"round_name = 'final'\n"
    )
    packs = (
        b"def units(n):\n"
        b"    return 6 * n\n"
        b"def bundle(n):\n"
        b"    def units(k):\n"
        b"        return 8 * k\n"
        b"    return units(n) + 1\n"
        b"def units(n):\n"
        b"    return 12 * n\n"
    )
    return (
        (tiles, 1, "total"),
        (tiles, 8, "total"),
        (tiles, 7, "total"),
        (rates, middle, "fee"),
        (rates, middle + 6, "fee"),
        (rates, middle + 8, "fee"),
        (scores, 1, "points"),
        (scores, 8, "points"),
        (scores, history.count(b"\n") + 1, "points"),
        (packs, 4, "units"),
    )
