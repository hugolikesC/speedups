"""Count full-resolution tile columns from packed image metadata."""


def label():
    return "Tile columns for oriented images"


def make(seed, n, k):
    batch = seed - 1
    origin = (batch >> 16) + 1973 * batch
    items = []
    for i in range(n):
        image = (batch + i) & 0xffff
        # Inclusive last column and row in display orientation.
        x = 511 + (origin + 1097 * (i % k)) % 16384
        y = 511 + (971 * batch + 853 * i) % 8192
        turn = (batch + i) & 1
        if turn:
            x, y = y, x
        items.append((image << 33) | (y << 17) | (x << 1) | turn)
    return tuple(items)


def prepare(item):
    """Return the displayed width in pixels after applying the quarter turn."""
    shift = 17 if item & 1 else 1
    return ((item >> shift) & 0xffff) + 1


def finish(value):
    """Allow a partial column of 256-pixel tiles at the right edge."""
    return (value + 255) // 256


def fast(items):
    # The upper byte of the selected coordinate is the last tile index.
    return tuple([1 + ((item >> (25 if item & 1 else 9)) & 0xff)
                  for item in items])
