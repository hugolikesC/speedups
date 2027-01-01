"""Exact repeats and near matches in planning records of different widths."""


def cases():
    text = (b"Warehouse dispatch   bay 17   cartons 063   " * 32)[:1280]

    # Each newly seen code splits the original leaf again. Its delayed
    # replay must follow every negative branch back to index zero.
    middle = tuple(text[:256] + bytes([i]) + text[257:512] for i in range(127))
    replay = middle + (bytes(bytearray(middle[0])),)

    # The only 256-byte row goes through the singleton long-row path.
    short = tuple(text[:254] + bytes([i]) for i in range(120))
    chain = (None, b"", text[:256]) + short + (short[0], None, b"", short[-1], short[0])

    # Different widths share the same length bucket. Each gets its own
    # branches for a changed final byte and a changed first byte.
    widths = tuple(text[:size] for size in range(256, 1281, 128))
    tails = tuple(row[:-1] + b"\xff" for row in reversed(widths))
    heads = tuple(b"\x80" + row[1:] for row in widths)
    collisions = widths + tails + heads + widths[::-1] + tails[::-1] + heads[::-1]

    # Probe both sides of the first bisection and each interior endpoint.
    # The last distinct row creates a branch with the highest possible tag.
    splits = []
    for mask in range(128):
        row = bytearray(text[:257])
        for bit, pos in enumerate((1, 16, 127, 128, 129, 240, 255)):
            if mask & (1 << bit):
                row[pos] ^= 255
        splits.append(bytes(row))

    return (
        ("Original dispatch after 126 splits", replay),
        ("Short records and empty notices", chain),
        ("Colliding lengths with changed ends", collisions),
        ("Interior changes around the midpoint", tuple(splits)),
    )
