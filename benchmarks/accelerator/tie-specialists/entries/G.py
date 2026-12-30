from bisect import bisect_right
from math import isqrt
from operator import itemgetter


TITLE = "Sampled session cutoff with stable burst ordering"
IDEA = (
    "The kth code in a strided sample bounds the kth code in the album, so a "
    "scan can discard later sessions before sorting and keep the entire boundary "
    "session for capture-time comparisons. A sample dominated by late sessions "
    "or a large tie can leave nearly every photo to sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    order = itemgetter(0, 1)
    if limit is None or limit >= n:
        return tuple(sorted(rows, key=order))
    if limit == 1:
        return (min(rows, key=order),)
    if 2 * limit >= n:
        return tuple(sorted(rows, key=order)[:limit])

    code = itemgetter(0)
    step = isqrt(n // limit)
    if step >= 4:
        # At least limit rows in this subset have codes at most ceiling.
        ceiling = sorted(map(code, rows[::step]))[limit - 1]
        picks = [row for row in rows if row[0] <= ceiling]
    else:
        picks = list(rows)

    if len(picks) > 2 * limit:
        picks.sort(key=code)
        boundary = picks[limit - 1][0]
        end = limit
        if picks[end][0] == boundary:
            end = bisect_right(picks, boundary, lo=end, key=code)
        picks = picks[:end]
        if picks[0][0] == boundary:
            order = itemgetter(1)

    # The filter and the code sort both retain import order on ties.
    picks.sort(key=order)
    return tuple(picks[:limit])
