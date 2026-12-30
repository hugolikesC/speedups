from bisect import bisect_right
from math import isqrt
from operator import itemgetter


TITLE = "Sampled ticket cutoff with stable boundary ties"
IDEA = (
    "For a short prefix, the k-th lowest sampled ticket bounds the winning tickets, "
    "then a stable ticket sort narrows product comparisons to the prefix and its "
    "boundary ties. A skewed sample can leave all bins to sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    rows = tuple(rows)
    pair = itemgetter(0, 1)
    if limit is None or limit >= len(rows):
        return tuple(sorted(rows, key=pair))
    if limit == 1:
        return (min(rows, key=pair),)

    ratio = len(rows) // limit
    if ratio < 3:
        return tuple(sorted(rows, key=pair)[:limit])

    ticket = itemgetter(0)
    if ratio >= 16:
        # The sample alone contains at least limit bins at or below this bound.
        step = isqrt(ratio)
        ceiling = sorted(map(ticket, rows[::step]))[limit - 1]
        bins = [row for row in rows if row[0] <= ceiling]
        bins.sort(key=ticket)
    else:
        bins = sorted(rows, key=ticket)

    # A later product on the same ticket may sort ahead of the current last bin.
    end = limit
    if len(bins) > limit and bins[limit][0] == bins[limit - 1][0]:
        end = bisect_right(bins, bins[limit][0], limit + 1, key=ticket)
    prefix = bins[:end]
    prefix.sort(key=pair)
    del prefix[limit:]
    return tuple(prefix)
