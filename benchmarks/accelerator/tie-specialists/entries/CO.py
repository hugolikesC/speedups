from collections import defaultdict
from heapq import nsmallest
from operator import itemgetter


TITLE = "Sort garden sign panels by post within each colour"
IDEA = (
    "Group panels by colour in arrival order and sort by post only in the groups "
    "needed for the order, using a heap for a short final prefix. When one colour "
    "dominates a full order, grouping saves few comparisons."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)
    if len(rows) < 24:
        ordered = sorted(rows, key=itemgetter(0, 1))
        return tuple(ordered if limit is None else ordered[:limit])

    batches = defaultdict(list)
    for panel in rows:
        batches[panel[0]].append(panel)

    by_post = itemgetter(1)
    remaining = len(rows) if limit is None else min(limit, len(rows))
    result = []
    for colour in sorted(batches):
        batch = batches[colour]
        size = len(batch)
        if 32 * remaining <= size:
            result.extend(nsmallest(remaining, batch, key=by_post))
            break
        batch.sort(key=by_post)
        if remaining < size:
            result.extend(batch[:remaining])
            break
        result.extend(batch)
        remaining -= size
        if remaining == 0:
            break
    return tuple(result)
