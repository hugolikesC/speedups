"""Sort drawing annotations by the sheet headings shown in a file browser."""

from itertools import repeat
from operator import floordiv, mod


def label():
    return "Sortable sheet headings for drawing annotations"


def make(seed, n, k):
    if not n:
        return ()
    first_mark, first_sheet = divmod(seed - 1, 99_999)
    return tuple(
        (1 + (first_sheet + 1024 * (i % k)) % 99_999) * 100_000
        + first_mark + i + 1
        for i in range(n)
    )


def prepare(item):
    """Return the unpadded sheet number used in compact annotation exports."""
    return b"%d" % (item // 100_000)


def finish(value):
    """Make an ASCII heading whose byte order agrees with sheet order."""
    return b"Sheet " + value.zfill(5)


def fast(items):
    if len(items) < 8:
        return tuple(b"Sheet %05d" % (item // 100_000) for item in items)

    sheets = tuple(map(floordiv, items, repeat(100_000)))
    headings = dict.fromkeys(sheets)
    if len(headings) == len(sheets):
        return tuple(map(mod, repeat(b"Sheet %05d"), sheets))

    for sheet in headings:
        headings[sheet] = b"Sheet %05d" % sheet
    return tuple(map(headings.__getitem__, sheets))
