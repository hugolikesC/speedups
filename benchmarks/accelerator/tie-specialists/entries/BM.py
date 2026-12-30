from collections import defaultdict
from heapq import nsmallest
from operator import itemgetter


TITLE = "Two-ended aisle cutoff and stable stock selection"
IDEA = (
    "For a short request of k bins, the lower aisle number of the kth bin "
    "from each end is a safe cutoff if at least k bins are at or below it. "
    "Only aisles contributing to the result need stock parsing, but a low "
    "guess on shuffled bins can waste a scan."
)


def _take(group, needed, secondary):
    # The group is a local list in the original order, all in one aisle.
    if len(group) > 1:
        if needed == 1:
            return [min(group, key=secondary)]
        if 16 * needed < len(group):
            return nsmallest(needed, group, key=secondary)
        group.sort(key=secondary)
    del group[needed:]
    return group


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if n == 1:
        return (rows[0],)
    k = n if limit is None else min(limit, n)

    if 2 * k <= n:
        cutoff = min(rows[k - 1][0], rows[-k][0])
        early = [row for row in rows if row[0] <= cutoff]
        if len(early) >= k:
            # All bins tied at the cutoff are still present in input order.
            if min(early, key=itemgetter(0))[0] == cutoff:
                return tuple(_take(early, k, secondary))
            rows = early

    aisles = defaultdict(list)
    for row in rows:
        aisles[row[0]].append(row)
    result = []
    for aisle in sorted(aisles):
        result.extend(_take(aisles[aisle], k - len(result), secondary))
        if len(result) == k:
            break
    return tuple(result)
