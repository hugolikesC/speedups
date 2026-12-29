"""Locate drawing annotations on a grid of printable sheets."""


def label():
    return "Drawing sheet labels for annotation pixels"


def make(seed, n, k):
    """Sample distinct pixels from k different sheets of a tiled canvas."""
    if not n:
        return ()
    first_sheet = (seed - 1) & 16383
    first_pixel = (seed - 1) >> 14
    return tuple(
        (((first_sheet + 509 * (i % k)) & 16383) << 16)
        | ((first_pixel + 1237 * i) & 65535)
        for i in range(n)
    )


def prepare(item):
    """Drop the two local pixel coordinates from a tile-major address."""
    return item >> 16


def _column(index):
    if index < 26:
        return chr(65 + index)
    high, low = divmod(index, 26)
    return chr(64 + high) + chr(65 + low)


def finish(value):
    """Use spreadsheet column letters and a one-based row number."""
    return _column(value & 127) + str((value >> 7) + 1)


def fast(items):
    if not items:
        return ()

    # Notes confined to a single sheet need no lookup tables.
    first = items[0] >> 16
    if items[-1] >> 16 == first:
        for address in items:
            if address >> 16 != first:
                break
        else:
            return (finish(first),) * len(items)

    columns = [None] * 128
    rows = [None] * 128
    labels = []
    for address in items:
        x = (address >> 16) & 127
        y = address >> 23
        column = columns[x]
        if column is None:
            column = columns[x] = (_column(x), [None] * 128)
        name = column[1][y]
        if name is None:
            number = rows[y]
            if number is None:
                number = rows[y] = str(y + 1)
            name = column[1][y] = column[0] + number
        labels.append(name)
    return tuple(labels)
