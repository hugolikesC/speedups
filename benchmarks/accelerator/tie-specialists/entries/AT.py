from collections import defaultdict
from heapq import nsmallest
from operator import itemgetter


TITLE = "Shift start buckets and stable reporting point sort"
IDEA = (
    "The one-digit day and padded clock form a seven-character prefix that sorts "
    "chronologically and excludes duration. Collecting shifts in time order before "
    "a stable point sort avoids parsing, but many distinct starts leave little "
    "sharing between shifts."
)


def _key(row):
    return row[0], row[1][:7]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if limit is not None and limit < n and limit * limit <= n:
        return tuple(nsmallest(limit, rows, key=_key))

    if n < 16:
        ordered = sorted(rows, key=_key)
    else:
        by_start = defaultdict(list)
        for row in rows:
            by_start[row[1][:7]].append(row)
        ordered = []
        for start in sorted(by_start):
            ordered.extend(by_start[start])
        ordered.sort(key=itemgetter(0))

    if limit is not None and limit < n:
        return tuple(ordered[:limit])
    return tuple(ordered)
