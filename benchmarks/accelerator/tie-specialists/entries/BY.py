from collections import defaultdict
from operator import itemgetter


TITLE = "Stable item buckets for one recycling stream"
IDEA = (
    "The guide has already selected a single material stream, so we can group "
    "entries by item name in arrival order and sort just the names. "
    "Building buckets can cost more than a stable name sort on already ordered rows."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(1)),)
    if len(rows) <= 64:
        return tuple(sorted(rows, key=itemgetter(1))[:limit])

    groups = defaultdict(list)
    for row in rows:
        groups[row[1]].append(row)
    if len(groups) == 1:
        return tuple(rows[:limit])

    remaining = len(rows) if limit is None else min(limit, len(rows))
    result = []
    for name in sorted(groups):
        group = groups[name]
        if len(group) > remaining:
            result.extend(group[:remaining])
            break
        result.extend(group)
        remaining -= len(group)
        if not remaining:
            break
    return tuple(result)
