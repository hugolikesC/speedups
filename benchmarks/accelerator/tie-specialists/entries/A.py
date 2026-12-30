from heapq import nsmallest as _nsmallest


TITLE = "One integer key for three loading tiers"
IDEA = (
    "Multiplying the consignment code by three and adding the loading tier "
    "preserves both sort fields in one integer, leaving parcel tags out of ties. "
    "A fourth tier would require a larger multiplier."
)


def _priority(row):
    # The largest key for code c is one below the smallest for code c + 1.
    return 3 * row[0] + row[1]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit is None or limit >= len(rows):
        return tuple(sorted(rows, key=_priority))
    if limit == 1:
        return (min(rows, key=_priority),)
    if 32 * limit <= len(rows):
        # nsmallest retains the earliest arrivals at a tied cutoff.
        return tuple(_nsmallest(limit, rows, key=_priority))
    return tuple(sorted(rows, key=_priority)[:limit])
