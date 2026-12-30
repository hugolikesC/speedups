from collections import defaultdict
from heapq import nsmallest
from operator import itemgetter


TITLE = "Stock buckets followed by a stable part code sort"
IDEA = (
    "Collect rows in scan order by units on hand, concatenate buckets from "
    "lowest stock to highest and sort stably on part code alone. "
    "When stock counts vary widely, allocating a list per distinct count "
    "can cost more than sorting on both fields."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    size = len(rows)
    if size < 2:
        return tuple(rows)
    if limit is not None and (limit == 1 or limit <= size // 16):
        return tuple(nsmallest(limit, rows, key=itemgetter(0, 2)))

    if size < 32:
        ordered = sorted(rows, key=itemgetter(0, 2))
    else:
        buckets = defaultdict(list)
        for row in rows:
            buckets[row[2]].append(row)

        # Reuse the first bucket. All lists here belong to this call.
        counts = sorted(buckets)
        ordered = buckets[counts[0]]
        for count in counts[1:]:
            ordered.extend(buckets[count])
        del buckets
        ordered.sort(key=itemgetter(0))

    if limit is not None and limit < size:
        del ordered[limit:]
    return tuple(ordered)
