"""Count tiles of each glaze needed for a horizontal course of a mosaic."""

from bisect import bisect_right
from itertools import accumulate
from random import Random


def label():
    return (
        "Tile counts by glaze for every course of a new mosaic",
        "Tile counts for scattered repairs on a tall mosaic",
    )


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def mosaic(height, strips, colors, shortest, longest):
        rows = []
        for _ in range(strips):
            width = 3 + draw(8)
            bottom = 0
            glaze = draw(colors)
            while bottom < height:
                top = min(height, bottom + shortest + draw(longest - shortest + 1))
                rows.append((glaze, bottom, top, width))
                bottom = top
                glaze = (glaze + 1 + draw(colors - 1)) % colors
        return tuple(rows)

    panel = mosaic(72, 10, 8, 6, 16)
    wall = mosaic(288, 16, 16, 8, 28)
    # Three damage reports each call for three consecutive courses.
    starts = tuple(draw(288 - 2) for _ in range(3))
    repairs = tuple(start + offset for start in starts for offset in range(3))
    return {
        "ordinary": ("load", 8, panel, tuple(range(72))),
        "adverse": ("load", 16, wall, repairs),
    }


def _strips(groups, rows, points):
    """Split at every break in adjacency, even within one physical strip."""
    runs = []
    ends = []
    for i, (_, bottom, top, _) in enumerate(rows):
        if not ends or bottom != ends[-1]:
            ends = []
            runs.append((i, bottom, ends))
        ends.append(top)

    answers = []
    for y in points:
        totals = [0] * groups
        for offset, start, ends in runs:
            if start <= y < ends[-1]:
                index = offset + bisect_right(ends, y)
                color, _, _, width = rows[index]
                totals[color] += width
        answers.append(tuple(totals))
    return tuple(answers)


def special(payload):
    """Answer load queries using a course table or contiguous strip runs."""
    kind, groups, rows, points = payload
    if kind != "load":
        raise ValueError(kind)
    if not points:
        return ()
    blank = (0,) * groups
    if not rows:
        return (blank,) * len(points)

    # A partial span can already rule out a dense grid. Reserve one cell
    # per color at the upper edge to hold the last subtraction.
    limit = min(65536, len(rows) * len(points)) // groups
    _, low, high, _ = rows[0]
    for _, bottom, top, _ in rows:
        if bottom < low:
            low = bottom
        if top > high:
            high = top
        if high - low >= limit:
            return _strips(groups, rows, points)

    length = high - low + 1
    changes = [[0] * length for _ in range(groups)]
    for color, bottom, top, width in rows:
        column = changes[color]
        column[bottom - low] += width
        column[top - low] -= width
    table = tuple(zip(*map(accumulate, changes)))
    return tuple(table[y - low] if low <= y < high else blank for y in points)
