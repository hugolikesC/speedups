"""Count complete ten-point lines in the usable height of each text frame."""

from operator import itemgetter as _itemgetter


def label():
    return "Full lines per page section on a ten-point grid"


def make(seed, n, k):
    if not n:
        return ()
    document = f"D{seed:010d}"
    start = (9973 * seed) % 72000
    records = []
    for i in range(n):
        page, section = divmod(i, 4)
        height = (start + 7919 * (i % k)) % 72000
        records.append(f"{document} P{page + 1:04d} S{section + 1} H={height:05d}")
    return tuple(records)


def prepare(item):
    """Extract the print engine's five-byte height in hundredths of a point."""
    return item[-5:].encode("ascii")


def finish(value):
    return int(value) // 1000


def fast(items):
    # A complete line consumes exactly 1000 units. Drop the remainder digits.
    whole_lines = _itemgetter(slice(-5, -3))
    return tuple(map(int, map(whole_lines, items)))
