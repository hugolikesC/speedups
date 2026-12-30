"""Stable cookbook selection using the minimum menu number."""

from collections import defaultdict
from itertools import filterfalse
from operator import itemgetter


TITLE = "Unused recipes first with stable cooking time buckets"
IDEA = (
    "Menu zero always comes first, so grouping those recipes by cooking time "
    "can fill a prefix without sorting any past menus. When the prefix reaches "
    "past menus, the extra scan and bucket setup can cost more than a direct sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        first = min(filterfalse(itemgetter(2), rows), key=itemgetter(3), default=None)
        if first is None:
            first = min(rows, key=itemgetter(2, 3))
        return (first,)
    if len(rows) <= 32:
        return tuple(sorted(rows, key=itemgetter(2, 3))[:limit])

    # Menu numbers are positive except for zero, the unused marker.
    unused = defaultdict(list)
    for row in rows:
        if not row[2]:
            unused[row[3]].append(row)

    left = len(rows) if limit is None else min(limit, len(rows))
    result = []
    for minutes in sorted(unused):
        bucket = unused[minutes]
        if len(bucket) >= left:
            result.extend(bucket[:left])
            return tuple(result)
        result.extend(bucket)
        left -= len(bucket)

    # Stable passes preserve the input order within exact ties.
    planned = list(filter(itemgetter(2), rows))
    planned.sort(key=itemgetter(3))
    planned.sort(key=itemgetter(2))
    del planned[left:]
    result.extend(planned)
    return tuple(result)
