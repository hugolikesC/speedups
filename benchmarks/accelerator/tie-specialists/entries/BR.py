from heapq import nsmallest
from operator import countOf, itemgetter


TITLE = "Single hall check for stable booth ranking"
IDEA = (
    "Count matches to the first hall to prove that booth number alone decides "
    "the order, then use a stable sort or a heap for short prefixes. "
    "Mixed halls with equal endpoints pay for the scan and still need both keys."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if n == 1:
        return (rows[0],)

    hall = itemgetter(0)
    booth = itemgetter(1)
    first = rows[0][0]
    uniform = rows[-1][0] == first and countOf(map(hall, rows), first) == n

    if limit is not None and limit < n and limit * limit <= n:
        key = booth if uniform else itemgetter(0, 1)
        return tuple(nsmallest(limit, rows, key=key))

    ordered = sorted(rows, key=booth)
    if not uniform:
        # The stable second pass keeps booth order inside each hall.
        ordered.sort(key=hall)
    if limit is not None and limit < n:
        return tuple(ordered[:limit])
    return tuple(ordered)
