"""Stable ordering of connector lots with equivalent fitting names."""

from heapq import nsmallest
from operator import itemgetter


TITLE = "Group fitting aliases before sorting by connector size"
IDEA = (
    "Each spelling routes to a shared list for its normalized fitting name, so a "
    "stable size sort over the lists in name order preserves complete ties. "
    "Regrouping costs extra space and can disrupt runs already sorted by size."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if n <= 16:
        # Every size occupies seven characters, so the two keys can be joined.
        ordered = sorted(rows, key=lambda row: row[0] + secondary(row))
    else:
        spellings = {}
        groups = {}
        for row in rows:
            name = row[1]
            bucket = spellings.get(name)
            if bucket is None:
                bucket = groups.setdefault(secondary(row), [])
                spellings[name] = bucket
            bucket.append(row)

        names = sorted(groups)
        ordered = groups[names[0]]
        for name in names[1:]:
            ordered.extend(groups[name])

        size = itemgetter(0)
        if limit is not None and 16 * limit < n:
            return tuple(nsmallest(limit, ordered, key=size))
        ordered.sort(key=size)

    if limit is not None and limit < n:
        return tuple(ordered[:limit])
    return tuple(ordered)
