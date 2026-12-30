from heapq import nsmallest


TITLE = "Pack platform and arrival minute into one key"
IDEA = (
    "Each platform gets 10080 consecutive keys, one per minute of the model week, "
    "so a stable integer sort preserves the order of cars arriving together. "
    "If every car uses one platform, sorting on minutes alone would avoid the arithmetic."
)


def _slot(row):
    return row[0] * (7 * 24 * 60) + row[1]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit is None or limit >= len(rows):
        return tuple(sorted(rows, key=_slot))
    if limit == 1:
        return (min(rows, key=_slot),)
    if limit <= len(rows) // 16:
        return tuple(nsmallest(limit, rows, key=_slot))
    return tuple(sorted(rows, key=_slot)[:limit])
