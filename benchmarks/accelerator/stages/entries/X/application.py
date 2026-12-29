"""Locate drawing segments in a top-down atlas of plan sections."""


def label():
    return "Map plan sections to drawing atlas positions"


def make(seed, n, k):
    if n == 0:
        return ()
    drawing = 10000 + seed
    first = (5237 * seed) % 10000
    return tuple(b"%04d/%d/%04d" % ((first + i % k) % 10000, drawing, i + 1)
                 for i in range(n))


def prepare(item):
    """Read the four-digit section label, preserving leading zeros."""
    return item[:4].decode("ascii")


def finish(value):
    """Plan rows count upward. The atlas starts at the upper left."""
    row = int(value[:2])
    column = int(value[2:])
    return (99 - row) * 100 + column


def fast(items):
    """Add the positional contributions of the four ASCII digits directly."""
    if not items:
        return ()
    zero = ord("0")
    padding = (0,) * zero
    # Complement each row digit to reverse the vertical axis.
    row_tens = padding + tuple(range(9000, -1, -1000))
    row_units = padding + tuple(range(900, -1, -100))
    # Subtract the ASCII offset here so the final byte can be added as is.
    column_tens = padding + tuple(range(-zero, 100 - zero, 10))
    return tuple(row_tens[s[0]] + row_units[s[1]] + column_tens[s[2]] + s[3]
                 for s in items)
