"""Rank dock banks without decoding the feed for an unshared stop."""

from math import isqrt
from operator import itemgetter


TITLE = "Shortlist map codes before decoding bike counts"
IDEA = (
    "The kth code in a strided sample bounds the full shortlist, so we keep "
    "all rows through that code and decode only tied stops touching the "
    "requested prefix. A sample dominated by high codes may discard little."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    keep = n if limit is None else min(n, limit)
    code = itemgetter(0)

    if n >= 128 and 16 * keep <= n:
        # At least keep sample rows are at or below this code, even if the
        # sample is skewed. Include every bank on the boundary.
        stride = isqrt(n // keep)
        ceiling = sorted(map(code, rows[::stride]))[keep - 1]
        ordered = [row for row in rows if row[0] <= ceiling]
        ordered.sort(key=code)
    else:
        ordered = sorted(rows, key=code)

    size = len(ordered)
    start = 0
    while start < keep:
        stop = start + 1
        station = ordered[start][0]
        while stop < size and ordered[stop][0] == station:
            stop += 1
        if stop > start + 1:
            banks = ordered[start:stop]
            if start + 1 == keep:
                ordered[start] = min(banks, key=secondary)
            else:
                banks.sort(key=secondary)
                ordered[start:stop] = banks
        start = stop
    return tuple(ordered[:keep])
