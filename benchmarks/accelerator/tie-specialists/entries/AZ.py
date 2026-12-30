"""Stable tide ordering after bucketing the buoy numbers."""

from operator import itemgetter


TITLE = "Buoy buckets followed by a stable tide sort"
IDEA = (
    "The 24 buoy numbers fit in small buckets that preserve arrival order. "
    "A stable tide sort then keeps buoy order within each tide, though "
    "bucketing can break up an already ordered sequence of tides."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    if len(rows) <= 24:
        ordered = sorted(rows, key=itemgetter(0, 1))
    else:
        # Buoy numbers are one-based. Keep the input order inside each bucket.
        buckets = [[] for _ in range(25)]
        for row in rows:
            buckets[row[1]].append(row)
        ordered = []
        for group in buckets:
            ordered.extend(group)
        del buckets, group
        ordered.sort(key=itemgetter(0))

    if limit is not None and limit < len(ordered):
        del ordered[limit:]
    return tuple(ordered)
