from collections import defaultdict
from operator import itemgetter


TITLE = "Weight buckets and a stable sort for delayed pickups"
IDEA = (
    "Pickup waits are nonnegative, so emit ready units by packed weight first "
    "and stably sort the remaining weight-ordered units by wait. "
    "If most units are delayed and weights vary widely, building the buckets "
    "can cost more than sorting directly."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(2, 3)),)
    if len(rows) <= 16:
        return tuple(sorted(rows, key=itemgetter(2, 3))[:limit])

    ready = defaultdict(list)
    delayed = defaultdict(list)
    for row in rows:
        (delayed if row[2] else ready)[row[3]].append(row)

    result = []
    for grams in sorted(ready):
        group = ready[grams]
        if limit is not None and len(result) + len(group) >= limit:
            result.extend(group[:limit - len(result)])
            return tuple(result)
        result.extend(group)

    if delayed:
        later = []
        for grams in sorted(delayed):
            later.extend(delayed[grams])
        # Equal waits keep weight order, and equal weights keep input order.
        later.sort(key=itemgetter(2))
        if limit is not None:
            del later[limit - len(result):]
        result.extend(later)
    return tuple(result)
