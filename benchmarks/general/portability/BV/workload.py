"""Find complete print pages in a vertically stacked production report."""

from bisect import bisect_left
from random import Random


PAGE_HEIGHT = 792
HEADING = 0
ORDER = 1
TOTALS = 2


def project(row):
    """Return the one-based sheet number from the absolute top in points."""
    return row[0] // PAGE_HEIGHT + 1


def special(rows, requests):
    """Find the first band on each sheet in a top-ordered layout."""
    result = []
    for page in requests:
        start = (page - 1) * PAGE_HEIGHT
        i = bisect_left(rows, (start,))
        result.append(i if i < len(rows) and rows[i][0] < start + PAGE_HEIGHT else -1)
    return tuple(result)


def export_pages(rows, requests):
    """Return the complete drawing bands in print order, with () for a miss."""
    pages = []
    for page, i in zip(requests, special(rows, requests)):
        if i == -1:
            pages.append(())
        else:
            end = bisect_left(rows, (page * PAGE_HEIGHT,), i + 1)
            pages.append(rows[i:end])
    return tuple(pages)


def _layout(count, pick):
    # Full-width bands: top, height, role, order number, done, planned.
    rows = []
    origin = 0
    top = 72
    done = planned = 0
    rows.append((36, 24, HEADING, 0, 0, 0))
    for order in range(1, count + 1):
        height = 20 + 12 * pick(3)
        if top + height > 720:
            rows.append((origin + 732, 24, TOTALS, 0, done, planned))
            origin += PAGE_HEIGHT
            rows.append((origin + 36, 24, HEADING, 0, 0, 0))
            top = 72
            done = planned = 0
        target = 1 + pick(120)
        finished = pick(target + 1)
        rows.append((origin + top, height, ORDER, order, finished, target))
        top += height
        done += finished
        planned += target
    rows.append((origin + 732, 24, TOTALS, 0, done, planned))
    return tuple(rows), origin // PAGE_HEIGHT + 1


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    daily, sheets = _layout(520 + pick(141), pick)
    # The print queue stops at its first missing page.
    whole = tuple(range(1, sheets + 2))

    revised, current = _layout(1170 + pick(151), pick)
    # A saved reprint list from a longer revision includes stale references.
    previous = current + 3 + pick(7)
    reprints = [1 + pick(previous) for _ in range(12 + pick(9))]
    reprints.insert(pick(len(reprints) + 1), previous)
    reprints.extend((current, 1))
    return {"ordinary": (daily, whole), "adverse": (revised, tuple(reprints))}
