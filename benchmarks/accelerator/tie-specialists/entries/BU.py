from heapq import nsmallest
from itertools import groupby
from operator import itemgetter


TITLE = "Stable meter differences within each interval"
IDEA = (
    "Sort by interval start and rank only the needed groups by watt-hour "
    "difference, since the conversion to average watts multiplies every "
    "difference by four. Even a short prefix can require decoding every "
    "reading in the earliest interval."
)


def _difference(row):
    start, _, end = row[2].partition("|")
    return int(end) - int(start)


def _take(group, count):
    size = len(group)
    if size == 1:
        return group
    if count == 1:
        return (min(group, key=_difference),)
    if 16 * count <= size:
        return nsmallest(count, group, key=_difference)
    group.sort(key=_difference)
    return group if count >= size else group[:count]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)

    count = len(rows) if limit is None else min(limit, len(rows))
    minute = itemgetter(0)
    ordered = sorted(rows, key=minute)
    if ordered[0][0] == ordered[-1][0]:
        return tuple(_take(ordered, count))

    result = []
    for _, group in groupby(ordered, minute):
        result.extend(_take(list(group), count - len(result)))
        if len(result) == count:
            break
    return tuple(result)
