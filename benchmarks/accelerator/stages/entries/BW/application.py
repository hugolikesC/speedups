"""Grid references for markers on a tiled drawing canvas."""

from operator import itemgetter


def label():
    return "Label canvas markers by grid row and column"


def make(seed, n, k):
    phase, origin = divmod(seed, 1_000_000)
    points = []
    for i in range(n):
        visit, slot = divmod(i, k)
        # Walk distinct cells, then vary pixel offsets on later visits.
        cell = (origin + 7919 * slot) % 1_000_000
        offset = (phase + 83 * slot + 137 * visit) % 10_000
        row, column = divmod(cell, 1000)
        dy, dx = divmod(offset, 100)
        points.append(b"%05d,%05d" % (100 * column + dx, 100 * row + dy))
    return tuple(points)


def prepare(item):
    """Return the row-major cell number from a fixed-width x,y pair."""
    return int(item[6:9] + item[:3])


def finish(value):
    return b"%03d-%03d" % divmod(value, 1000)


def fast(items):
    # Fixed-width coordinates already contain the zero-padded cell digits.
    row_column = itemgetter(slice(6, 9), slice(3))
    return tuple(map(b"-".join, map(row_column, items)))
