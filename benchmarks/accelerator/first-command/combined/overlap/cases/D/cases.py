"""Exact repeats among short reports and long reports with shared text."""


def cases():
    # All 128 reports are long. The first half of each odd-length report
    # is identical. The oldest entry reappears just before a final split.
    prefix = (b"loading dock schedule, " * 12)[:256]
    suffix = (b" - awaiting dispatch" * 13)[:256]
    middle = tuple(prefix + bytes([i]) + suffix for i in range(126))
    middle += (prefix + b"\x00" + suffix, prefix + b"\xff" + suffix)

    # Lengths 0, 128, 256 and 384 use the same short chain. The one
    # long report is deferred. The final short entry gets link 128.
    labels = tuple(b"\xff" * (128 * (1 + i % 3) - 1) + bytes([i])
                   for i in range(121))
    chain = (None, b"") + labels + (b"A" * 512, labels[0], b"", None, b"B" * 128)

    # A later 512-byte report must skip a comparison at offset 2047.
    # Include copies from both sides of the 512-byte cutoff.
    short = b"." * 511
    large = b"." * 2048
    changed = large[:-1] + b"!"
    boundary = (short, large, changed, short + b".", short + b"!",
                large + b".", short, large + b"!", changed, short + b".",
                large, large + b".", short + b"!", short + b"\x00")

    # All variants take the same first branch. Their next differences
    # straddle several bisection points, with an equal final byte.
    base = b"X" * 1025
    edits = tuple(b"Y" + base[1:k] + b"Z" + base[k+1:]
                  for k in (1023, 512, 511, 513, 1, 2, 255, 256, 257, 768))
    branches = (base,) + edits + (b"Y" + base[1:],) + edits[::-1] + (base,)

    return (
        ("Distant middle byte repeat", middle),
        ("One long report among short collisions", chain),
        ("Mixed lengths and endings", boundary),
        ("Repeated splits on a shared branch", branches),
    )
