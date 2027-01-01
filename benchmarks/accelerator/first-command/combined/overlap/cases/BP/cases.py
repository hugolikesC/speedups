"""Packets that exercise the switch from length chains to byte splits."""


def cases():
    block = bytes(range(256))
    short = tuple(block[:254] + bytes([i]) for i in range(120))
    boundary = (None, b"", block, block + b"\0") + short + (
        block, short[0], b"", block + b"\0",
    )

    # Rising adjacent values keep sending each new line down the high side.
    # The final distinct line creates a split with the largest possible tag.
    tags = tuple(range(129, 255)) + (129, 255)
    ordered = tuple(b"p" * 255 + bytes([tag]) for tag in tags)

    # The final byte agrees. Differences straddle the bisection points.
    note = (b"dispatch note for rack 08 and bay 31 " * 32)[:1025]
    offsets = (512, 511, 513, 496, 527, 528, 480, 543, 544,
               256, 767, 768, 255, 1008, 1023)
    changed = (note,) + tuple(
        note[:pos] + mark + note[pos+1:]
        for pos in offsets for mark in (b"Z", b"!")
    )

    # Twelve independent lengths use slot zero. Each inserts two splits.
    groups = []
    for size in range(256, 1665, 128):
        stem = b"." * (size - 1)
        groups.append((stem + b"\xff", stem + b"\0", b"\0" + stem[1:] + b"\xff"))
    mixed = tuple(group[i] for i in (0, 1, 2, 1, 0, 2) for group in groups)

    return (
        ("Empty values and the short line cutoff", boundary),
        ("Ascending final bytes and a late repeat", ordered),
        ("Edits around the middle of a dispatch note", changed + changed[::-1]),
        ("Interleaved lengths sharing a directory slot", mixed),
    )
