from collections import defaultdict
from heapq import nsmallest
from itertools import chain
from operator import itemgetter

TITLE = "Stable take buckets and one catalogue sort"
IDEA = (
    "Group files by take number in arrival order, then stably sort the joined "
    "buckets by catalogue code. Many distinct take numbers make the extra lists "
    "costly."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if limit is not None and limit < n and limit * limit <= n:
        return tuple(nsmallest(limit, rows, key=itemgetter(0, 1)))
    if n < 16:
        ordered = sorted(rows, key=itemgetter(0, 1))
    else:
        takes = defaultdict(list)
        for row in rows:
            takes[row[1]].append(row)
        if len(takes) == 1:
            ordered = next(iter(takes.values()))
        else:
            groups = map(takes.__getitem__, sorted(takes))
            ordered = list(chain.from_iterable(groups))
        ordered.sort(key=itemgetter(0))
    if limit is not None and limit < n:
        return tuple(ordered[:limit])
    return tuple(ordered)
