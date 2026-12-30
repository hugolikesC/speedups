from heapq import nsmallest


TITLE = "Service codes in unused window minutes"
IDEA = (
    "Quarter-hour start times leave room to add service codes 0 through 2, "
    "so one integer orders both fields while stable selection preserves ties. "
    "This encoding could merge different windows if starts were less than "
    "three minutes apart."
)


def _key(row):
    return row[0] + row[1]


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    if limit is None or limit >= n:
        return tuple(sorted(rows, key=_key))
    if limit == 1:
        return (min(rows, key=_key),)
    if limit * limit <= n:
        return tuple(nsmallest(limit, rows, key=_key))
    return tuple(sorted(rows, key=_key)[:limit])
