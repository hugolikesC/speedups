"""Stable ordering for stage scenery tags."""

from heapq import nsmallest
from operator import itemgetter


TITLE = "Stable cart order within loading waves"
IDEA = (
    "Collect tags in scan order by loading wave and sort only the needed waves "
    "by cart number, using a small heap for a narrow cutoff. "
    "An already ordered manifest still pays for the extra grouping pass."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) < 12:
        return tuple(sorted(rows, key=itemgetter(0, 1))[:limit])

    # Wave numbers are 1 through 4. Cart numbers can be sparse or repeated.
    waves = (None, [], [], [], [])
    for row in rows:
        waves[row[0]].append(row)

    cart = itemgetter(1)
    left = len(rows) if limit is None else min(limit, len(rows))
    ordered = []
    for group in waves:
        if not group:
            continue
        size = len(group)
        if left == 1:
            ordered.append(min(group, key=cart))
            break
        if left * 32 < size:
            ordered.extend(nsmallest(left, group, key=cart))
            break
        group.sort(key=cart)
        if left < size:
            ordered.extend(group[:left])
            break
        ordered.extend(group)
        left -= size
        if left == 0:
            break
    return tuple(ordered)
